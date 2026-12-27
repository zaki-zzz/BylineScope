"""Check explicitly named cells of a flat PDF or literal LaTeX table, locally."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import recheck
import tabcheck


def _rows(raw, kind, stub, page):
    if kind == "pdf":
        pages, _ = recheck.text_pages(raw)
        if page < 1 or page > len(pages):
            raise ValueError("missing_page")
        return [(i,line.split()) for i,line in enumerate(pages[page-1],1) if line.strip()]
    if kind != "tex" or page != 1 or len(raw) > 1_048_576:
        raise ValueError("unsupported_source")
    lines = raw.decode("utf-8-sig").splitlines()
    active = [(i,s.strip()) for i,s in enumerate(lines,1) if s.strip()]
    if (len(active) < 4 or not re.fullmatch(r"\\begin\{tabular\}\{[lrc|]+\}",active[0][1])
            or active[-1][1] != r"\end{tabular}"):
        raise ValueError("unsupported_tabular")
    result = []
    for i,s in active[1:-1]:
        if not s.endswith("\\\\") or any(c in s[:-2] for c in "\\{}%$#~^"):
            raise ValueError("unsupported_markup")
        cells = [x.strip() for x in s[:-2].split("&")]
        if any(len(x.split()) != 1 for x in cells):
            raise ValueError("nonliteral_cell")
        result.append((i,cells))
    if result[0][1][0] != stub:
        raise ValueError("missing_header")
    return result


def check(raw, kind, row, columns, op, *, page=1, stub="Method"):
    """One table per page. Abstain if the requested binding is ambiguous."""
    result = dict(source_sha256=hashlib.sha256(raw).hexdigest(),state="unverified",
                  coordinate=None, kind=kind, page=page, op=op)
    if (type(columns) is not list or not 3 <= len(columns) <= 41
            or any(type(k) is not str or not k or k.split() != [k] for k in [stub,row,*columns])
            or len(set([stub,*columns])) != len(columns)+1 or type(page) is not int
            or op not in ("sum","difference","mean")):
        raise ValueError("invalid selection")
    try:
        entries = _rows(raw,kind,stub,page)
        headers = [(i,fields) for i,fields in entries if fields[0] == stub]
        if len(headers) != 1:
            raise ValueError("header_not_unique")
        start, names = headers[0]
        if len(set(names)) != len(names) or not set(columns).issubset(names):
            raise ValueError("unknown_or_repeated_column")
        # Only the first block can supply a row. A second occurrence after
        # a section break still makes the requested label ambiguous.
        matches = []
        in_block = True
        for i,fields in entries:
            if i <= start:
                continue
            if kind == "pdf" and in_block:
                in_block = len(fields) == len(names) and any(
                    tabcheck.NUMBER.fullmatch(v) for v in fields[1:])
            if fields[0] == row:
                if not in_block:
                    raise ValueError("row_not_unique")
                matches.append((i,fields))
        if len(matches) != 1:
            raise ValueError("row_not_unique")
        line, fields = matches[0]
        if len(fields) != len(names):
            raise ValueError("ragged_row")
        indexes = [names.index(k) for k in columns]
        values = [fields[j] for j in indexes]
        if not all(tabcheck.NUMBER.fullmatch(v) for v in values):
            raise ValueError("non_numeric_cell")
        calc = tabcheck.measure(op, values[:-1], values[-1])
    except UnicodeError:
        return dict(result,reason="encoding")
    except ValueError as exc:
        return dict(result,reason=str(exc))
    return dict(result,state="difference" if calc["status"]=="outside" else "compatible",
                coordinate=[fields[0], *[names[j] for j in indexes]], header_line=start,
                line=line, positions=[j+1 for j in indexes], calculation=calc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("--row",required=True)
    parser.add_argument("--columns",required=True,nargs="+",help="inputs, then reported result")
    parser.add_argument("--op",required=True,choices=("sum","mean","difference"))
    parser.add_argument("--stub",default="Method")
    parser.add_argument("--page",type=int,default=1)
    args = parser.parse_args()
    try:
        if args.source.suffix.lower() not in (".tex",".pdf") or not args.source.is_file():
            raise ValueError("select a PDF or TeX file")
        with args.source.open("rb") as stream:
            raw = stream.read(recheck.MAX_FILE + 1)
        data = check(raw,args.source.suffix[1:].lower(),args.row,args.columns,args.op,
                     page=args.page,stub=args.stub)
        print(json.dumps(data,sort_keys=True))
    except (OSError, ValueError, recheck.Problem) as exc:
        print(str(exc),file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
