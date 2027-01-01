"""Adversarial edits to the public observations should fail replay."""
import json
import unittest

import printed_location as study


class PrintedLocation(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(study.DATA.read_bytes())

    def test_split_units(self):
        measured = study.replay()
        self.assertEqual((measured["no_page_before"], measured["no_page_after"]), (118, 0))
        self.assertEqual((measured["links"], measured["short_to_held"]), (635, 46))
        self.assertEqual((measured["opened"], measured["supported"], measured["unresolved"]),
                         (118, 115, 3))
        self.assertEqual(measured["footers"], 57)

    def test_wrong_page(self):
        self.data["views"][0][3] = 1
        with self.assertRaisesRegex(ValueError, "wrong source page"):
            study.compare(self.data)

    def test_right_page_wrong_region(self):
        self.data["views"][0][-1] = [[10, 5, 50, 8], [10, 15, 50, 8]]
        with self.assertRaisesRegex(ValueError, "missed text region"):
            study.compare(self.data)

    def test_only_the_number_marked(self):
        name, row = self.data["footers"][0][:2]
        view = next(item for item in self.data["views"] if item[:2] == [name, row])
        view[-1] = [[1169, 1656, 15, 35], [1169, 1658, 15, 35]]
        with self.assertRaisesRegex(ValueError, "missed text region"):
            study.compare(self.data)

    def test_no_guess_from_multiple_pages(self):
        ambiguous = next(i for i in self.data["other"] if i[3] > 1)
        ambiguous[4] = 1
        with self.assertRaisesRegex(ValueError, "ambiguous footer assigned"):
            study.compare(self.data)

    def test_omitted_row(self):
        self.data["views"].pop()
        with self.assertRaisesRegex(ValueError, "missing view"):
            study.compare(self.data)

    def test_duplicate_row(self):
        self.data["views"].append(self.data["views"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            study.compare(self.data)

    def test_silent_query_change(self):
        next(iter(self.data["documents"].values()))[-1] = "0" * 64
        with self.assertRaisesRegex(ValueError, "form changed"):
            study.compare(self.data)
