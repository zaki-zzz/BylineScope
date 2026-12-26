"""Compare anonymous, local context records without looking up people or domains."""
import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys

_MAX_BYTES = 2 << 20
_SCOPE = {
    "domain": "Only the supplied suffixes are compared. Multiple affiliations, aliases and personal providers can differ.",
    "history": "Only earlier joint records in the supplied interval count. Coverage, name changes and field boundaries affect visibility.",
    "field": "Field codes are labels only. A cross-field record still counts.",
    "coverage": "Completeness is supplied by the user. No conclusion extends past history_through.",
}


def demo():
    return {
        "works": [
            {"work_id": "W3", "date": "2025-03-10", "field": "F2",
             "email_domain": "mail.provider.example", "institution_domains": ["campus.example"],
             "pairs": [["A1", "A2"], ["A1", "A3"], ["A1", "A4"]]},
            {"work_id": "W4", "date": "2025-04-02", "field": "F1",
             "email_domain": "lab.campus.example", "institution_domains": ["campus.example"]},
        ],
        "history": {
            "start": "2020-01-01", "end": "2024-12-31", "complete": True,
            "covered_authors": ["A1", "A2", "A3"],
            "events": [{"work_id": "W1", "date": "2023-04-22", "field": "F1",
                        "pair": ["A2", "A1"]}],
        },
    }


def _fields(row, allowed):
    if not isinstance(row, dict) or set(row) - set(allowed.split()):
        raise ValueError("Unexpected field or object. Use --demo-input for a template.")


def _array(value, limit):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"Expected an array of at most {limit} entries.")
    return value


def _code(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"[1-9][0-9]{0,8}", value):
        raise ValueError(f"Expected an anonymous code such as {prefix}1.")
    return value


def _pair(value):
    if not isinstance(value, list) or len(value) != 2 or value[0] == value[1]:
        raise ValueError("Expected two distinct anonymous author codes.")
    return tuple(sorted(_code(a, "A") for a in value))


def _day(value):
    if value is not None:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Expected YYYY-MM-DD.")
        try:
            date.fromisoformat(value)
        except ValueError:
            raise ValueError("Invalid calendar date.") from None
    return value


def _work(row):
    field = row.get("field")
    return (_code(row.get("work_id"), "W"), _day(row.get("date")),
            _code(field, "F") if field is not None else None)


def _domain(value):
    if not isinstance(value, str) or not value.isascii():
        raise ValueError("Use an ASCII domain only, without an address.")
    name = value.removesuffix(".").lower()
    parts = name.split(".")
    if (len(name) > 253 or len(parts) < 2 or parts[-1].isdigit() or
            any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s) for s in parts)):
        raise ValueError("Use a bare host domain, without an address, path, wildcard or port.")
    return name


def _domain_note(row):
    email, listed = row.get("email_domain"), row.get("institution_domains")
    host = _domain(email) if email is not None else None
    roots = sorted({_domain(d) for d in _array(listed, 32)}) if listed is not None else []
    if not host or not roots:
        return dict(state="unknown", reason="missing_email_domain" if not host else "missing_institution_domains")
    state = "matches_list" if any(host == r or host.endswith("." + r) for r in roots) else "outside_list"
    return dict(state=state, email_domain=host, institution_domains=roots)


def _history(history):
    _fields(history, "start end complete covered_authors events")
    start, end = _day(history.get("start")), _day(history.get("end"))
    if start and end and start > end:
        raise ValueError("History dates are reversed.")
    complete = history.get("complete", False)
    if type(complete) is not bool:
        raise ValueError("History completeness must be a boolean.")
    covered = {_code(a, "A") for a in _array(history.get("covered_authors", []), 10000)}
    events = history.get("events")
    index = {}
    for event in _array([] if events is None else events, 10000):
        _fields(event, "work_id date field pair")
        work, day, field = _work(event)
        pair = _pair(event.get("pair"))
        if not day:
            raise ValueError("Each supplied event requires a date.")
        if start and end and start <= day <= end:
            index.setdefault(pair, []).append(dict(work_id=work, date=day, field=field))
    for entries in index.values():
        entries.sort(key=lambda e: (e["date"], e["work_id"]))

    def compare(pair, work, day):
        result = dict(pair=list(pair), state="unknown")
        if not day:
            return dict(result, reason="missing_work_date")
        if not start or not end:
            return dict(result, reason="missing_window")
        if start >= day:
            return dict(result, reason="no_earlier_interval")
        if events is None:
            return dict(result, reason="missing_events")
        for prior in index.get(pair, []):
            if prior["date"] >= day:
                break
            if prior["work_id"] != work:
                return dict(result, state="seen", evidence=prior)
        if not complete:
            return dict(result, reason="incomplete_history")
        if not covered.issuperset(pair):
            return dict(result, reason="coverage_unconfirmed")
        return dict(result, state="not_seen_in_window")

    return dict(start=start, end=end, complete=complete), compare


def analyze(data):
    """Use a closed coverage window and a strict publication-date cutoff."""
    _fields(data, "works history")
    history = data.get("history")
    window, compare = _history({} if history is None else history)
    works, ids = [], set()
    for row in _array(data.get("works"), 100):
        _fields(row, "work_id date field email_domain institution_domains pairs")
        work, day, field = _work(row)
        if work in ids:
            raise ValueError("Duplicate work code.")
        ids.add(work)
        pairs = sorted({_pair(p) for p in _array(row.get("pairs", []), 100)})
        through = None
        if day and window["start"] and window["end"] and window["start"] < day:
            yesterday = (date.fromisoformat(day) - timedelta(days=1)).isoformat()
            through = min(window["end"], yesterday)
        result = dict(work_id=work, date=day, field=field, domain=_domain_note(row),
                      history_through=through,
                      pairs=[compare(p, work, day) for p in pairs])
        if not pairs:
            result["pairs_note"] = "no_pairs_supplied"
        works.append(result)
    if not works:
        raise ValueError("Supply at least one work.")
    return dict(window=window, works=works, scope=dict(_SCOPE))


def _unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate JSON field.")
    return obj


def _read(filename):
    if filename == "-":
        raw = sys.stdin.buffer.read(_MAX_BYTES + 1)
    else:
        if filename.startswith(("//", "\\\\")) or "://" in filename or not Path(filename).is_file():
            raise ValueError("Expected a local file or standard input.")
        with open(filename, "rb") as stream:
            raw = stream.read(_MAX_BYTES + 1)
    if len(raw) > _MAX_BYTES:
        raise ValueError("Input exceeds 2 MiB.")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--demo", action="store_true", help="inspect a synthetic example")
    args.add_argument("--demo-input", action="store_true", help="print a synthetic JSON template")
    args.add_argument("file", nargs="?", help="local UTF-8 JSON file or - for stdin")
    options = parser.parse_args(argv)
    try:
        data = _read(options.file) if options.file is not None else demo()
        print(json.dumps(data if options.demo_input else analyze(data), indent=2))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        parser.error("Cannot read local UTF-8 JSON. See --demo-input.")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
