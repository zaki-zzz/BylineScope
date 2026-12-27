"""Ordered DBLP signatures in one query; Crossref metadata for DOI-only citations."""
from urllib.error import HTTPError
from urllib.request import Request
from urllib.parse import quote
import hashlib
import html
import http.client
import json
import re
import time
import unicodedata

import bibliography
import papers
import records

_BASE = "https://dblp.org/rec/"
_KEY = re.compile(r"[a-zA-Z0-9_+-]+(?:/[a-zA-Z0-9_.:+-]+)+")
_QUERY = """SELECT DISTINCT ?pub ?title ?n ?i ?name ?canonical ?year ?kind ?doi ?venue ?pages ?volume ?issue WHERE {
 VALUES ?pub { %s }
 ?pub d:title ?title ; d:numberOfCreators ?n ; d:yearOfPublication ?year ; d:hasSignature ?sig .
 ?sig a d:AuthorSignature ; d:signatureOrdinal ?i ; d:signatureDblpName ?name .
 OPTIONAL { ?sig d:signatureCreator ?pid . ?pid d:primaryCreatorName ?canonical }
 OPTIONAL { ?pub d:doi ?doi } OPTIONAL { ?pub d:bibtexType ?kind }
 OPTIONAL { ?pub d:publishedIn ?venue } OPTIONAL { ?pub d:pagination ?pages }
 OPTIONAL { ?pub d:publishedInJournalVolume ?volume }
 OPTIONAL { ?pub d:publishedInJournalVolumeIssue ?issue }
} LIMIT 4097"""
_TYPES = {
    "article": ("article", "JOUR"), "journal-article": ("article", "JOUR"),
    "inproceedings": ("inproceedings", "CPAPER"), "proceedings-article": ("inproceedings", "CPAPER"),
    "book": ("book", "BOOK"), "incollection": ("incollection", "CHAP"), "book-chapter": ("incollection", "CHAP"),
    "phdthesis": ("phdthesis", "THES"), "dissertation": ("phdthesis", "THES"),
}
_ERRORS = (OSError, RuntimeError, http.client.HTTPException, KeyError, ValueError, TypeError, AttributeError, IndexError)


class Problem(ValueError):
    """Only trusted descriptions are displayed."""


def _clean(s):
    if not isinstance(s, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in s).split())


def _norm(s):
    return unicodedata.normalize("NFKC", html.unescape(_clean(s))).casefold().rstrip(" .。")


def _valid(item):
    if not isinstance(item, dict):
        return False
    key, doi = item.get("key", ""), item.get("doi", "")
    return (isinstance(key, str) and isinstance(doi, str) and
            isinstance(item.get("title", ""), str) and len(item.get("title", "")) <= 4096 and
            (not key or (len(key) <= 200 and _KEY.fullmatch(key) and
                         not any(p in {".", ".."} for p in key.split("/")))) and
            (not doi or (records._doi(doi) and doi.isprintable())) and bool(key or doi))


def _dblp(row, data):
    if not data:
        raise Problem("DBLP 未返回作者署名。")
    if any(x["pub"] != _BASE + row["key"] for x in data):
        raise Problem("DBLP 作品编号不一致。")
    def field(k):
        values = {_clean(x.get(k)) for x in data} - {""}
        if len(values) > 1:
            raise Problem("DBLP 记录存在多种取值。")
        return next(iter(values), "")
    doi = records._doi(field("doi").removeprefix("https://doi.org/"))
    if row["doi"] and row["doi"] != doi:
        raise Problem("DBLP 作品与所选 DOI 未能对齐。")
    count = int(field("n"))
    ordered = {}
    for x in data:
        index = int(x["i"])
        name = _clean(x["name"])
        # DBLP may append a numeric disambiguator. Preserve a genuine numeric
        # surname or group name when it belongs to the underlying profile.
        if name != _clean(x.get("canonical")):
            name = re.sub(r" [0-9]{4}$", "", name)
        if not name or ordered.setdefault(index, name) != name:
            raise Problem("同一作者序位缺失或有多条署名。")
    if count < 1 or count > 4096 or sorted(ordered) != list(range(1, count+1)):
        raise Problem("DBLP 作者人数或序位不完整。")
    return dict(doi=doi, title=field("title"), authors=[ordered[i] for i in range(1, count+1)],
                kind=field("kind").split("#")[-1].lower(), year=field("year"),
                venue=field("venue"), volume=field("volume"), issue=field("issue"),
                pages=field("pages"), publisher="")


