"""Explicitly fetch or locally verify the optional multilingual paragraph encoder."""
import argparse
import hashlib
import http.client
import os
from pathlib import Path
import sys
import tempfile
import urllib.error
from urllib.parse import urlsplit
import urllib.request

from semantic_pairs import MODEL, PINS, REVISION


def _require_https(url):
    address = urlsplit(url)
    host = address.hostname or ""
    if (address.scheme != "https" or address.port not in (None, 443)
            or address.username is not None or address.password is not None
            or not (host in ("huggingface.co", "hf.co")
                    or host.endswith((".huggingface.co", ".hf.co")))):
        raise ValueError("Unexpected model download destination.")


class _ModelRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _check_stream(name, source, output=None):
    size, expected = PINS[name]
    digest = hashlib.sha256()
    remaining = size
    while remaining:
        chunk = source.read(min(512 * 1024, remaining))
        if not chunk or len(chunk) > remaining:
            raise ValueError(f"Incomplete file / 文件不完整  {name}")
        remaining -= len(chunk)
        digest.update(chunk)
        if output is not None:
            output.write(chunk)
    if source.read(1) or digest.hexdigest() != expected:
        raise ValueError(f"Size or SHA-256 mismatch / 大小或摘要不符  {name}")


def verify(folder):
    """Read only the two files in PINS. No network or inference libraries needed."""
    for name in PINS:
        path = folder / name
        if not path.is_file():
            raise ValueError(f"Missing model file / 缺少模型文件  {name}")
        with path.open("rb") as source:
            _check_stream(name, source)


def _download(folder):
    if os.path.lexists(folder):
        raise FileExistsError
    if not folder.parent.is_dir():
        raise ValueError("Choose an existing parent directory / 请先创建上级目录。")
    opener = urllib.request.build_opener(_ModelRedirects())
    # A sibling staging directory keeps the final rename on one file system.
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".byline-encoder-") as work:
        staged = Path(work) / "model"
        for name, (size, _) in PINS.items():
            print(f"{name}  ({size:,} bytes)", flush=True)
            path = staged / name
            path.parent.mkdir(parents=True, exist_ok=True)
            url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}?download=true"
            request = urllib.request.Request(url, headers={"User-Agent": "BylineScope-encoder"})
            with opener.open(request, timeout=90) as response:
                _require_https(response.geturl())
                if response.status != 200 or response.headers.get("Content-Length", str(size)) != str(size):
                    raise ValueError(f"Unexpected HTTP response  {name}")
                with path.open("xb") as output:
                    _check_stream(name, response, output)
        verify(staged)
        if os.path.lexists(folder):
            raise FileExistsError
        staged.rename(folder)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--download", action="store_true", help="download pinned model files from Hugging Face")
    mode.add_argument("--verify", action="store_true", help="check existing files offline")
    parser.add_argument("--output", type=Path, help="model directory, default ~/BylineScope-model")
    args = parser.parse_args(argv)
    if not (args.download or args.verify):
        parser.print_help()
        return 0
    try:
        folder = args.output.expanduser() if args.output else Path.home() / "BylineScope-model"
        if args.download:
            print(f"https://huggingface.co/{MODEL}/tree/{REVISION}", flush=True)
            _download(folder)
        else:
            verify(folder)
    except FileExistsError:
        print("Destination exists. Use --verify or choose a new directory. 已保留原有目录。", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except urllib.error.HTTPError as exc:
        exc.close()
        print(f"Download failed (HTTP {exc.code}). 下载失败。", file=sys.stderr)
        return 1
    except (OSError, RuntimeError, http.client.HTTPException):
        print("Check access to the model files or destination. 请检查文件与路径。", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Cancelled / 已取消", file=sys.stderr)
        return 1
    print(f"SHA-256 OK / 校验通过  {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
