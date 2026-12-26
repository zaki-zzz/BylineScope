"""Synthetic page bounds, in-memory rendering and Poppler failure handling."""
import base64
import hashlib
from pathlib import Path
import shutil
import struct
import tempfile
import time
import unittest
from unittest.mock import patch

import demo_paper
import figure_page
import frontpage
from test_frontpage import fixture


ONE_PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUB"
    "AScY42YAAAAASUVORK5CYII="
)


class PageBoundsTests(unittest.TestCase):
    def test_validate_before_running_a_tool(self):
        with patch.object(frontpage, "_run") as run:
            raw = demo_paper.build()
            for page in (False, True, 0, -1, 161, 1.0, "2", None, []):
                with self.subTest(page=page), self.assertRaises(ValueError):
                    figure_page.render(raw, page)
            for bad in (None, bytearray(raw), b"", b"Other", "%PDF-1.5"):
                with self.assertRaises(ValueError):
                    figure_page.render(bad, 1)
            with patch.object(frontpage, "_MAX_PDF", len(raw) - 1), self.assertRaises(ValueError):
                figure_page.render(raw, 1)
            run.assert_not_called()

    def test_one_bounded_call_at_page_limit(self):
        raw = demo_paper.build()
        start = time.monotonic()
        with patch.object(frontpage, "_run", return_value=ONE_PIXEL) as run:
            result = figure_page.render(raw, 160)
        self.assertEqual(result["page"], 160)
        run.assert_called_once()
        tool, args, data, limit, deadline = run.call_args.args
        self.assertEqual(tool, "pdftoppm")
        self.assertEqual(args[-1], "-")
        self.assertIn("-singlefile", args)
        self.assertIn("-cropbox", args)
        for flag, value in (("-f", "160"), ("-l", "160"), ("-scale-to", "1800")):
            self.assertEqual(args[args.index(flag)+1], value)
        self.assertIs(data, raw)
        self.assertLessEqual(limit, 12 << 20)
        self.assertGreater(deadline, start)
        self.assertLessEqual(deadline, time.monotonic() + 10)

    def test_poppler_missing(self):
        with patch.object(frontpage.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "pdftoppm"):
                figure_page.render(demo_paper.build(), 1)

    def test_expired_deadline_does_not_launch_poppler(self):
        with patch.object(frontpage.shutil, "which", return_value="pdftoppm"), \
                patch.object(frontpage, "_TIMEOUT", -1), \
                patch.object(frontpage.subprocess, "Popen") as launch:
            with self.assertRaisesRegex(RuntimeError, "超时"):
                figure_page.render(demo_paper.build(), 1)
            launch.assert_not_called()

    def test_invalid_outputs(self):
        for png in (b"", ONE_PIXEL[:-1], b"!" + ONE_PIXEL[1:],
                    ONE_PIXEL[:16] + struct.pack(">II", 0, 1) + ONE_PIXEL[24:],
                    ONE_PIXEL[:16] + struct.pack(">II", 4, 1801) + ONE_PIXEL[24:]):
            with patch.object(frontpage, "_run", return_value=png), self.assertRaises(ValueError):
                figure_page.render(demo_paper.build(), 1)
        with patch.object(frontpage, "_MAX_PNG", len(ONE_PIXEL)-1), \
                patch.object(frontpage, "_run", return_value=ONE_PIXEL), self.assertRaises(ValueError):
            figure_page.render(demo_paper.build(), 1)


@unittest.skipUnless(shutil.which("pdftoppm"), "Poppler pdftoppm required")
class PageRenderTests(unittest.TestCase):
    def test_selected_page_matches_its_geometry(self):
        # Preserve xref offsets. Only the first page is landscape.
        raw = fixture().replace(b"/MediaBox [0 0 250 300]", b"/MediaBox [0 0 300 250]", 1)
        first = figure_page.render(raw, 1)
        second = figure_page.render(raw, 2)
        for page, result in enumerate((first, second), 1):
            self.assertEqual(set(result), {"page", "sha256", "width", "height", "image"})
            self.assertEqual(result["page"], page)
            self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
            prefix, data = result["image"].split(",", 1)
            self.assertEqual(prefix, "data:image/png;base64")
            png = base64.b64decode(data, validate=True)
            dimensions = struct.unpack(">II", png[16:24])
            self.assertEqual((result["width"], result["height"]), dimensions)
            self.assertEqual(max(dimensions), 1800)
        self.assertGreater(first["width"], first["height"])
        self.assertLess(second["width"], second["height"])

    def test_out_of_range_does_not_substitute_another_page(self):
        with self.assertRaisesRegex(ValueError, "第 3 页"):
            figure_page.render(fixture(), 3)
        with self.assertRaisesRegex(ValueError, "第 2 页"):
            figure_page.render(demo_paper.build(), 2)

    def test_crop_and_display_rotation_with_no_temp_artifacts(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(tempfile, "tempdir", folder):
            result = figure_page.render(fixture(rotate=90, crop=True), 2)
            self.assertEqual(result["width"], 1800)
            self.assertAlmostEqual(result["height"], 1617, delta=1)
            with self.assertRaises(ValueError) as error:
                figure_page.render(b"%PDF-1.4\nbroken@example.invalid", 2)
            self.assertNotIn("@", str(error.exception))
            self.assertEqual(list(Path(folder).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
