"""Small exhaustive cases and failure checks for the order certificates."""


import json
import tempfile
import unittest
from fractions import Fraction
from itertools import product
from pathlib import Path

from order_proof import Table, dot, extrema, tree, verify

FOLDER = Path(__file__).resolve().parent / "evidence"


class Arithmetic(unittest.TestCase):
    def test_ratio_support(self):
        caps = (2, 3, 1)
        dg = (1, -1, 0)
        dh = (2, -1, -1)
        values = [Fraction(7+dot(dh, x), 19+dot(dg, x))
                  for x in product(range(3), range(4), range(2))]
        self.assertEqual(tuple(extrema(7, 19, dh, dg, caps)), (min(values), max(values)))

    def test_tie_and_threshold_partitions(self):
        # Four edits and a padding group with no effect on these two systems.
        data = {"systems": [{"hits": [1, 2], "predicted": 2},
                            {"hits": [1, 3], "predicted": 9}],
                "gold": [6, 6],
                "effects": [[1, 1, 0, 1], [0, 0, 1, 2], [-1, 0, 0, 1], [0, 0, 0, 182]]}
        ties = splits_tested = 0
        for start in (0, 1):
            table = Table(data, start, 2)
            for a, b, c in product(range(2), range(3), range(2)):
                x = (a, b, c, 0)
                u, v, w = (a, b, c) if not start else (1-a, 2-b, 1-c)
                gold = 6+u-w
                gap = (1+u)*(9+gold) - (1+v)*(2+gold)
                ties += gap == 0
                actual = (1, 2) if gap >= 0 else (2, 1)
                self.assertEqual(table.witness(list(x), actual, False), sum(x))
                for order, fixed in product(((1, 2), (2, 1)), (False, True)):
                    rows, splits = table.constraints(order, fixed)
                    ok = all(dot(j, x) >= t for j, t in rows)
                    for alternatives in splits.values():
                        splits_tested += 1
                        ok &= any(dot(j, x) >= t for j, t in alternatives)
                    self.assertEqual(ok, order == actual and (not fixed or gold == 6))
        self.assertGreater(ties, 0)
        self.assertGreater(splits_tested, 0)

    def test_integer_bound_and_box(self):
        # x >= 1, x in {0,1}. The left branch is infeasible, the right costs one.
        rows = [((1,), 1)]
        proof = ["box", 0, 0, ["dual", 0, [1]], ["dual", 1, [0]]]
        tree(proof, rows, {}, (0,), (1,), 1)
        for node, cost in [(proof, 2), (proof, None), (["dual", 1, [0]], 1),
                           (["dual", 0, [1]], None), (["dual", 1, [-1]], 1),
                           (["dual", True, [1]], 1), (["dual", 1, [True]], 1),
                           (["box", 0, 1, *proof[3:]], 1), (["pair", 0, *proof[3:]], 1)]:
            with self.subTest(node=node, cost=cost), self.assertRaises(ValueError):
                tree(node, rows, {}, (0,), (1,), cost)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.valid = verify(FOLDER)
        cls.source = (FOLDER / "outputs03.json").read_bytes()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        (self.folder / "outputs03.json").write_bytes(self.source)

    def reject(self, data):
        (self.folder / "orders03.json").write_text(
            data if type(data) is str else json.dumps(data), encoding="utf-8")
        with self.assertRaises(ValueError):
            verify(self.folder)

    def test_input_bytes(self):
        (self.folder / "outputs03.json").write_bytes(self.source + b" ")
        self.reject(self.valid)

    def test_json_and_coverage(self):
        head = self.valid[0]
        self.reject(json.dumps(self.valid).replace('"fixed":', '"fixed": false, "fixed":', 1))
        self.reject(self.valid[:-1])
        self.reject([head, *self.valid])
        self.reject([dict(head, start=bool(head["start"])), *self.valid[1:]])
        self.reject([dict(head, fixed=int(head["fixed"])), *self.valid[1:]])
        self.reject([dict(head, extra=1), *self.valid[1:]])
        for rows in (head["rows"][:-1], [head["rows"][0]] * 2):
            self.reject([dict(head, rows=rows), *self.valid[1:]])

    def test_corrupt_order_witness_and_proof(self):
        case = self.valid[0]
        row = next(r for r in case["rows"] if r["counts"] and sum(r["counts"]) > 0)
        remaining = [r for r in case["rows"] if r is not row]
        for patch in ({"counts": [0] * 94}, {"counts": None}, {"counts": [1] * 93},
                      {"counts": [False] + row["counts"][1:]}, {"counts": [999] * 94},
                      {"order": [1] * case["files"]}, {"proof": ["bogus"]},
                      {"proof": ["dual", 0, []]}, {"unexpected": 0}):
            rows = [dict(row, **patch), *remaining]
            self.reject([dict(case, rows=rows), *self.valid[1:]])

    def test_conflict_and_minimum(self):
        from rank_orders import conflict, flips, summarize

        case, = (c for c in self.valid if (c["start"], c["files"], c["fixed"]) == (0, 12, False))
        table = Table(json.loads(self.source)["projection"], 0, 12)
        result = summarize(table, case)
        self.assertEqual((result["candidates"], result["reachable"]), (246, 228))
        self.assertEqual(result["edits"], [1, 1, 2, 5, 7, 8, 12, 23, 25, 26])
        self.assertEqual(conflict(table), {"required": [33, 4], "available": 30})
        bad = {(6, 11), (12, 1)}
        simultaneous = [row for row in case["rows"] if bad <= flips(table.base, row["order"])]
        self.assertTrue(simultaneous)
        self.assertTrue(all(row["counts"] is None for row in simultaneous))
        target = [8, 12, 9, 2, 11, 7, 1, 6, 4, 3, 5, 10]
        winner, = (row for row in case["rows"] if row["order"] == target)
        self.assertEqual(len(flips(table.base, target)), 10)
        self.assertEqual(sum(winner["counts"]), 26)
        # Independently check the short inequality used in the hand calculation.
        rows, _ = table.constraints(target, False)
        weights = [0, 1, 4, 5, 3]
        self.assertEqual(dot(weights, [b for _, b in rows]), 135)
        terms = zip(*(a for a, _ in rows))
        extra = sum(n * max(0, dot(weights, col) - 4)
                    for n, col in zip(table.caps, terms, strict=True))
        self.assertEqual(extra, 34)

    def test_every_locked_comparison(self):
        from rank_orders import summarize

        data = json.loads(self.source)["projection"]
        for case in self.valid:
            table = Table(data, case["start"], case["files"])
            metrics = summarize(table, case)
            self.assertEqual(metrics["reversible"], 13 if case["files"] == 12 else 5)
            self.assertEqual(len(metrics["edits"]), (10 - case["start"]) if case["files"] == 12 else 4)
