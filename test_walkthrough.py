"""No real papers, network or model credentials are needed for the walkthrough."""
from contextlib import redirect_stderr
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import check_setup
import demo_paper
import evidence_pdf
import recheck
import walkthrough


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.urls.extend(v for k, v in attrs if k in ("href", "src"))


class WalkthroughTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "演练 1"
        for method in ("socket.create_connection", "socket.socket.connect",
                       "review.generate", "evidence_pdf.fetch_pdf", "target_check.propose"):
            guard = patch(method, side_effect=AssertionError(f"Unexpected call to {method}"))
            guard.start()
            self.addCleanup(guard.stop)

    def test_existing_folder_and_file_untouched(self):
        self.folder.mkdir()
        keep = self.folder / "index.html"
        keep.write_bytes(b"existing")
        with patch("walkthrough.exercise") as exercise:
            for path in (self.folder, keep):
                with self.assertRaises(FileExistsError):
                    walkthrough.run(path)
            exercise.assert_not_called()
        self.assertEqual(keep.read_bytes(), b"existing")
        self.assertEqual(list(self.folder.iterdir()), [keep])

    def test_missing_poppler_prints_fix_without_creating_folder(self):
        errors = io.StringIO()
        with patch("walkthrough.shutil.which", return_value=None), redirect_stderr(errors):
            with self.assertRaises(SystemExit) as aborted:
                walkthrough.main(["--out", str(self.folder)])
        self.assertEqual(aborted.exception.code, 2)
        for word in ("pdftotext", "poppler-utils", "install-pdf.cmd", "brew install"):
            self.assertIn(word, errors.getvalue())
        self.assertFalse(self.folder.exists())

    def require_pdf(self):
        check_setup.enable_local_pdf()
        if not shutil.which("pdftotext"):
            self.skipTest("Poppler pdftotext required")

    def test_paper_receipt_replay_and_local_report(self):
        self.require_pdf()
        with patch("zipfile.ZipFile.extractall", side_effect=AssertionError("No extraction")):
            index = walkthrough.run(self.folder)
        expected = {"paper.pdf", "changed.pdf", "replay.zip", "receipt.json"}
        self.assertEqual({p.name for p in self.folder.iterdir()}, expected | {"index.html"})
        html = index.read_text(encoding="utf8")
        page = LocalLinks()
        page.feed(html)
        self.assertNotIn("script", page.tags)
        self.assertEqual({url.split("#")[0] for url in page.urls}, expected)
        self.assertNotIn(str(self.folder), html)
        for name in expected:
            self.assertIn(sha256((self.folder / name).read_bytes()).hexdigest(), html)
        raw = (self.folder / "paper.pdf").read_bytes()
        self.assertEqual(raw, demo_paper.build())
        altered = (self.folder / "changed.pdf").read_bytes()
        changed_lines = recheck.text_pages(altered)[0][0]
        self.assertTrue(any("Glider" in line and "4.0" in line for line in changed_lines))
        with zipfile.ZipFile(self.folder / "replay.zip") as archive:
            receipt = archive.read("receipt.json")
        self.assertEqual(receipt, (self.folder / "receipt.json").read_bytes())
        record = json.loads(receipt)
        measured = recheck.verify(record, raw)
        self.assertEqual(measured["status"], "outside")
        self.assertEqual(measured["expected"], "4.8")
        self.assertEqual(measured["inputs"], ["2.0", "6.0"])
        self.assertIn("4.0 s", html)
        for item in measured["range"] + measured["reported_range"]:
            self.assertIn(item, html)
        pos = record["calculation"]["target"]
        self.assertIn(f"line {pos[1]}", html)
        self.assertIn(f"token {pos[2]}", html)
        with self.assertRaisesRegex(recheck.Problem, "^different PDF bytes$"):
            recheck.verify(record, altered)

    def test_changed_pdf_must_be_rejected_for_the_right_reason(self):
        self.require_pdf()
        original = recheck.verify
        reference = demo_paper.build()
        for error in (None, recheck.Problem("record or schema changed")):
            def simulate(record, raw):
                if raw == reference:
                    return original(record, raw)
                if error:
                    raise error
                return {}
            with patch("recheck.verify", side_effect=simulate):
                with self.assertRaises((walkthrough.SelfTestError, recheck.Problem)):
                    walkthrough.run(self.folder)
            self.assertFalse(self.folder.exists())

    def test_failed_target_releases_demo_document(self):
        self.require_pdf()
        with patch("target_check.check", side_effect=ValueError("bad selection")) as check:
            with self.assertRaisesRegex(ValueError, "bad selection"):
                walkthrough.run(self.folder)
        key = check.call_args.args[0]["key"]
        with self.assertRaisesRegex(recheck.Problem, "expired"):
            evidence_pdf.document(key)
        self.assertFalse(self.folder.exists())


if __name__ == "__main__":
    unittest.main()
