"""Behavioural checks for the preserved paired readings."""
import json
import unittest
from doi_destinations import DATA, compare, replay


class DestinationReplay(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(DATA.read_bytes())
        self.views = self.data["fresh"]["views"]

    def test_accounting(self):
        stats = replay()
        for group in ("initial", "recheck", "fresh"):
            s = stats[group]
            self.assertEqual(s["views"], sum(s[key] for key in
                ("both", "disagree", "browser_only", "second_only", "neither")))
            self.assertEqual(s["before_missing"], s["held"])
            self.assertLess(s["after_missing"], s["before_missing"])
        self.assertEqual(stats["initial"]["coverage_diff"], 26)
        self.assertEqual(stats["initial"]["rows"], stats["recheck"]["rows"])

    def test_disagreement_and_abstention_are_distinct(self):
        row = next(v for v in self.views if v[5] and v[5] == v[7])
        old = compare(self.data)["fresh"]
        row[5] = "0" * 64
        result = compare(self.data)["fresh"]
        self.assertEqual(result["disagree"], old["disagree"] + 1)
        self.assertEqual(result["both"], old["both"] - 1)
        row[5:7] = [None, 0]
        missing = compare(self.data)["fresh"]
        self.assertEqual(missing["second_only"], old["second_only"] + 1)
        self.assertEqual(missing["disagree"], old["disagree"])

    def test_modified_form_rejected(self):
        next(iter(self.data["fresh"]["documents"].values()))[4] = "0" * 64
        with self.assertRaisesRegex(ValueError, "changed form"):
            compare(self.data)

    def test_coverage_must_refer_to_marked_lines(self):
        self.views[0][6] = self.views[0][3] + 1
        with self.assertRaisesRegex(ValueError, "coverage"):
            compare(self.data)

    def test_paired_and_disjoint_panels(self):
        self.views.append(self.views[0])
        with self.assertRaisesRegex(ValueError, "repeated page"):
            compare(self.data)
        self.views.pop()
        self.data["fresh"] = self.data["recheck"]
        with self.assertRaisesRegex(ValueError, "overlapping"):
            compare(self.data)

    def test_omitted_observation(self):
        self.data["recheck"]["initial"].pop()
        with self.assertRaises(ValueError):
            compare(self.data)
