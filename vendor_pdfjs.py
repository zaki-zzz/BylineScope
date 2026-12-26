"""Build the local PDF reader from a pinned pdfjs-dist archive."""
from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256, sha512
from io import BytesIO
import json
from pathlib import Path
import tarfile
import urllib.request

VERSION = "6.5.438"
URL = f"https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-{VERSION}.tgz"
INTEGRITY = "vg8Pw1x+AFKy4AMDvhuWl5cOYV8d698UoEANoFFhc79hqXDnZQqnOXoxw3HG907WHOg1JYOvLhP756boddFxpA=="
ROOT = Path(__file__).resolve().parent
ASSET = "pdfjs-browser.min.js"
LICENSE = "PDFJS-LICENSE.md"


def build(archive):
    if b64encode(sha512(archive).digest()).decode("ascii") != INTEGRITY:
        raise ValueError("Archive differs from the pinned pdfjs-dist release")
    with tarfile.open(fileobj=BytesIO(archive), mode="r:gz") as tg:
        def read(name):
            entry = tg.getmember("package/" + name)
            if not entry.isfile():
                raise ValueError(name)
            return tg.extractfile(entry).read()

        def source(name):
            return read(name).decode("utf-8")

        if json.loads(source("package.json"))["version"] != VERSION:
            raise ValueError("Version mismatch")
        main, separator, exports = source("build/pdf.min.mjs").rpartition("export{")
        if (not separator or "globalThis.pdfjsLib=" not in main or
                not exports.rstrip().endswith("};") or main.count("import.meta.url") != 1):
            raise ValueError("Review upstream module format")
        main = main.replace("import.meta.url", "document.currentScript.src")
        assets = {}
        for name in sorted(tg.getnames()):
            path = name.removeprefix("package/")
            if (path.startswith("cmaps/") and path.endswith(".bcmap") or
                    path.startswith("standard_fonts/") and path.endswith((".ttf", ".pfb"))):
                assets[path] = b64encode(read(path)).decode("ascii")
        licenses = ["LICENSE", "cmaps/LICENSE", "standard_fonts/LICENSE_FOXIT",
                    "standard_fonts/LICENSE_LIBERATION"]
        doc = (f"# PDF.js {VERSION} and bundled data\n\n[Upstream archive]({URL})\n\n"
               "The browser build wraps the display module as a classic script, removes its ESM export "
               "and substitutes the script URL for Node's import metadata. The worker uses its own location "
               "as its URL and omits the ESM export for classic workers. Original character maps and standard fonts are stored as base64. "
               "See vendor_pdfjs.py for the reproducible conversion.\n")
        for path in licenses:
            doc += "\n## " + path + "\n\n~~~text\n" + source(path).strip() + "\n~~~\n"
        worker = source("build/pdf.worker.min.mjs").rstrip()
        suffix = "export{WorkerMessageHandler};"
        if not worker.endswith(suffix) or worker.count("import.meta.url") != 2:
            raise ValueError("Review upstream worker format")
        worker = worker.removesuffix(suffix).replace("import.meta.url", "self.location.href")
        worker = json.dumps('"use strict";\n' + worker, ensure_ascii=True)
        library = (f"/* PDF.js {VERSION} | Mozilla Foundation | Apache-2.0 | see {LICENSE}\n"
                   " * Repackaged for local file access by vendor_pdfjs.py. */\n"
                   '(()=>{"use strict";\n' + main + "\n"
                   "globalThis.BylinePdfAssets=Object.freeze({worker:" + worker +
                   ",files:Object.freeze(" + json.dumps(assets, separators=(",", ":")) +
                   ")});\n})();\n")
        doc = "\n".join(line.rstrip() for line in doc.splitlines()) + "\n"
        return {ASSET: library.encode(), LICENSE: doc.encode()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Use a previously downloaded .tgz")
    parser.add_argument("--check", action="store_true", help="Compare without writing")
    args = parser.parse_args()
    if args.archive:
        blob = args.archive.read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=60) as response:
            blob = response.read(32 << 20)
    for fname, content in build(blob).items():
        target = ROOT / fname
        if args.check:
            if target.read_bytes() != content:
                raise SystemExit("Mismatch in " + fname)
        else:
            target.write_bytes(content)
        print(fname, len(content), sha256(content).hexdigest())
