"""Synthetic transport and tiny test data only. No requests to the model host."""
import contextlib
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fetch_encoder as fetch

GRAPH, VOCAB = fetch.PINS
DATA = {GRAPH: b"graph", VOCAB: b"{}"}


class Response(io.BytesIO):
    status = 200

    def __init__(self, body, headers=None):
        super().__init__(body)
        self.headers = headers or {}

    def geturl(self):
        return "https://cas-bridge.xethub.hf.co/public"


class FetchEncoderTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.dest = self.root / "BylineScope-model"
        self.output = ["--output", str(self.dest)]
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        pins = {name: (len(data), hashlib.sha256(data).hexdigest()) for name, data in DATA.items()}
        self.enterContext(patch.object(fetch, "PINS", pins))
        self.opener = self.enterContext(patch("urllib.request.build_opener"))
        self.get = self.opener.return_value.open
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def test_only_explicit_download_can_network(self):
        self.assertEqual(fetch.main([]), 0)
        self.assertEqual(fetch.main(self.output), 0)
        self.assertEqual(fetch.main(["--verify"]), 1)
        for args in (["--down"], ["--verify", "--download"]):
            with self.assertRaises(SystemExit) as stop:
                fetch.main(args)
            self.assertEqual(stop.exception.code, 2)
        self.opener.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_install_once_and_verify_offline(self):
        self.get.side_effect = [Response(DATA[GRAPH], {"Content-Length": "5"}), Response(DATA[VOCAB])]
        self.assertEqual(fetch.main(["--download"]), 0)
        self.assertEqual(fetch.main(["--download", *self.output]), 1)
        self.assertEqual(list(self.root.iterdir()), [self.dest])
        self.assertEqual(self.get.call_count, len(DATA))
        for call, name in zip(self.get.call_args_list, DATA):
            request, = call.args
            self.assertEqual(request.full_url, f"https://huggingface.co/{fetch.MODEL}/resolve/{fetch.REVISION}/{name}?download=true")
            self.assertEqual(request.get_method(), "GET")
            self.assertIsNone(request.data)
            self.assertEqual((self.dest / name).read_bytes(), DATA[name])
        self.opener.reset_mock()
        self.assertEqual(fetch.main(["--verify", *self.output]), 0)
        (self.dest / VOCAB).write_bytes(b"[]")
        self.assertEqual(fetch.main(["--verify"]), 1)
        self.assertEqual((self.dest / VOCAB).read_bytes(), b"[]")
        self.opener.assert_not_called()

    def test_no_staging_files_left_after_bad_second_file_or_interruption(self):
        partial = Response(DATA[VOCAB])
        partial.status = 206
        for bad in (Response(b"{"), Response(b"{}x"), Response(b"[]"),
                    Response(b"{}", {"Content-Length": "9"}), partial,
                    TimeoutError(), KeyboardInterrupt()):
            with self.subTest(response=bad):
                self.get.side_effect = [Response(DATA[GRAPH]), bad]
                self.assertEqual(fetch.main(["--download", *self.output]), 1)
                self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_user_files_prevent_download(self):
        self.dest.mkdir()
        sentinel = self.dest / "notes"
        sentinel.write_bytes(b"keep")
        self.assertEqual(fetch.main(["--download"]), 1)
        self.assertEqual(sentinel.read_bytes(), b"keep")
        self.assertEqual(list(self.dest.iterdir()), [sentinel])
        self.opener.assert_not_called()

    def test_destination_created_during_download_survives(self):
        def responses():
            yield Response(DATA[GRAPH])
            self.dest.write_bytes(b"keep")
            yield Response(DATA[VOCAB])

        self.get.side_effect = responses()
        self.assertEqual(fetch.main(["--download"]), 1)
        self.assertEqual(list(self.root.iterdir()), [self.dest])
        self.assertEqual(self.dest.read_bytes(), b"keep")

    def test_redirects_stay_on_publisher_https(self):
        for bad in ("http://hf.co/test", "https://hf.co.evil.invalid/",
                    "https://example.invalid@hf.co/", "https://hf.co:8080/"):
            with self.subTest(url=bad), self.assertRaises(ValueError):
                fetch._ModelRedirects().redirect_request(None, None, 302, "", {}, bad)


if __name__ == "__main__":
    unittest.main()
