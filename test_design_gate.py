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

    def test_tokens_and_polarity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("DESIGN.md", "style.css", "llms.txt"):
                (root / name).write_bytes((design_gate.ROOT / name).read_bytes())
            probe = root / "probe.css"
            for css in (
                "header{background:#fff;color:#d6eb83}",
                ".x{background:white;color:var(--zz-lime);}",
                ".x{--ink:var(--zz-lime);color:var( --ink )!important}",
                ".x{background:#fff;border:1px solid #d6eb83}",
                ".x{outline-color:var(--zz-lime)}",
                ".x{fill:var(--zz-lime)}",
                ".x{border-radius:22px}",
                ".x{--big:22px;border-top-left-radius:var(--big)}",
                ".x:lang(zh){letter-spacing:-.8px}",
                "header b{letter-spacing:-0.01em}",
                ".x{box-shadow:1px 3px 12px #122}",
            ):
                with self.subTest(css=css):
                    probe.write_text(css, encoding="utf-8")
                    self.assertTrue(any("probe.css" in err for err in design_gate.run_all(root)))
            probe.write_text("""
                .dark{color:var(--zz-lime);background:var(--zz-pine)}
                .light{background:var(--zz-lime);color:var(--zz-pine);border-radius:6px 8px 12px 0}
                html:lang(en) h1{letter-spacing:-.01em}
                .x:lang(zh){letter-spacing:0}
            """, encoding="utf-8")
            self.assertEqual(design_gate.run_all(root), [])


if __name__ == "__main__":
    unittest.main()
