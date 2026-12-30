"""Exact pair order under every subset of whole-sentence reference updates."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path

from archive_counts import require

RECORD = Path(__file__).with_name("evidence") / "outputs03.json"
PIN = "6f835875c0a745bc4a161e44e3cfca85003cfccea00e453df1f1d99d78dea130"


def sign(x):
    return (x > 0) - (x < 0)


def merge(bucket, key, ways, cost, witness):
    """Sum multiplicities and retain one cheapest subset as an integer mask."""
    if key in bucket:
        count, least, example = bucket[key]
        ways += count
        if least <= cost:
            cost, witness = least, example
    bucket[key] = (ways, cost, witness)


def distribution(effects, offset, target=None):
    """Count subsets by hit difference, optionally refining a single difference."""
    groups = defaultdict(list)
    for i, effect in enumerate(effects):
        groups[effect].append(i)
    states = {(offset, 0): (1, 0, 0)}
    lo = sum(min(d, 0) for d, _ in effects)
    hi = sum(max(d, 0) for d, _ in effects)
    # Process nonzero differences first so an unreachable target drops early.
    for (d, w), members in sorted(groups.items(), key=lambda g: g[0][0] == 0):
        m = len(members)
        if not d and not w:
            states = {k: (n << m, c, mask) for k, (n, c, mask) in states.items()}
            continue
        lo -= m * min(0, d)
        hi -= m * max(0, d)
        out = {}
        mask = 0
        for j in range(m + 1):
            if j:
                mask |= 1 << members[j - 1]
            choices = comb(m, j)
            for (b, v), (n, cost, chosen) in states.items():
                x = b + j*d
                if target is not None and not x + lo <= target <= x + hi:
                    continue
                merge(out, (x, v + j*w), n * choices, cost + j, chosen | mask)
        states = out
    return states


def score_range(gold, predicted, hits, shifts):
    """Relax the common-subset constraint, preserving each system's exact F1."""
    limits = {gold: (hits, hits)}
    for dg, dh in shifts:
        updated = limits.copy()
        for g, (low, high) in limits.items():
            dest = g + dg
            a, b = updated.get(dest, (low + dh, high + dh))
            updated[dest] = min(a, low + dh), max(b, high + dh)
        limits = updated
    values = [Fraction(2*h, predicted + g) for g, pair in limits.items() for h in pair]
    return min(values), max(values)


def pair(gold, left, right, shifts):
    """Each shift is (delta gold size, delta left hits, delta right hits)."""
    p, a = left
    q, b = right
    require(gold > 0 and gold + sum(min(0, row[0]) for row in shifts) > 0, "empty gold")
    old = sign(a * (q + gold) - b * (p + gold))
    require(old, "a strict starting order is required")
    winners = {}
    coarse = distribution([(x-y, 0) for _, x, y in shifts], a-b)
    refined = []
    for (d, _), (n, cost, mask) in sorted(coarse.items()):
        # At fixed final hit difference d the F1 comparison is linear.
        constant = d*(q + gold) + (q-p)*b
        terms = [(x-y, d*dg + (q-p)*y) for dg, x, y in shifts]
        low = constant + sum(min(0, t) for _, t in terms)
        high = constant + sum(max(0, t) for _, t in terms)
        if low > 0 or high < 0 or low == high:
            merge(winners, old*sign(low), n, cost, mask)
            continue
        refined.append(d)
        exact = distribution(terms, a-b, d)
        require(sum(v[0] for v in exact.values()) == n, "lost subsets")
        for (check, weight), counts in exact.items():
            require(check == d, "wrong slice")
            merge(winners, old*sign(constant + weight), *counts)
    require(sum(v[0] for v in winners.values()) == 1 << len(shifts), "subset partition")

    def outcome(key):
        if key not in winners:
            return dict(count=0, minimum=None, effects=[])
        count, least, chosen = winners[key]
        histogram = Counter(row for i, row in enumerate(shifts) if chosen & (1 << i))
        examples = [[*r, m] for r, m in sorted(histogram.items())]
        require(histogram.total() == least and histogram <= Counter(shifts), "bad witness")
        dg, dx, dy = (sum(v[t]*m for v, m in histogram.items()) for t in range(3))
        order = sign((a+dx)*(q+gold+dg) - (b+dy)*(p+gold+dg))
        require(order*old == key, "wrong witness")
        return dict(count=count, minimum=least, effects=examples)

    g2 = gold + sum(s[0] for s in shifts)
    a2 = a + sum(s[1] for s in shifts)
    b2 = b + sum(s[2] for s in shifts)
    final = sign(a2*(g2+q) - b2*(g2+p))
    x0, x1 = score_range(gold, p, a, [(r[0], r[1]) for r in shifts])
    y0, y1 = score_range(gold, q, b, [(r[0], r[2]) for r in shifts])
    possible = x0 < y1 if old > 0 else x1 > y0
    require(possible or -1 not in winners, "relaxation missed reversal")
    return dict(old=old, final=final, separate=possible, reverse=outcome(-1),
                tie=outcome(0), differences=len(coarse), refined=refined)


