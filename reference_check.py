"""Check user-supplied references against Crossref. Keep field comparison local."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import html
import http.client
import io
import json
import re
import sys
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urlencode, urlsplit

import records

BASE = "https://api.crossref.org/works"
LIMITS = {"doi": 512, "title": 1000, "author": 240, "year": 4}
PER_SEARCH = 3
MAX_AUTHORS = 80
MAX_BYTES = 2 << 20
SPACING = 1.1
DEMO = [
    dict(doi="10.0000/fold", title="Folding a clock", author="Example", year="2020"),
    dict(doi="10.0000/fold", title="Folding a calendar", author="Fixture", year="2015"),
    dict(doi="10.0000/absent", title="Toy index entry"),
    dict(title="一座纸桥的两个影子", year="2021"),
    dict(title="A miniature book of orbits", author="Demo"),
]


def _validate(rows, limit):
    if not isinstance(rows, list) or not 1 <= len(rows) <= limit:
        raise ValueError("Invalid number of references")
    for row in rows:
        if not isinstance(row, dict) or set(row) - LIMITS.keys():
            raise ValueError("Unexpected reference fields")
        for key, val in row.items():
            if not isinstance(val, str) or len(val) > LIMITS[key]:
                raise ValueError("Invalid reference field")
            if any(unicodedata.category(c) == "Cs" for c in val):
                raise ValueError("Invalid text")


def _doi(s):
    """Accept bare DOIs, DOI labels and plain doi.org URLs, never arbitrary hosts."""
    if not isinstance(s, str) or len(s) > 512 or not s.isprintable():
        return ""
    s = re.sub(r"^doi:\s*", "", s.strip(), flags=re.I)
    if re.match(r"https?://", s, re.I):
        try:
            url = urlsplit(s)
            if url.netloc.lower() not in ("doi.org", "dx.doi.org") or url.query or url.fragment:
                return ""
            s = unquote(url.path[1:], errors="strict")
        except ValueError:
            return ""
    if (not s.isprintable() or any(c in s for c in '"@＠%') or
            s.endswith("/") or s != s.strip()):
        return ""
    if ("<" in s or ">" in s) and not re.fullmatch(
        r"10\.\d{4,9}/[a-z0-9.():;_+/-]+<[a-z0-9.:-]+::[a-z0-9._:-]+>"
        r"[a-z0-9.]+;[a-z0-9#+_-]+", s, re.I | re.ASCII
    ):
        return ""
    return records._doi(s)


def _text(s):
    return " ".join(s.split()) if isinstance(s, str) else ""


def _norm(s):
    text = unicodedata.normalize("NFKC", s).casefold()
    return " ".join(text.split()).rstrip(".。")


def _person(s):
    return " ".join(re.sub(r"[,，.]", " ", _norm(s)).split())


def _year(work, key):
    parts = work.get(key)
    if isinstance(parts, dict):
        rows = parts.get("date-parts")
        if isinstance(rows, list) and rows and isinstance(rows[0], list) and rows[0]:
            year = str(rows[0][0])
            return year if re.fullmatch("[1-9][0-9]{3}", year) else ""
    return ""


def _index(work, demo):
    """Bound the response cache and discard unrelated metadata on receipt."""
    doi = _doi(work.get("DOI"))
    if not doi:
        raise ValueError("Missing source DOI")
    tags = r"</?(?:[A-Za-z]+:)?(?:i|b|em|italic|bold|sub|sup|title)>"
    value = next((t for t in records._many(work.get("title")) if isinstance(t, str) and t.strip()), "")
    title = _text(html.unescape(re.sub(tags, "", value, flags=re.I)))
    people = work.get("author")
    if not isinstance(people, list):
        people = []
    incomplete = not people or len(people) > MAX_AUTHORS
    authors, names = [], set()
    for p in people[:MAX_AUTHORS]:
        if not isinstance(p, dict):
            incomplete = True
            continue
        family, given, group = (_text(p.get(k)) for k in ("family", "given", "name"))
        display = group or (given+" "+family).strip()
        if not display or not display.isprintable() or len(display) > 240 or not (family or group):
            incomplete = True
            continue
        authors.append(display)
        if group:
            names.add(_person(group))
        else:
            names.update(_person(s) for s in (display, family, family+" "+given))
            if re.search(r"[\u3400-\u9fff]", family):
                names.add(_person(family+given))
    dates = {key: val for key in ("published-print", "published-online", "published", "issued")
             if (val := _year(work, key))}
    years = sorted(set(dates.values()))
    if title and not title.isprintable():
        title = ""
    evidence = dict(doi=doi, title=title[:1200], title_truncated=len(title) > 1200,
                    authors=authors, authors_incomplete=incomplete, dates=dates, years=years,
                    url="" if demo else "https://doi.org/"+quote(doi, safe="/"))
    return evidence, names


def _checks(row):
    return {k: "unknown" if row[k] else "omitted" for k in ("title", "author", "year")}


def _candidate(item, row):
    evidence, names = item
    checks = _checks(row)
    title = evidence["title"]
    if row["title"] and _norm(title) and not evidence["title_truncated"]:
        checks["title"] = "match" if _norm(row["title"]) == _norm(title) else "different"
    if row["author"] and _person(row["author"]):
        if _person(row["author"]) in names:
            checks["author"] = "match"
        elif not evidence["authors_incomplete"]:
            checks["author"] = "different"
    if row["year"] and evidence["years"]:
        checks["year"] = "match" if row["year"] in evidence["years"] else "different"
    return dict(evidence, checks=checks)


def _fetch(source):
    raw = records._read(source, MAX_BYTES)
    payload = json.loads(raw)
    if payload["status"] != "ok" or not isinstance(payload["message"], dict):
        raise ValueError("Invalid Crossref response")
    return payload["message"]


def _sample(kind, key):
    if kind == "doi":
        if key == DEMO[2]["doi"]:
            return None
        return {"DOI": DEMO[0]["doi"], "title": [DEMO[0]["title"]],
                "author": [{"family": "Example", "given": "A."}],
                "published-online": {"date-parts": [[2020]]},
                "published-print": {"date-parts": [[2021]]}}
    if key == DEMO[3]["title"]:
        return {"items": [{"DOI": f"10.0000/bridge{i}", "title": [key],
                          "issued": {"date-parts": [[2021+i]]}} for i in range(2)]}
    return {"items": [{"DOI": "10.0000/orbits", "title": [key],
                       "author": [{"family": "Demo", "given": "B."}]}]}


def _source(kind, key):
    if kind == "doi":
        return BASE+"/"+quote(key, safe="/")
    return BASE+"?"+urlencode({"query.bibliographic": key, "rows": PER_SEARCH})


def _query(kind, key, demo):
    """Only a DOI endpoint 404 means an unindexed DOI on this service."""
    try:
        work = _sample(kind, key) if demo else _fetch(_source(kind, key))
        if kind == "doi":
            if work is None and demo:
                return []
            if _doi(work.get("DOI")) != key:
                raise ValueError("Inconsistent DOI")
            return [_index(work, demo)]
        items = work["items"]
        if not isinstance(items, list) or len(items) > PER_SEARCH:
            raise ValueError("Invalid result set")
        for item in items:
            if not isinstance(item, dict) or not _doi(item.get("DOI")):
                raise ValueError("Invalid search result")
        return [_index(item, demo) for item in items]
    except HTTPError as exc:
        if kind == "doi" and exc.code == 404:
            return []
        raise


def _describe(kind, candidates, checks):
    if kind == "title":
        if not candidates:
            return "no_candidate", "题名查询未返回候选。可补充 DOI 后再查。"
        if len(candidates) > 1:
            return "ambiguous", "返回多条题名候选，需逐篇确认 DOI。"
        return "candidate", "题名检索返回候选，需对照原文核实。"
    if not candidates:
        return "not_indexed", "本次 Crossref DOI 查询返回 404。可另查其他注册机构或出版页。"
    if "different" in checks.values():
        return "different", "所填字段与该 DOI 记录有差异。请核对版本、署名写法及出版日期。"
    if "unknown" in checks.values() or "match" not in checks.values():
        return "partial", "取得 DOI 记录，但缺少可对照字段或来源信息不全。"
    return "matched", "所填字段与该 DOI 的可比记录相符。"


def _job(row, search_titles):
    if row["year"] and not re.fullmatch("[1-9][0-9]{3}", row["year"]):
        return "invalid", "年份应为四位数字。"
    if row["doi"]:
        doi = _doi(row["doi"])
        return ("doi", doi) if doi else ("invalid", "DOI 格式未识别，未发送查询。")
    if not row["title"] or not search_titles:
        return "skipped", "缺少 DOI，未发起题名查询。"
    title = row["title"]
    if (not title.isprintable() or not any(c.isalnum() for c in title)
            or re.search(r"[@＠]|https?://", title, re.I)):
        return "invalid", "请提供可公开查询的纯题名。未发送查询。"
    return "title", title


def _report(rows, limit, search_titles=False, demo=False):
    _validate(rows, limit)
    result, cache = [], {}
    requests = 0
    stopped = False
    deadline = time.monotonic() + (45 if limit <= 12 else 600)
    for index, raw in enumerate(rows, 1):
        row = {k: _text(raw.get(k)) for k in LIMITS}
        checks = _checks(row)
        entry = dict(line=index, input=row, state="", reason="", source="", checks=checks, candidates=[])
        result.append(entry)
        kind, key = _job(row, search_titles)
        if kind in ("invalid", "skipped"):
            entry.update(state=kind, reason=key)
            continue
        job = (kind, key)
        if job not in cache and (stopped or time.monotonic() >= deadline):
            entry.update(state="skipped", reason="本批遇到异常或达到时间上限，未发起新请求。")
            continue
        entry["source"] = "" if demo else _source(kind, key)
        if job not in cache:
            if not demo:
                if requests:
                    time.sleep(SPACING)
                requests += 1
            try:
                cache[job] = _query(kind, key, demo)
            except (OSError, RuntimeError, http.client.HTTPException, KeyError, ValueError,
                    TypeError, AttributeError, OverflowError) as exc:
                if isinstance(exc, HTTPError) and exc.code == 429:
                    message = "Crossref 限流。停止本批新请求，请稍后再试。"
                else:
                    message = "查询失败、响应不完整或 DOI 不一致。已停止本批新请求。"
                cache[job] = message
                stopped = True
        items = cache[job]
        if isinstance(items, str):
            entry.update(state="unavailable", reason=items)
            continue
        candidates = [_candidate(work, row) for work in items]
        if kind == "doi" and candidates:
            checks = candidates[0]["checks"]
        state, reason = _describe(kind, candidates, checks)
        entry.update(state=state, reason=reason, candidates=candidates, checks=checks)
    counts = dict(Counter(r["state"] for r in result))
    return dict(schema="references/1", demo=demo, search_titles=search_titles,
                checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                rows=result, summary=dict(total=len(result), requests=requests, counts=counts))


def web(obj):
    if not isinstance(obj, dict):
        raise ValueError("Invalid request")
    if set(obj) == {"demo"} and obj["demo"] is True:
        return _report(DEMO, 12, True, True)
    if set(obj) - {"rows", "search_titles"} or type(obj.get("search_titles", False)) is not bool:
        raise ValueError("Unexpected request fields")
    return _report(obj.get("rows"), 12, obj.get("search_titles", False))


def _csv(data):
    if len(data) > 512*1024:
        raise ValueError("Input exceeds 512 KiB")
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    names = reader.fieldnames or []
    if len(set(names)) != len(names) or set(names) - LIMITS.keys() or not {"title", "doi"} & set(names):
        raise ValueError("Expected CSV columns doi,title,author,year")
    return list(reader)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="fictional records only, no network")
    mode.add_argument("--stdin", action="store_true", help="read UTF-8 CSV, query Crossref by DOI")
    parser.add_argument("--search-titles", action="store_true",
                        help="also send public titles for rows without a DOI")
    args = parser.parse_args()
    try:
        if args.demo:
            report = web({"demo": True})
        else:
            report = _report(_csv(sys.stdin.buffer.read(512*1024 + 1)), 120, args.search_titles)
    except (csv.Error, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
