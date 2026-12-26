"""Offline checks for the browser reader and its embedded example."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import demo_paper
import serve
import vendor_pdfjs


ROOT = Path(__file__).resolve().parent


class BrowserVendorTests(unittest.TestCase):
    def test_display_worker_and_font_bundle(self):
        script = (ROOT / "pdfjs-browser.min.js").read_bytes()
        self.assertEqual(sha256(script).hexdigest(),
                         "94ec9bc7369d91c5cf3ac82af914ce4d59015875bd2b9d9113ad07302f2607da")

    def test_upstream_notices(self):
        text = (ROOT / "PDFJS-LICENSE.md").read_text(encoding="utf-8")
        # Ignore checkout line endings and trailing spaces in upstream notices.
        normalized = "\n".join(line.rstrip() for line in text.splitlines())
        self.assertEqual(sha256(normalized.encode("utf-8")).hexdigest(),
                         "6ab807f62ddfac5afcff5b40ae1ebda75ee38de1130b508060f98e982c2073b0")

    def test_archive_digest_checked_before_parsing(self):
        with patch.object(vendor_pdfjs.tarfile, "open") as unpack:
            with self.assertRaisesRegex(ValueError, "pinned pdfjs-dist release"):
                vendor_pdfjs.build(b"synthetic archive with an incorrect digest")
            unpack.assert_not_called()

    def test_reader_sample_matches_the_fictional_paper(self):
        script = (ROOT / "role_demo.js").read_text(encoding="utf-8")
        data = json.loads(script.partition("const RoleDemoPage=")[2].strip().removesuffix(";"))
        raw = b64decode(data["sample"], validate=True)
        self.assertEqual(raw, demo_paper.build())
        self.assertEqual(sha256(raw).hexdigest(), data["sha256"])

    def test_server_serves_reader_code_and_guides(self):
        assets = {
            "browser_lines.js": "application/javascript",
            "browser_pdf.js": "application/javascript",
            "pdfjs-browser.min.js": "application/javascript",
            "reader.js": "application/javascript",
            "role_demo.js": "application/javascript",
            "reader.css": "text/css",
            "PDFJS-LICENSE.md": "text/plain",
            "READER.md": "text/plain",
        }
        for name, content_type in assets.items():
            with self.subTest(asset=name):
                self.assertEqual(serve.ASSETS.get(name), content_type)


if __name__ == "__main__":
    unittest.main()
