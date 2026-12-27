"""Synthetic layouts only. No source PDF, external request or Poppler needed."""
from hashlib import sha256
import unittest
from unittest.mock import patch

import count_pdf


def layout():
    pages = [[] for _ in range(6)]
    for k, language in enumerate(("English", "German")):
        title = language + " data"
        pages[1].append(f"{title:17}Articles   Sentences   Tokens    {title:17}LOC    MISC   ORG    PER")
        for i, split in enumerate(("Training set", "Development set", "Test set")):
            pages[1].append(f"{split:17}123        1,234       45,67{i+k}    "
                            f"{split:17}100    200    300    40{i+k}")
        pages[5].append(f"{'Prose':20}{language + ' test':16}Precision   Recall     Fβ=1")
        for i in range(17):
            label = "Baseline" if i == 16 else "System " + str(i)
            pages[5].append("left column only")
            pages[5].append(f"{'Text 17.00%':20}{label:16}84.10%      83.00%     {86-i-k}.20±1.4")
    pages[1].append("Table 1: other data           Table 2: counts")
    pages[5].append("Table 5: results")
    return pages


def read(pages, truncated=False):
    raw = b"synthetic"
    with patch.object(count_pdf, "PDF_SHA256", sha256(raw).hexdigest()), \
            patch.object(count_pdf.recheck, "text_pages", return_value=(pages, truncated)):
        return count_pdf.extract(raw)


class CountPdfTests(unittest.TestCase):
    def test_read_two_blocks_and_discard_spread(self):
        data = read(layout())
        self.assertEqual(data["sha256"], sha256(b"synthetic").hexdigest())
        for k, language in enumerate(("English", "German")):
            self.assertEqual(data["groups"][k], dict(
                language=language, tokens=45672+k, counts=[100, 200, 300, 402+k],
                scores=[["84.10", "83.00", f"{86-i-k}.20"] for i in range(17)]))

    def test_wrong_digest_never_calls_poppler(self):
        with patch.object(count_pdf.recheck, "text_pages") as parse:
            with self.assertRaises(ValueError):
                count_pdf.extract(b"changed bytes")
            parse.assert_not_called()

    def test_truncation_and_missing_row(self):
        pages = layout()
        with self.assertRaises(ValueError):
            read(pages, True)
        with self.assertRaises(ValueError):
            read(pages[:-1])
        del pages[5][2]
        with self.assertRaises(ValueError):
            read(pages)

    def test_columns_splits_and_order(self):
        for page, row, before, after in (
                (1, 0, "LOC", "ORG"), (1, 2, "Development", "Training"),
                (1, 3, "45,672", "45.672"), (1, 4, "German", "English"),
                (1, 8, "Table 2", "Table 3"), (5, 0, "Recall", "Precision"),
                (5, 2, "84.10", "84.1"), (5, 2, "84.10", "184.10"),
                (5, 2, "83.00%", "       83.00%"),
                (5, 2, "±", ""), (5, 4, "85.20", "86.21"), (5, 34, "Baseline", "Another")):
            with self.subTest(before=before):
                pages = layout()
                self.assertIn(before, pages[page][row])
                pages[page][row] = pages[page][row].replace(before, after)
                with self.assertRaises(ValueError):
                    read(pages)


if __name__ == "__main__":
    unittest.main()
