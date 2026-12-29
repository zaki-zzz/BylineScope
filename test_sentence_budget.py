"""Independent small brute-force cases and controls for the Dutch archive."""
from fractions import Fraction
from itertools import combinations, product
from math import comb
import unittest

import sentence_budget as sb


class SentenceBudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = sb.replay()

    def test_states_use_whole_sentences(self):
        groups = [[0, 1, 3], [2, 1, 1], [1, 0, 2]]
        tokens = [(r, a) for r, a, n in groups for _ in range(n)]
        actual = sb.states(groups)
        possible = {(len(part), sum(x for x, _ in part), sum(y for _, y in part))
                    for k in range(len(tokens)+1) for part in combinations(tokens, k)}
        self.assertEqual({(k, r, a) for k, r, a, _ in actual}, possible)
        for k, r, a, plan in actual:
            self.assertEqual(sum(plan), k)
            self.assertEqual([sum(x[i]*n for x, n in zip(groups, plan)) for i in (0, 1)], [r, a])
            self.assertTrue(all(0 <= n <= g[2] for g, n in zip(groups, plan)))

    def test_strict_orders_and_ties_against_all_scores(self):
        rows = [[1, 10, 17], [2, 9, 15], [3, 8, 14], [4, 7, 13]]
        for r, a in product(range(3), repeat=2):
            gold = 18 + a - r
            orders, flips, ties = set(), set(), set()
            domains = [[Fraction(t+i, n+gold) for i in range(-r, a+1)] for _, t, n in rows]
            for values in product(*domains):
                for i, j in combinations(range(len(rows)), 2):
                    if values[i] < values[j]:
                        flips.add((i+1, j+1))
                    if values[i] == values[j]:
                        ties.add((i+1, j+1))
                if len(set(values)) == len(rows):
                    orders.add(tuple(sorted(range(len(rows)), key=values.__getitem__, reverse=True)))
            count, maximum, _ = sb.strict(rows, gold, r, a)
            self.assertEqual(count, len(orders))
            self.assertEqual(maximum, max(sum(i > j for i, j in combinations(x, 2)) for x in orders))
            pairs = list(sb.compare(rows, gold, r, a))
            self.assertEqual({x for x, f, _ in pairs if f}, flips)
            self.assertEqual({x for x, _, t in pairs if t}, ties)

    def test_joint_witnesses_use_one_plan(self):
        report = self.report
        self.assertEqual([(x["k"], x["maximum"]) for x in report["frontier"]],
                         [(0, 0), (5, 1), (13, 2), (23, 3), (24, 4), (35, 5)])
        for item in report["frontier"]:
            r, a = item["removed"], item["added"]
            k, plan = item["k"], item["plan"]
            self.assertEqual(sum(plan), k)
            self.assertTrue(all(0 <= x <= g[2] for x, g in zip(plan, sb.EDITS)))
            self.assertEqual([sum(n*g[i] for n, g in zip(plan, sb.EDITS)) for i in (0, 1)], [r, a])
            hits = dict(item["order"])
            self.assertEqual(len(hits), len(report["rows"]))
            scores = {}
            for i, t, n in report["rows"]:
                self.assertTrue(t-r <= hits[i] <= t+a)
                scores[i] = Fraction(hits[i], report["gold"] - r + a + n)
            self.assertTrue(all(scores[i] > scores[j] for i, j in combinations(hits, 2)))
            self.assertEqual(sum(i > j for i, j in combinations(hits, 2)), item["maximum"])

    def test_exact_cost_is_not_an_upper_limit(self):
        result = self.report
        self.assertEqual(result["tie_budgets"], [[31, [[4, 5]]], [32, [[4, 5]]]])
        self.assertEqual(result["exact_flips"][-1], 8)
        self.assertEqual(result["full"], {"orders": 60, "maximum": 5})
        self.assertEqual((result["costs"], result["states"]), (2242, 534))
        self.assertEqual(comb(len(result["rows"]), 2) * (len(result["exact_max"])-2), 1710)
        self.assertEqual(sb.comparison(result), (154, 123))
        self.assertEqual(sum(result["unrestricted"][1:-1]), 303)

    def test_fail_closed_on_unsupported_domain(self):
        with self.assertRaisesRegex(ValueError, "slack"):
            sb.analyse([[1, 4, 4], [2, 2, 5]], 6, [[0, 1, 1]])
        with self.assertRaisesRegex(ValueError, "order"):
            sb.analyse([[1, 2, 5], [2, 2, 5]], 6, [[1, 1, 1]])


if __name__ == "__main__":
    unittest.main()
