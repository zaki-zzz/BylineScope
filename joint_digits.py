"""Compare two published checks on stipulated row pairings and synthetic edits."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from math import comb
import argparse
import json
import sys
from pathlib import Path
from decimal import Decimal

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import joint_report
import paired_report

NAMES = ("AB", "AC", "BC")
PAIRS = tuple(combinations(range(3), 2))
FIELDS = (
    "originals",
    "original_rejects",
    "out_of_range",
    "edited",
    "pair_reject",
    "joint_extra",
    "still_possible",
    "missed_conflicts",
    "false_rejects",
)


def check(flag, *details):
    if not flag:
        raise ArithmeticError(details)


def printed(number, places):
    v = str(int(number * 10**places + Q(1, 2))).zfill(places + 1)
    return v[:-places] + "." + v[-places:]


@lru_cache(None)
def raw_p(x, y):
    return min(Q(1), Q(2 * sum(comb(x + y, j) for j in range(min(x, y) + 1)), 2 ** (x + y)))


@lru_cache(None)
def options(n, a, b, r):
    result = defaultdict(list)
    for x in range(max(0, a + b - n), min(a, b) + 1):
        result[printed(raw_p(a - x, b - x), r)].append(x)
    return dict(result)


def intervals(n, totals, ps, r):
    return [options(n, totals[i], totals[j], r).get(p, ()) for (i, j), p in zip(PAIRS, ps)]


def oracle(n, totals, spans):
    # Split the sample by A. Inside each stratum, B and C have fixed counts.
    # All their integer overlaps within the ordinary two-set bounds are possible.
    a, b, c = totals
    xs, ys, zs = spans
    if not all(spans):
        return False
    for x, y in product(xs, ys):
        low = max(0, x + y - a) + max(0, b - x + c - y - (n - a))
        high = min(x, y) + min(b - x, c - y)
        if any(low <= z <= high for z in zs):
            return True
    return False


def from_counts(counts):
    check(len(counts) == 8 and all(type(x) is int and x >= 0 for x in counts), counts)
    bits = (4, 2, 1)
    margins = [sum(v for k, v in enumerate(counts) if k & m) for m in bits]
    hits = [sum(v for k, v in enumerate(counts) if k & bits[i] and k & bits[j]) for i, j in PAIRS]
    return margins, hits


@lru_cache(None)
def base(n, a, b, p):
    return paired_report.check(n, a, b, p)["matched"] > 0


def analyze(n, totals, acc, ps, r):
    spans = intervals(n, totals, ps, r)
    three = oracle(n, totals, spans)
    checks = [base(str(n), acc[i], acc[j], p) for (i, j), p in zip(PAIRS, ps)]
    check(checks == list(map(bool, spans)), (n, totals, ps))
    row = joint_report.check(str(n), *acc, *ps)
    ok = row["status"] == "compatible"
    check(
        row["shared"] == int(all(checks)) and row["feasible"] == int(ok),
        "solver mismatch",
        n,
        totals,
        ps,
    )
    if ok:
        w = row["witness"]
        m, hits = from_counts(w["cells"])
        check(sum(w["cells"]) == n and m == totals == w["totals"])
        check(all(h in s for h, s in zip(hits, spans)), hits)
        check(w["distances"] == [m[i] + m[j] - 2 * x for (i, j), x in zip(PAIRS, hits)])
    else:
        check(row["witness"] is None)
    category = "still_possible" if ok else "joint_extra" if all(checks) else "pair_reject"
    return category, row, three


def mutations(ps, r):
    for j, name in enumerate(NAMES):
        for k in range(r):
            for ch in "0123456789":
                if ch == ps[j][k + 2]:
                    continue
                new = list(ps)
                new[j] = ps[j][: 2 + k] + ch + ps[j][3 + k :]
                yield name, k + 1, new


ROOT = Path(__file__).resolve().parent / "evidence/digits"
PREFIX = Path("tsml_eval/testing/_test_results_files/classification")


def from_source(checkout):
    """Validate an already downloaded upstream data snapshot without importing it."""
    base = Path(checkout) / PREFIX
    known = json.loads((ROOT / "inputs.json").read_bytes())
    found = {}
    counts = Counter()
    for p in base.glob("*/Predictions/*/*"):
        if p.name.casefold() == "testresample0.csv" and p.is_file():
            found[p.relative_to(base).as_posix()] = p
            counts[p.parent.name] += 1
    selected = {k: f for k, f in found.items() if counts[f.parent.name] >= 3}
    check(selected.keys() == known.keys(), "different fixture roster")
    groups = defaultdict(dict)
    labels = {}
    for name, src in sorted(selected.items()):
        classifier, _, dataset, _ = Path(name).parts
        data = src.read_bytes().replace(b"\r\n", b"\n")
        check(sha256(data).hexdigest() == known[name], "file digest", name)
        lines = data.decode("utf8").splitlines()
        head = lines[0].split(",")
        check(
            head[:2] == [dataset, classifier] and head[2].lower() == "test" and head[3] == "0",
            "header",
            name,
        )
        truth = []
        bits = []
        for row in lines[3:]:
            actual, predicted = map(Decimal, row.split(",")[:2])
            check(actual.is_finite() and predicted.is_finite(), "non-numeric", name)
            truth.append(actual)
            bits.append("1" if actual == predicted else "0")
        check(truth and labels.setdefault(dataset, truth) == truth, "row order", name)
        check(
            abs(Decimal(bits.count("1")) / len(bits) - Decimal(lines[2].split(",")[0]))
            < Decimal("1e-12"),
            "accuracy",
            name,
        )
        groups[dataset][classifier] = "".join(bits)
    check(groups == json.loads((ROOT / "binary.json").read_bytes()), "correctness mismatch")
    return len(selected)


def replay():
    raw = (ROOT / "binary.json").read_bytes().replace(b"\r\n", b"\n")
    check(
        sha256(raw).hexdigest()
        == "d5a03213a8c673a0222a9081fc1e60906d2cee5c8e9d7450c1e4d35baa04ba50",
        "input changed",
    )
    groups = json.loads(raw)
    check(
        {name: len(cols) for name, cols in groups.items()}
        == dict(ArrowHead=4, Chinatown=3, ItalyPowerDemand=7, Trace=3),
        "datasets",
    )
    result = {}
    for r in (3, 2, 4):
        stats = {}
        first = None
        event_log = sha256()
        for ds in sorted(groups):
            models = groups[ds]
            counts = Counter({k: 0 for k in FIELDS})
            for names in combinations(sorted(models), 3):
                seq = [models[m] for m in names]
                n = len(seq[0])
                check(all(len(s) == n and set(s) <= {"0", "1"} for s in seq) and 0 < n <= 5000)
                patterns = Counter(int("".join(row), 2) for row in zip(*seq))
                cells = [patterns[k] for k in range(8)]
                totals, hits = from_counts(cells)
                acc = [printed(Q(100 * a, n), 2) for a in totals]
                ps = [
                    printed(raw_p(totals[i] - x, totals[j] - x), r)
                    for (i, j), x in zip(PAIRS, hits)
                ]
                # At N <= 5000 each two-place accuracy fixes a unique integer total.
                check(all(x in s for x, s in zip(hits, intervals(n, totals, ps, r))))
                category, original, valid = analyze(n, totals, acc, ps, r)
                check(valid, "source table missing")
                counts["original_rejects"] += int(category != "still_possible")
                counts["originals"] += 1
                for name, pos, mutation in mutations(ps, r):
                    if any(Q(x) > 1 for x in mutation):
                        counts["out_of_range"] += 1
                        continue
                    category, row, valid = analyze(n, totals, acc, mutation, r)
                    counts["missed_conflicts"] += int(category == "still_possible" and not valid)
                    counts["false_rejects"] += int(category != "still_possible" and valid)
                    counts["edited"] += 1
                    counts[category] += 1
                    event = [ds, names, name, pos, mutation, category]
                    event_log.update(
                        (json.dumps(event, separators=(",", ":")) + "\n").encode("ascii")
                    )
                    if first is None and category == "joint_extra":
                        first = dict(
                            dataset=ds,
                            models=list(names),
                            source_cells=cells,
                            original=original["input"],
                            changed=row["input"],
                            edge=name,
                            digit=pos,
                            conflict=row["conflict"],
                        )
            check(counts["edited"] + counts["out_of_range"] == counts["originals"] * 27 * r)
            check(
                counts["edited"]
                == sum(counts[k] for k in ("pair_reject", "joint_extra", "still_possible"))
            )
            stats[ds] = dict(counts)
        total = {key: sum(row[key] for row in stats.values()) for key in FIELDS}
        check(total["originals"] == 41)
        result[str(r)] = dict(
            datasets=stats, total=total, first=first, event_sha256=event_log.hexdigest()
        )
    check(result["3"]["total"]["joint_extra"] > 0, "no reduction")
    for entry in result.values():
        check(
            not any(
                entry["total"][k]
                for k in ("original_rejects", "missed_conflicts", "false_rejects")
            ),
            "disagreement",
            entry["total"],
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        help="Check a local tsml-eval checkout against the fixture manifest first",
    )
    args = parser.parse_args()
    if args.source:
        print("Verified", from_source(args.source), "source files", file=sys.stderr)
    print(json.dumps(replay(), indent=2))
