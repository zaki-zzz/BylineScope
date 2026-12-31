"""Behavioral controls for keyed score matrices and the complete event stream."""
from base64 import b64encode
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

import design_gate
from joint_digits import mutations
from joint_report import check
import matrix_study as ms

HERE = Path(__file__).resolve().parent


class MatrixStudyTests(unittest.TestCase):
    def test_filters_start_from_the_same_matrix(self):
        names = list("ABCD")
        rows = [["x", "1100"], ["y", "001-"], ["z", "1001"]]
        self.assertEqual(ms.retained(names, rows, "rows"), (2, dict(A=3, B=2, C=0, D=1)))
        self.assertEqual(ms.retained(names, rows, "cols"), (3, dict(A=5, B=4, C=2)))
        with self.assertRaises(ValueError):
            ms.retained(names, rows, "mixed")

    def test_duplicate_keys_bad_cells_and_empty_support(self):
        for names, rows in [
            ("ABC", [["a", "000"], ["a", "111"]]),
            ("ABC", [[" ", "111"]]),
            ("ABB", [["a", "111"]]),
            ("ABC", [["a", "112"]]),
            ("ABC", [["a", "11"]]),
            ("ABC", [["a", "-11"]]),
        ]:
            for policy in ("rows", "cols"):
                with self.subTest(names=names, rows=rows, policy=policy), self.assertRaises(ArithmeticError):
                    ms.retained(list(names), rows, policy)

    def test_source_mismatch_precedes_optional_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.parquet"
            path.write_bytes(b"unverified")
            with self.assertRaisesRegex(ArithmeticError, "SHA-256"):
                ms.convert(path, "0" * 64)

    def test_unchanged_and_invalid_are_not_detections(self):
        data = ms.study(list("ABC"), [["s","111"], ["t","000"]], "rows")
        for kind, excluded in (("digit", 81), ("swap", 3)):
            self.assertEqual(data[kind]["excluded"], excluded)
            self.assertEqual(data[kind]["edited"], 0)
            self.assertEqual(data[kind]["affected_triples"], 0)
            self.assertIsNone(data[kind]["first"])

    def test_complete_event_order_against_unbatched_checker(self):
        # Six all-correct, four BC, four C, six all-wrong.
        bits = ["111"] * 6 + ["011"] * 4 + ["001"] * 4 + ["000"] * 6
        rows = [[str(i).zfill(2), s] for i, s in enumerate(bits)]
        ps = ["0.125", "0.008", "0.125"]
        codes = {"pair-impossible": 1, "joint-conflict": 2, "compatible": 3}
        variants = [v for _, _, v in mutations(ps, 3)]
        for i, j in combinations(range(3), 2):
            edited = ps.copy()
            edited[i], edited[j] = ps[j], ps[i]
            variants.append(edited)
        log = bytearray()
        for v in variants:
            if ps == v:
                log.append(0)
            else:
                log.append(codes[check("20", "30", "50", "70", *v)["status"]])
        result = ms.study(list("ABC"), rows, "rows")
        self.assertEqual(result["decisions_sha256"], sha256(log).hexdigest())

    def test_report_data_and_local_policy(self):
        page = (HERE / "docs/matrices.html").read_text(encoding="utf-8")
        inline = page.split('<script type="application/json" id="raw">')[1].split("</script>")[0]
        expected = json.loads((HERE / "evidence/claim.json").read_bytes())["expected"]["matrices"]
        self.assertEqual(json.loads(inline), expected)
        raw = (json.dumps(expected, indent=2) + "\n").encode()
        self.assertIn(sha256(raw).hexdigest(), page)
        for tag in ("style", "script"):
            text = page.split("<" + tag + ">")[1].split("</" + tag + ">")[0]
            code = b64encode(sha256(text.encode()).digest()).decode()
            self.assertIn(tag + "-src 'sha256-" + code + "'", page)
        for policy in ("default-src", "connect-src", "base-uri", "form-action"):
            self.assertIn(policy + " 'none'", page)
        with tempfile.TemporaryDirectory() as folder:
            css = page.split("<style>")[1].split("</style>")[0]
            (Path(folder) / "style.css").write_text(css, encoding="utf-8")
            self.assertEqual(design_gate.check_stylesheets(Path(folder)), [])

    def test_offline_cli_matches_released_counts(self):
        data = json.loads(subprocess.check_output(
            [sys.executable, "-IB", str(HERE / "matrix_study.py")], cwd=HERE.parent))
        expected = json.loads((HERE / "evidence/claim.json").read_bytes())["expected"]["matrices"]
        self.assertEqual(data, expected)
        for mode, triples, digit, swap in (("rows", 140556, 7069, 478), ("cols", 36615, 6989, 513)):
            tasks = data[mode]
            self.assertEqual(sum(s["triples"] for s in tasks.values()), triples)
            self.assertTrue(all(s["missing"] and not s["original_rejects"] for s in tasks.values()))
            for arm, extra in (("digit", digit), ("swap", swap)):
                self.assertEqual(sum(s[arm]["joint_extra"] for s in tasks.values()), extra)
                for s in tasks.values():
                    first = s[arm]["first"]
                    self.assertEqual(check(*first["original"])["status"], "compatible")
                    self.assertEqual(check(*first["changed"])["conflict"], first["conflict"])


if __name__ == "__main__":
    unittest.main()
