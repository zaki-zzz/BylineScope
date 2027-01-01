"""Recount paired browser observations without reloading the source papers."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

DATA = Path(__file__).with_name("evidence") / "doi-destinations.json"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def count(data, size=96):
    docs, excluded = data["documents"], data["excluded"]
    require(not (docs.keys() & excluded.keys()) and len(docs) + len(excluded) == size, "cohort")
    require(all(re.fullmatch(r"joss\.\d{5}", k) for k in docs.keys() | excluded.keys()), "paper")
    require(digest(data["lock"]) and data["base"] == "46a859ce575118c4ef10a1bf5e00101529ffc07a", "revision")
    result = Counter(papers=len(docs), excluded=len(excluded), views=len(data["views"]))
    result.update(dict.fromkeys(("disagree", "both", "coverage_diff", "browser_only", "second_only",
                                 "neither", "multiple_pages", "missing_controls", "before_missing",
                                 "after_missing", "one_line", "two_lines", "other_lines"), 0))
    held = set()
    for name, (pdf, rows, batches, before, after, ids) in docs.items():
        require(digest(pdf) and digest(before) and before == after, "changed form")
        require(type(rows) is int and rows >= 0 and batches == (rows + 11) // 12, "batch count")
        require(ids == sorted(set(ids)) and all(type(k) is int and 1 <= k <= rows for k in ids), "held ids")
        held.update((name, k) for k in ids)
        result.update(rows=rows, batches=batches, held=len(ids), papers_with_held=bool(ids))
    by_row = defaultdict(dict)
    for name, row, page, lines, old, new, covered, other, marked, reason in data["views"]:
        key = name, row
        require(key in held and type(page) is int and 1 <= page <= 160, "unknown view")
        require(page not in by_row[key] and old is None, "repeated page or baseline drift")
        require(type(lines) is int and lines >= 0, "line count")
        for value, n in ((new, covered), (other, marked)):
            require(type(n) is int and (value is None and n == 0 or digest(value) and 0 < n <= lines),
                    "invalid target or coverage")
        require((reason == "single") == (other is not None), "independent status")
        by_row[key][page] = (old, new)
        if new and other:
            result["both" if new == other else "disagree"] += 1
            result["coverage_diff"] += covered != marked
        else:
            result["browser_only" if new else "second_only" if other else "neither"] += 1
        if new:
            result[{1:"one_line", 2:"two_lines"}.get(covered, "other_lines")] += 1
    for key in held:
        pages = by_row[key]
        result["multiple_pages"] += len(pages) > 1
        result["missing_controls"] += not pages
        for index, field in enumerate(("before_missing", "after_missing")):
            result[field] += len({v[index] for v in pages.values() if v[index]}) != 1
    return dict(result)


def compare(record):
    """Use the same first-panel rows for the initial and adjusted geometry."""
    first, second = record["recheck"], record["fresh"]
    require(first["lock"] == second["lock"] and first["browser"] == second["browser"], "measurement drift")
    require(digest(first["initial_lock"]) and first["initial_lock"] != first["lock"], "missing first pass")
    group = lambda d: d["documents"].keys() | d["excluded"].keys()
    require(not group(first).intersection(group(second)), "overlapping groups")
    original = []
    for row, old in zip(first["views"], first["initial"], strict=True):
        require(len(old) == 2, "initial view")
        original.append(row[:5] + old + row[7:])
    return dict(initial=count(dict(first, views=original)), recheck=count(first), fresh=count(second, 60))


def replay():
    raw = DATA.read_bytes().replace(b"\r\n", b"\n")
    record = json.loads((DATA.parent / "claim.json").read_bytes())
    require(sha256(raw).hexdigest() == record["inputs"]["evidence/doi-destinations.json"], "data changed")
    result = compare(json.loads(raw))
    require(result == record["expected"]["doi_destinations"], "replay mismatch")
    return result


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
