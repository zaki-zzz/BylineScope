"""Cross-table evidence, edit policy and conditional recovery."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import linked_counts as study
from skills.bylinescope.scripts.count_bound import possible_totals


class TableLinks(unittest.TestCase):
    def test_whole_study(self):
        source = study.load()
        actual = study.replay(source, details=True)
        self.assertEqual(actual["original"], dict(cases=34, feasible=34, infeasible=0,
            interval_misses=0, count_misses=0, interval_flags=0, count_flags=0))
        self.assertEqual(actual["edits"], dict(cases=204, feasible=4, infeasible=200,
            interval_misses=151, count_misses=0, interval_flags=0, count_flags=0))
        for lang, first, stated, count in (("English", 37906, 5648, 23846),
                                             ("German", 43938, 3673, 28696)):
            result = actual["languages"][lang]
            self.assertEqual(result["stated"], stated)
            sizes = result["after_each_row"]
            self.assertEqual([len(sizes), sizes[0], sizes[-1]], [17, first, count])
            self.assertEqual(sizes, sorted(sizes, reverse=True))
            totals = result["totals"]
            self.assertEqual(totals, sorted(set(totals)))
            self.assertEqual((totals[0], len(totals)), (stated, count))
            self.assertIn(2 * stated, totals)
        self.assertEqual(actual["original_rows"][0]["witness"], [5001, 5620])
        outcomes = [(x["language"], x["row"], x["field"], x["step"])
                    for x in actual["edited_rows"] if x["feasible"]]
        self.assertEqual(outcomes, [
            ("English", 11, "precision", -1), ("English", 14, "precision", -1),
            ("English", 16, "precision", 1), ("German", 17, "precision", -1)])

    def test_reject_modified_source_or_projection(self):
        with TemporaryDirectory() as temp:
            f = Path(temp) / "test"
            f.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "pinned"):
                study.load(f)
            with patch.object(study, "PROJECTION", f), self.assertRaisesRegex(ValueError, "changed"):
                study.load()
            changed = json.loads(study.PROJECTION.read_bytes())
            changed["groups"][0]["scores"][0][2] = "88.77"
            with patch("count_pdf.extract", return_value=changed), self.assertRaisesRegex(ValueError, "disagree"):
                study.load(f)

    def test_reject_disagreement_on_a_nonminimal_candidate(self):
        row = ["50.00"] * 3
        self.assertEqual(study.intersection([row], 6), ([2, 4, 6], [3]))
        with patch.object(study, "possible", return_value={2, 6}), self.assertRaises(ValueError):
            study.intersection([row], 6)
        self.assertEqual(study.intersection([["50.00", "50.00", "90.00"]], 6), ([], [0]))
        for limit in (False, 0, 1_000_001):
            with self.assertRaises(ValueError):
                possible_totals(row, limit)

    def test_all_and_only_six_one_digit_edits(self):
        row = ["88.99", "88.54", "88.76"]
        mutations = list(study.edits(row))
        self.assertEqual(len({tuple(x[2]) for x in mutations}), 6)
        self.assertEqual(mutations[1][2][0], "89.00")
        self.assertEqual(row, ["88.99", "88.54", "88.76"])
        control = study.evaluate(mutations[-1][2], 5648)
        self.assertTrue(control["continuous"])
        self.assertFalse(control["feasible"])
        self.assertEqual(control["state"], "difference")
