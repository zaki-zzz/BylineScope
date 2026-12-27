"""Unit tests for the deterministic zaki-zzz design contract gate."""
import tempfile
import unittest
from pathlib import Path

import design_gate


class DesignGateTests(unittest.TestCase):
    def test_repository_passes_design_contract(self):
        self.assertEqual(design_gate.run_all(), [])

    def test_rejects_blurred_shadow_and_light_lime_ink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "DESIGN.md").write_text(
                (design_gate.ROOT / "DESIGN.md").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            (root / "llms.txt").write_text("# index\n", encoding="utf-8")
            tokens = "".join(f"{k}:#111;" for k in design_gate.REQUIRED_TOKENS)
            (root / "style.css").write_text(
                f":root{{{tokens}}}body{{text-autospace:normal}}"
                ":focus-visible{outline:2px solid #0052a6}"
                ".card{box-shadow:0 8px 24px rgba(0,0,0,.12);color:#d6eb83}",
                encoding="utf-8",
            )
            errors = design_gate.run_all(root)
            self.assertTrue(any("blurred box-shadow" in e for e in errors), errors)
            self.assertTrue(any("light-surface lime text" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
