"""Compare local order costs with literal subsequences and constructed entity sets."""

from itertools import combinations, permutations, product
import json
from math import inf
from pathlib import Path
import unittest

from subrankings import example, projections, study


def literal(orders, costs):
    result = [[] for _ in orders]
    for k in range(2, len(orders[0])+1):
        col = [0] * len(orders)
        for selected in combinations(orders[0], k):
            views = [tuple(x for x in row if x in selected) for row in orders]
            for i, view in enumerate(views):
                best = min(cost for cost, other in zip(costs, views) if view == other)
                col[i] = max(col[i], best)
        for row, value in zip(result, col):
            row.append(value)
    return list(map(tuple, result))


def entities(m):
    """Pairs of flat prediction files. Each position is a separate sentence."""
    r = m - 1
    anchors = r * (2*r+1)
    fixed = "A" * anchors
    files = []
    for j in range(r):
        base = (r-j)*(2*r+1)
        for hit in "BA":
            files.append("C"*j + hit + "C"*(r-j-1) + "A"*base + "C"*(anchors-base))
    files.extend(["A"*r + "A"*(r-1) + "C"*(anchors-r+1), "B"*r + "C"*anchors])
    for labels in product("AB", repeat=r):
        gold = "".join(labels) + fixed
        scores = [sum(a == b for a, b in zip(gold, file, strict=True)) for file in files]
        yield labels, scores


class LocalOrders(unittest.TestCase):
    def test_small_oracle(self):
        orders = list(permutations(range(4)))
        for stride in (2, 3, 7, 23):
            costs = [inf if i % stride else i for i in range(len(orders))]
            self.assertEqual(projections(orders, costs), literal(orders, costs))
        self.assertEqual(projections([(3, 1, 2)], [0]), [(0, 0)])
        cycle = [(1, 2, 3), (2, 3, 1), (3, 1, 2), (1, 3, 2)]
        for cost in [2, 186, inf]:
            self.assertEqual(projections(cycle, [0, 1, 1, cost])[-1], (1, cost))

    def test_flat_family(self):
        for m in range(2, 10):
            n = 2*m
            target = tuple(range(n))
            covers = set()
            for labels, scores in entities(m):
                self.assertEqual(len(set(scores)), n)
                ranked = tuple(sorted(target, key=scores.__getitem__, reverse=True))
                self.assertNotEqual(ranked, target)
                for i in range(0, n, 2):
                    self.assertEqual({i, i+1}, set(ranked[i:i+2]))
                hits = tuple(i for i in target if tuple(x for x in ranked if x != i)
                             == tuple(x for x in target if x != i))
                if hits:
                    covers.add(hits)
                self.assertLessEqual(len(hits), 2)
                self.assertEqual(scores[-2]-scores[-1], 2*labels.count("A")-1)
            self.assertEqual(covers, {(i, i+1) for i in range(0, n, 2)})

    def test_complete_sweep(self):
        result = study(details=True)
        self.assertEqual([r["exact"] for r in result], [5, 5, 7, 7]*2)
        rows = [t for case in result for t in case["orders"]]
        self.assertEqual(len(rows), 1040)
        self.assertEqual(sum(len(t["lower"]) for t in rows), 11328)
        json.dumps(result, allow_nan=False)
        for t in rows:
            lower = [inf if x is None else x for x in t["lower"]]
            self.assertEqual(lower, sorted(lower))
        focus = example()["target"]
        for i, expected in [(2, [19,22,23,35,35,37]), (3, [19,25,36,49,49,None]),
                            (6, [10,10,20,25,25,39]), (7, [10,10,21,25,25,39])]:
            row = next(t for t in result[i]["orders"] if tuple(t["order"]) == focus)
            self.assertEqual(row["lower"][:6], expected)

    def test_every_six_file_panel(self):
        result = example()
        self.assertEqual((result["required"], result["available"]), (496, 495))
        target, cover = result["target"], result["cover"]
        self.assertEqual([w["edits"] for w in cover], [49, 25, 36, 26])
        sixes = list(combinations(target, 6))
        self.assertEqual(len(sixes), 924)
        for six in sixes:
            self.assertTrue(any(tuple(i for i in w["order"] if i in six) == six for w in cover))
        core = (2, 9, 6, 12, 11, 1, 7)
        panels = list(combinations(core, 6))
        atlas = json.loads((Path(__file__).parent / "evidence/orders03.json").read_bytes())
        case = next(c for c in atlas if (c["start"], c["files"], c["fixed"]) == (0, 12, True))
        rows = [r for r in case["rows"] if r["counts"] is not None]
        hits = [[r for r in rows if tuple(i for i in r["order"] if i in s) == s] for s in panels]
        self.assertEqual(max(min(sum(r["counts"]) for r in group) for group in hits), 49)
        self.assertEqual(max(sum(row in group for group in hits) for row in rows), 2)


if __name__ == "__main__":
    unittest.main()