def _crossref(row, timeout):
    with records._opener.open(records.provider_settings.prepare(Request(
            row["source"], headers={"User-Agent": "BylineScope/0.1"})), timeout=timeout) as stream:
        raw = stream.read((2 << 20)+1)
    if len(raw) > 2 << 20:
        raise Problem("Crossref 元数据超出大小限制。")
    response = json.loads(raw)
    work = response["message"]
    if response.get("status") != "ok" or records._doi(work.get("DOI")) != row["doi"]:
        raise Problem("Crossref 返回的 DOI 不一致。")
    def plain(text):
        return _clean(html.unescape(re.sub(r"</?(?:[A-Za-z]+:)?(?:i|b|em|italic|bold|sub|sup|title)>",
                                            "", text, flags=re.I)))
    authors = []
    persons = work.get("author")
    if not isinstance(persons, list) or not persons:
        raise Problem("Crossref 未给出作者名单。")
    for person in persons:
        family, given = _clean(person.get("family")), _clean(person.get("given"))
        name = _clean(person.get("name")) or ", ".join(filter(None, [family, _clean(person.get("suffix")), given]))
        if not name or not (family or person.get("name")):
            raise Problem("Crossref 署名信息不完整。")
        authors.append(name)
    variants = [plain(v) for v in records._many(work.get("title")) if isinstance(v, str) and v.strip()]
    sub = plain(papers._first(work.get("subtitle")))
    if sub and variants:
        variants[0] += ": " + sub
    title = next((v for v in variants if _norm(v) == _norm(row["title"])), papers._first(variants))
    year = papers._year(work)
    if work.get("type") == "journal-article" and "published-print" in work and (work.get("volume") or work.get("issue")):
        year = papers._year({"published-print":work["published-print"]}) or year
    return dict(doi=row["doi"], title=title, authors=authors, kind=_clean(work.get("type")),
                year=year, venue=plain(papers._first(work.get("container-title"))),
                volume=_clean(work.get("volume")), issue=_clean(work.get("issue")),
                pages=_clean(work.get("page")), publisher=_clean(work.get("publisher")))


def _tex(s):
    specials = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(specials.get(c, "\\" + c if c in "%$&#_{}" else c) for c in s)


def _format(fmt, meta, source):
    kind, ris = _TYPES.get(meta["kind"], ("misc", "GEN"))
    doi, names = meta["doi"], meta["authors"]
    url = "https://doi.org/" + quote(doi, safe="/") if doi else source
    if fmt == "bib":
        token = "ref" + hashlib.sha256(url.encode()).hexdigest()[:16]
        venue = {"article": "journal", "inproceedings": "booktitle", "incollection": "booktitle"}.get(kind, "howpublished")
        fields = [("title", "{" + _tex(meta["title"]) + "}"),
                  ("author", " and ".join(("{" + _tex(n) + "}") if " and " in n.lower() or
                                          (not source.startswith(_BASE) and "," not in n) else _tex(n) for n in names))]
        for label, value in [(venue, meta["venue"]), ("year", meta["year"]), ("volume", meta["volume"]),
                             ("number", meta["issue"]), ("pages", re.sub(r"(?<=\d)-(?=\d)", "--", meta["pages"])),
                             ("publisher", meta["publisher"]), ("doi", doi), ("url", url)]:
            if value:
                fields.append((label, _tex(value)))
        return "@" + kind + "{" + token + ",\n" + ",\n".join(
            "  " + label + " = {" + value + "}" for label, value in fields) + "\n}"
    pages = re.split(r"[-–—]+", meta["pages"], maxsplit=1)
    lines = [("TY", ris), ("TI", meta["title"])] + [("AU", n) for n in names]
    lines += [("PY", meta["year"]), ("JO" if ris == "JOUR" else "T2", meta["venue"]),
              ("VL", meta["volume"]), ("IS", meta["issue"]), ("SP", pages[0]),
              ("EP", pages[1] if len(pages) > 1 else ""), ("PB", meta["publisher"]),
              ("DO", doi), ("UR", url)]
    return "\r\n".join(k + "  - " + value for k, value in lines if value) + "\r\nER  -"


