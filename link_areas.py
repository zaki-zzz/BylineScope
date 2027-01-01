"""Generate synthetic link footprints. No network or PDF writer is required."""
from hashlib import sha256
from pathlib import Path
import argparse
import json

# Each link specifies its destination relative to the print and the slots
# receiving its footprint. A and B name printed lines. L,R,U,D name decorations.
# Ordinary control links use /Rect only. All other links use /QuadPoints.
TEMPLATES = [
    ("rect-match", 1, [("print", "A")]),
    ("rect-different", 1, [("other", "A")]),
    ("rect-conflict", 2, [("print", "A"), ("other", "B")]),
    ("rect-empty", 1, []),
    ("quad-wrap", 2, [("print", "AB")]),
    ("quad-different", 2, [("other", "AB")]),
    ("quad-remote", 1, [("print", "AU")]),
    ("quad-repeat", 1, [("other", "AL"), ("other", "AR")]),
    ("quad-lower-only", 2, [("other", "BU")]),
    ("quad-upper-only", 2, [("print", "AD")]),
    ("quad-side-gap", 1, [("other", "LR")]),
    ("quad-middle-gap", 1, [("other", "UD")]),
    ("quad-wrap-gap", 2, [("print", "LRUD")]),
    ("quad-distractor", 2, [("print", "AB"), ("other", "LR")]),
    ("quad-conflict", 1, [("other", "AU"), ("print", "AD")]),
    ("quad-wrap-conflict", 2, [("print", "AU"), ("other", "BD")]),
]


def bounds(boxes):
    return (min(r[0] for r in boxes), min(r[1] for r in boxes),
            max(r[2] for r in boxes), max(r[3] for r in boxes))


def vector(numbers):
    return "[" + " ".join(map(str, numbers)) + "]"


def footprint(box):
    x0, y0, x1, y1 = box
    return x0, y0, x1, y0, x1, y1, x0, y1


def link(doi, boxes, multi):
    q = [v for box in boxes for v in footprint(box)]
    extra = " /QuadPoints " + vector(q) if multi else ""
    return (f"<< /Type /Annot /Subtype /Link /Rect {vector(bounds(boxes))}{extra}"
            f" /Border [0 0 0] /A << /S /URI /URI (https://doi.org/{doi}) >> >>")


def panel(page, row, width, pitch):
    index = 8 * (page - 1) + row
    key = f"{index+1:03}"
    rep, panel_no = divmod(index, 16)
    kind, n, links = TEMPLATES[(panel_no * 5 + rep * 3) % 16]
    printed = f"10.5555/q{key}.ref{key}"
    lines = [printed] if n == 1 else [printed[:-6], printed[-6:]]
    size = 9 + (3 * row + 2 * page + rep) % 6
    y = 24 + (7 - row) * pitch + pitch // 2
    x = width // 2 - 60 + (row * 19 + rep * 11) % 91 - 45
    gap = size + 5 + (row + rep) % 5
    upper = y if n == 1 else y + gap // 2
    boxes = {}
    commands = []
    for i, text in enumerate(lines):
        a = x + (0 if i == 0 else (rep * 13 + row) % 47 - 23)
        b = upper - gap * i
        boxes["AB"[i]] = (a - 2, b - 3, a + (len(text) * size * 56 + 99) // 100 + 2, b + size)
        commands.append(f"BT /F1 {size} Tf {a} {b} Td ({text}) Tj ET")
    boxes.update(L=(32, upper - 3, 61, upper + size),
                 R=(width - 61, upper - 3, width - 32, upper + size),
                 U=(x, y + 30, x + 36, y + 37),
                 D=(x, y - 37, x + 36, y - 30))
    active = {}
    annotations = []
    marked = set()
    for choice, slots in links:
        doi = printed if choice == "print" else f"10.5555/z{key}.alt{key}"
        hits = set(slots).intersection("AB")
        if hits:
            active.setdefault(doi, set()).update(hits)
        marked.update(set(slots).difference("AB"))
        areas = [boxes[s] for s in slots]
        if rep % 2:
            areas.reverse()
        annotations.append(link(doi, areas, kind.startswith("quad-")))
    for slot in sorted(marked):
        a, b, c, d = boxes[slot]
        commands.append(f"q 0.83 g {a} {b} {c-a} {d-b} re f Q")
    if len(active) == 1:
        doi, hits = next(iter(active.items()))
        expected = dict(doi=doi, covered=len(hits))
    else:
        expected = dict(state="multiple" if active else "absent")
    record = dict(id="Q" + key, page=page, kind=kind, lines=lines, printed=printed, expected=expected)
    return commands, annotations, record


def build():
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None,
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    def add(obj):
        objects.append(obj)
        return f"{len(objects)} 0 R"

    pages, cases = [], []
    for number in range(1, 17):
        width = [540, 580, 612, 640][number % 4]
        pitch = 88 + 2 * ((number * 5) % 9)
        commands, annots = [], []
        for row in range(8):
            text, annotations, record = panel(number, row, width, pitch)
            commands.extend(text)
            annots.extend(add(a) for a in annotations)
            cases.append(record)
        stream = "\n".join(commands) + "\n"
        contents = add(f"<< /Length {len(stream)} >>\nstream\n{stream}endstream")
        pages.append(add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {pitch*8+48}]"
                         f" /Resources << /Font << /F1 3 0 R >> >> /Contents {contents}"
                         f" /Annots [{' '.join(annots)}] >>"))
    objects[1] = f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(pages)}] >>"
    raw = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(raw))
        raw.extend(f"{i} 0 obj\n{obj}\nendobj\n".encode("ascii"))
    pos = len(raw)
    raw.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        raw.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    raw.extend((f"trailer\n<< /Root 1 0 R /Size {len(objects)+1} >>\nstartxref\n{pos}\n%%EOF\n").encode("ascii"))
    data = dict(file="quad.pdf",sha256=sha256(raw).hexdigest(),cases=cases)
    return {"quad.pdf": bytes(raw), "manifest.json": (json.dumps(data, indent=2)+"\n").encode("ascii")}


