"""Regressions for the pinned classification-fixture experiment."""
import unittest
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from joint_control import discordances, printed
from joint_digits import from_source, mutations, oracle, replay


class DigitTests(unittest.TestCase):
    def test_reference_on_literal_tables(self):
        # Give each of five distinct items one of the eight correctness patterns.
        reachable = set()
        for sample in product(range(8), repeat=5):
            pattern = Counter(sample)
            cells = [pattern[k] for k in range(8)]
            correct = tuple(sum(bool(x & bit) for x in sample) for bit in (4, 2, 1))
            reports = tuple(printed(x, y, 1) for x, y in discordances(cells))
            reachable.add((correct, reports))
        for a, b, c in product(range(6), repeat=3):
            choices = []
            for u, v in ((a, b), (a, c), (b, c)):
                overlap = {}
                for x in range(max(0, u+v-5), min(u, v)+1):
                    overlap.setdefault(printed(u-x, v-x, 1), []).append(x)
                choices.append(overlap)
            for reports in product(*choices):
                spans = [row[p] for row, p in zip(choices, reports)]
                self.assertEqual(oracle(5, (a, b, c), spans), ((a, b, c), reports) in reachable)

    def test_decimal_positions(self):
        ps = ["0.001", "0.652", "1.000"]
        rows = list(mutations(ps, 3))
        self.assertEqual(len(rows), 81)
        self.assertEqual(len({tuple(new) for _, _, new in rows}), 81)
        self.assertIn(("AB", 2, ["0.031", "0.652", "1.000"]), rows)
        self.assertEqual(sum(new[2] > "1.000" for _, _, new in rows), 27)
        self.assertEqual(ps, ["0.001", "0.652", "1.000"])

    def test_missing_source(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ArithmeticError, "roster"):
                from_source(Path(tmp))

    def test_complete_replay(self):
        outcomes = replay()
        for places, expected in (("3", (2646, 675, 2134, 51, 461)),
                                 ("2", (1764, 450, 1102, 81, 581)),
                                 ("4", (3528, 900, 3292, 15, 221))):
            row = outcomes[places]["total"]
            self.assertEqual(tuple(row[k] for k in (
                "edited", "out_of_range", "pair_reject", "joint_extra", "still_possible")), expected)
            self.assertEqual(row["originals"], 41)
            for field in ("missed_conflicts", "false_rejects", "original_rejects"):
                self.assertEqual(row[field], 0)
        primary = outcomes["3"]
        self.assertEqual(primary["datasets"]["ItalyPowerDemand"]["joint_extra"], 51)
        self.assertEqual(primary["datasets"]["Trace"]["edited"], 0)
        first = primary["first"]
        self.assertEqual(first["conflict"]["ranges"], [[78, 78], [44, 44], [24, 26]])
        self.assertEqual(first["edge"], "AB")
        self.assertEqual(first["original"][4], "0.001")
        self.assertEqual(first["changed"][4], "0.031")


if __name__ == "__main__":
    unittest.main()
