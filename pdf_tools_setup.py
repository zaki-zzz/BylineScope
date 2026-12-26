"""Opt-in, application-local Poppler setup for Windows. Uses only the standard library."""
import hashlib
import http.client
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
from urllib.parse import urlsplit
import urllib.request
import zipfile


URL = ("https://github.com/oschwartz10612/poppler-windows/releases/download/"
       "v26.09.0-0/Release-26.09.0-0.zip")
SHA256 = "7a6f256a0ddf7536182246a5733331bf4677cbcc34f4663774947ad34556c8d0"
SIZE = 43_709_956
ROOT = "poppler-26.09.0"
TOOLS = ("pdftotext.exe", "pdftoppm.exe")
HOSTS = {"github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}


class GitHubRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc not in HOSTS:
            raise ValueError("Unexpected download host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(archive):
    opener = urllib.request.build_opener(GitHubRedirects())
    digest = hashlib.sha256()
    count = 0
    with opener.open(URL, timeout=90) as response, archive.open("xb") as output:
        if response.status != 200 or response.headers.get("Content-Length", str(SIZE)) != str(SIZE):
            raise ValueError("Unexpected download length or HTTP status")
        while chunk := response.read(512 * 1024):
            count += len(chunk)
            if count > SIZE:
                raise ValueError("Download exceeded expected size")
            digest.update(chunk)
            output.write(chunk)
    if count != SIZE or digest.hexdigest() != SHA256:
        raise ValueError("Poppler size or SHA-256 mismatch")


def unpack(archive, staging):
    with zipfile.ZipFile(archive) as bundle:
        if len(bundle.filelist) > 1024 or sum(x.file_size for x in bundle.filelist) > 150 * 1024**2:
            raise ValueError("Unexpected archive size")
        seen = set()
        for entry in bundle.infolist():
            name = entry.filename.removesuffix("/")
            parts = name.split("/")
            if (len(parts) < 2 or parts[0] != ROOT or name.casefold() in seen
                    or entry.orig_filename != entry.filename
                    or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFDIR, stat.S_IFREG)
                    or any(not re.fullmatch(r"[\w.-]+", part, re.ASCII) or part.endswith(".")
                           or re.fullmatch(r"CON|NUL|PRN|AUX|(?:COM|LPT)[1-9]", part.split(".")[0], re.I)
                           for part in parts)):
                raise ValueError("Invalid archive member")
            seen.add(name.casefold())
            dest = staging.joinpath(*parts[1:])
            if entry.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(entry) as src, dest.open("xb") as out:
                    shutil.copyfileobj(src, out)
    for exe in TOOLS:
        binary = staging / "Library" / "bin" / exe
        if not binary.is_file() or not binary.stat().st_size:
            raise ValueError("Archive missing " + exe)


def install(app):
    target = app / "pdf-tools"
    if os.path.lexists(target):
        print("目录已存在，保留原样。 / Existing path left untouched:", target)
        return 1
    print("可选 PDF 组件 / Optional Windows Poppler build")
    print(URL)
    print(f"{SIZE:,} bytes  (allow 200 MB of disk space)")
    print("SHA-256", SHA256)
    print("安装到 / Destination:", target)
    if not str(target).isascii():
        print("部分字符映射在非英文路径下可能无法读取。建议先移到纯英文路径。")
        print("Some character maps may fail here. An ASCII-only path is recommended.")
    answer = input("从 GitHub 下载并解压？ / Download and extract from GitHub? [y/N] ")
    if answer.strip().casefold() not in {"y", "yes"}:
        print("已取消。 / Cancelled.")
        return 0
    with tempfile.TemporaryDirectory(prefix=".pdf-tools-", dir=app) as temp:
        archive = Path(temp) / "poppler.zip"
        staging = Path(temp) / "files"
        print("下载并校验中… / Downloading and verifying…", flush=True)
        download(archive)
        print("SHA-256 OK. 解压中… / Extracting…", flush=True)
        unpack(archive, staging)
        if os.path.lexists(target):
            raise FileExistsError(target)
        # On Windows this same-volume rename also refuses a concurrently created target.
        staging.rename(target)
    print("已安装。请重启 BylineScope。 / Installed. Restart BylineScope.")
    return 0


def main():
    if sys.platform != "win32" or sys.version_info < (3, 11):
        print("Requires Windows and Python 3.11+.")
        return 1
    try:
        return install(Path(__file__).resolve().parent)
    except (KeyboardInterrupt, EOFError):
        print("已取消。 / Cancelled.")
        return 1
    except (OSError, ValueError, http.client.HTTPException, zipfile.BadZipFile) as exc:
        print("安装失败 / Setup failed:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