def replay(data):
    g, g2 = data["gold"]
    rows = data["effects"]
    systems = data["systems"]
    require(len(systems) == 12 and len(rows) == 94, "projection size")
    require(all(len(r) == 14 and r[-1] > 0 and all(type(x) is int for x in r)
                for r in rows), "effect rows")
    require(sum(r[-1] for r in rows) == 186, "sentence count")
    require(g + sum(r[0]*r[-1] for r in rows) == g2, "gold count")
    inputs = {}
    for i, s in enumerate(systems, 1):
        a, b = s["hits"]
        require(a + sum(r[i]*r[-1] for r in rows) == b, "endpoint")
        require(0 <= a <= min(s["predicted"], g) and
                0 <= b <= min(s["predicted"], g2), "invalid hits")
        inputs[i] = s["predicted"], a
    results = {}
    for i, j in combinations(inputs, 2):
        changes = [(r[0], r[i], r[j]) for r in rows for _ in range(r[-1])]
        results[f"{i}/{j}"] = pair(g, inputs[i], inputs[j], changes)
    return results


def load():
    raw = RECORD.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == PIN, "numerical record changed")
    return json.loads(raw)


def summary(results, limit=12):
    rows = [r for key, r in results.items() if int(key.split("/")[1]) <= limit]
    return dict(pairs=len(rows), endpoints=sum(r["old"]*r["final"] < 0 for r in rows),
                shared=sum(bool(r["reverse"]["count"]) for r in rows),
                separate=sum(r["separate"] for r in rows),
                ties=sum(bool(r["tie"]["count"]) for r in rows),
                slices=sum(r["differences"] for r in rows),
                refined=sum(len(r["refined"]) for r in rows))


def proof():
    results = replay(load()["projection"])
    encoded = json.dumps(results, sort_keys=True, separators=(",", ":")).encode()
    return dict(sha256=sha256(encoded).hexdigest(), all=summary(results), flat=summary(results, 10))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--files", type=Path, help="folder with 14 pinned .txt files, by basename")
    parser.add_argument("--json", action="store_true", help="print exact integer counts and witnesses")
    parser.add_argument("--zh", action="store_true", help="中文摘要")
    args = parser.parse_args()
    doc = load()
    if args.files:
        from fixed_inputs import project
        require(project(args.files, doc["sources"]) == doc["projection"], "projection mismatch")
    results = replay(doc["projection"])
    if args.json:
        print(json.dumps(dict(verified_files=14 if args.files else 0, results=results),
                         indent=2, sort_keys=True))
        return
    if args.files:
        print("已核对 14 份文件" if args.zh else "Matched all 14 source files")
    else:
        print("离线汇总复算" if args.zh else "Offline numerical replay")
    print("输出数  系统对  全部替换  共同子集  分开选择  可平局" if args.zh
          else "Files   Pairs   Full   Shared   Separate   Can tie")
    for k in (10, 12):
        s = summary(results, k)
        print(f"{k:5} {s['pairs']:7} {s['endpoints']:6} {s['shared']:8} "
              f"{s['separate']:10} {s['ties']:9}")
    print("输出对  最少反转句数  最少平局句数" if args.zh else "Pair    Min reverse   Min tie")
    for k, r in results.items():
        if r["reverse"]["count"] or r["tie"]["count"]:
            print(f"{k:6} {r['reverse']['minimum'] or '-':>12} {r['tie']['minimum'] or '-':>9}")
    print("部分替换是假设情形，各对可以选不同的子集。" if args.zh else
          "Partial updates are hypothetical. Witnesses can differ across pairs.")


if __name__ == "__main__":
    main()
