"""Verify how many prediction pairs can reverse under one shared label revision."""

import argparse
import json
from itertools import combinations
from pathlib import Path

from order_proof import Table, require, verify

EVIDENCE = Path(__file__).resolve().parent / "evidence"


def flips(base, order):
    position = {item: k for k, item in enumerate(order)}
    return {(a, b) for a, b in combinations(base, 2) if position[a] > position[b]}


def summarize(table, case):
    reachable = [r for r in case["rows"] if r["counts"] is not None]
    pairs = set()
    cheapest = {}
    for row in reachable:
        changed = flips(table.base, row["order"])
        pairs.update(changed)
        for target in range(1, len(changed) + 1):
            cost = sum(row["counts"])
            cheapest[target] = min(cost, cheapest.get(target, cost))
    # Every comparison left unlocked by the bounds must really be reversible.
    require(pairs == set(combinations(table.base, 2)) - table.locks, "unresolved pairs")
    return {
        "start": case["start"],
        "files": case["files"],
        "fixed": case["fixed"],
        "reversible": len(pairs),
        "candidates": len(case["rows"]),
        "reachable": len(reachable),
        "edits": [cheapest[k] for k in range(1, len(cheapest) + 1)],
    }


def conflict(table):
    """Two separately attainable reversals in the original twelve-file setting."""
    def needed(i, j):
        return table.thresholds(j, i, True)[0] + table.h[i] - table.h[j]

    def gains(i, j):
        return [y - x for x, y in zip(table.delta[i], table.delta[j], strict=True)]

    first = gains(6, 11)
    second = gains(12, 1)
    best = sum(n * max(0, a+b) for n, a, b in zip(table.caps, first, second, strict=True))
    bounds = [needed(6, 11), needed(12, 1)]
    require(sum(bounds) > best, "conflict not established")
    return {"required": bounds, "available": best}


def proof(folder=EVIDENCE):
    atlas = verify(folder)
    data = json.loads((folder / "outputs03.json").read_bytes())["projection"]
    rows = [summarize(Table(data, c["start"], c["files"]), c) for c in atlas]
    rows.sort(key=lambda row: (row["start"], row["files"], row["fixed"]))
    return {"settings": rows, "conflict": conflict(Table(data, 0, 12))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zh", action="store_true", help="中文摘要")
    parser.add_argument("--json", action="store_true", help="verified summaries for all settings")
    parser.add_argument("--directory", type=Path, default=EVIDENCE,
                        help="folder containing outputs03.json and orders03.json")
    args = parser.parse_args()
    result = proof(args.directory)
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print("起点  文件  固定实体数  可反转对数  可达/候选  至少反转 1、2、… 对所需的最少改句数"
          if args.zh else "Start    Files Fixed Pairs Orders     Min edits for at least 1, 2, ... reversals")
    for row in result["settings"]:
        start = (("旧版", "新版") if args.zh else ("Original", "Revised"))[row["start"]]
        fixed = (("否", "是") if args.zh else ("no", "yes"))[row["fixed"]]
        orders = f"{row['reachable']}/{row['candidates']}"
        edits = " ".join(map(str, row["edits"]))
        print(f"{start:<8} {row['files']:>4}  {fixed:>4}  {row['reversible']:>4}  {orders:<9}  {edits}")
    a, b = result["conflict"]["required"]
    bound = result["conflict"]["available"]
    print(f"11 > 06 & 01 > 12  |  {a} + {b} > {bound}")
    print("所有文件共用同一份假设标注。平局保留起点顺序。"
          if args.zh else "One hypothetical reference per order. Ties keep the starting order.")


if __name__ == "__main__":
    main()
