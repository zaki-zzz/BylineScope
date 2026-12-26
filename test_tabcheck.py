"""Offline regression tests for arithmetic and one-based table selections."""

import unittest
from fractions import Fraction

import tabcheck


def row_cells(count, row=1, page=1):
    return [[page, row, column] for column in range(1, count + 1)]



class Arithmetic(unittest.TestCase):
    def test_unicode_minus_and_trailing_zero_precision(self):
        nominal, lo, hi = tabcheck.interval("−.20")
        self.assertEqual(nominal, Fraction(-1, 5))
        self.assertEqual((lo, hi), (Fraction(-41, 200), Fraction(-39, 200)))
        self.assertEqual(tabcheck.interval("−.20"), tabcheck.interval("-0.20"))
        self.assertNotEqual(tabcheck.interval("-0.2"), tabcheck.interval("-0.20"))

    def test_sum_uses_exact_decimals(self):
        result = tabcheck.measure("sum", ["+.1", ".2", "−.3"], "0.0")
        self.assertEqual(result["value"], "0")
        self.assertEqual(result["error"], "0")
        self.assertEqual(result["status"], "exact")

    def test_difference_is_second_minus_first(self):
        result = tabcheck.measure("difference", ["2.00", "-3.0"], "−5")
        self.assertEqual(result["fraction"], "-5")
        self.assertEqual(result["range"], ["-5.055", "-4.945"])
        self.assertEqual(result["status"], "exact")

    def test_negative_tie(self):
        result = tabcheck.measure("mean", ["-2.1", "−2.2"], "-2.2")
        self.assertEqual(result["reported_range"], ["-2.25", "-2.15"])
        self.assertEqual(result["status"], "tie")

    def test_inclusive_overlap_and_disjoint_rounding_intervals(self):
        # Input sum 3.0 spans [2.9, 3.1]. Report 3.15 spans [3.145, 3.155].
        for target, error, status in (
            ("3.1", "0.1", "possible"),
            ("3.15", "0.15", "outside"),
            ("2.8", "0.2", "outside"),
        ):
            with self.subTest(target=target):
                result = tabcheck.measure("sum", ["1.0", "2.0"], target)
                self.assertEqual(result["range"], ["2.9", "3.1"])
                self.assertEqual(result["status"], status)
                self.assertEqual(result["error"], error)
        touching = tabcheck.measure("mean", ["1.0", "2.0"], "1.6")
        self.assertEqual(touching["range"][1], touching["reported_range"][0])
        self.assertEqual(touching["status"], "possible")

    def test_percent_of_and_change_use_first_value_as_base(self):
        for op, expected in (("percent_of", "75"), ("percent_change", "-25")):
            with self.subTest(op=op):
                result = tabcheck.measure(op, ["12", "9"], expected)
                self.assertEqual(result["value"], expected)
                self.assertEqual(result["status"], "exact")

    def test_ratio_bounds_for_negative_denominator(self):
        result = tabcheck.measure("percent_of", ["-2", "3"], "-150")
        self.assertEqual(result["range"], ["-233.3333333333", "-100"])
        self.assertEqual(result["status"], "exact")

    def test_zero_denominator(self):
        for op in ("percent_of", "percent_change"):
            with self.subTest(op=op), self.assertRaises(ValueError):
                tabcheck.measure(op, ["−0.0", "2"], "0")

    def test_invalid_numbers_rejected(self):
        for raw in (None, True, 1, 0.1, "", " 1", ".", "1.", "1e2", "NaN", "Inf",
                    "1,000", "20%", "1±2", "1234567890123", "0.12345678901"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                tabcheck.interval(raw)

    def test_invalid_operation_and_arity(self):
        for op, inputs in (
            ("product", ["1", "2"]), ("sum", ["1"]), ("mean", ["1"] * 41),
            ("sum", "12"), ("difference", ["1", "2", "3"]),
            ("percent_of", ["1", "2", "3"]), ("percent_change", []),
        ):
            with self.subTest(op=op, inputs=inputs), self.assertRaises(ValueError):
                tabcheck.measure(op, inputs, "0")
        self.assertEqual(tabcheck.measure("sum", ["1"] * 40, "40")["status"], "exact")


class TableSelection(unittest.TestCase):
    def test_offsets_and_uncertainty(self):
        line = "指标 −.2% ± .01% 0.4%±.2% (+.1%)"
        cells = tabcheck.tokens(line)
        self.assertEqual([c["text"] for c in cells], ["−.2", "0.4", "+.1"])
        self.assertEqual([c["unit"] for c in cells], ["%"] * 3)
        self.assertEqual([c["uncertainty"] for c in cells], [" ± .01%", "±.2%", ""])
        self.assertEqual([line[c["start"]:c["end"]] for c in cells],
                         ["−.2% ± .01%", "0.4%±.2%", "+.1%"])
        result = tabcheck.from_positions([[line]], "mean", row_cells(3))
        self.assertEqual(result["range"], ["0.05", "0.15"])
        self.assertEqual(result["status"], "exact")

    def test_mixed_units_rejected(self):
        for op, line in (
            ("mean", "1% 2 1.5%"), ("sum", "1 2% 3"), ("difference", "1% 2 1"),
            ("percent_change", "1 2% 100%"), ("percent_of", "1% 2 200%"),
            ("mean", "1% 2% 1.5"), ("sum", "1 2 3%"),
        ):
            with self.subTest(op=op, line=line), self.assertRaises(ValueError):
                tabcheck.from_positions([[line]], op, row_cells(3))

    def test_page_row_column_order_and_equal_values_at_distinct_positions(self):
        pages = [["first 7 5"], ["next 6", "last 2 5"]]
        points = [[2, 2, 2], [1, 1, 2], [2, 2, 1]]
        result = tabcheck.from_positions(pages, "sum", points)
        self.assertEqual(result["inputs"], ["5", "5"])
        self.assertEqual(result["positions"], points)
        self.assertEqual(result["expected"], "2")
        self.assertEqual(result["status"], "outside")

    def test_invalid_positions_and_duplicates(self):
        points = row_cells(3)
        for invalid in (
            None, [], points[:2], row_cells(42), [points[0], points[0], points[2]],
            [points[0], points[1], points[1]],
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                tabcheck.from_positions([["1 2 3"]], "sum", invalid)
        for bad in (
            None, [1, 1], [1, 1, 1, 1], [0, 1, 1], [1, 0, 1], [1, 1, -1],
            [True, 1, 1], [1, "1", 1], [1, 1, 1.0], [2, 1, 1], [1, 2, 1], [1, 1, 4],
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tabcheck.from_positions([["1 2 3"]], "sum", [bad] + points[1:])

    def test_non_cells_do_not_shift_positions(self):
        self.assertEqual(tabcheck.tokens("GPT2 0.3M 1,000 1e-4 42KB"), [])
        self.assertEqual(tabcheck.tokens("1 2 3".ljust(1201)), [])


if __name__ == "__main__":
    unittest.main()
