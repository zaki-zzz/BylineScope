"""Offline tests of portable packaging. Fixtures contain no executable code."""
import hashlib
import io
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import windows_portable as wp


class PortableTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "source.zip"
        self.output = self.root / "portable.zip"
        self.runtime = self.root / "fixture.zip"
        with zipfile.ZipFile(self.runtime, "w") as z:
            for name in ("python.exe", "LICENSE.txt", "python314.zip"):
                z.writestr(name, "dummy")
            z.writestr(wp.PTH, "python314.zip\r\n.\r\n")
        self.payload = self.runtime.read_bytes()
        self.pin = hashlib.sha256(self.payload).hexdigest()
        self.write_source()

    def write_source(self, extra=(), reverse=False, commit=b"a"*40):
        names = ["serve.py", "check_setup.py", "index.html", "start.cmd"]
        with zipfile.ZipFile(self.source, "w") as z:
            z.comment = commit
            for name in reversed(names) if reverse else names:
                z.writestr(wp.ROOT + name, "fixture")
            for name in extra:
                z.writestr(name, "extra")

    def test_local_and_download_builds_match(self):
        second = self.root / "中文 空格.zip"
        with patch.object(wp, "SHA256", self.pin), \
                patch("urllib.request.urlopen", return_value=io.BytesIO(self.payload)) as request:
            digest = wp.build(self.source, self.output, self.runtime)
            request.assert_not_called()
            self.write_source(reverse=True)
            self.assertEqual(digest, wp.build(self.source, second))
            request.assert_called_once_with(wp.URL, timeout=90)
        self.assertEqual(self.output.read_bytes(), second.read_bytes())
        self.assertEqual(hashlib.sha256(second.read_bytes()).hexdigest(), digest)
        self.assertEqual(second.with_suffix(".sha256").read_bytes(),
                         f"{digest}  {second.name}\n".encode("utf-8"))
        with zipfile.ZipFile(self.output) as z:
            self.assertEqual(z.comment, b"a"*40)
            self.assertIsNone(z.testzip())
            self.assertEqual(z.read(wp.ROOT + "serve.py"), b"fixture")
            launcher = z.read(wp.ROOT + "start.cmd")
            self.assertIn(b'"runtime\\python.exe" -B -X utf8 serve.py\r\n', launcher)
            self.assertIn(b"pdf-tools\\Library\\bin", launcher)
            self.assertNotIn(b"py -3", launcher)
            self.assertEqual(z.read(wp.ROOT + "runtime/LICENSE.txt"), b"dummy")
            self.assertIn(self.pin.encode(), z.read(wp.ROOT + "runtime/ORIGIN.txt"))
            self.assertEqual(z.read(wp.ROOT + "runtime/" + wp.PTH).splitlines(),
                             [b"python314.zip", b".", b".."])

    def test_runtime_digest_mismatch_fails_before_unpacking(self):
        self.runtime.write_bytes(b"damaged download")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            wp.build(self.source, self.output, self.runtime)
        self.assertFalse(self.output.exists())
        self.assertFalse(self.output.with_suffix(".sha256").exists())

    def test_existing_archive_or_digest_not_replaced(self):
        checksum = self.output.with_suffix(".sha256")
        for path in (checksum, self.output):
            path.write_bytes(b"old")
            with self.assertRaisesRegex(ValueError, "new .zip"):
                wp.build(self.source, self.output, self.runtime)
            self.assertEqual(path.read_bytes(), b"old")
            path.unlink()

    def test_source_needs_git_id_and_application_files(self):
        self.write_source(commit=b"")
        with self.assertRaisesRegex(ValueError, "commit"):
            wp.source_files(self.source)
        with zipfile.ZipFile(self.source, "w") as z:
            z.comment = b"a"*40
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            wp.source_files(self.source)

    def test_nonportable_separator_in_zip_header(self):
        self.write_source([wp.ROOT + "x/y"])
        # Python on Windows normalizes separators when writing the fixture.
        self.source.write_bytes(self.source.read_bytes().replace(b"Scope/x/y", br"Scope/x\y"))
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            wp.source_files(self.source)

    def test_reserved_or_ambiguous_output_paths(self):
        link = zipfile.ZipInfo(wp.ROOT + "alias")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        for item in ("elsewhere", wp.ROOT + "Runtime/helper.py", wp.ROOT + "PDF-tools/file",
                     wp.ROOT + "../out", wp.ROOT + "C:/x", wp.ROOT + "Serve.py",
                     wp.ROOT + "x./y", wp.ROOT + "/outside", link):
            with self.subTest(entry=item):
                self.write_source([item])
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    wp.source_files(self.source)


if __name__ == "__main__":
    unittest.main()
