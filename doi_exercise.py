"""Replay the five fixed references without a browser. Standard library only.

This checks one known synthetic ReportLab fixture with an unrotated page,
Courier text and seven individual link rectangles. It is not a PDF parser.
"""
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import zlib

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"


def load():
    data = (DOCS / "doi-sample.js").read_text("utf-8").strip()
    if not data.startswith("const doiSample = ") or not data.endswith(";"):
        raise ValueError("expected a single recorded sample")
    return json.loads(data[len("const doiSample = "):-1])


def verify(sample):
    pdf = (ROOT / "evidence/doi-destinations.pdf").read_bytes()
    image = (DOCS / "doi-sheet.png").read_bytes()
    if sha256(pdf).hexdigest() != sample["sha256"] or sha256(image).hexdigest() != sample["png"]:
        raise ValueError("unexpected sheet or PDF digest")
    if image[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", image[16:24]) != (
            sample["width"], sample["height"]):
        raise ValueError("wrong page dimensions")
    if (DOCS / "browser_lines.js").read_text("utf-8") != (ROOT / "browser_lines.js").read_text("utf-8"):
        raise ValueError("two different versions of the reader")

    # Recover the source strings, baselines and link rectangles independently.
    block, = re.findall(rb"\nstream\r?\n(.*?)endstream", pdf, re.S)
    stream = zlib.decompress(base64.a85decode(block.strip(), adobe=True))
    printed = re.findall(rb"BT 1 0 0 1 58 (\d+) Tm \(([^()]+)\) Tj", stream)
    lines = [line for row in sample["rows"] for line in row]
    if [len(row) for row in sample["rows"]] != [2] * 5 or len(printed) != 10:
        raise ValueError("expected five two-line examples")
    scale = 1799.999 / 760
    if sample["transform"] != [scale, 0, 0, -scale, 0, 1799.999]:
        raise ValueError("unexpected viewport")
    for line, (y, text) in zip(lines, printed):
        if (text.decode("ascii") != line["text"] or line["x"] != round(58 * scale)
                or abs((760 - int(y)) * scale - line["y"] - line["h"]) > 8):
            raise ValueError("text or baseline changed")
    urls = re.findall(rb"/URI \((https://doi\.org/[^()]+)\)", pdf)
    boxes = re.findall(rb"/Rect \[ ([\d. ]+) \] /Subtype /Link", pdf)
    originals = [
        dict(url=url.decode("ascii"), rect=list(map(float, box.split())), subtype="Link")
        for url, box in zip(urls, boxes)
    ]
    if len(urls) != 7 or len(boxes) != 7 or sample["annotations"] != originals:
        raise ValueError("link targets or positions changed")


def measure(sample, links):
    """Use rectangle centres as an independent oracle for these single-line boxes."""
    a, _, _, d, e, f = sample["transform"]
    targets = [set() for row in sample["rows"]]
    covered = [set() for row in sample["rows"]]
    for link in links:
        left, bottom, right, top = link["rect"]
        x, y = a * (left + right) / 2 + e, d * (bottom + top) / 2 + f
        matches = [(i, j) for i, row in enumerate(sample["rows"]) for j, line in enumerate(row)
                   if line["x"] <= x <= line["x"] + line["w"]
                   and line["y"] <= y <= line["y"] + line["h"]]
        if len(matches) != 1:
            raise ValueError("link centre must land on one printed line")
        i, j = matches[0]
        targets[i].add(link["url"])
        covered[i].add(j)
    return dict(unique=sum(len(t) == 1 for t in targets),
                conflicts=sum(len(t) > 1 for t in targets),
                empty=sum(not t for t in targets),
                line_hits=list(map(len, covered)))


def replay():
    sample = load()
    verify(sample)
    plain = measure(sample, [])
    annotated = measure(sample, sample["annotations"])
    count = len(sample["rows"])
    return dict(print_missing=count - plain["unique"],
                annotated_missing=count - annotated["unique"], **annotated)


if __name__ == "__main__":
    print(json.dumps(replay()))
