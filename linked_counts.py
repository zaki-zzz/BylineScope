"""Can one gold entity count explain every system's printed P, R and F1?"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from skills.bylinescope.scripts.count_bound import check, possible_totals
from count_inverse import feasible, possible

PROJECTION = Path(__file__).with_name("evidence") / "conll03.json"
PIN = "4e1e328910831b96cbe35c5bcd13c768d5d71a2176aa5b888ec30ad2841c9653"


def load(pdf=None):
    data = PROJECTION.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != PIN:
        raise ValueError("numeric projection changed")
    source = json.loads(data)
    if pdf is not None:
        from count_pdf import extract
        from recheck import MAX_FILE

        if not pdf.is_file() or pdf.stat().st_size > MAX_FILE:
            raise ValueError("select the original W03-0419.pdf")
        with pdf.open("rb") as f:
            projection = extract(f.read(MAX_FILE + 1))
        if source != projection:
            raise ValueError("PDF and numeric projection disagree")
    return source


def edits(scores):
    for col, field in enumerate(("precision", "recall", "f1")):
        for delta in (-1, 1):
            changed = list(scores)
            point = int(changed[col].replace(".", "")) + delta
            changed[col] = f"{point // 100}.{point % 100:02d}"
            yield field, delta, changed


def evaluate(scores, gold):
    # The direct control does not use the forward witness or the interval check.
    truth = feasible(scores, gold)
    result = check(gold, *scores, pooled=True)
    if result["witness"] is not None:
        tp, predicted = result["witness"]
        ratios = [(tp, predicted), (tp, gold), (2 * tp, gold + predicted)]
        if not 1 <= tp <= min(gold, predicted) or any(
                2 * abs(10_000 * a - int(cell.replace(".", "")) * b) > b
                for (a, b), cell in zip(ratios, scores, strict=True)):
            raise ValueError("invalid witness")
    return dict(scores=scores, feasible=truth, **result)


def rates(items):
    return dict(cases=len(items), feasible=sum(row["feasible"] for row in items),
                infeasible=sum(not row["feasible"] for row in items),
                interval_misses=sum(not r["feasible"] and r["continuous"] for r in items),
                count_misses=sum(not r["feasible"] and r["state"] == "compatible" for r in items),
                interval_flags=sum(r["feasible"] and not r["continuous"] for r in items),
                count_flags=sum(r["feasible"] and r["state"] == "difference" for r in items))


def intersection(scores, cap):
    """No input from Table 2. Cross-check BOTH full sets before intersecting."""
    common = set(range(1, cap + 1))
    sizes = []
    for ordinal, row in enumerate(scores, 1):
        candidates = possible_totals(row, cap)
        if candidates != possible(row, cap):
            raise ValueError(f"denominator replays differ at row {ordinal}")
        common.intersection_update(candidates)
        sizes.append(len(common))
    return sorted(common), sizes


def replay(source, *, details=False):
    languages = {}
    rows, controls = [], []
    for group in source["groups"]:
        lang, cap = group["language"], group["tokens"]
        candidates, sizes = intersection(group["scores"], cap)
        gold = sum(group["counts"])
        multiples = [x for x in candidates if x % gold == 0]
        summary = dict(token_cap=cap, after_each_row=sizes, stated=gold,
                       minimum=min(candidates, default=None), includes_stated=gold in candidates,
                       multiples=multiples, other_solutions=len(candidates) - len(multiples),
                       totals_sha256=sha256(json.dumps(candidates, separators=(",", ":")).encode()).hexdigest())
        if details:
            summary["totals"] = candidates
        languages[lang] = summary
        for i, scores in enumerate(group["scores"], 1):
            row = dict(language=lang, row=i, **evaluate(scores, gold))
            rows.append(row)
            if row["feasible"]:
                for field, delta, change in edits(scores):
                    controls.append(dict(language=lang, row=i, field=field, step=delta,
                                         **evaluate(change, gold)))
    report = dict(languages=languages, original=rates(rows), edits=rates(controls))
    if details:
        report.update(assumption="one pooled entity count per language, closed rounding bins",
                      original_rows=rows, edited_rows=controls)
    return report


def print_summary(report, verified):
    print("CoNLL-2003 | pooled entities | Tables 1, 2 and 5")
    print("Verified local PDF" if verified else "Bundled numeric projection only")
    for language, group in report["languages"].items():
        sizes = group["after_each_row"]
        print(f"{language}: {sizes[0]} -> {sizes[-1]} totals after 1 -> {len(sizes)} rows, "
              f"minimum {group['minimum']}, Table 2 sum {group['stated']}, "
              f"included {group['includes_stated']}")
    for label in ("original", "edits"):
        r = report[label]
        print(f"{label}: {r['feasible']}/{r['cases']} compatible, "
              f"misses among {r['infeasible']} infeasible (interval/count) "
              f"{r['interval_misses']}/{r['count_misses']}, "
              f"flags among {r['feasible']} feasible {r['interval_flags']}/{r['count_flags']}")
    print("A feasible count is one possible explanation. See COUNTS.md for assumptions.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pdf", type=Path, help="verify a local copy of W03-0419.pdf with Poppler")
    mode.add_argument("--pooled", nargs=4, metavar=("G", "P", "R", "F1"),
                      help="check one pooled row, e.g. 5648 88.99 88.54 88.76")
    parser.add_argument("--json", action="store_true", help="include every candidate, witness and edit")
    args = parser.parse_args()
    if args.pooled:
        g, *scores = args.pooled
        if not g.isascii() or not g.isdecimal():
            raise ValueError("gold must be a positive decimal integer")
        result = check(int(g), *scores, pooled=True)
        print(json.dumps(dict(gold=int(g), scores=scores, pooled=True, **result)))
        return
    source = load(args.pdf)
    report = replay(source, details=args.json)
    if args.json:
        print(json.dumps(dict(schema="linked-counts/1", original_pdf_sha256=source["sha256"],
                              projection_sha256=PIN, verified_pdf=args.pdf is not None, **report)))
    else:
        print_summary(report, args.pdf is not None)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
