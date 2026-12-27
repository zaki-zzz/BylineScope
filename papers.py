"""Resolve publication metadata using fixed source URLs, without downloading papers."""
from collections import defaultdict
from html.parser import HTMLParser
import http.client
import json
import re
import threading
import time
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request

import records

_ARXIV = re.compile(
    r"(?:(?P<archive>[a-z][a-z-]{0,24})(?:\.[A-Z]{2})?/(?P<old>\d{4})(?P<seq>\d{3})|"
    r"(?P<new>\d{4})\.(?P<number>\d{4,5}))(?P<version>v[1-9]\d{0,4})?", re.I | re.ASCII)
_GATE = threading.Lock()
_last_arxiv = -float("inf")


def _arxiv_id(value):
    m = _ARXIV.fullmatch(value)
    if not m:
        raise ValueError("Invalid arXiv ID")
    when = int(m["new"] or m["old"])
    if not 1 <= when % 100 <= 12 or int(m["number"] or m["seq"]) < 1:
        raise ValueError("Invalid arXiv month or sequence")
    if m["new"]:
        if when < 704 or len(m["number"]) != (4 if when < 1501 else 5):
            raise ValueError("Invalid arXiv numbering period")
        base = m["new"] + "." + m["number"]
    else:
        if 704 <= when < 9107:
            raise ValueError("Invalid legacy arXiv numbering period")
        base = m["archive"].lower() + "/" + m["old"] + m["seq"]
    return base, (m["version"] or "").lower()


def _parse(raw):
    if not isinstance(raw, str) or not raw.isprintable() or len(raw) > 512:
        raise ValueError("Expected one identifier")
    value = raw.strip()
    scheme = ""
    if value.lower().startswith(("https://", "http://")):
        url = urlsplit(value)
        host = url.netloc.lower()
        if host in {"doi.org", "dx.doi.org"}:
            scheme, value = "doi", url.path[1:]
        elif host in {"arxiv.org", "www.arxiv.org"} and url.path.startswith(("/abs/", "/pdf/")):
            scheme, value = "arxiv", url.path[5:]
            if url.path.startswith("/pdf/"):
                value = value.removesuffix(".pdf")
        else:
            raise ValueError("Unsupported identifier URL")
        value = unquote(value, errors="strict")
    else:
        m = re.match(r"^(doi|arxiv):\s*", value, re.I)
        if m:
            scheme, value = m[1].lower(), value[m.end():]
    if not value.isprintable() or re.search(r"[\s\\%]", value) or "//" in value:
        raise ValueError("Invalid characters in identifier")
    if scheme == "arxiv" or (not scheme and not value.startswith("10.")):
        return _arxiv_id(value)
    doi = records._doi(value)
    if not doi or doi.endswith("/"):
        raise ValueError("Invalid DOI")
    if doi.startswith("10.48550/arxiv."):
        return _arxiv_id(doi.removeprefix("10.48550/arxiv."))
    return doi, None


def _read(url, *, arxiv=False):
    global _last_arxiv
    if arxiv:
        with _GATE:
            wait = 3.1 - (time.monotonic()-_last_arxiv)
            if wait > 0:
                time.sleep(wait)
            _last_arxiv = time.monotonic()
    headers = {"User-Agent":"BylineScope/0.1",
               "Accept":"text/html" if arxiv else "application/json"}
    limit = 2 << 20
    with records._opener.open(records.provider_settings.prepare(Request(url, headers=headers)), timeout=8) as response:
        data = response.read(limit+1)
    if len(data) > limit:
        raise ValueError("Oversized metadata")
    return data


