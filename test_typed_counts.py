"""Controls for the CoNLL-2002 numerical projection and exact count joins."""
from fractions import Fraction
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import typed_counts as tc


def direct(scores, cap):
    # Independent enumeration for the small controls below. P >= 40% bounds n < 3G.
    centers = [Fraction(v) for v in scores]
    assert centers[0] >= 40
    for g in range(1, cap + 1):
        for t in range(1, g + 1):
            for n in range(t, 3*g + 1):
                values = (Fraction(100*t, n), Fraction(100*t, g), Fraction(200*t, n+g))
                if all(abs(v - c) <= Fraction(1, 200) for v, c in zip(values, centers)):
                    yield g, t, n


class TypedCounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = tc.load()
        cls.report = tc.study(cls.data)

    def test_rounding_and_bounds(self):
        for scores in (["100.00"] * 3, ["50.00", "33.33", "40.00"],
                       ["66.67", "80.00", "72.73"], ["50.00", "50.00", "70.00"]):
            self.assertEqual(list(tc.triples(scores, 20)), list(direct(scores, 20)))
        for cap in (True, -1, 0, 10001):
            with self.assertRaises(ValueError):
                list(tc.triples(["50.00"] * 3, cap))
        for text in ("0.00", "3.1", "100.01", "NaN", 52):
            with self.assertRaises(ValueError):
                list(tc.triples([text] * 3, 10))

    def test_all_decompositions_survive_colliding_pair_sums(self):
        rows = [[(n, n, n) for n in range(1, k)] for k in (6, 3, 7, 5)]
        overall = [(g, g, g) for g in range(1, 10)]
        expected = sorted(x + (tuple(map(sum, zip(*x))),) for x in product(*rows)
                          if sum(t[0] for t in x) <= 9)
        self.assertGreater(len(expected), len(overall))
        self.assertEqual(tc.decompositions(rows + [overall]), expected)
        self.assertEqual(tc.decompositions(rows + [[]]), [])
        self.assertEqual(tc.decompositions(rows + [[(9, 8, 9)]]), [])

    def test_select_later_witness_when_first_fails(self):
        # Both entries have the same gold count. The second right-hand pair is required.
        u = (1, 1, 1)
        v = (1, 1, 2)
        total = (4, 4, 5)
        self.assertEqual(tc.decompositions([[u], [u, v], [u], [u], [total]]),
                         [(u, v, u, u, total)])

    def test_masks_against_cartesian_product(self):
        one = ["100.00"] * 3
        half = ["50.00"] * 3
        panels = [dict(split="esp", row=i, rows=dict.fromkeys((*tc.TYPES, "ALL"), one))
                  for i in (1, 2, 3)]
        panels[1]["rows"]["ALL"] = half
        panels[2]["rows"]["ORG"] = half
        panels[2]["rows"]["ALL"] = half
        choices = [[list(direct(p["rows"][k], 9)) for k in (*tc.TYPES, "ALL")] for p in panels]
        actual = list(tc.support(panels, 9, 2))
        expected = []
        for vec in product(range(1, 7), repeat=4):
            if sum(vec) > 9:
                continue
            loose, joint = [], []
            for i, domain in enumerate(choices, 1):
                values = [[v for v in row if v[0] == g] for row, g in zip(domain, (*vec, sum(vec)))]
                if all(values):
                    loose.append(i)
                    if any(tuple(map(sum, zip(*x))) in values[-1] for x in product(*values[:-1])):
                        joint.append(i)
            if len(loose) >= 2:
                expected.append(dict(split="esp", gold=list(vec), separate=loose, additive=joint))
        self.assertEqual(actual, expected)

    def test_panel_witnesses_and_empty_sets(self):
        rows = self.report["details"]["panels"]
        self.assertEqual((len(rows), sum(len(x["solutions"]) for x in rows)), (29, 60))
        self.assertEqual(sum(not x["solutions"] for x in rows), 3)
        for p, row in zip(self.data["panels"], rows, strict=True):
            for solution in row["solutions"]:
                self.assertEqual(tuple(map(sum, zip(*solution[:4]))), solution[4])
                self.assertLessEqual(solution[4][0], 5000)
                for key, (g, t, n) in zip((*tc.TYPES, "ALL"), solution, strict=True):
                    self.assertTrue(1 <= t <= min(g, n))
                    scores = (Fraction(100*t, n), Fraction(100*t, g), Fraction(200*t, g+n))
                    for value, printed in zip(scores, p["rows"][key], strict=True):
                        self.assertLessEqual(abs(value - Fraction(printed)), Fraction(1, 200))

    def test_counterexample_and_scale(self):
        example = tc.worked_example(self.data)
        self.assertEqual(example["class_sum"], [9791, 7261, 9118])
        self.assertEqual(example["overall"], [9791, 7470, 9598])
        vectors = self.report["details"]["vectors"]
        self.assertEqual(len(vectors), 226)
        row, = [r for r in vectors if r["split"] == "ned" and r["gold"] == example["hypothesis"]]
        self.assertEqual((len(row["separate"]), row["additive"]), (11, []))
        summary = self.report["summary"]
        self.assertEqual(tc.comparison(summary), (66, 4))
        for lang in tc.LANGUAGES:
            a, b = summary[lang]["at_least_ten"]
            self.assertEqual(b["gold"], [2 * g for g in a["gold"]])
            self.assertEqual(len(a["additive"]), 10)
            self.assertEqual(a["additive"], b["additive"])
            for r in summary[lang]["grid"]:
                self.assertLessEqual(r["additive"], r["separate"])

    def test_pdf_identity_fails_closed(self):
        with TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                tc.verify_pdfs(Path(d), self.data)
            (Path(d)/"W02-2002.pdf").write_bytes(b"different document")
            with self.assertRaises(ValueError):
                tc.verify_pdfs(Path(d), self.data)


if __name__ == "__main__":
    unittest.main()
