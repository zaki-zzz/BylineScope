"""How much of a shared revision budget is visible in smaller rankings?"""

import argparse
import json
from itertools import combinations
from math import inf
from pathlib import Path

from order_proof import Table, dot, require, verify

EVIDENCE = Path(__file__).resolve().parent / "evidence"


def projections(orders, costs):
    """Return L2 through Ln per order. The caller supplies certified full orders."""
    n = len(orders[0])
    positions = [{x: i for i, x in enumerate(order)} for order in orders]
    pairs = [(a, b) for a, b in combinations(orders[0], 2)
             if any(p[a] > p[b] for p in positions)]
    active = sorted({x for pair in pairs for x in pair})
    signatures = [sum(1 << j for j, (a, b) in enumerate(pairs) if p[a] > p[b])
                  for p in positions]
    # Files incident only to invariant pairs add no restrictions. Any smaller
    # panel can be enlarged without reducing its minimum cost.
    best = [min(costs)] * len(orders)
    columns = []
    for k in range(2, n + 1):
        for panel in combinations(active, k):
            mask = sum(1 << j for j, (a, b) in enumerate(pairs)
                       if a in panel and b in panel)
            keys = [signature & mask for signature in signatures]
            cheapest = {}
            for key, cost in zip(keys, costs, strict=True):
                cheapest[key] = min(cost, cheapest.get(key, inf))
            best = [max(old, cheapest[key]) for old, key in zip(best, keys, strict=True)]
        columns.append(best)
    return list(zip(*columns, strict=True))


def evaluate(case):
    orders = [row["order"] for row in case["rows"]]
    costs = [inf if r["counts"] is None else sum(r["counts"]) for r in case["rows"]]
    bounds = projections(orders, costs)
    require([v[-1] for v in bounds] == costs, "full order cost mismatch")
    panels = []
    for k, column in enumerate(zip(*bounds, strict=True), start=2):
        shortfalls = [cost - low for cost, low in zip(costs, column, strict=True)
                      if cost != inf and low < cost]
        missed = sum(cost == inf and low != inf for cost, low in zip(costs, column, strict=True))
        panels.append(dict(k=k, underestimated=len(shortfalls),
                           missed=missed, max_shortfall=max(shortfalls, default=0)))
    exact = next(p["k"] for p in panels if p["underestimated"] == p["missed"] == 0)
    return dict(start=case["start"], files=case["files"], fixed=case["fixed"],
                exact=exact, panels=panels), bounds


def study(folder=EVIDENCE, details=False):
    result = []
    for case in verify(folder):
        summary, bounds = evaluate(case)
        if details:
            summary["orders"] = [
                dict(order=row["order"], lower=[None if x == inf else x for x in values])
                for row, values in zip(case["rows"], bounds, strict=True)
            ]
        result.append(summary)
    return sorted(result, key=lambda x: (x["start"], x["files"], x["fixed"]))


def replay():
    """Compact columns for the offline comparison, indexed from k=2."""
    return [
        dict(start=c["start"], files=c["files"], fixed=c["fixed"], exact=c["exact"],
             **{name: [p[name] for p in c["panels"]]
                for name in ("underestimated", "missed", "max_shortfall")})
        for c in study()
    ]


def example(folder=EVIDENCE):
    """Four full revisions cover all six-file panels. An integer bound rules out all seven."""
    cases = verify(folder)
    case = next(c for c in cases if (c["start"], c["files"], c["fixed"]) == (0, 12, True))
    rows = {tuple(r["order"]): r for r in case["rows"]}
    active = (2, 9, 6, 12, 11, 1, 7)

    def complete(middle):
        return (8, *middle, 4, 3, 5, 10)

    target = complete(active)
    require(rows[target]["counts"] is None, "expected an impossible order")
    cover = []
    for middle in [(9, 2, 6, 12, 11, 1, 7), (2, 9, 12, 6, 11, 1, 7),
                   (2, 9, 6, 12, 1, 11, 7), (2, 9, 6, 12, 7, 11, 1)]:
        witness = complete(middle)
        # Deleting any one of these files restores the target on all the others.
        omitted = [i for i in active if tuple(j for j in active if j != i)
                   == tuple(j for j in middle if j != i)]
        cover.append(dict(order=witness, edits=sum(rows[witness]["counts"]), omit=omitted))
    require({i for row in cover for i in row["omit"]} == set(active), "incomplete cover")

    data = json.loads((folder / "outputs03.json").read_bytes())["projection"]
    table = Table(data, 0, 12)
    constraints, _ = table.constraints(target, True)
    weights = (0, 12, 2, 18, 19, 12)
    required = dot(weights, [b for _, b in constraints])
    coefficients = zip(*(a for a, _ in constraints), strict=True)
    available = sum(n * max(0, dot(weights, col))
                    for n, col in zip(table.caps, coefficients, strict=True))
    require(required > available, "no contradiction")
    return dict(target=target, cover=cover, required=required, available=available)


def show_example(zh):
    result = example()
    print("目标" if zh else "Target", *result["target"])
    print("可省略其中一份 | 改句数 | 实际顺序" if zh else "Omit any one | Edits | Attained order")
    for row in result["cover"]:
        print(*row["omit"], "|", row["edits"], "|", *row["order"])
    print("全表所需 > 上限" if zh else "Full order needs more than available",
          result["required"], ">", result["available"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zh", action="store_true", help="中文摘要")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--example", action="store_true", help="four witnesses and the contradiction")
    group.add_argument("--json", action="store_true", help="all orders, null means impossible")
    args = parser.parse_args()
    if args.example:
        return show_example(args.zh)
    results = study(details=args.json)
    if args.json:
        print(json.dumps(results, separators=(",", ":"), allow_nan=False))
        return
    print("每格为低估成本的可达排名数 / 漏检的不可达排名数，k 从 2 开始。"
          if args.zh else "Underpriced attainable / missed impossible orders, starting at k=2.")
    print("起点   文件  固定实体数  全部准确的最小 k  各组结果"
          if args.zh else "Start     Files  Fixed  Exact k   Counts through first exact k")
    for row in results:
        start = (("原版", "新版") if args.zh else ("Original", "Revised"))[row["start"]]
        fixed = (("否", "是") if args.zh else ("no", "yes"))[row["fixed"]]
        cells = "  ".join(f"{p['underestimated']}/{p['missed']}"
                          for p in row["panels"] if p["k"] <= row["exact"])
        print(f"{start:<9} {row['files']:>5} {fixed:>6} {row['exact']:>8}   {cells}")
    print("不同小组可使用不同改法。平局保留起点顺序。"
          if args.zh else "Each subset may use its own edits. Ties keep the starting order.")


if __name__ == "__main__":
    main()