class _Citations(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = defaultdict(list)

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            meta = dict(attrs)
            name = meta.get("name") or meta.get("property")
            text = " ".join((meta.get("content") or "").split())
            if text:
                self.fields[name].append(text)


def _arxiv(base, version, result):
    source = "https://arxiv.org/abs/" + base + version
    result.update(venue="arXiv", kind="preprint", arxiv=base+version, version=version,
                  paper_url=source, source="arXiv", source_url=source)
    metadata = _Citations()
    metadata.feed(_read(source, arxiv=True).decode("utf8"))
    metadata.close()
    fields = metadata.fields
    if fields["citation_arxiv_id"] != [base] or len(fields["og:url"]) != 1:
        raise ValueError("Unconfirmed arXiv identity")
    canonical = fields["og:url"][0]
    ref = "https://arxiv.org/abs/" + base
    revision = canonical.removeprefix(ref)
    if not re.fullmatch(r"v[1-9]\d*",revision) or canonical != ref+revision or (version and revision != version):
        raise ValueError("Unconfirmed arXiv version")
    if len(fields["citation_title"]) != 1:
        raise ValueError("Missing arXiv title")
    # citation_pdf_url can omit vN even on an older revision's metadata page.
    pdf = "https://arxiv.org/pdf/" + base
    official = fields["citation_pdf_url"]
    pinned = pdf + revision if official in ([pdf],[pdf+revision]) else ""
    dates = fields["citation_date"]
    year = dates[0][:4] if dates and re.fullmatch(r"\d{4}",dates[0][:4]) else ""
    return dict(result, state="ok", title=fields["citation_title"][0],
                paper_url=canonical, version=revision, arxiv=base+revision, pdf_url=pinned,
                year=year, authors=fields["citation_author"])


def _first(value):
    values = records._many(value)
    return next((" ".join(s.split()) for s in values if isinstance(s,str) and s.strip()), "")


def _year(work):
    for key in ("published", "published-print", "published-online", "issued"):
        if key in work:
            year = str(work[key]["date-parts"][0][0])
            if re.fullmatch(r"[1-9][0-9]{3}", year):
                return year
    return ""


def _crossref(doi, result):
    encoded = quote(doi,safe="/")
    source = "https://api.crossref.org/works/" + encoded
    result.update(doi=doi, source="Crossref", source_url=source,
                  paper_url="https://doi.org/" + encoded)
    payload = json.loads(_read(source))
    work = payload["message"]
    if payload["status"] != "ok" or records._doi(work.get("DOI")) != doi:
        raise ValueError("Unconfirmed DOI")
    title = _first(work.get("title"))
    if not title:
        raise ValueError("Missing title")
    authors = []
    for person in work.get("author") or ():
        if isinstance(person,dict):
            name = _first(person.get("name")) or " ".join(
                _first(person.get(k)) for k in ("given","family")).strip()
            if name:
                authors.append(name)
    pdf = ""
    for item in work.get("link") or ():
        if not isinstance(item,dict) or item.get("content-type") != "application/pdf":
            continue
        href = item.get("URL")
        if not isinstance(href,str):
            continue
        trusted, explicit = records._edition(href)
        if trusted and (explicit or urlsplit(trusted).hostname in records._OPEN_HOSTS):
            pdf = trusted
            break
    # ACL Anthology identifiers have a canonical public document route.
    if not pdf and re.fullmatch(r"10\.18653/v1/[0-9]{4}\.[a-z0-9.-]+\.[0-9]+",doi):
        pdf="https://aclanthology.org/"+doi.split("/")[-1]+".pdf"
    if not pdf and re.fullmatch(r"10\.18653/v1/[a-z][0-9]{2}-[0-9]{4}",doi):
        pdf="https://aclanthology.org/"+doi.split("/")[-1].upper()+".pdf"
    return dict(result, title=title, state="ok", kind=_first(work.get("type")) or "work",
                authors=authors, venue=_first(work.get("container-title")), pdf_url=pdf,
                year=_year(work))


def lookup(raw: str):
    """Return 'ok' for confirmed metadata or 'link_only' for an unresolved citation.

    A DOI or arXiv link is not proof of free full text. Invalid input raises
    ValueError before making any requests. key is reserved for DBLP records.
    """
    base, version = _parse(raw)
    result = dict(id=base+(version or ""), source="", source_url="", state="link_only",
                  title="", year="", venue="", authors=[], doi="", arxiv="", version="",
                  paper_url="", pdf_url="", kind="work", key="", reason="")
    try:
        if version is None:
            return _crossref(base,result)
        return _arxiv(base,version,result)
    except HTTPError as exc:
        result["reason"] = "not-indexed" if exc.code == 404 else "network"
    except (OSError,http.client.HTTPException):
        result["reason"] = "network"
    except (KeyError,IndexError,AttributeError,TypeError,ValueError,RecursionError):
        result["reason"] = "unconfirmed"
    return result
