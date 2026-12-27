"""Compare exact numeric settings in one transcribed table and one JSON configuration."""
import argparse
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import unicodedata

LIMIT = 1024 * 1024
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,4})?")


class NumericToken(str):
    """A JSON number, kept distinct from a JSON string containing digits."""


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def invalid(_):
    raise ValueError("nonfinite JSON")


def decode(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                      parse_int=NumericToken, parse_float=NumericToken,
                      parse_constant=invalid)


def label(value):
    if (type(value) is not str or not 1 <= len(value) <= 200
            or value.strip() != value
            or any(unicodedata.category(c).startswith("C") for c in value)):
        raise ValueError("expected a short printable label")
    return value


def table(raw):
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(rows, [])
    if not 2 <= len(header) <= 128 or len(set(map(label, header))) != len(header):
        raise ValueError("invalid table header")
    index = {}
    for row in rows:
        if len(row) != len(header) or label(row[0]) in index or len(index) >= 4096:
            raise ValueError("invalid table row")
        index[row[0]] = row
    if not index:
        raise ValueError("empty table")
    return index, {name:i for i, name in enumerate(header) if i}


def lookup(config, pointer):
    if not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
        raise ValueError("invalid JSON pointer")
    node = config
    for field in pointer[1:].split("/"):
        key = field.replace("~1", "/").replace("~0", "~")
        if type(node) is dict and key in node:
            node = node[key]
        elif (type(node) is list and re.fullmatch(r"0|[1-9][0-9]{0,6}", key)
              and int(key) < len(node)):
            node = node[int(key)]
        else:
            return None, "missing_path"
    if type(node) is not NumericToken:
        return None, "non_numeric_config"
    if len(node) > 80 or not NUMBER.fullmatch(node):
        return None, "unsupported_number"
    return str(node), None


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def align(paper, config, mapping):
    sources = {"table":paper, "configuration":config, "mapping":mapping}
    if any(len(raw) > LIMIT for raw in sources.values()):
        raise ValueError("input exceeds 1 MiB")
    rows, columns = table(paper)
    data = decode(config)
    plan = decode(mapping)
    if (type(data) not in (dict, list) or type(plan) is not dict
            or set(plan) != {"locator", "checks"} or type(plan["checks"]) is not list
            or not 1 <= len(plan["checks"]) <= 128):
        raise ValueError("invalid configuration or plan")
    locator = label(plan["locator"])
    results = []
    seen = set()
    for item in plan["checks"]:
        if type(item) is not dict or set(item) != {"row","column","unit","pointer"}:
            raise ValueError("invalid mapping")
        row, column, pointer, unit = (label(item[k]) for k in ("row","column","pointer","unit"))
        if (row, column, pointer) in seen:
            raise ValueError("duplicate comparison")
        seen.add((row, column, pointer))
        value, reason = lookup(data, pointer)
        printed = None
        if row not in rows or column not in columns:
            reason = "missing_cell"
        else:
            cell = rows[row][columns[column]]
            if len(cell) <= 80 and NUMBER.fullmatch(cell):
                printed = cell
            else:
                reason = "non_numeric_cell"
        status = "unverified"
        if reason is None:
            status = "match" if Decimal(printed) == Decimal(value) else "difference"
        results.append(dict(row=row, column=column, pointer=pointer, unit=unit,
                            reported=printed, configured=value, status=status, reason=reason))
    body = dict(schema="bylinescope.parameters.v1", locator=locator, checks=results,
                inputs={k:sha256(v).hexdigest() for k,v in sources.items()})
    return dict(body, sha256=sha256(canonical(body)).hexdigest())


def read(path):
    if not path.is_file():
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        return stream.read(LIMIT + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("table", "config", "mapping"):
        parser.add_argument(field, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="create a new local specification file")
    mode.add_argument("--verify", type=Path, help="recompute and compare canonical bytes")
    args = parser.parse_args()
    try:
        receipt = align(read(args.table), read(args.config), read(args.mapping))
        raw = canonical(receipt) + b"\n"
        if args.verify:
            if read(args.verify) != raw:
                print("REPLAY DIFF", file=sys.stderr)
                return 1
            print("REPLAY MATCH", receipt["sha256"])
        elif args.out:
            with args.out.open("xb") as stream:
                stream.write(raw)
        else:
            sys.stdout.buffer.write(raw)
    except (OSError, ValueError, RecursionError, csv.Error):
        print("Check the local files, CSV labels, JSON keys, mapping and output path.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
