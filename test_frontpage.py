"""Offline, fictional page fixtures. No files, downloads or real author data."""
import base64
import hashlib
import json
import shutil
import struct
import sys
import time
import unittest
from unittest.mock import patch

import frontpage as fp


def fixture(rotate=0, text=True, crop=False):
    first = (b"BT /F1 15 Tf 30 240 Td (Invented Unlisted99) Tj ET\n"
             b"BT /F1 10 Tf 30 25 Td (Equal contribution: fictitious@example.invalid) Tj ET\n"
             if text else b"")
    second = b"BT /F1 15 Tf 30 160 Td (Corresponding author) Tj ET\n"
    def page(n):
        box = b"/CropBox [20 15 240 260] " if crop else b""
        return (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 250 300] " + box +
                b"/Resources << /Font << /F1 5 0 R >> >> /Contents %d 0 R /Rotate %d >>" % (n, rotate))
    def stream(data):
        return b"<< /Length %d >>\nstream\n" % len(data) + data + b"endstream"
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] >>", page(6), page(7),
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               stream(first), stream(second)]
    buf = bytearray(b"%PDF-1.4\n")
    xref = [b"0000000000 65535 f \n"]
    for i, obj in enumerate(objects, 1):
        xref.append(b"%010d 00000 n \n" % len(buf))
        buf.extend(b"%d 0 obj\n" % i + obj + b"\nendobj\n")
    offset = len(buf)
    buf.extend(b"xref\n0 8\n" + b"".join(xref))
    buf.extend(b"trailer\n<< /Size 8 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % offset)
    return bytes(buf)


def layout(lines):
    rows = []
    for y, words in enumerate(lines):
        row = [f'<word xMin="{10*i}" yMin="{10*y}" xMax="{10*i+9}" '
               f'yMax="{10*y+8}">{word}</word>' for i, word in enumerate(words)]
        rows.append("<line>" + "".join(row) + "</line>")
    return ('<page width="100" height="200"><flow><block>' + "".join(rows) +
            '</block></flow></page>').encode()


class LayoutTests(unittest.TestCase):
    def boxes(self, rows, terms=None):
        return fp._layout(layout(rows), 500, 1000, list(fp._patterns(terms or [])), [])

    def test_chinese_words_and_glyphs(self):
        for phrase in ("共同一作", "共同第一作者", "同等贡献", "通讯作者", "通信作者",
                       "同等貢獻", "通訊作者", "並列第一作者"):
            result = self.boxes([["虚", "构", "甲¹"], list(phrase)], ["虚构甲"])
            self.assertEqual(result[0], dict(kind="name", x=0, y=0, w=145, h=40))
            self.assertEqual(result[1], dict(kind="footnote", x=0, y=50,
                                             w=50*len(phrase)-5, h=40))

    def test_adjacent_chinese_names(self):
        result = self.boxes([list("虚构甲虚构乙")], ["虚构甲", "虚构乙"])
        self.assertEqual([b["x"] for b in result], [0, 150])
        self.assertEqual([b["w"] for b in result], [145, 145])

    def test_english_boundaries_and_wrapped_keyword(self):
        result = self.boxes([["NewUnlisted", "EXAMPLE"], ["UNLISTED", "Example1*"],
                             ["Both", "contributed"], ["equally.", "Details"]],
                            ["unlisted example"])
        self.assertEqual(result, [dict(kind="name", x=0, y=50, w=95, h=40),
                                  dict(kind="footnote", x=50, y=100, w=45, h=40),
                                  dict(kind="footnote", x=0, y=150, w=45, h=40)])
        for phrase in ("co-first authors", "Corresponding Author", "Correspondence to",
                       "equal contributions", "Joint first author"):
            self.assertEqual(self.boxes([phrase.split()])[0]["kind"], "footnote")

    def test_cap_and_clip(self):
        xml = layout([["共同一作"] * 11] * 12)
        notes = []
        boxes = fp._layout(xml, 500, 1000, list(fp._patterns([])), notes)
        self.assertEqual(len(boxes), 96)
        self.assertTrue(notes)
        self.assertTrue(all(0 <= b["x"] < b["x"] + b["w"] <= 500 for b in boxes))
        with self.assertRaises(ValueError):
            fp._layout(xml, 500, 720, [], [])

    def test_reject_before_invoking_poppler(self):
        with patch.object(fp, "_run") as run:
            for raw in (b"", b"not a PDF", "path.pdf", b"%PDF-" + b"0" * (24 << 20)):
                with self.assertRaises(ValueError):
                    fp.inspect(raw)
            for terms in ("name", [False], [""], ["..."], ["x" * 121], ["x"] * 25):
                with self.assertRaises(ValueError):
                    fp.inspect(fixture(), terms)
            run.assert_not_called()

    def test_render_failure_and_missing_binary(self):
        with patch.object(fp.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "pdftoppm"):
                fp.inspect(fixture())
        with patch.object(fp, "_run", return_value=b"broken PNG"):
            with self.assertRaises(RuntimeError):
                fp.inspect(fixture())

    def test_subprocess_timeout_and_output_limits(self):
        for script, seconds in [("import time; time.sleep(30)", 0.3), ("print('x'*10000)", 3)]:
            with self.assertRaises(RuntimeError):
                fp._run(sys.executable, ["-B", "-c", script], b"0" * 65536, 100,
                        time.monotonic() + seconds)


@unittest.skipUnless(shutil.which("pdftoppm") and shutil.which("pdftotext"), "Poppler required")
class RenderTests(unittest.TestCase):
    def test_real_pipes_first_page_only(self):
        raw = fixture()
        result = fp.inspect(raw, ["Invented Unlisted99"])
        png = base64.b64decode(result["image"], validate=True)
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual((result["width"], result["height"]), struct.unpack(">II", png[16:24]))
        self.assertEqual(set(result), {"width", "height", "sha256", "boxes", "image", "notes"})
        self.assertNotIn("fictitious@", json.dumps(result))
        self.assertNotIn("Invented", json.dumps(result))
        self.assertEqual(len(result["boxes"]), 2)
        foot, name = sorted(result["boxes"], key=lambda b: b["kind"])
        self.assertEqual((name["kind"], foot["kind"]), ("name", "footnote"))
        self.assertAlmostEqual(name["x"], 180, delta=2)
        self.assertTrue(250 < name["y"] < 360)
        self.assertTrue(1550 < foot["y"] < 1650)
        self.assertLess(foot["x"] + foot["w"], 690)

    def test_rotated_page(self):
        result = fp.inspect(fixture(90), ["Invented"])
        foot, name = sorted(result["boxes"], key=lambda b: b["kind"])
        self.assertTrue(result["width"] > result["height"])
        self.assertAlmostEqual(name["y"], 180, delta=2)
        self.assertTrue(1350 < name["x"] < 1500)
        self.assertTrue(90 < foot["x"] < 190)

    def test_offset_crop_box_in_all_orientations(self):
        for angle in (0, 90, 180, 270):
            result = fp.inspect(fixture(angle, crop=True), ["Invented"])
            self.assertEqual(max(result["width"], result["height"]), 1800)
            self.assertAlmostEqual(min(result["width"], result["height"]), 1617, delta=1)
            name = next(b for b in result["boxes"] if b["kind"] == "name")
            # Distances to page edges rotate with the text.
            edges = [name["x"], name["y"], result["width"] - name["x"] - name["w"],
                     result["height"] - name["y"] - name["h"]]
            self.assertAlmostEqual(edges[angle // 90], 73, delta=2)
            self.assertAlmostEqual(edges[(angle // 90 + 1) % 4], 68, delta=6)

    def test_invalid_pdf_does_not_echo_content(self):
        with self.assertRaises(RuntimeError) as error:
            fp.inspect(b"%PDF-1.4\ninvalid+email@example.invalid")
        self.assertNotIn("@", str(error.exception))

    def test_scanned_or_empty_page(self):
        result = fp.inspect(fixture(text=False))
        self.assertEqual(result["boxes"], [])
        self.assertTrue(result["image"])
        self.assertGreater(len(result["notes"]), 1)

    def test_layout_failure_keeps_picture(self):
        lookup = shutil.which
        with patch.object(fp.shutil, "which",
                          side_effect=lambda tool: None if tool == "pdftotext" else lookup(tool)):
            result = fp.inspect(fixture())
        self.assertTrue(result["image"])
        self.assertFalse(result["boxes"])
        self.assertIn("坐标", result["notes"][-1])


if __name__ == "__main__":
    unittest.main()
