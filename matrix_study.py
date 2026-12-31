"""Replay controlled edits of paired p values from six item-keyed score matrices."""

import argparse
import json
import sys
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from joint_digits import PAIRS, check, mutations, printed, raw_p
from joint_report import check as report, exclusion
from paired_report import margins, tails

ROOT = Path(__file__).resolve().parent / "evidence" / "matrices"
TASKS = ("boolq", "gsm8k", "hellaswag", "imdb", "openbook_qa", "truthful_qa")


def validate(names, rows):
    for keys in (names, [key for key, _ in rows]):
        check(all(isinstance(k, str) and k.strip() for k in keys), "empty key")
        check(sorted(set(keys)) == keys, "duplicate or unsorted key")
    check(3 <= len(names) <= 53 and 1 <= len(rows) <= 5000, "matrix dimensions")
    for _, bits in rows:
        check(isinstance(bits, str) and len(bits) == len(names) and set(bits) <= set("01-"),
              "invalid score row")


def convert(path, digest):
    """Read only a digest-matched local Parquet file. Optional dependency."""
    check(sha256(path.read_bytes()).hexdigest() == digest, "source SHA-256", path.name)
    import duckdb

    with duckdb.connect(config={"threads": 1}) as db:
        table = db.read_parquet(str(path))
        check(table.columns[0] == "item_key", "missing item_key")
        names = table.columns[1:]
        rows = []
        for key, *scores in table.fetchall():
            check(all(x is None or x in (0.0, 1.0) for x in scores), "nonbinary input")
            rows.append([key, "".join("-" if x is None else str(int(x)) for x in scores)])
    rows.sort()
    validate(names, rows)
    return [names, rows]


def retained(names, rows, policy):
    """Select complete items OR complete models from the original matrix."""
    validate(names, rows)
    if policy == "rows":
        rows = [(key, bits) for key, bits in rows if "-" not in bits]
        check(rows, "no complete items")
    elif policy != "cols":
        raise ValueError("expected rows or cols")
    columns = {}
    for j, name in enumerate(names):
        bits = "".join(row[j] for _, row in rows)
        if "-" not in bits:
            columns[name] = int(bits, 2)
    check(len(columns) >= 3, "insufficient complete models")
    return len(rows), columns


def bin_text(p):
    return f"{p // 1000}.{p % 1000:03d}"


def edge(n, x, y):
    """Index all attainable three-place p bins by their disagreement ranges."""
    a, b = x.bit_count(), y.bit_count()
    delta = abs(a - b)
    ranges = {}
    for k, p in enumerate(tails(delta, min(a, b, n - a, n - b), 1000)):
        distance = delta + 2 * k
        lo = ranges.get(p, (distance,))[0]
        ranges[p] = (lo, distance)
    d = (x ^ y).bit_count()
    p = printed(raw_p((d - delta) // 2, (d + delta) // 2), 3)
    code = int(p.replace(".", ""))
    lo, hi = ranges[code]
    check(lo <= d <= hi and (d - lo) % 2 == 0, "original pair missing")
    edits = []
    for place in (100, 10, 1):
        digit = code // place % 10
        for new in range(10):
            if new != digit:
                edits.append(code + (new - digit) * place)
    return code, ranges, edits


def classify(n, ab, ac, bc):
    if ab is None or ac is None or bc is None:
        return 1
    return 3 if exclusion(n, ab, ac, bc) is None else 2


def decisions(n, edges):
    """One byte per event. Zero is out of range or unchanged."""
    original = [p for p, _, _ in edges]
    spans = [bins[p] for p, bins, _ in edges]
    original_status = classify(n, *spans)
    events = bytearray()
    for i, (_, bins, edits) in enumerate(edges):
        for new in edits:
            spans[i] = bins.get(new)
            events.append(0 if new > 1000 else classify(n, *spans))
        spans[i] = bins[original[i]]
    for i, j in PAIRS:
        if original[i] == original[j]:
            events.append(0)
            continue
        swapped = spans.copy()
        swapped[i] = edges[i][1].get(original[j])
        swapped[j] = edges[j][1].get(original[i])
        events.append(classify(n, *swapped))
    return original_status, events


def example(n, names, accuracies, ps, kind, event):
    before = [bin_text(p) for p in ps]
    if kind == "digit":
        after = list(mutations(before, 3))[event][2]
    else:
        after = before.copy()
        i, j = PAIRS[event]
        after[i], after[j] = before[j], before[i]
    fields = [str(n), *(accuracies[name] for name in names)]
    original = report(*fields, *before)
    changed = report(*fields, *after)
    check(original["status"] == "compatible" and changed["status"] == "joint-conflict",
          "example disagrees with CLI")
    return dict(models=list(names), original=original["input"], changed=changed["input"],
                conflict=changed["conflict"])


def study(names, rows, policy):
    n, columns = retained(names, rows, policy)
    acc = {}
    for name, mask in columns.items():
        a = mask.bit_count()
        acc[name] = printed(Fraction(100 * a, n), 2)
        check(margins(n, acc[name]) == (a, a), "ambiguous total")
    pairs = {(a, b): edge(n, columns[a], columns[b]) for a, b in combinations(columns, 2)}
    digest = sha256()
    totals = {"digit": Counter(), "swap": Counter()}
    first = {}
    triples = rejected = 0
    for triple in combinations(columns, 3):
        edges = [pairs[key] for key in combinations(triple, 2)]
        original, events = decisions(n, edges)
        rejected += int(original != 3)
        digest.update(events)
        triples += 1
        for kind, cases in (("digit", events[:81]), ("swap", events[81:])):
            total = totals[kind]
            for code in range(4):
                total[code] += cases.count(code)
            if 2 in cases:
                total["affected"] += 1
                if kind not in first:
                    first[kind] = example(n, triple, acc, [p for p, _, _ in edges],
                                          kind, cases.index(2))
    check(rejected == 0, "original rejected", rejected)
    result = dict(items=n, models=len(columns), original_items=len(rows),
                  missing=sum(bits.count("-") for _, bits in rows), triples=triples,
                  original_rejects=rejected, decisions_sha256=digest.hexdigest())
    for kind, total in totals.items():
        edited = total[1] + total[2] + total[3]
        check(edited + total[0] == triples * (81 if kind == "digit" else 3), "event count")
        result[kind] = dict(excluded=total[0], edited=edited, pair_reject=total[1],
                            joint_extra=total[2], still_possible=total[3],
                            affected_triples=total["affected"], first=first.get(kind))
    return result


def replay(source=None):
    manifest = json.loads((ROOT / "sources.json").read_bytes())
    check(tuple(manifest) == TASKS, "task list changed")
    out = {"rows": {}, "cols": {}}
    for task, hashes in manifest.items():
        raw = (ROOT / (task + ".json")).read_bytes().replace(b"\r\n", b"\n")
        check(sha256(raw).hexdigest() == hashes["matrix"], "matrix SHA-256", task)
        matrix = json.loads(raw)
        if source is not None:
            check(convert(source / (task + ".parquet"), hashes["parquet"]) == matrix,
                  "matrix differs from source", task)
        for policy in out:
            out[policy][task] = study(*matrix, policy)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="verify six local score Parquets via DuckDB")
    print(json.dumps(replay(parser.parse_args().source), indent=2))
