"""Synthetic BylineScope bags. The inputs never leave the temporary directory."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

import verify_bundle as verifier


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def manifest(files):
    return "".join(f"{digest(data)}  {path}\n" for path, data in files.items()).encode()


def fixture(attachments=None, *, edit_review=None, edit_tags=None, review_bytes=None):
    if attachments is None:
        attachments = {"data/items/001.json": b'{"fictional":true}',
                       "data/items/002.zip": b"opaque attachment, do not open"}
    review = {"schema": "bylinescope-bag/1", "unknown": [True],
              "items": [{"path": key, "sha256": digest(data), "bytes": len(data), "note": "示例"}
                        for key, data in sorted(attachments.items())]}
    if edit_review:
        edit_review(review)
    payload = {**attachments, "data/report.txt": b"Test",
               "data/review.json": json.dumps(review, ensure_ascii=False).encode()}
    if review_bytes is not None:
        payload["data/review.json"] = review_bytes
    oxum = f"{sum(map(len, payload.values()))}.{len(payload)}"
    tags = {"bagit.txt": b"BagIt-Version: 1.0\nTag-File-Character-Encoding: UTF-8\n",
            "bag-info.txt": f"Bagging-Date: 2026-01-01\nPayload-Oxum: {oxum}\n".encode(),
            "manifest-sha256.txt": manifest(payload)}
    if edit_tags:
        edit_tags(tags)
    return {**tags, "tagmanifest-sha256.txt": manifest(tags), **payload}


class BundleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name, "example file.zip")

    def write(self, files, *, compression=zipfile.ZIP_STORED, duplicate=False, symlink=False):
        with zipfile.ZipFile(self.path, "w", compression=compression) as z:
            for name, data in files.items():
                if symlink and name == "data/items/001.json":
                    name = zipfile.ZipInfo(name)
                    name.external_attr = (stat.S_IFLNK | 0o777) << 16
                z.writestr(name, data)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    z.writestr("bagit.txt", files["bagit.txt"])

    def reject(self, files, **options):
        self.write(files, **options)
        with self.assertRaises(verifier.Problem):
            verifier.verify(self.path)

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = verifier.main([str(self.path), *args])
        return status, out.getvalue(), err.getvalue()

    def test_internal_then_external(self):
        self.write(fixture())
        expected = digest(self.path.read_bytes())
        self.assertEqual(verifier.verify(self.path), (expected, 2))
        status, out, err = self.cli()
        self.assertEqual((status, err), (0, ""))
        self.assertIn("internal consistency only", out)
        self.assertIn(expected, out)
        status, out, err = self.cli("--sha256", expected.upper())
        self.assertEqual((status, err), (0, ""))
        self.assertIn("external SHA-256 matched", out)

    def test_rebuilt_internally_valid_bag_differs_from_original(self):
        self.write(fixture())
        expected = digest(self.path.read_bytes())
        self.write(fixture(edit_review=lambda doc: doc.update({"status": "changed"})))
        self.assertEqual(verifier.verify(self.path)[1], 2)
        status, out, err = self.cli("--sha256", expected)
        self.assertEqual((status, out), (1, ""))
        self.assertIn("external ZIP SHA-256 mismatch", err)
        self.assertEqual(self.cli("--sha256", "zzz")[0], 1)

    def test_cli_errors_are_nonzero_and_private(self):
        self.assertEqual(self.cli()[0], 1)
        self.path.write_bytes(b"not a ZIP")
        self.assertEqual(self.cli()[0], 1)
        self.write({**fixture(), "private-name.txt": b"secret"})
        status, out, err = self.cli()
        self.assertEqual((status, out), (1, ""))
        self.assertNotIn("private-name", err)
        self.assertNotIn("secret", err)

    def test_item_count_and_numbering(self):
        self.write(fixture({f"data/items/{i:03d}.pdf": b"" for i in range(1, 25)}))
        self.assertEqual(verifier.verify(self.path)[1], 24)
        self.reject(fixture({}))
        self.reject(fixture({f"data/items/{i:03d}.pdf": b"" for i in range(1, 26)}))
        self.reject(fixture({"data/items/002.txt": b""}))
        self.reject(fixture({"data/items/001.txt": b"", "data/items/001.pdf": b""}))

    def test_unsafe_and_unexpected_entries(self):
        for path in ("../x", "/data/items/001.pdf", "data/items/001.py", "data/",
                     "data/items/../001.txt", "data\\items\\001.txt", "C:/tmp/001.md"):
            with self.subTest(path=path):
                self.reject(fixture({path: b""}))
        self.reject(fixture(), duplicate=True)
        self.reject(fixture(), symlink=True)
        self.reject(fixture(), compression=zipfile.ZIP_DEFLATED)

    def test_member_missing_or_changed_after_manifest(self):
        for key in fixture():
            with self.subTest(key=key):
                data = fixture()
                data[key] += b"x"
                self.reject(data)
                del data[key]
                self.reject(data)

    def test_recreated_tag_manifest_still_checks_tag_content(self):
        for name, content in (("bagit.txt", b"\xff"), ("bagit.txt", b"invalid\n"),
                              ("bag-info.txt", b"Payload-Oxum: 1.1\n"),
                              ("bag-info.txt", b"Bagging-Date: 2026-01-01\n")):
            with self.subTest(name=name, content=content):
                self.reject(fixture(edit_tags=lambda tags: tags.update({name: content})))

    def test_invalid_manifests_with_valid_tag_digests(self):
        key = "manifest-sha256.txt"
        original = fixture()[key]
        rows = original.splitlines(keepends=True)
        for changed in (rows[0] + rows[0] + b"".join(rows[2:]), original.rstrip(),
                        original.replace(b"  ", b" "), original.replace(b"001", b"003"),
                        original[:64].upper() + original[64:]):
            with self.subTest(changed=changed[:64]):
                self.reject(fixture(edit_tags=lambda tags: tags.update({key: changed})))

    def test_review_rows_checked_even_with_recomputed_hashes(self):
        self.reject(fixture(edit_review=lambda obj: obj.update(schema="other")))
        self.reject(fixture(edit_review=lambda obj: obj["items"].reverse()))
        self.reject(fixture(edit_review=lambda obj: obj["items"].pop()))
        for change in ({"path": None}, {"bytes": True}, {"bytes": 1.0}, {"bytes": 2},
                       {"sha256": "0" * 64}):
            with self.subTest(change=change):
                self.reject(fixture({"data/items/001.txt": b"x"},
                                    edit_review=lambda obj: obj["items"][0].update(change)))

    def test_ambiguous_or_invalid_review_json(self):
        valid = fixture()["data/review.json"]
        for prefix in (b'{"schema":"ambiguous",', b'{"extra":NaN,', b'{"secret":"\xff",'):
            with self.subTest(prefix=prefix):
                self.reject(fixture(review_bytes=prefix + valid[1:]))
        self.reject(fixture(review_bytes=b"[" * 2000 + b"]" * 2000))

    def test_local_header_and_directory_consistency(self):
        self.write(fixture())
        raw = self.path.read_bytes()
        for altered in (raw[:-1], raw+b"x", b"x"+raw, raw.replace(b"bagit.txt", b"other.txt", 1),
                        raw.replace(b"Test", b"Best", 1), raw[:8]+b"\x08"+raw[9:]):
            self.path.write_bytes(altered)
            with self.assertRaises(verifier.Problem):
                verifier.verify(self.path)

    def test_limits(self):
        for name in ("ARCHIVE_LIMIT", "ITEM_LIMIT", "REPORT_LIMIT"):
            with self.subTest(limit=name), patch.object(verifier, name, 10):
                self.reject(fixture())
        self.reject(fixture(edit_tags=lambda tags: tags.update({"bag-info.txt": b"X"*65537})))


if __name__ == "__main__":
    unittest.main()
