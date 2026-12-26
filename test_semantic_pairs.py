"""Offline contract tests. Optional model and inference wheels are not needed."""
from contextlib import redirect_stderr
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import semantic_pairs as s


def inputs():
    return {"schema": "paragraphs/1",
            "left": ["原文 / 第一段\n ", "短句"],
            "right": ["Original paragraph.", "A short sentence.", "A", "B"]}


class SemanticTests(unittest.TestCase):
    def test_hash_and_direction(self):
        doc = inputs()
        doc["model_dir"] = "supplied-in-document"
        matrix = [[0.8, 0.9, -0.7, 1.0], [0.5, 0.25, 0.6, 0.5]]
        with patch.object(s, "_matrix", return_value=(matrix, [0, 2, 5], {})) as run:
            report = s.score(doc, "trusted")
        run.assert_called_once_with(doc["left"], doc["right"], "trusted")
        self.assertEqual(report["schema"], "semantic-pairs/1")
        self.assertEqual(report["leftHashes"][0], sha256("原文 / 第一段\n ".encode()).hexdigest())
        self.assertEqual(report["rightHashes"][3], sha256(b"B").hexdigest())
        self.assertNotIn("原文", json.dumps(report, ensure_ascii=False))
        self.assertEqual(report["leftTruncated"], [0])
        self.assertEqual(report["rightTruncated"], [0, 3])
        self.assertEqual([row["a"] for row in report["pairs"]], [0, 0, 0, 1, 1, 1])
        self.assertEqual([row["b"] for row in report["pairs"]], [3, 1, 0, 2, 0, 3])

    def test_data_constraints_before_any_runtime_import(self):
        with patch.object(s, "_matrix") as run:
            for bad in (None, {}, "abc", [], dict(inputs(), schema="anything")):
                with self.assertRaises(ValueError):
                    s.score(bad, ".")
            for side in ("left", "right"):
                for bad in ("abc", [], ["\t "], [False], [None], ["\ud800"],
                            ["x"] * 241, ["字" * 2001]):
                    doc = inputs()
                    doc[side] = bad
                    with self.assertRaises(ValueError):
                        s.score(doc, ".")
            run.assert_not_called()
        self.assertEqual(len(s._hashes(["中" * 2000] * 240)), 240)

    def test_top_three_or_fewer_and_finite_scores(self):
        self.assertEqual(s._rank([[1.00000001, -1.00000001]]),
                         [{"a": 0, "b": 0, "score": 1.0},
                          {"a": 0, "b": 1, "score": -1.0}])
        for value in (float("nan"), float("inf")):
            with self.assertRaises(RuntimeError):
                s._rank([[value]])

    def test_pin_size_and_digest_are_both_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(RuntimeError):
                s._model_bytes(root, s.GRAPH)
            with patch.dict(s.PINS, {s.VOCAB: (3, sha256(b"abc").hexdigest())}):
                f = root / s.VOCAB
                for raw in (b"ab", b"abd", b"abcd"):
                    f.write_bytes(raw)
                    with self.assertRaises(RuntimeError):
                        s._model_bytes(root, s.VOCAB)
                f.write_bytes(b"abc")
                self.assertEqual(s._model_bytes(root, s.VOCAB), b"abc")

    def test_missing_optional_dependency(self):
        with patch.dict(sys.modules, {"onnxruntime": None}):
            with self.assertRaisesRegex(RuntimeError, "requirements-semantic"):
                s.score(inputs(), ".")

    def test_cli_reads_utf8_bom_and_will_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp) / "input.json", Path(tmp) / "output.json"
            source.write_text(json.dumps(inputs()), encoding="utf-8-sig")
            args = [str(source), "--model-dir", tmp, "--out", str(out)]
            with patch.object(s, "_matrix", return_value=([[.5] * 4] * 2, [], {})):
                self.assertEqual(s.main(args), 0)
                report = json.loads(out.read_text(encoding="utf-8"))
                self.assertEqual(len(report["pairs"]), 6)
                out.write_bytes(b"keep")
                with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                    s.main(args)
                self.assertEqual(out.read_bytes(), b"keep")

    def test_cli_rejects_malformed_documents(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp) / "in.json", Path(tmp) / "out.json"
            with patch.object(s, "_matrix") as run, patch.object(s, "MAX_INPUT", 32):
                for data in (b'{"x":1,"x":2}', b"\xff", b"{" * 33, b"[]"):
                    source.write_bytes(data)
                    with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                        s.main([str(source), "--model-dir", tmp, "--out", str(out)])
                self.assertFalse(out.exists())
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
