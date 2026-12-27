"""Exhaustive tiny count tables and rounding boundaries."""
from collections import defaultdict
from fractions import Fraction
from itertools import product
import unittest

from count_inverse import feasible, possible


def _percent(hundredths):
    return f"{hundredths // 100}.{hundredths % 100:02d}"


def _displayed(value):
    # Include both possible printed digits when the true score is halfway.
    base = int(value)
    return [n for n in (base, base + 1)
            if 2000 <= n <= 9900 and 2 * abs(value - n) <= 1]


def _tiny_tables(cap):
    # All relevant denominators are < 6*tp since precision is >= 19.995%.
    answers = defaultdict(set)
    for gold in range(1, cap + 1):
        for tp in range(1, gold + 1):
            for predicted in range(tp, 6 * tp + 1):
                p = _displayed(Fraction(10_000 * tp, predicted))
                r = _displayed(Fraction(10_000 * tp, gold))
                f = _displayed(Fraction(20_000 * tp, predicted + gold))
                for triple in product(p, r, f):
                    answers[triple].add(gold)
    return answers


class InverseTests(unittest.TestCase):
    def test_all_small_count_tables_and_one_unit_edits(self):
        cap = 9
        oracle = _tiny_tables(cap)
        cases = set(oracle)
        for triple in oracle:
            for index, step in product(range(3), (-1, 1)):
                edited = list(triple)
                edited[index] += step
                if 2000 <= edited[index] <= 9900:
                    cases.add(tuple(edited))
        self.assertGreater(len(cases), 1000)
        for triple in sorted(cases):
            scores = list(map(_percent, triple))
            expected = oracle.get(triple, set())
            self.assertEqual(possible(scores, cap), expected, scores)
            self.assertEqual({g for g in range(1, cap + 1) if feasible(scores, g)},
                             expected, scores)

    def test_halfway_ties(self):
        # 401 true positives out of 800 predicted and 800 gold gives
        # exactly 50.125% on all three measures.
        for scores in product(("50.12", "50.13"), repeat=3):
            self.assertIn(800, possible(scores, 800))
            self.assertTrue(feasible(scores, 800))
        for i in range(3):
            scores = ["50.12"] * 3
            scores[i] = "50.14"
            self.assertNotIn(800, possible(scores, 800))
            self.assertFalse(feasible(scores, 800))

    def test_bounded_union(self):
        scores = ["50.00"] * 3
        self.assertEqual(possible(scores, 1), set())
        self.assertEqual(possible(scores, 10), {2, 4, 6, 8, 10})
        # Every sufficiently large total admits rounding to 50.00.
        self.assertIn(51_943, possible(scores, 51_943))
        self.assertTrue(feasible(scores, 51_943))
        self.assertEqual(possible(["20.00"] * 3, 5), {5})
        self.assertTrue(feasible(["99.00"] * 3, 100))

    def test_fixture_limits(self):
        for fn in (possible, feasible):
            for value in (0, True, -1, 1.0, 51_944):
                with self.assertRaises(ValueError):
                    fn(["50.00"] * 3, value)
            for bad in ("19.99", "99.01", "50.0", 50, "50.00\n", "５０.００", None):
                with self.assertRaises(ValueError):
                    fn([bad, "50.00", "50.00"], 10)
            for bad in ([], ["50.00"] * 4, "abc", None):
                with self.assertRaises(ValueError):
                    fn(bad, 10)
