"""Replay the bounded CoNLL-2002 typed span count study, offline."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from count_inverse import possible
from skills.bylinescope.scripts.count_bound import SCALE, _bin, _ceil

TYPES = ("LOC", "MISC", "ORG", "PER")
LANGUAGES = ("esp", "ned")
DATA = Path(__file__).with_name("evidence") / "typed02.json"
PIN = "fb0a4c8257a79d870a40c7474d2155f770926f1e3d166973e2d4251167809443"
PANEL_CAP = 5000
CAP = 10000
FLOOR = 9


def load():
    raw = DATA.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("typed score projection changed")
    source = json.loads(raw)
    for split in LANGUAGES:
        overview = source["overview"][split]
        group = [x for x in source["panels"] if x["split"] == split]
        if len(overview) != 13 or len(set(map(tuple, overview))) != 13:
            raise ValueError("expected 12 distinct official results and a baseline")
        for panel in group:
            scores = panel["rows"]
            indices = [i for i, row in enumerate(overview, 1) if scores["ALL"] == row]
            if set(scores) != set(TYPES) | {"ALL"} or indices != ([] if panel["row"] is None else [panel["row"]]):
                raise ValueError("unexpected panel or organizer row")
        matches = [x for x in group if x["row"] is not None]
        if [p["row"] for p in matches] != list(range(1, 13)) or len({p["id"] for p in matches}) != 12:
            raise ValueError("participant panels missing, duplicated or out of order")
    return source


def triples(scores, cap):
    """Enumerate all (gold, hits, predicted) in closed half-unit rounding bins."""
    if type(cap) is not int or not 1 <= cap <= CAP:
        raise ValueError("unsupported gold range")
    (pl, ph), (rl, rh), (fl, fh) = map(_bin, scores)
    for g in range(1, cap + 1):
        for t in range(_ceil(rl * g, SCALE), rh * g // SCALE + 1):
            a = SCALE * t
            lo = max(t, _ceil(a, ph), _ceil(2 * a, fh) - g)
            hi = min(a // pl, 2 * a // fl - g)
            for n in range(lo, hi + 1):
                yield g, t, n


def decompositions(domains):
    """Join two pairs of class rows at each pooled integer triple.

    Inputs are sorted by gold. Two different pairs can have the same sum.
    Keep every decomposition, even when they yield the same total.
    """
    if any(not x for x in domains):
        return []
    order = sorted(range(4), key=lambda i: len(domains[i]))
    a, b, c, d = (domains[i] for i in order)
    pooled = domains[4]

    def pairs(u, v, reserve):
        limit = pooled[-1][0] - reserve
        for left in u:
            g, t, n = left
            if g + v[0][0] > limit:
                break
            for right in v:
                x, y, z = right
                if g + x > limit:
                    break
                yield (g + x, t + y, n + z), left, right

    floor = c[0][0] + d[0][0]
    left = sorted(pairs(a, b, floor))
    if not left:
        return []
    right = defaultdict(list)
    for key, u, v in pairs(c, d, left[0][0][0]):
        right[key].append((u, v))
    back = [order.index(i) for i in range(4)]
    found = []
    for total in pooled:
        gold, hits, predicted = total
        for (g, t, n), u, v in left:
            if g > gold - floor:
                break
            for w, x in right.get((gold - g, hits - t, predicted - n), ()):
                vec = (u, v, w, x)
                found.append(tuple(vec[i] for i in back) + (total,))
    return sorted(found)


def panel_result(panel):
    rows = panel["rows"]
    domains = [list(triples(rows[key], PANEL_CAP)) for key in (*TYPES, "ALL")]
    overall = {g for g, _, _ in domains[-1]}
    # An independent hits-first sweep checks the pooled baseline.
    if overall != possible(rows["ALL"], PANEL_CAP):
        raise ValueError("inverse count check disagrees")
    solutions = decompositions(domains)
    totals = sorted({v[-1][0] for v in solutions})
    return dict(split=panel["split"], id=panel["id"], row=panel["row"], locator=panel["locator"],
                pooled_totals=len(overall), additive_totals=totals, solutions=solutions)


def index_rows(panels, cap):
    """Each bit means one participant panel admits a given class count."""
    masks = [defaultdict(int) for _ in range(5)]
    records = []
    for pos, panel in enumerate(panels):
        rows = []
        for k, tag in enumerate((*TYPES, "ALL")):
            domain = defaultdict(list)
            for g, t, n in triples(panel["rows"][tag], cap):
                masks[k][g] |= 1 << pos
                domain[g].append((t, n))
            rows.append(domain)
        records.append(rows)
    return masks, records


def support(panels, cap=CAP, floor=FLOOR):
    """Return the full thresholded set, not just the most common vector."""
    if not 1 <= floor <= len(panels):
        raise ValueError("invalid support threshold")
    masks, records = index_rows(panels, cap)
    candidates = [sorted((g, m) for g, m in idx.items() if m.bit_count() >= floor)
                  for idx in masks[:4]]

    def descend(prefix, mask, total):
        if len(prefix) == 4:
            mask &= masks[4].get(total, 0)
            if mask.bit_count() >= floor:
                yield prefix, mask
            return
        for g, bits in candidates[len(prefix)]:
            if total + g > cap:
                break
            # More constraints can only remove supporting panels.
            if (mask & bits).bit_count() >= floor:
                yield from descend(prefix + [g], mask & bits, total + g)

    for gold, mask in descend([], (1 << len(panels)) - 1, 0):
        separate, additive = [], []
        for i, rows in enumerate(records):
            if not mask & (1 << i):
                continue
            separate.append(panels[i]["row"])
            overall = rows[4][sum(gold)]
            for counts in product(*(rows[j][g] for j, g in enumerate(gold))):
                if tuple(map(sum, zip(*counts))) in overall:
                    additive.append(panels[i]["row"])
                    break
        yield dict(split=panels[0]["split"], gold=gold, separate=separate, additive=additive)


def summarize(rows, panel_results):
    grid = []
    for cap in (PANEL_CAP, CAP):
        for threshold in range(FLOOR, 13):
            selected = [v for v in rows if sum(v["gold"]) <= cap]
            grid.append(dict(cap=cap, threshold=threshold,
                             separate=sum(len(v["separate"]) >= threshold for v in selected),
                             additive=sum(len(v["additive"]) >= threshold for v in selected)))
    answers = [r for r in rows if len(r["additive"]) >= 10]
    sizes = Counter(len(p["additive_totals"]) for p in panel_results)
    return dict(grid=grid, at_least_ten=answers,
                pooled=sum(p["pooled_totals"] for p in panel_results),
                additive=sum(len(p["additive_totals"]) for p in panel_results),
                empty=sizes[0], unique=sizes[1], multiple=len(panel_results)-sizes[0]-sizes[1])


def worked_example(source):
    """A hypothetical vector that passes each printed row in eleven Dutch panels."""
    gold = [771, 5935, 877, 2208]
    panel = next(p for p in source["panels"] if p["split"] == "ned" and p["row"] == 1)
    counts = []
    for key, value in zip((*TYPES, "ALL"), gold + [sum(gold)], strict=True):
        options = [v for v in triples(panel["rows"][key], value) if v[0] == value]
        if len(options) != 1:
            raise ValueError("example requires one witness per row")
        counts.append(options[0])
    return dict(hypothesis=gold, example_panel=panel["id"], classes=counts[:4],
                class_sum=list(map(sum, zip(*counts[:4]))), overall=list(counts[-1]))



def study(source):
    results = [panel_result(p) for p in source["panels"]]
    details = dict(order=[*TYPES, "ALL"], units=["gold", "hits", "predicted"],
                   cap=PANEL_CAP, panels=results, vectors=[])
    summary = {"example": worked_example(source)}
    for split in LANGUAGES:
        group = [p for p in source["panels"] if p["split"] == split and p["row"]]
        vectors = list(support(group))
        details["vectors"].extend(vectors)
        selected = [p for p in results if p["split"] == split and p["row"]]
        summary[split] = summarize(vectors, selected)
    raw = json.dumps(details, separators=(",", ":"), sort_keys=True).encode()
    summary["detail_sha256"] = sha256(raw).hexdigest()
    summary["solutions_including_variants"] = sum(len(r["solutions"]) for r in results)
    return dict(summary=summary, details=details)


def comparison(summary):
    rows = [r for s in LANGUAGES for r in summary[s]["grid"]
            if r["cap"] == CAP and r["threshold"] == 10]
    return sum(r["separate"] for r in rows), sum(r["additive"] for r in rows)


def verify_pdfs(directory, source):
    for paper, digest in source["pdf_sha256"].items():
        file = directory / (paper + ".pdf")
        if not file.is_file() or file.stat().st_size > 16_000_000 or sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError("missing or changed PDF: " + paper)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--json", action="store_true", help="all panel solutions and support lists")
    cli.add_argument("--pdf-dir", type=Path, help="also verify the identities of 13 local ACL PDFs")
    args = cli.parse_args()
    source = load()
    if args.pdf_dir:
        verify_pdfs(args.pdf_dir, source)
    result = study(source)
    result["pdf_hashes_checked"] = args.pdf_dir is not None
    if args.json:
        print(json.dumps(result, sort_keys=True))
        return
    print("CoNLL-2002 | candidate vectors supported by >=10/12 panels | total <=10,000")
    print("Language     separate  additive       LOC MISC ORG PER")
    for split in LANGUAGES:
        summary = result["summary"][split]
        row = next(r for r in summary["grid"] if r["cap"] == CAP and r["threshold"] == 10)
        print(f"{split:12} {row['separate']:8} {row['additive']:9}      "
              + " or ".join(str(a["gold"]) for a in summary["at_least_ten"]))
    example = result["summary"]["example"]
    print("Dutch hypothetical vector", example["hypothesis"], "| gold, hits, predictions")
    print("Class sum", example["class_sum"], "vs pooled", example["overall"])
    print("These are conditional integer solutions. Doubling every count preserves the scores.")
    print("Source mode:", "numeric projection + PDF hash check" if args.pdf_dir else "numeric projection only")


if __name__ == "__main__":
    main()
