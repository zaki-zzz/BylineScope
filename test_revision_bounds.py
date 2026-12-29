from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import revision_bounds as rb
from revision_spans import aligned_spans, construct, projection


class RevisionBoundsTest(unittest.TestCase):
    def test_three_per_changed_tag(self):
        # Every valid three-token IOB2 sequence using either of two classes.
        def spans(tags):
            result = set()
            for i, tag in enumerate(tags):
                if tag.startswith("B"):
                    stop = i + 1
                    while stop < len(tags) and tags[stop] == "I" + tag[1]:
                        stop += 1
                    result.add((i, stop, tag[1]))
            return result

        labels = ("O", "BA", "BB", "IA", "IB")
        seqs = [s for s in product(labels, repeat=3) if all(
            x[0] != "I" or (i > 0 and s[i - 1][1:] == x[1:]) for i, x in enumerate(s))]
        examples = set()
        for a, b in product(seqs, repeat=2):
            old, new = spans(a), spans(b)
            e = sum(x != y for x, y in zip(a, b))
            _, (rem, add) = rb.changes(e, len(new) - len(old))
            self.assertLessEqual(len(old - new), rem)
            self.assertLessEqual(len(new - old), add)
            if e == 1:
                examples.add((len(old - new), len(new - old)))
        self.assertTrue({(2, 1), (1, 2)} <= examples)
        self.assertEqual(rb.changes(52, 2), ((102, 104), (77, 79)))
        with self.assertRaises(ValueError):
            rb.changes(1, 2)

    def test_retag_and_fill(self):
        a = [("x", "B-PER"), ("y", "B-LOC"), ("z", "O"), ("t", "O")]
        b = [("x", "B-LOC"), ("y", "B-LOC"), ("z", "O"), ("t", "O")]
        args = aligned_spans(a, b)
        self.assertEqual(projection(*args), dict(shared=[1, 0, 0, 0], removed=[0, 0, 0, 1],
                                                  added=[1, 0, 0, 0], outside=2))
        # A PER hit cannot be replaced from the shared pool here.
        with self.assertRaisesRegex(ValueError, "construction"):
            list(construct(*args, [0, 0, 0, 1], [1, 0, 0, 1]))
        common = [("r", "B-PER")]
        self.assertEqual(list(construct(*aligned_spans(a + common, b + common),
                                        [0, 0, 0, 1], [1, 0, 0, 1])), [-1, 0, 1])

    def test_failed_sufficiency_is_not_an_impossibility_proof(self):
        with self.assertRaisesRegex(ValueError, "O positions"):
            rb.sufficient([100] * 4, [200] * 4, dict(rb.OVERLAP, outside=399))
        with self.assertRaisesRegex(ValueError, "class slack"):
            rb.sufficient([100] * 4, [100] * 4, rb.OVERLAP)

    def test_tie_and_gaps(self):
        # The middle domain crosses the other two but misses the interior.
        d = {1: {3}, 2: {1, 4}, 3: {2}}
        self.assertFalse(rb.pairs(d)["ties"])
        self.assertEqual(rb.ranks(d)["positions"]["2"], [1, 3])
        tied = {1: {3}, 2: {3}}
        self.assertEqual(rb.pairs(tied), dict(unresolved=[[1, 2]], reversals=[], ties=[[1, 2]]))
        self.assertEqual(rb.ranks(tied)["count"], 0)

    def test_ranks_by_brute_force(self):
        choices = [(v,) for v in range(4)] + list(combinations(range(4), 2))
        for domains in product(choices, repeat=3):
            orders = {tuple(sorted(range(3), key=nums.__getitem__, reverse=True))
                      for nums in product(*domains) if len(set(nums)) == 3}
            actual = rb.ranks(dict(enumerate(domains)))
            hist = Counter(str(sum(x > y for x, y in combinations(order, 2))) for order in orders)
            self.assertEqual(actual["inversions"], dict(hist))
            for r in range(3):
                self.assertEqual(actual["positions"][str(r)], sorted({o.index(r) + 1 for o in orders}))

    def test_hypothetical_revisions(self):
        data = rb.replay()
        self.assertEqual(data["abstain"], [3, 12])
        self.assertEqual((data["assessed"], data["abstained_pairs"]), (45, 21))
        self.assertEqual(rb.comparison(data), (23, 8))
        self.assertEqual(len(data["joint"]["unresolved"]), 18)
        self.assertFalse(data["span"]["ties"])
        self.assertEqual(data["span"]["reversals"], data["span"]["unresolved"])
        self.assertEqual(data["span"]["reversals"],
                         [[4, 5], [4, 6], [5, 6], [5, 7], [6, 7], [7, 8], [8, 9], [10, 11]])
        orders = data["orders"]
        self.assertEqual((orders["count"], orders["maximum"]), (60, 5))
        self.assertEqual(list(orders["inversions"].values()), [1, 6, 15, 20, 14, 4])
        self.assertEqual(orders["positions"]["1"], [1])
        self.assertEqual(orders["positions"]["2"], [2])
        ratios = list(map(Fraction, orders["scores"]))
        self.assertTrue(all(x > y for x, y in zip(ratios, ratios[1:])))
        self.assertEqual(sum(x > y for x, y in combinations(orders["example"], 2)), 5)
        records = {r["row"]: r for r in data["feasible"]}
        self.assertEqual(Fraction(records[1]["low"]) - Fraction(records[2]["high"]), Fraction(33995, 752893))
        gaps = [(Fraction(records[i]["low"]) - Fraction(records[j]["high"]), i, j)
                for i, j in combinations(records, 2)]
        self.assertEqual(min(g for g in gaps if g[0] > 0), (Fraction(2150, 84639), 6, 8))
        self.assertEqual(sum(g[0] > 0 for g in gaps), 37)
        for row, value in zip(orders["example"], ratios, strict=True):
            entry = records[row]
            self.assertEqual(entry["values"], 65)
            (hits, predictions), = entry["witnesses"]
            revised = value * (3941 + sum(predictions)) / 200
            self.assertEqual(revised.denominator, 1)
            self.assertIn(revised - sum(hits), range(-31, 34))

    def test_reject_unknown_archive(self):
        with TemporaryDirectory() as d:
            fake = Path(d, "ner.tgz")
            fake.write_bytes(b"unknown")
            with self.assertRaisesRegex(ValueError, "unrecognized input"):
                rb.replay(fake)
