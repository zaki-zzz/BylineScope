"""Offline self-check of the six public practice tables, using integer endpoints."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEADER = "packet,case,decision,row_line,result_column"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def practice():
    source = (ROOT / "index.html").read_text(encoding="utf-8")
    parts = source.split('<script type="application/json" id="packet-data">')
    require(len(parts) == 2, "missing practice packet")
    data = json.loads(parts[1].split("</script>", 1)[0])
    require(set(data) == {"packet", "tasks"} and data["packet"] == "DEMO", "practice only")
    tasks = data["tasks"]
    require([task["id"] for task in tasks] == [f"T{i:02d}" for i in range(1, 7)], "wrong task set")
    return tasks


def reference(task):
    """One unit here is a quarter of a printed unit. Touching is compatible."""
    cols = [task["headers"].index(name) for name in ("Left", "Right", "Result")]
    matches = [(i, row) for i, row in enumerate(task["rows"], 3) if row[0] == task["target"]]
    if len(matches) != 1:
        return "U", "", ""
    line, row = matches[0]
    numbers = [row[i] for i in cols]
    if "NA" in numbers:
        return "U", "", ""
    a, b, y = map(int, numbers)
    mean, result = 2 * (a + b), 4 * y
    decision = "D" if abs(mean - result) > 4 else "C"
    return decision, str(line), str(cols[-1] + 1)


def parse(raw, ids):
    require(0 < len(raw) < 8192, "invalid response size")
    lines = raw.decode("utf-8-sig").replace("\r\n", "\n").removesuffix("\n").split("\n")
    require(lines[0] == HEADER and len(lines) == len(ids) + 1, "unexpected header or length")
    answers = {}
    for line in lines[1:]:
        fields = line.split(",")
        require(len(fields) == 5, "expected five fields")
        packet, task, label, row, column = fields
        require(packet == "DEMO" and task in ids and task not in answers, "wrong packet or repeated item")
        if label in ("", "U"):
            require(row == column == "", "blank and unverified answers take no location")
        else:
            require(label in ("C", "D") and row in ("3", "4", "5")
                    and column in ("2", "3", "4"), "invalid choice")
        answers[task] = label, row, column
    return answers


def score(raw):
    tasks = practice()
    answers = parse(raw, {task["id"] for task in tasks})
    counts = dict(answered=0, skipped=0, label_right=0, grounded=0, wrong_location=0, forced=0)
    items = []
    for task in tasks:
        actual = answers[task["id"]]
        expected = reference(task)
        skipped = not actual[0]
        label = expected[0] == actual[0]
        correct = expected == actual
        counts["answered"] += not skipped
        counts["skipped"] += skipped
        counts["label_right"] += label
        counts["grounded"] += correct
        counts["wrong_location"] += label and not correct
        counts["forced"] += expected[0] == "U" and actual[0] in ("C", "D")
        items.append(dict(id=task["id"], expected=expected, observed=actual, grounded=correct))
    return dict(schema="bylinescope-practice/1", sha256=sha256(raw).hexdigest(),
                total=len(tasks), counts=counts, items=items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        if not args.csv.is_file():
            raise ValueError("missing file")
        with args.csv.open("rb") as stream:
            result = score(stream.read(8192))
    except (ValueError, OSError, TypeError, KeyError, IndexError):
        parser.error("Choose an unmodified practice packet and its DEMO.csv. 请使用原版练习包和对应答卷。")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
