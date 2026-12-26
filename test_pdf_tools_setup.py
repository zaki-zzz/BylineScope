"""Exercise opt-in setup offline with synthetic archives."""
import contextlib
import hashlib
import io
from pathlib import Path
import stat
import tempfile
from unittest import TestCase
from unittest.mock import patch
import zipfile

import pdf_tools_setup as setup


def fixture(extra=None, missing=False):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for exe in setup.TOOLS[:1 if missing else 2]:
            z.writestr(f"{setup.ROOT}/Library/bin/{exe}", b"mock only")
        z.writestr(f"{setup.ROOT}/share/notice.txt", b"retain me")
        if extra:
            z.writestr(extra, b"unwanted")
    return buffer.getvalue()


class SetupTests(TestCase):
    def setUp(self):
        self.app = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.target = self.app / "pdf-tools"
        self.reply = self.enterContext(patch("builtins.input", return_value="y"))
        self.remote = self.enterContext(patch("urllib.request.build_opener")).return_value.open
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def response(self, raw, expected=None):
        if expected is None:
            expected = raw
        self.enterContext(patch.object(setup, "SIZE", len(expected)))
        self.enterContext(patch.object(setup, "SHA256", hashlib.sha256(expected).hexdigest()))
        stream = io.BytesIO(raw)
        stream.headers = {}
        stream.status = 200
        self.remote.return_value = stream

    def test_decline_without_network(self):
        for reply in ("", "n", "ok", "download"):
            self.reply.return_value = reply
            self.assertEqual(setup.install(self.app), 0)
        self.remote.assert_not_called()
        self.assertEqual(list(self.app.iterdir()), [])

    def test_complete_distribution_no_overwrite(self):
        self.response(fixture())
        self.assertEqual(setup.install(self.app), 0)
        self.remote.assert_called_once_with(setup.URL, timeout=90)
        notice = self.target / "share" / "notice.txt"
        self.assertEqual(notice.read_bytes(), b"retain me")
        notice.write_bytes(b"local")
        self.assertNotEqual(setup.install(self.app), 0)
        self.assertEqual(notice.read_bytes(), b"local")
        self.assertEqual(self.reply.call_count, 1)
        self.assertEqual(list(self.app.iterdir()), [self.target])

    def test_wrong_size_or_hash(self):
        raw = fixture()
        for wrong in (raw[:-1], raw + b"!", b"?" + raw[1:]):
            self.response(wrong, raw)
            with patch.object(setup, "unpack") as unpack, self.assertRaises(ValueError):
                setup.install(self.app)
            unpack.assert_not_called()
            self.assertEqual(list(self.app.iterdir()), [])

    def test_incomplete_release(self):
        self.response(fixture(missing=True))
        with self.assertRaisesRegex(ValueError, "pdftoppm"):
            setup.install(self.app)
        self.assertEqual(list(self.app.iterdir()), [])

    def test_unsafe_members(self):
        link = zipfile.ZipInfo(f"{setup.ROOT}/shortcut")
        link.external_attr = stat.S_IFLNK << 16
        for path in (link, "other/file", f"{setup.ROOT}/../escape", f"{setup.ROOT}/C:/x",
                     f"{setup.ROOT}/A\\..\\b", f"{setup.ROOT}/con.txt", f"{setup.ROOT}/one.",
                     f"{setup.ROOT}/share/NOTICE.txt"):
            with self.subTest(path=path):
                self.response(fixture(extra=path))
                with self.assertRaises(ValueError):
                    setup.install(self.app)
                self.assertEqual(list(self.app.iterdir()), [])

    def test_racing_install(self):
        original = setup.unpack
        self.response(fixture())

        def other_install(archive, dest):
            original(archive, dest)
            self.target.mkdir()

        with patch.object(setup, "unpack", other_install), self.assertRaises(FileExistsError):
            setup.install(self.app)
        self.assertEqual(list(self.target.iterdir()), [])
        self.assertEqual(list(self.app.iterdir()), [self.target])

    def test_redirect_policy(self):
        for url in ("http://github.com/release", "https://github.com.example.invalid/release"):
            with self.assertRaises(ValueError):
                setup.GitHubRedirects().redirect_request(None, None, 302, "", {}, url)
