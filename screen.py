"""Local, work-level review of directed Crossref updates. See SCREEN.md."""

import argparse
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import time
import unicodedata
from urllib.parse import quote

import bibliography
import records


TYPES = {
    "retraction": "撤稿", "partial_retraction": "部分撤稿", "withdrawal": "撤回",
    "removal": "移除", "correction": "更正", "erratum": "勘误", "corrigendum": "更正",
    "expression_of_concern": "关注声明", "reinstatement": "恢复",
    "retraction_rescinded": "撤稿撤销", "clarification": "澄清", "addendum": "补遗",
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_rows(stream):
    data = csv.DictReader(stream, strict=True)
    fields = data.fieldnames or []
    if (len(set(fields)) != len(fields) or set(fields) - {"tag", "pid", "doi"}
            or not set(fields) & {"pid", "doi"}):
        raise ValueError("Expected unique columns tag,pid,doi with at least pid or doi")
    rows = []
    for row in data:
        if len(rows) >= 200 or None in row or None in row.values():
            raise ValueError(f"Check row width or 200-row limit at line {data.line_num}")
        tag, pid, doi = (row.get(k, "").strip() for k in ("tag", "pid", "doi"))
        if len(tag) > 100 or not tag.isprintable():
            raise ValueError(f"Invalid tag at line {data.line_num}")
        if pid:
            records._pid(pid)
        if doi and not records._doi(doi):
            raise ValueError(f"Invalid DOI at line {data.line_num}")
        rows.append(dict(line=data.line_num, tag=tag, pid=pid, doi=records._doi(doi)))
    if not rows:
        raise ValueError("No input records")
    return rows


def demo_events(doi):
    incoming = dict(direction="updated-by", type="correction", doi="10.0000/mock-update",
                    date="2000-01-02", source="synthetic")
    mapping = {"10.0000/mock-work": [incoming],
               "10.0000/mock-update": [dict(incoming, direction="update-to", doi="10.0000/mock-work")]}
    titles = {"10.0000/mock-work": "示例研究 · 三种虚构路径的测量",
              "10.0000/mock-update": "示例更正 · 表二单位修订",
              "10.0000/mock-other": "示例研究 · 另一组模拟记录"}
    return dict(state="found" if doi in mapping else "none", items=mapping.get(doi, []),
                title=titles.get(doi, ""))


def evidence(items):
    seen = set()
    for item in items:
        key = tuple(str(item[k]) for k in ("direction", "type", "doi", "date", "source"))
        if key in seen:
            continue
        seen.add(key)
        kind = item["type"].lower().replace("-", "_").replace(" ", "_")
        yield {**item, "type_zh": TYPES.get(kind, "其他"), "linked_doi_missing": not item["doi"]}


def link_count(links, direction):
    """Count each linked DOI once even if both publisher and tracker supplied it."""
    return len({x["doi"] or (x["type"], x["date"]) for x in links if x["direction"] == direction})


def unique_rows(rows):
    seen = set()
    for row in rows:
        if row["doi"] and row["doi"] in seen:
            continue
        if row["doi"]:
            seen.add(row["doi"])
        yield row


def summary(rows):
    units = list(unique_rows(rows))
    checked = sum(r["state"] in {"incoming", "notice", "none"} for r in units)
    updated = sum(bool(r["incoming"]) for r in units)
    links = sum(r["incoming"] for r in units)
    return dict(slots=len(rows), units=len(units), duplicates=len(rows)-len(units),
                checked=checked, updated_works=updated, notices=sum(bool(r["outgoing"]) for r in units),
                updated_fraction=updated/checked if checked else None, incoming_links=links,
                links_per_checked=links/checked if checked else None,
                **{s: sum(r["state"] == s for r in units) for s in ("missing", "failed", "skipped", "none")})


def screen(rows, per_pid=0, demo=False):
    profiles, results, works, titles = {}, {}, [], {}
    stopped = False
    last = None

    def request(fn, identifier):
        nonlocal last
        if last is not None:
            time.sleep(max(0, 1.1 - (time.monotonic() - last)))
        result = fn(identifier)
        last = time.monotonic()
        return result

    for row in rows:
        pid = row["pid"]
        reason, source = "", ""
        selected = [row]
        if not row["doi"] and pid:
            if not per_pid or demo:
                reason = "pid-disabled"
            elif stopped and pid not in profiles:
                reason = "batch-stopped"
            else:
                source = "https://dblp.org/pid/" + pid + ".html"
                if pid not in profiles:
                    try:
                        profile = request(bibliography.profile, pid)
                        profiles[pid] = dict(works=profile["works"][:per_pid], eligible=len(profile["works"]),
                                             partial=bool(profile.get("partial")), via=profile.get("source", "DBLP XML"),
                                             selected=min(len(profile["works"]), per_pid),
                                             retrieved=now(), source=source)
                    except (OSError, RuntimeError, ValueError, KeyError, TypeError):
                        profiles[pid] = dict(works=[], eligible=None, retrieved=now(), source=source)
                        stopped = True
                selected = profiles[pid]["works"] or [{}]
                if profiles[pid]["eligible"] is None:
                    reason = "profile-error"
                elif not profiles[pid]["works"]:
                    reason = "profile-empty"

        for work in selected:
            doi = records._doi(work.get("doi"))
            result = dict(source="", checked_at="", events=[], reason=reason or "missing-doi",
                          state={"pid-disabled": "skipped", "batch-stopped": "skipped",
                                 "profile-error": "failed"}.get(reason, "missing"))
            if doi and doi not in results and not stopped:
                data = demo_events(doi) if demo else request(records.events, doi)
                links = list(evidence(data["items"]))
                if isinstance(data.get("title"), str):
                    titles[doi] = data["title"][:1000]
                state = ("failed" if data["state"] == "error" else
                         "incoming" if any(x["direction"] == "updated-by" for x in links) else
                         "notice" if links else "none")
                endpoint = "https://api.crossref.org/works/" + quote(doi, safe="/")
                results[doi] = dict(source="synthetic" if demo else endpoint, checked_at=now(),
                                    events=links, state=state, reason=data.get("reason", ""))
                stopped = data.get("reason") == "network"
            if doi:
                result = results.get(doi, dict(result, state="skipped", reason="batch-stopped"))
            links = result["events"]
            incoming = link_count(links, "updated-by")
            works.append({**row, "doi": doi, "title": work.get("title") or titles.get(doi, ""),
                          "key": work.get("key", ""),
                          "profile_source": source, **result, "incoming": incoming,
                          "outgoing": link_count(links, "update-to")})

    queue = sorted((r for r in unique_rows(works) if r["incoming"]), key=lambda r: -r["incoming"])
    rank = {r["doi"]: i for i, r in enumerate(queue, 1)}
    for work in works:
        work["priority"] = rank.get(work["doi"])
    tags = dict.fromkeys(r["tag"] for r in works if r["tag"])
    return dict(generated=now(), demo=demo, per_pid=per_pid, stopped=stopped,
                summary=summary(works), review_queue=list(rank),
                groups={tag: summary([r for r in works if r["tag"] == tag]) for tag in tags},
                profiles={p: {k: v for k, v in info.items() if k != "works"} for p, info in profiles.items()},
                works=works)


def cell(value):
    if not isinstance(value, str):
        return value
    clean = "".join(c if c.isprintable() else " " for c in value)
    if unicodedata.normalize("NFKC", clean).lstrip().startswith(("=", "+", "-", "@")):
        return "'" + clean
    return clean


def write_report(report, out):
    out.mkdir(parents=True, exist_ok=False)
    with (out / "report.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    for name in ("works", "events"):
        with (out / (name + ".csv")).open("x", encoding="utf-8-sig", newline="") as f:
            write_csv(report, name, f)


def write_csv(report, name, stream):
    columns = "priority line tag pid doi title key profile_source state reason incoming outgoing source checked_at"
    event_fields = ("line doi source checked_at event_direction event_type event_type_zh event_doi "
                    "event_date event_source event_linked_doi_missing")
    fields = (columns if name == "works" else event_fields).split()
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
    writer.writerow(fields)
    for row in report["works"]:
        for event in (row["events"] if name == "events" else [{}]):
            data = {**row, **{"event_"+k: v for k, v in event.items()}}
            writer.writerow([cell(data[key]) for key in fields])


def demo_rows():
    return [dict(line=i, tag="demo", pid="", doi="10.0000/mock-" + suffix)
            for i, suffix in enumerate(("work", "update", "other"), 2)]


def web(obj):
    """Small loopback batches only. No filesystem arguments, paths or storage."""
    if not isinstance(obj, dict):
        raise ValueError("Expected a batch")
    if obj.get("demo") is True and len(obj) == 1:
        result = screen(demo_rows(), demo=True)
    else:
        data = obj.get("csv")
        per_pid = obj.get("per_pid", 0)
        if (set(obj) - {"csv", "per_pid"} or not isinstance(data, str)
                or len(data.encode("utf-8")) > 4096 or type(per_pid) is not int
                or not 0 <= per_pid <= 5):
            raise ValueError("Invalid batch settings")
        try:
            rows = read_rows(io.StringIO(data.removeprefix("\ufeff"), newline=""))
        except csv.Error as exc:
            raise ValueError("Invalid CSV") from exc
        count = sum(per_pid if r["pid"] and not r["doi"] and per_pid else 1 for r in rows)
        if count > 8:
            raise ValueError("At most eight expanded slots")
        result = screen(rows, per_pid=per_pid)
    exports = {}
    for name in ("works", "events"):
        output = io.StringIO(newline="")
        write_csv(result, name, output)
        exports[name] = output.getvalue()
    return {**result, "csv": exports}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path)
    parser.add_argument("--demo", action="store_true", help="Offline synthetic run")
    parser.add_argument("--per-pid", type=int, default=0, help="First N DBLP works for PID-only rows (0..50)")
    parser.add_argument("--out", type=Path, required=True, help="New local directory")
    args = parser.parse_args(argv)
    if bool(args.input) == args.demo or not 0 <= args.per_pid <= 50:
        parser.error("Choose one input CSV or --demo and set --per-pid within 0..50")
    if args.out.exists():
        parser.error("Choose a new directory")
    try:
        if args.demo:
            rows = demo_rows()
        else:
            with args.input.open("r", encoding="utf-8-sig", newline="") as f:
                rows = read_rows(f)
        report = screen(rows, per_pid=args.per_pid, demo=args.demo)
        write_report(report, args.out)
    except (csv.Error, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report["summary"]))
    return int(report["stopped"] or report["summary"]["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
