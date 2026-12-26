"""Build a reproducible Windows x64 app from a trusted BylineScope git archive."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import stat
import urllib.request
import zipfile

ROOT = "BylineScope/"
VERSION = "3.14.11"
URL = f"https://www.python.org/ftp/python/{VERSION}/python-{VERSION}-embed-amd64.zip"
RELEASE = "https://www.python.org/downloads/release/python-31411/"
SHA256 = "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"
PTH = "python314._pth"

LAUNCHER = r"""@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if exist "pdf-tools\Library\bin\pdftotext.exe" if exist "pdf-tools\Library\bin\pdftoppm.exe" set "PATH=%~dp0pdf-tools\Library\bin;%PATH%"
if /i "%~1"=="--check" goto check
if /i "%~1"=="--check-pdf" goto pdf
if /i "%~1"=="--test" goto test
"runtime\python.exe" -B -X utf8 serve.py
if not errorlevel 1 exit /b 0
echo Unable to start. Extract the entire ZIP to a local folder first.
pause
exit /b 1
:check
"runtime\python.exe" -B -X utf8 check_setup.py
exit /b %errorlevel%
:pdf
"runtime\python.exe" -B -X utf8 check_setup.py --require-pdf
exit /b %errorlevel%
:test
"runtime\python.exe" -B -X utf8 serve.py --test
exit /b %errorlevel%
""".replace("\n", "\r\n").encode("ascii")


def runtime_files(local):
    if local is None:
        with urllib.request.urlopen(URL, timeout=90) as response:
            data = response.read(16 * 1024 * 1024)
    else:
        data = local.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"Unexpected runtime SHA-256. Check {RELEASE}")
    with zipfile.ZipFile(io.BytesIO(data)) as runtime:
        entries = {name: runtime.read(name) for name in runtime.namelist()}
    if not {"python.exe", "LICENSE.txt", "python314.zip", PTH} <= entries.keys():
        raise ValueError("Incomplete Python runtime")
    # Keep Python isolated. Add only the application directory to its import path.
    entries[PTH] += b"..\r\n"
    entries["ORIGIN.txt"] = (
        f"CPython {VERSION} Windows embeddable package (64-bit)\r\n{URL}\r\n"
        f"{RELEASE}\r\nOriginal SHA-256: {SHA256}\r\n"
        f"BylineScope adds .. to {PTH}. See LICENSE.txt for the Python license.\r\n"
    ).encode("ascii")
    return {"runtime/" + name: content for name, content in entries.items()}


def source_files(path):
    with zipfile.ZipFile(path) as source:
        if not re.fullmatch(b"[a-f0-9]{40}|[a-f0-9]{64}", source.comment):
            raise ValueError("Expected a git archive with a commit ID")
        files, seen = {}, set()
        for item in source.infolist():
            if item.is_dir():
                continue
            name = item.filename.removeprefix(ROOT)
            parts = name.split("/")
            if (not item.filename.startswith(ROOT) or item.orig_filename != item.filename
                    or stat.S_ISLNK(item.external_attr >> 16)
                    or any(not part or part.endswith((" ", ".")) for part in parts)
                    or re.search(r'[\x00-\x1f<>:"\\|?*]', name)
                    or parts[0].casefold() in ("runtime", "pdf-tools")
                    or name.casefold() in seen):
                raise ValueError(f"Unexpected source entry {item.filename!r}")
            seen.add(name.casefold())
            files[name] = source.read(item)
        if not {"serve.py", "check_setup.py", "start.cmd", "index.html"} <= files.keys():
            raise ValueError("Incomplete BylineScope git archive")
        files["start.cmd"] = LAUNCHER
        return source.comment, files


def build(source, output, runtime=None):
    checksum = output.with_suffix(".sha256")
    if output.suffix.lower() != ".zip" or output.exists() or checksum.exists():
        raise ValueError("Choose a new .zip filename with no existing .sha256 file")
    commit, files = source_files(source)
    files.update(runtime_files(runtime))
    # Stable order, fixed metadata and ZIP_STORED give identical bytes across zlib versions.
    with zipfile.ZipFile(output, "x") as bundle:
        bundle.comment = commit
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(ROOT + name)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | (0o755 if name == "start.sh" else 0o644)) << 16
            bundle.writestr(info, data)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    with checksum.open("x", encoding="utf-8", newline="\n") as f:
        f.write(f"{digest}  {output.name}\n")
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="ZIP from git archive --prefix=BylineScope/")
    parser.add_argument("output", type=Path, help="New Windows portable .zip")
    parser.add_argument("--runtime", type=Path, help="Offline Python ZIP, SHA-256 checked")
    args = parser.parse_args()
    try:
        print(build(args.source, args.output, args.runtime), args.output)
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
