"""Count revisions of a whole table, counting any one sentence choice once."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from math import comb

from archive_counts import require
from fixed_outputs import load


def shifts(effects, width, limit):
    """Map a net (gold, hits...) change to its multiplicity at each budget."""
    tables = [Counter() for _ in range(limit + 1)]
    tables[0][(0,) * width] = 1
    for row in effects:
        require(len(row) == width + 1 and all(type(x) is int for x in row)
                and row[-1] > 0, "invalid pooled effect")
        # Descend so a group contributes only once, even for a zero delta.
        for k in range(limit, 0, -1):
            for take in range(1, min(k, row[-1]) + 1):
                choices = comb(row[-1], take)
                delta = [take * x for x in row[:-1]]
                for prev, count in tables[k - take].items():
                    key = tuple(x + y for x, y in zip(prev, delta))
                    tables[k][key] += choices * count
    total = sum(row[-1] for row in effects)
    for k, table in enumerate(tables):
        require(sum(table.values()) == comb(total, k), "lost choices")
    return tables


def order(pred, endpoint):
    scores = [Fraction(h, p + endpoint[0]) for p, h in zip(pred, endpoint[1:])]
    require(len(set(scores)) == len(pred), "baseline tie")
    ranking = sorted(range(len(pred)), key=scores.__getitem__, reverse=True)
    return [(i, j, f"{min(i, j) + 1:02d}-{max(i, j) + 1:02d}")
            for i, j in combinations(ranking, 2)], ranking[0]


def differences(pred, gold, hits, pairs):
    """Each pair is ordered by its baseline winner. A tie is never a reversal."""
    flips, ties = [], []
    for i, j, name in pairs:
        margin = hits[i] * (pred[j] + gold) - hits[j] * (pred[i] + gold)
        if margin < 0:
            flips.append((i, j, name))
        elif margin == 0:
            ties.append((i, j, name))
    return flips, ties


def replay(data):
    pred = [s["predicted"] for s in data["systems"]]
    effects = data["effects"]
    require(len(pred) == 12 and sum(e[-1] for e in effects) == 186, "record size")
    endpoints = [[g] + [s["hits"][b] for s in data["systems"]]
                 for b, g in enumerate(data["gold"])]
    tables = shifts(effects, len(pred) + 1, 3)
    require([x + sum(r[i] * r[-1] for r in effects)
             for i, x in enumerate(endpoints[0])] == endpoints[1], "endpoint mismatch")
    result = []
    for b, base in enumerate(endpoints):
        pairs, leader = order(pred, base)
        require(leader < 10, "expected same leader on both panels")
        sign = 1 - 2 * b
        for k, table in enumerate(tables):
            acc = {(n, fixed): (Counter(), Counter(), Counter())
                   for n in (10, 12) for fixed in (False, True)}
            for v, weight in table.items():
                gold = base[0] + sign * v[0]
                hits = [x + sign * y for x, y in zip(base[1:], v[1:])]
                flips, ties = differences(pred, gold, hits, pairs)
                for n in (10, 12):
                    active = [(i, label) for i, j, label in flips if max(i, j) < n]
                    tied = any(max(i, j) < n for i, j, _ in ties)
                    beaten = any(i == leader for i, _ in active)
                    for fixed in ((False, True) if v[0] == 0 else (False,)):
                        hist, counts, stats = acc[n, fixed]
                        hist[str(len(active))] += weight
                        for _, label in active:
                            counts[label] += weight
                        stats["ties"] += weight * tied
                        stats["leader"] += weight * beaten
            for (n, fixed), (hist, counts, stats) in acc.items():
                eligible = sum(hist.values())
                require(eligible and sum(int(i) * t for i, t in hist.items()) ==
                        sum(counts.values()), "inconsistent inversion count")
                result.append(dict(n=n, baseline=("old", "revised")[b], k=k, fixed=fixed,
                                   eligible=eligible, changed=eligible - hist["0"],
                                   pair_events=sum(counts.values()), pairs=dict(counts),
                                   possible_pairs=len(counts), max_simultaneous=max(map(int, hist)),
                                   hist=dict(hist), ties=stats["ties"],
                                   leader_id=leader + 1, leader=stats["leader"]))
    return result


def proof():
    rows = replay(load()["projection"])
    digest = sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode())
    sample = next(r for r in rows if (r["baseline"], r["n"], r["k"], r["fixed"])
                  == ("old", 12, 2, False))
    return dict(sha256=digest.hexdigest(), rows=len(rows), old_two=sample)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="all histograms and pair counts")
    parser.add_argument("--zh", action="store_true", help="中文摘要")
    args = parser.parse_args()
    rows = replay(load()["projection"])
    if args.json:
        print(json.dumps(rows, indent=2, sort_keys=True))
        return
    print("文件  起点      句数  固定实体数  合法组合  有反转  逐对合计  最多同时反转  第一名落败"
          if args.zh else "Files   Start    K  Fixed      Sets  Any flip  Pair hits  Max flips  Top beaten")
    for r in rows:
        if r["k"]:
            label = {"old": "旧版", "revised": "新版"}[r["baseline"]] if args.zh else r["baseline"]
            print(f"{r['n']:4}    {label:<7} {r['k']:2}  {str(r['fixed']):>5}  {r['eligible']:8}"
                  f"  {r['changed']:8}  {r['pair_events']:9}  {r['max_simultaneous']:9}  {r['leader']:10}")
    print("同一组改动同时用于所有预测。组合计数只描述假设情形。" if args.zh else
          "Each hypothetical revision applies to every file. Counts do not estimate real error rates.")


if __name__ == "__main__":
    main()
