"""Small exhaustive controls and round trips for DROP.md."""
from decimal import Decimal, localcontext
from itertools import product
from math import comb
from pathlib import Path
import json
import subprocess
import sys
import unittest

import drop_source
import drop_study as study
import exact_drop as exact


def brute(pairs):
    # Enumerate success counts. Use high-precision roots on the tiny support
    # and weight each configuration by its number of binary outcomes.
    with localcontext() as ctx:
        ctx.prec = 60
        def z(i, n):
            return round(Decimal(2 * i - n) / Decimal(n).sqrt(), 36)
        (a, b), (c, d) = pairs
        m, n = a + b, c + d
        obs = max(z(a, m), z(c, n))
        upper = lower = tie = 0
        for i, j in product(range(m + 1), range(n + 1)):
            value = max(z(i, m), z(j, n))
            weight = comb(m, i) * comb(n, j)
            upper += weight * (value >= obs)
            lower += weight * (value <= obs)
            tie += weight * (value == obs)
        return upper, lower, tie


class ExactDrop(unittest.TestCase):
    def test_full_support(self):
        tasks = [(i, n - i) for n in range(1, 8) for i in range(n + 1)]
        for pair in product(tasks, repeat=2):
            r = exact.counts(pair)
            self.assertEqual((r["upper"], r["lower"], r["tie"]), brute(pair), pair)
            self.assertEqual(r["lower"] + r["upper"] - r["tie"], 1 << r["bits"])

    def test_negative_ties_and_zeros(self):
        self.assertIsNone(exact.counts([(0, 0)]))
        r = exact.counts([(0, 1), (0, 0), (1, 3), (0, 2)])
        self.assertEqual(r["winners"], [0, 2])
        self.assertEqual(r["active"], 3)
        self.assertEqual(exact.counts([(20000, 0)])["upper"], 1)
        self.assertEqual(exact.report([(0, 0)])["status"], "no-disagreements")
        for invalid in [[], [(2, -1)], [(1, True)], [[9]], [(0, 1)] * 65, [(20000, 1)]]:
            with self.assertRaises(ValueError):
                exact.counts(invalid)

    def test_cli(self):
        path = Path(exact.__file__)
        raw = subprocess.check_output([sys.executable, "-IB", str(path), "1,2", "162,166"])
        r = json.loads(raw)
        self.assertEqual(r["denominator_power"], 331)
        self.assertEqual(r["upper"]["p"], "8.04365616307E-1")
        nums = [int(r[k]["events_hex"], 16) for k in ("upper", "lower", "tie")]
        self.assertEqual(nums[0] + nums[1] - nums[2], 1 << 331)

    def test_rounding(self):
        self.assertEqual(study.span(20000, "0.00"), [0, 0])
        self.assertEqual(study.span(20000, "0.00", True), [0, 1])
        self.assertEqual(study.span(20000, "100.00"), [19999, 20000])
        with self.assertRaises(ValueError):
            study.span(1192, "28.53")

    def test_discrete_bands(self):
        self.assertEqual(study.prediction(Decimal(".5"), 6), [0, 6])
        self.assertEqual(study.prediction(Decimal(".5"), 10), [1, 9])
        self.assertEqual(study.prediction(Decimal(1)), [250000, 250000])
        self.assertFalse(study.simulation("5.00e-01", Decimal(".5"), 9)["compatible"])
        self.assertTrue(study.simulation("0.00e+00", Decimal("1e-31"))["compatible"])

    def test_tables(self):
        report = study.replay()
        self.assertEqual(len(report["ranges"]), 21)
        gaps = [r for r in report["ranges"] if r["gap"] or r["closed_gap"]]
        self.assertEqual(gaps, [dict(table=6, name="transformers", total=[10754, 10755],
                                     pooled=[10747, 10748], gap=6, closed_gap=6)])
        self.assertEqual(report["inferred"], dict(flips=[697, 699], tested=2097, pairs=[[339, 359]]))
        tests = report["tests"]
        self.assertEqual(len(tests), 16)
        self.assertEqual(sum(t["same_decisions"] for t in tests), 48)
        self.assertEqual(sum(t["below_step"] for t in tests), 3)
        self.assertEqual(sum(t["opposite_decision"] for t in tests), 9)
        self.assertTrue(all(t["upper_mc"]["compatible"] and not t["lower_mc"]["compatible"]
                            for t in tests))
        self.assertEqual(tests[0]["upper_mc"]["band"], [200580, 201602])
        self.assertEqual([(t["table"], t["name"]) for t in tests if t["fisher_match"] == "outside"],
                         [(6, "A100"), (6, "FP8")])
        with self.assertRaisesRegex(ValueError, "pinned"):
            drop_source.extract(__file__)
