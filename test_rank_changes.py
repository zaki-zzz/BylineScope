"""Small exact controls and a direct check of every two-sentence choice."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
import unittest
import json
from hashlib import sha256

from fixed_outputs import load
import rank_changes as rank


class JointTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()["projection"]
        cls.rows = rank.replay(cls.data)

    def test_order_certificates_match_every_small_budget(self):
        import rank_orders

        settings = rank_orders.proof()["settings"]
        self.assertEqual(len(self.rows), 32)
        for case in settings:
            rows = [r for r in self.rows if r["n"] == case["files"]
                    and (r["baseline"] == "revised") == case["start"]
                    and r["fixed"] == case["fixed"]]
            for budget in range(4):
                best = max(r["max_simultaneous"] for r in rows if r["k"] <= budget)
                self.assertEqual(sum(cost <= budget for cost in case["edits"]), best)

    def test_repeated_and_zero_effects(self):
        # The labels may change while the measured gold count and hits do not.
        rows = [[0, 1, 0, 2], [0, 0, 0, 2]]
        tables = rank.shifts(rows, 3, 3)
        self.assertEqual(tables[2], {(0, 2, 0): 1, (0, 1, 0): 4, (0, 0, 0): 1})
        self.assertEqual(tables[3], {(0, 2, 0): 2, (0, 1, 0): 2})
        with self.assertRaises(ValueError):
            rank.shifts([[1, 0, 0, -1]], 3, 1)

    def test_ties(self):
        pairs, first = rank.order([5, 5], [5, 3, 4])
        self.assertEqual(first, 1)
        flips, ties = rank.differences([5, 5], 5, [4, 4], pairs)
        self.assertEqual((len(flips), len(ties)), (0, 1))
        self.assertEqual(rank.differences([5, 5], 5, [5, 4], pairs), (pairs, []))
        with self.assertRaises(ValueError):
            rank.order([5, 5], [5, 4, 4])

    def test_every_two(self):
        # Expand all 186 individual effects and score using literal fractions.
        s = self.data["systems"]
        g = self.data["gold"][0]
        def score(v):
            return [Fraction(2 * (f["hits"][0] + v[i + 1]), g + v[0] + f["predicted"])
                    for i, f in enumerate(s)]
        old = score([0] * 13)
        order = sorted(range(len(old)), key=old.__getitem__, reverse=True)
        effects = [x[:-1] for x in self.data["effects"] for _ in range(x[-1])]
        hist, fixed, joint = Counter(), Counter(), []
        for a, b in combinations(effects, 2):
            delta = [x + y for x, y in zip(a, b)]
            values = score(delta)
            inversions = [(i, j) for i, j in combinations(order, 2) if values[i] < values[j]]
            hist[str(len(inversions))] += 1
            if delta[0] == 0:
                fixed[str(len(inversions))] += 1
            if len(inversions) >= 3:
                joint.append((delta, sorted((min(i, j) + 1, max(i, j) + 1) for i, j in inversions)))
        self.assertEqual(hist, {"0": 13817, "1": 3103, "2": 284, "3": 1})
        self.assertEqual(joint, [([0, -1, -2, 2, 2, 1, 1, 1, 1, 1, -1, 3, 3],
                                  [(1, 7), (2, 9), (6, 12)])])
        for r in self.rows:
            if (r["n"], r["k"], r["baseline"]) == (12, 2, "old"):
                self.assertEqual(r["hist"], fixed if r["fixed"] else hist)
                self.assertEqual(r["pairs"]["02-09"], 63 if r["fixed"] else 105)
                self.assertEqual(r["changed"], 1547 if r["fixed"] else 3388)

    def test_independent_full_census(self):
        fields = ("n", "baseline", "k", "fixed", "hist", "pairs", "ties")
        rows = [{k: r[k] for k in fields} for r in self.rows]
        rows.sort(key=lambda r: (r["baseline"], r["k"], r["n"], r["fixed"]))
        blob = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
        # Recorded from an independent literal enumeration of sentence indices.
        self.assertEqual(sha256(blob).hexdigest(), "236d0f6e54ff12312dfe0906cea0717338c720525e8fa39d2e68514e81404302")
        self.assertEqual(len(rows), 32)
        self.assertEqual({r["leader_id"] for r in self.rows}, {8})
        self.assertTrue(all(r["leader"] == r["ties"] == 0 for r in self.rows))
