"""Synthetic byline page tests. Only the loopback server receives requests."""
import base64
import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
import shutil
import struct
import threading
import unittest
from unittest.mock import patch

import demo_paper
import frontpage
import serve


PDF = demo_paper.build()
DIGEST = hashlib.sha256(PDF).hexdigest()


def bundled_page():
    script = Path(__file__).with_name("role_demo.js").read_text(encoding="utf-8")
    return json.loads(script.partition("const RoleDemoPage=")[2].strip().removesuffix(";"))


class RolePageTests(unittest.TestCase):
    def check_page(self, page):
        self.assertEqual(page["sha256"], DIGEST)
        png = base64.b64decode(page["image"], validate=True)
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", png[16:24])
        self.assertEqual((width, height), (page["width"], page["height"]))
        rows = page["lines"]
        for row in rows:
            self.assertEqual(row["kind"], "line")
            x, y, w, h = (row[k] for k in ("x", "y", "w", "h"))
            self.assertTrue(all(type(v) is int for v in (x, y, w, h)))
            self.assertTrue(0 <= x < x + w <= width and 0 <= y < y + h <= height, row)
        # Poppler builds can split the byline into different numbers of rows.
        text = " ".join(" ".join(row["text"] for row in rows).split())
        for phrase in ("Ada Demo", "Bo Example", "Cy Fixture", "contributed equally",
                       "Corresponding author"):
            self.assertIn(phrase, text)
        self.assertGreaterEqual(text.count("*"), 3)
        author_y = min(r["y"] + r["h"] for r in rows if "Ada" in r["text"])
        footnote = next(r for r in rows if "contributed" in r["text"])
        self.assertLess(author_y, footnote["y"])

    def test_bundled_page_matches_demo_pdf(self):
        self.check_page(bundled_page())

    @unittest.skipUnless(shutil.which("pdftotext") and shutil.which("pdftoppm"),
                         "real PDF rendering needs Poppler")
    def test_live_demo_anchors_are_opt_in(self):
        default = frontpage.inspect(PDF, ["Ada Demo"])
        self.assertNotIn("lines", default)
        page = frontpage.inspect(PDF, ["Ada Demo"], include_lines=True)
        self.check_page(page)
        self.assertEqual(page["boxes"], default["boxes"])
        self.assertTrue(any(b["kind"] == "name" for b in page["boxes"]))


class BylineRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), serve.Site)
        thread = threading.Thread(target=cls.server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(cls.server.shutdown)

    def setUp(self):
        # Keep real routing, PDF validation and coordinate conversion without
        # requiring Poppler. These synthetic boxes scale by exactly two.
        page = bundled_page()
        self.png = base64.b64decode(page["image"])
        self.xml = (f'<page width="{page["width"]/2}" height="{page["height"]/2}">'
                    '<block><line><word xMin="10" yMin="20" xMax="28" yMax="29">Ada</word>'
                    '<word xMin="30" yMin="21" xMax="50" yMax="30">Demo</word>'
                    '<word xMin="52" yMin="18" xMax="54" yMax="20">*</word>'
                    '</line></block></page>').encode()

    def post(self, path, body, **headers):
        host, port = self.server.server_address
        mime = "application/pdf" if path == "/api/front-local" else "application/json"
        headers.update({"Origin": f"http://{host}:{port}", "X-Study": "1", "Content-Type": mime})
        with patch.object(frontpage, "_run", side_effect=[self.png, self.xml]) as run:
            conn = HTTPConnection(host, port, timeout=10)
            try:
                conn.request("POST", path, body, headers)
                response = conn.getresponse()
                data = json.loads(response.read())
                self.assertEqual(response.status, 200)
            finally:
                conn.close()
            self.assertEqual([c.args[2] for c in run.call_args_list], [PDF, PDF])
        self.assertEqual(data["sha256"], DIGEST)
        return data

    def check_line(self, data):
        self.assertEqual(data["lines"], [
            dict(text="Ada Demo *", x=20, y=36, w=88, h=24, kind="line")
        ])

    def test_front_local_requires_explicit_header(self):
        for headers in ({}, {"X-Byline": "0"}, {"X-Byline": "true"}):
            with self.subTest(headers=headers):
                self.assertNotIn("lines", self.post("/api/front-local", PDF, **headers))
        page = self.post("/api/front-local", PDF, **{"X-Byline": "1"})
        self.check_line(page)
        self.assertNotIn("source", page)

    def test_front_requires_boolean_true(self):
        source = "https://example.invalid/fixture.pdf"
        identifier = "10.0000/fictional"
        for extra in ({}, {"byline": False}, {"byline": "true"}, {"byline": 1}, {"byline": True}):
            with self.subTest(extra=extra), patch.object(
                    serve.evidence_pdf, "fetch_pdf", return_value=(PDF, source)) as fetch:
                data = self.post("/api/front", json.dumps({"id": identifier, **extra}).encode())
                fetch.assert_called_once_with(identifier)
                if extra.get("byline") is True:
                    self.check_line(data)
                    self.assertEqual(data["source"], source)
                else:
                    self.assertNotIn("lines", data)
                    self.assertNotIn("source", data)

    def test_invalid_coordinates_keep_picture_without_partial_lines(self):
        self.xml = self.xml.replace(b"</block>", b'<line><word xMin="nan" yMin="1" '
                                     b'xMax="10" yMax="20">Bo</word></line></block>')
        page = self.post("/api/front-local", PDF, **{"X-Byline": "1"})
        self.assertEqual(page["lines"], [])
        self.assertTrue(page["image"])


if __name__ == "__main__":
    unittest.main()
