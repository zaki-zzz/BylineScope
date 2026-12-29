"""Explain which pooled rows can share one bounded entity count. Offline only."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from skills.bylinescope.scripts import byline
from skills.bylinescope.scripts.count_bound import check

SCHEMA = "bylinescope.shared-counts.v1"
FIELDS = ("precision", "recall", "f1")
MAX_RECEIPT = 16 * 1024 * 1024


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _positive(n):
    return type(n) is int and 1 <= n <= 1_000_000


def validate(req):
    _require(type(req) is dict and set(req) == {"locator", "pooled", "gold", "rows"},
             "expected locator, pooled, gold and rows")
    byline._locator(req["locator"])
    _require(req["locator"].isprintable(), "use a printable locator")
    _require(type(req["pooled"]) is bool, "pooled must be a boolean")
    gold = req["gold"]
    _require(type(gold) is list and len(gold) == 2 and all(map(_positive, gold))
             and 0 <= gold[1] - gold[0] < 4096, "expected 1..4096 consecutive totals in 1..1000000")
    data = req["rows"]
    _require(type(data) is list and 1 <= len(data) <= 32, "expected 1..32 rows")
    rows = {}
    for entry in data:
        _require(type(entry) is dict and set(entry) == {"row", *FIELDS},
                 "expected row, precision, recall and f1")
        key = entry["row"]
        _require(_positive(key) and key not in rows, "row numbers must be distinct positive integers")
        rows[key] = tuple(entry[name] for name in FIELDS)
        check(gold[0], *rows[key], pooled=False)  # Same decimal grammar even on abstention.
    return dict(sorted(rows.items()))


def admissible(scores, low, high):
    """All totals with an exact integer witness for this one row."""
    return frozenset(g for g in range(low, high + 1)
                     if check(g, *scores, pooled=True)["witness"] is not None)


def optimal(domain, allowed):
    """For fixed g, every incompatible row must go and all other rows can stay."""
    best = len(allowed) + 1
    groups = defaultdict(list)
    ids = sorted(allowed)
    for g in domain:
        omitted = tuple(i for i in ids if g not in allowed[i])
        if len(omitted) < best:
            best = len(omitted)
            groups.clear()
        if len(omitted) == best:
            groups[omitted].append(g)
    return best, dict(sorted(groups.items()))


def conflict(domain, allowed):
    """Shrink in reverse row order. Each survivor is necessary in the remaining core."""
    def feasible(ids):
        common = set(domain)
        for i in ids:
            common.intersection_update(allowed[i])
            if not common:
                break
        return common

    core = sorted(allowed)
    if feasible(core):
        return None
    for i in reversed(core.copy()):
        trial = [j for j in core if j != i]
        if not feasible(trial):
            core = trial
    return dict(rows=core, after_omission=[
        dict(row=i, gold=min(feasible(j for j in core if j != i))) for i in core
    ])


def analyze(req):
    rows = validate(req)
    if not req["pooled"]:
        return {"state": "unverified", "reason": "common pooled total not confirmed"}
    lo, hi = req["gold"]
    domain = range(lo, hi + 1)
    allowed = {i: admissible(s, lo, hi) for i, s in rows.items()}
    minimum, groups = optimal(domain, allowed)
    explanations = []
    for omitted, totals in groups.items():
        first = totals[0]
        witnesses = []
        for i, scores in rows.items():
            if i not in omitted:
                t, n = check(first, *scores, pooled=True)["witness"]
                witnesses.append(dict(row=i, matches=t, predictions=n))
        explanations.append(dict(omitted=list(omitted), totals=totals,
                                 witness_gold=first, retained=witnesses))
    return dict(state="difference" if minimum else "compatible",
                individually_feasible=[i for i in rows if allowed[i]],
                minimum_omissions=minimum, explanations=explanations,
                conflict=conflict(domain, allowed) if minimum else None)


def receipt(req):
    result = analyze(req)
    body = dict(schema=SCHEMA, request=req, calculation=result)
    return dict(body, sha256=sha256(byline.encode(body)).hexdigest())


def replay(obj):
    _require(type(obj) is dict and obj.get("schema") == SCHEMA, "expected a shared-count receipt")
    rebuilt = receipt(obj.get("request"))
    _require(byline.encode(rebuilt) == byline.encode(obj), "receipt differs from recomputation")
    return rebuilt


def demo():
    # Each pair of rows can agree, but the three rows cannot.
    return dict(locator="Synthetic triangle", gold=[4999, 5001], pooled=True, rows=[
        dict(row=1, precision="79.98", recall="80.00", f1="79.99"),
        dict(row=2, precision="79.96", recall="80.00", f1="79.98"),
        dict(row=3, precision="79.94", recall="80.00", f1="79.97")])


def _read(path, limit):
    if path == "-":
        raw = sys.stdin.buffer.read(limit + 1)
    else:
        with Path(path).open("rb") as f:
            raw = f.read(limit + 1)
    _require(len(raw) <= limit, "file exceeds size limit")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--input", metavar="FILE", help="UTF-8 table JSON or - for stdin")
    mode.add_argument("--replay", metavar="FILE", help="verify a full JSON receipt, or - for stdin")
    args = parser.parse_args()
    try:
        if args.replay is not None:
            obj = json.loads(_read(args.replay, MAX_RECEIPT).decode("utf8"),
                             object_pairs_hook=byline.unique, parse_constant=byline.invalid_number)
            response = replay(obj)
        elif args.input is not None:
            response = receipt(byline.parse(_read(args.input, byline.LIMIT)))
        else:
            response = receipt(demo())
        print(json.dumps(response, ensure_ascii=True, indent=2, sort_keys=True))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
