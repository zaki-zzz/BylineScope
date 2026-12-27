"""Direct enumeration and exact boundary controls for pooled count checks."""
from decimal import Decimal
from fractions import Fraction
import unittest

from skills.bylinescope.scripts.count_bound import check


def exhaustive(gold, scores):
    # Used only for G <= 7 and printed precision >= 50.00. For n > 2G,
    # even t = G gives precision <= 700/15, strictly below 49.995.
    p, r, f = map(Decimal, scores)
    half = Decimal("0.005")
    for t in range(1, gold + 1):
        for n in range(t, 2 * gold + 1):
            if (abs(p * n - 100 * t) <= half * n
                    and abs(r * gold - 100 * t) <= half * gold
                    and abs(f * (gold + n) - 200 * t) <= half * (gold + n)):
                return [t, n]
    return None


def harmonic_overlap(scores):
    p, r, f = map(Fraction, scores)
    half = Fraction("0.005")

    def harmonic(x, y):
        return 2 / (1 / x + 1 / y)

    return (harmonic(p - half, r - half) <= f + half
            and harmonic(min(100, p + half), min(100, r + half)) >= f - half)


class CountBoundTests(unittest.TestCase):
    def test_small_counts_against_enumeration(self):
        for gold in range(1, 8):
            for t in range(1, gold + 1):
                for n in range(t, 2 * t + 1):
                    row = (Decimal(100 * t) / n, Decimal(100 * t) / gold,
                           Decimal(200 * t) / (gold + n))
                    variants = {tuple(format(x, ".2f") for x in row)}
                    for i in range(3):
                        for shift in (Decimal("-0.01"), Decimal("0.01")):
                            changed = list(row)
                            changed[i] += shift
                            if changed[0] >= 50 and max(changed) <= 100:
                                variants.add(tuple(format(x, ".2f") for x in changed))
                    for scores in sorted(variants):
                        with self.subTest(gold=gold, scores=scores):
                            expected = exhaustive(gold, scores)
                            self.assertEqual(check(gold, *scores, pooled=True), dict(
                                state="compatible" if expected else "difference",
                                witness=expected, continuous=harmonic_overlap(scores)))

    def test_closed_endpoints(self):
        # 100/32 = 3.125 can round in either direction in every column.
        for f in ("3.12", "3.13"):
            self.assertEqual(check(32, "3.12", "3.13", f, pooled=True),
                             dict(state="compatible", witness=[1, 32], continuous=True))
        for f, t in (("49.99", 9999), ("50.01", 10001)):
            self.assertEqual(check(20000, "50.00", "50.00", f, pooled=True),
                             dict(state="compatible", witness=[t, 20000], continuous=True))

    def test_integer_and_continuous_constraints_differ(self):
        for gold, f, continuous in ((3, "50.00", True), (1000, "50.01", True),
                                    (1000, "50.02", False), (1000, "49.98", False)):
            self.assertEqual(check(gold, "50.00", "50.00", f, pooled=True),
                             dict(state="difference", witness=None, continuous=continuous))

    def test_smallest_witness_and_clipping(self):
        for score, expected in (("100.00", [999950, 999950]), ("0.01", [50, 333334])):
            self.assertEqual(check(1_000_000, score, score, score, pooled=True),
                             dict(state="compatible", witness=expected, continuous=True))
        # Only the last of 101 feasible recall counts meets the F1 bound.
        self.assertEqual(check(1_000_000, "50.00", "50.00", "50.01", pooled=True),
                         dict(state="compatible", witness=[500050, 1_000_000], continuous=True))

    def test_explicit_pooled_counts_required(self):
        for flag in (False, None, 1, "True", "macro"):
            self.assertEqual(check(1, "100.00", "100.00", "100.00", pooled=flag),
                             dict(state="unverified", witness=None, continuous=None))

    def test_invalid_counts_and_scores(self):
        for g in (-1, 0, 1_000_001, True, "3", 2.0):
            with self.assertRaises(ValueError):
                check(g, "50.00", "50.00", "50.00", pooled=True)
        for value in (None, 1, 0.01, "0.00", "-0.01", "100.01", "01.23", " 1.00",
                      "1.00%", "2.10\n", "0.1", "1.000", "1e-1", "NaN", "１.00"):
            for i in range(3):
                row = ["50.00"] * 3
                row[i] = value
                with self.assertRaises(ValueError):
                    check(12, *row, pooled=True)


if __name__ == "__main__":
    unittest.main()