def score(rows, observations):
    """Count exact matches. Flagging a different target is a separate diagnostic."""
    from collections import Counter
    counts = Counter(total=len(rows), correct=0, rectangle_errors=0, spurious=0,
                     wrong=0, missed=0, coverage_errors=0, conflicts_missed=0,
                     detected=0, false_flags=0, missed_differences=0)
    for row, record in zip(rows, observations, strict=True):
        if row["id"] != record["id"]:
            raise ValueError("misaligned case")
        expected, actual = row["expected"], record["actual"]
        counts["correct"] += expected == actual
        if row["kind"].startswith("rect-"):
            counts["rectangle_errors"] += expected != actual
        if "doi" not in expected:
            counts[expected["state"]] += 1
            counts["spurious"] += "doi" in actual
            counts["conflicts_missed"] += expected["state"] == "multiple" and expected != actual
            continue
        if "doi" not in actual:
            counts["missed"] += 1
        elif expected["doi"] != actual["doi"]:
            counts["wrong"] += 1
        elif expected != actual:
            counts["coverage_errors"] += 1
        printed = row["printed"].casefold()
        differs = expected["doi"].casefold() != printed
        flagged = "doi" in actual and actual["doi"].casefold() != printed
        counts["different" if differs else "same"] += 1
        counts["detected"] += differs and flagged
        counts["missed_differences"] += differs and not flagged
        counts["false_flags"] += not differs and flagged
    return dict(counts)


def replay(browser=False):
    data = build()
    labels = json.loads(data["manifest.json"])
    root = Path(__file__).resolve().parent
    results = json.loads((root/"evidence/link-areas.json").read_bytes())
    if results["sha256"] != labels["sha256"] or results["labels"] != sha256(data["manifest.json"]).hexdigest():
        raise ValueError("generated cases changed")
    rows = labels["cases"]
    for row in rows:
        if row["printed"] != "".join(row["lines"]):
            raise ValueError("printed DOI")
    if browser:
        import base64
        import subprocess
        # Pass only the file and the marked line texts to the reader.
        packet = dict(sha=labels["sha256"], encoded=base64.b64encode(data["quad.pdf"]).decode(),
                      items=[{k: row[k] for k in ("id","page","lines")} for row in rows])
        live = subprocess.run(["node", "link_areas_smoke.cjs"], cwd=root, check=True,
                              input=json.dumps(packet).encode(), stdout=subprocess.PIPE, timeout=160)
        if json.loads(live.stdout) != results["current"]:
            raise ValueError("browser observations changed")
    scores = {k: score(rows, results[k]) for k in ("baseline", "current")}
    regressions = sum(old["actual"] == row["expected"] != new["actual"]
                      for row, old, new in zip(rows, results["baseline"], results["current"], strict=True))
    return dict(**scores, regressions=regressions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", action="store_true", help="recheck all 128 cases in the browser")
    parser.add_argument("--export", type=Path, help="write the test PDF and labels to a new folder")
    opts = parser.parse_args()
    if opts.export:
        opts.export.mkdir()
        for name, data in build().items():
            (opts.export/name).write_bytes(data)
    print(json.dumps(replay(opts.browser), indent=2))
