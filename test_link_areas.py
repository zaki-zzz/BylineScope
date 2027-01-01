import json
import unittest

import link_areas as areas


class LinkAreas(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(areas.build()["manifest.json"])["cases"]

    def test_labels_and_control_counts(self):
        self.assertEqual(len({r["id"] for r in self.rows}), 128)
        self.assertEqual(len({line for r in self.rows for line in r["lines"]}), 192)
        current = areas.replay()["current"]
        self.assertEqual([current[k] for k in ("same", "different", "multiple", "absent")],
                         [40, 32, 24, 32])
        self.assertEqual(current["correct"], 128)

    def test_a_wrong_link_can_still_flag_a_difference(self):
        row = next(r for r in self.rows if r["kind"] == "quad-different")
        record = dict(id=row["id"], actual=dict(doi="10.5555/unrelated", covered=1))
        counts = areas.score([row], [record])
        self.assertEqual((counts["wrong"], counts["correct"], counts["detected"]), (1, 0, 1))

    def test_require_alignment_and_full_coverage(self):
        rows = self.rows[:2]
        records = [dict(id=r["id"], actual=r["expected"]) for r in rows]
        for invalid in (records[:1], records[::-1], records + records):
            with self.assertRaises(ValueError):
                areas.score(rows, invalid)