def export(req):
    """Return a per-input ledger and UTF-8-ready text. Never use caller-supplied author lists."""
    if not isinstance(req, dict) or req.get("format") not in ("bib", "ris"):
        raise ValueError("Expected bib or ris")
    fmt, items = req["format"], req.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 8:
        raise ValueError("Expected one to eight items")
    start = time.monotonic()
    rows, groups = [], {}
    for x in items:
        record = dict(key="", doi="", title="", state="error", reason="", source="", authors=[])
        rows.append(record)
        if not _valid(x):
            record["title"] = _clean(x.get("title"))[:4096] if isinstance(x, dict) else ""
            record["reason"] = "缺少有效的论文标识。"
            continue
        doi, key = records._doi(x.get("doi")), x.get("key", "")
        record.update(key=key, doi=doi, title=_clean(x.get("title", "")),
                      source=(_BASE + key if key else "https://api.crossref.org/works/" + quote(doi, safe="/")))
        if key:
            groups.setdefault(record["source"], [])
    stopped, graph_error = False, ""
    if groups:
        try:
            values = " ".join("<" + u + ">" for u in groups)
            data = bibliography.query(_QUERY % values)
            if len(data) >= 4097:
                raise Problem("作者条目过多，无法核实完整性。")
            for x in data:
                if x["pub"] in groups:
                    groups[x["pub"]].append(x)
        except HTTPError as exc:
            stopped = exc.code in (403, 429)
            graph_error = "DBLP 服务不可用。"
        except Problem as exc:
            graph_error = str(exc)
        except _ERRORS:
            graph_error = "DBLP 查询未完成。"
    parts, seen = [], set()
    last = 0
    for row in rows:
        if row["reason"]:
            continue
        try:
            if stopped:
                raise Problem("服务限流或拒绝访问，已停止后续请求。")
            if row["doi"] in seen or row["source"] in seen:
                raise Problem("该作品已在本批次导出。")
            if row["key"]:
                if graph_error:
                    raise Problem(graph_error)
                meta = _dblp(row, groups[row["source"]])
            else:
                delay = last + 0.6 - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
                last = time.monotonic()
                remaining = 24 - (last - start)
                if remaining < 1:
                    raise Problem("本批查询已超时，请另选此条重试。")
                meta = _crossref(row, min(remaining, 5))
            if (not _norm(meta["title"]) or
                    (row["title"] and _norm(meta["title"]) != _norm(row["title"]))):
                raise Problem("来源题名缺失或与所选题名不一致。")
            if not re.fullmatch(r"[1-9][0-9]{3}", meta["year"]):
                raise Problem("缺少可核实的出版年份。")
            if any(name.casefold().rstrip(".") in ("others", "anonymous", "unknown", "等")
                   or re.search(r"(?:^|\s)et\s+al\.?$", name, re.I) for name in meta["authors"]):
                raise Problem("来源未列完整作者。")
            if meta["doi"] in seen:
                raise Problem("该作品已在本批次导出。")
            parts.append(_format(fmt, meta, row["source"]))
            seen.add(row["source"])
            if meta["doi"]:
                seen.add(meta["doi"])
            row.update(meta, state="ok")
        except Problem as exc:
            row["reason"] = str(exc)
        except HTTPError as exc:
            stopped = exc.code in (403, 429)
            row["reason"] = "来源返回 HTTP " + str(exc.code) + "。"
        except _ERRORS:
            row["reason"] = "未取得完整、可核对的书目记录。"
    newline = "\n" if fmt == "bib" else "\r\n"
    return dict(format=fmt, text=(newline*2).join(parts) + (newline if parts else ""),
                items=rows, matched=len(parts), total=len(rows))
