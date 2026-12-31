"""Check the numerical transcription against a pinned local conference PDF."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess

PINS = {
    "ICLR": "c94e4734f5030829e285e4a1d877f9542f990304349c3a3890794abd4188f20a",
    "Amazon": "15b1d7daf3336b31d7e64d5fdb7a0f36c10ca0bf8608f9deb2022a1d4168111c",
    "arXiv-v2": "7b644eeb17c34876750ae653a339c39c3291c29bed3618403cd28aba80bd448b",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(page, width):
    rows = []
    for line in page.splitlines():
        parts = line.split()
        if len(parts) <= width or not parts[-width].endswith("%"):
            continue
        if not parts[-1].endswith(("%", "–")):
            continue
        cells = [None if v == "–" else v.removesuffix("%") for v in parts[-width:]]
        rows.append((" ".join(parts[:-width]), cells))
    require(len(rows) == 21, "table size changed")
    return rows


def parse(text):
    pages = text.split("\f")
    summary, per_task = table(pages[7], 7), table(pages[16], 6)
    sizes = [int(x) for x in re.findall(r"\((\d+)\)", next(
        line for line in pages[16].splitlines() if "# Samples" in line))]
    require(sizes == [5761, 1192, 541, 5000, 12032, 756], "task sizes")
    blocks = {}
    section = None
    for line in (pages[17] + "\n" + pages[18]).splitlines():
        heading = re.match(r"Table ([6789]):", line)
        if heading:
            section = int(heading[1])
        row = re.fullmatch(r"\s*(.+?)\s+([abcd])\s+((?:\d+\s+){5,6}\d+)\s*", line)
        if row:
            name = " ".join(row[1].split())
            block = blocks.setdefault((section, name), {})
            values = [int(x) for x in row[3].split()]
            require(len(values) == (6 if section == 7 else 7), "count width")
            require(sum(values[:-1]) == values[-1], "count sum")
            require(row[2] not in block, "duplicate count")
            block[row[2]] = values[:-1]

    records = []
    section = 5
    for (name, printed), (label, accuracies) in zip(summary, per_task):
        require(name == label, "model order")
        if printed[1] is None:
            section += 1
        tasks = [j for j, value in enumerate(accuracies) if value is not None]
        require(tasks == ([0, 1, 2, 4, 5] if section == 7 else list(range(6))), "task order")
        record = dict(table=section, name=name, summary=printed, task_pct=accuracies)
        if printed[1] is not None and name != "transformers":
            block = blocks.pop((section, name))
            require(set(block) == set("bcd" if name == "Baseline (rerun)" else "abcd"),
                    "missing counts")
            if "a" in block:
                for i, j in enumerate(tasks):
                    require(sum(block[k][i] for k in "abcd") == sizes[j], "task count sum")
            record["pairs"] = [list(pair) for pair in zip(block["b"], block["c"])]
            record["both"] = block["d"]
        records.append(record)
    require(section == 9 and not blocks, "unexpected table")
    return dict(sizes=sizes, rows=records)


def extract(pdf):
    path = Path(pdf).resolve(strict=True)
    digest = sha256(path.read_bytes()).hexdigest()
    require(digest in PINS.values(), "PDF is not a pinned edition")
    text = subprocess.check_output(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"], timeout=60
    ).decode("utf-8")
    return parse(text)
