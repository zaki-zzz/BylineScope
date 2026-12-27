"""Exercise the public practice packet with explicit decisions and coordinates."""
import unittest

from reviewer import check
from proof_case import practice_control

ROWS = ["DEMO,T01,C,4,4", "DEMO,T02,D,3,2", "DEMO,T03,U,,",
        "DEMO,T04,D,5,3", "DEMO,T05,U,,", "DEMO,T06,C,4,3"]


def csv_bytes(rows):
    return ("\r\n".join([check.HEADER, *rows])+"\r\n").encode("utf-8-sig")


class OfflineReviewTests(unittest.TestCase):
    def test_independent_reference_and_release_control(self):
        stats = check.score(csv_bytes(ROWS[::-1]))
        self.assertEqual(stats["counts"], dict(answered=6, skipped=0, label_right=6,
                                               grounded=6, wrong_location=0, forced=0))
        self.assertEqual(practice_control(), dict(simulated=True, tables=6, displaced=4,
                                                 label_only_misses=4, grounded_misses=0,
                                                 forced_detected=2))

    def test_same_value_wrong_row_and_forced_choice(self):
        rows = ROWS.copy()
        # T01 has 28 in two Result rows. An identical value is not the same evidence.
        rows[0], rows[2], rows[3] = "DEMO,T01,C,5,4", "DEMO,T03,C,5,3", "DEMO,T04,,,"
        result = check.score(csv_bytes(rows))
        self.assertEqual(result["counts"], dict(answered=5, skipped=1, label_right=4,
                                                grounded=3, wrong_location=1, forced=1))
        self.assertFalse(result["items"][0]["grounded"])

    def test_reject_entire_csv(self):
        for row in ("P01,T01,C,4,4", ROWS[1], "DEMO,T01,D,3,", "DEMO,T01,U,3,2",
                    "DEMO,T01,,,3", "DEMO,T01,=1,4,4", "DEMO,T01,C,4,1", "DEMO,T07,C,4,4"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                check.score(csv_bytes([row, *ROWS[1:]]))
        for raw in (csv_bytes(ROWS[:-1]), csv_bytes(ROWS)+b"\n", b"\xff",
                    b"\xef\xbb\xbf"+csv_bytes(ROWS), b"x"*8192):
            with self.assertRaises(ValueError):
                check.score(raw)

    def test_practice_page_is_offline(self):
        src = (check.ROOT / "index.html").read_text(encoding="utf8")
        self.assertIn("connect-src 'none'", src)
        self.assertIn("form-action 'none'", src)
        self.assertIn("script-src 'self'", src)
        self.assertEqual(src.count('<script defer src='), 2)
        self.assertEqual(sum(bool(t["hint"]) for t in check.practice()), 3)
        self.assertNotIn("http://", src)
        self.assertNotIn("https://", src)
        self.assertNotIn('id="answer-key"', src)


if __name__ == "__main__":
    unittest.main()
