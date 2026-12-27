"""Read public author records and publication notices, without ranking people."""

import html.entities
import provider_settings
import http.client
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from xml.etree import ElementTree

_DBLP = "https://api.dblp.org/v1/"
_PID = re.compile(r"[a-z0-9-]{1,12}/[a-z0-9_-]{1,100}", re.I | re.ASCII)
_DOI = re.compile(r"10\.[0-9]{4,9}/[^\s\x00-\x1f\x7f\\]+")
_FRONT_MATTER = re.compile(
    r"^(?:editorial(?:\b|:)|guest editorial\b|preface\b|foreword\b|"
    r"(?:a |an )?(?:welcome )?message (?:from|by|of) (?:the )?(?:chairs?|editors?|program|conference|general|organizing|president|co-chair)|"
    r"(?:welcome|greetings) from the\b|chair(?:s)?['’]?s? (?:welcome|message)\b|"
    r"寄语|编者按|主编寄语|大会主席致辞|序言)", re.I
)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect())


def _read(url, limit=4 << 20):
    req = urllib.request.Request(url, headers={"User-Agent": "BylineScope/0.1"})
    with _opener.open(provider_settings.prepare(req), timeout=12) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError("Metadata exceeds the size limit")
    return data


def _text(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def _many(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _unique(items):
    return list(dict.fromkeys(x for x in items if x))


def _pid(value):
    if not isinstance(value, str) or not _PID.fullmatch(value):
        raise ValueError("Invalid DBLP PID")
    return value


def _doi(value):
    if not isinstance(value, str) or len(value) > 512:
        return ""
    value = value.strip()
    if not _DOI.fullmatch(value) or any(x in {".", ".."} for x in value.split("/")):
        return ""
    return value.lower()


def search(name):
    if (not isinstance(name, str) or not 1 <= len(name.strip()) <= 110
            or not name.isprintable() or not any(c.isalpha() for c in name)
            or any(c in name for c in "/\\:#?&|=*%")):
        raise ValueError("Enter an author name")
    query = urllib.parse.urlencode({"q": name.strip(), "format": "json", "h": 20})
    try:
        result = json.loads(_read(_DBLP + "search/author/api?" + query))["result"]
        if str(result["status"]["@code"]) != "200":
            raise RuntimeError("DBLP search unavailable")
        hits = result["hits"]
        total = int(hits["@total"])
        items = []
        for hit in _many(hits.get("hit")):
            info = hit["info"]
            url = urllib.parse.urlsplit(info["url"])
            if url.hostname not in {"dblp.org", "www.dblp.org"} or not url.path.startswith("/pid/"):
                continue
            pid = url.path[5:]
            if not _PID.fullmatch(pid):
                continue
            notes = (info.get("notes") or {}).get("note")
            affiliations = _unique(n.get("text") for n in _many(notes)
                                   if isinstance(n, dict) and n.get("@type") == "affiliation")
            author = info["author"]
            if isinstance(author, dict):
                author = author.get("text")
            if not isinstance(author, str) or not author:
                continue
            items.append({"name": author, "pid": pid, "affiliation": " · ".join(affiliations)})
        if total and not items:
            raise RuntimeError("DBLP returned no usable author identifiers")
        return {"total": total, "items": items}
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise RuntimeError("Unable to read DBLP author search") from exc


# Use only DBLP's explicit edition links. Never guess from the title or a landing-page path.
_OPEN_HOSTS = {
    "proceedings.iclr.cc", "www.isca-archive.org",
    "aclanthology.org", "www.aclweb.org", "proceedings.mlr.press", "jmlr.org", "www.jmlr.org",
    "openaccess.thecvf.com", "proceedings.neurips.cc", "papers.nips.cc", "proceedings.nips.cc",
    "www.usenix.org", "www.ijcai.org", "drops.dagstuhl.de", "ceur-ws.org", "ojs.aaai.org",
    "www.vldb.org", "vldb.org", "www.aaai.org", "www.ndss-symposium.org", "proceedings.mlsys.org",
}
_PUBLISHERS = {
    "dl.acm.org", "ieeexplore.ieee.org", "link.springer.com", "www.sciencedirect.com",
    "academic.oup.com", "onlinelibrary.wiley.com", "www.computer.org", "www.nature.com",
    "www.jos.org.cn", "jos.org.cn", "cjc.ict.ac.cn", "crad.ict.ac.cn", "www.aas.net.cn",
    "www.jcad.cn", "jcst.ict.ac.cn", "www.joca.cn", "www.sciengine.com",
    "journal.hep.com.cn", "www.ceaj.org", "kns.cnki.net", "www.cnki.com.cn",
}
_ARXIV = re.compile(r"/(abs|pdf)/(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Za-z]+)?/\d{7})(v[1-9]\d*)?(\.pdf)?", re.ASCII)
_QUERY = re.compile(
    r"(?:id|doi|arnumber|articleid|fileid|file_no|flag|year|v|volume|number|p|dbcode|dbname|"
    r"filename|dbflag|uniplatform|lang|format)=[A-Za-z0-9_.+/-]{1,200}", re.I | re.ASCII)
_PREFERRED = _OPEN_HOSTS | {"arxiv.org", "www.arxiv.org", "openreview.net"}


def _edition(url):
    """Return a safe HTTPS landing page or an explicitly listed public PDF."""
    if len(url) > 2048 or not url.isprintable() or re.search(r"[\s\\<>]",url):
        return "", False
    try:
        u = urllib.parse.urlsplit(url)
        path = urllib.parse.unquote(u.path, errors="strict")
    except ValueError:
        return "", False
    host = u.netloc.lower()
    if (u.scheme not in ("https", "http") or not path.startswith("/") or "//" in path
            or any(piece in {".", ".."} for piece in path.split("/"))
            or not path.isprintable() or re.search(r"[\\%?#<>]",path)
            or u.fragment or (u.query and not all(_QUERY.fullmatch(q) for q in u.query.split("&")))):
        return "", False
    if host in {"arxiv.org", "www.arxiv.org"}:
        m = _ARXIV.fullmatch(path)
        if not m or u.query or (m[1] == "abs" and m[4]):
            return "", False
        pdf = m[1] == "pdf"
    elif host == "openreview.net":
        if path not in ("/forum", "/pdf") or not re.fullmatch(r"id=[a-zA-Z0-9_-]+",u.query):
            return "", False
        pdf = path == "/pdf"
    elif host in _OPEN_HOSTS or host in _PUBLISHERS:
        if path == "/" or re.search(r"/(?:redir(?:ect)?|logout|login|auth)(?:/|$)",path,re.I):
            return "", False
        pdf = host in _OPEN_HOSTS and path.lower().endswith(".pdf") and not u.query
    else:
        return "", False
    return urllib.parse.urlunsplit(("https", host, u.path, u.query, "")), pdf


def _publication_links(work):
    doi = landing = pdf = preferred = ""
    for link in work.findall("ee"):
        text = _text(link)
        match = re.fullmatch(r"https?://(?:dx\.)?doi\.org/([^?#]+)(?:[?#].*)?", text, re.I)
        candidate = urllib.parse.unquote(match[1]) if match else text
        if not doi and "%" not in candidate and "\ufffd" not in candidate:
            doi = _doi(candidate)
        url, explicit_pdf = _edition(text)
        if not url:
            continue
        if explicit_pdf:
            pdf = pdf or url
        elif link.get("type") == "oa" or urllib.parse.urlsplit(url).hostname in _PREFERRED:
            preferred = preferred or url
        else:
            landing = landing or url
    resolver = "https://doi.org/" + urllib.parse.quote(doi, safe="/") if doi else ""
    return {"doi": doi, "paper_url": preferred or pdf or landing or resolver, "pdf_url": pdf}


def _entity(match):
    code = html.entities.name2codepoint.get(match.group(1))
    return f"&#{code};" if code else match.group()


def _parse_profile(data, pid):
    xml = data.decode("utf-8-sig")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", xml, re.I):
        raise ValueError("No XML declarations with external dependencies")
    # Convert legacy DBLP HTML entities without treating escaped markup as XML.
    root = ElementTree.fromstring(re.sub(r"&([a-zA-Z][a-zA-Z0-9]*);", _entity, xml))
    if root.tag != "dblpperson" or root.get("pid") != pid or not root.get("name"):
        raise ValueError("Profile does not match the selected identifier")
    person = root.find("person")
    if person is None:
        raise ValueError("Missing DBLP person record")
    name = root.get("name")
    affiliations = _unique(_text(x) for x in person.findall("note[@type='affiliation']"))
    awards = _unique((x.get("label", "") + " " + _text(x)).strip()
                     for x in person.findall("note[@type='award']"))
    aliases = _unique(_text(x) for x in person.findall("author")
                      if _text(x) != name and x.get("pid", pid) == pid)
    works = []
    unassigned = excluded = 0
    entries = root.findall("r/*")
    if int(root.get("n", len(entries))) != len(entries):
        raise ValueError("DBLP profile is incomplete")
    for work in entries:
        title = _text(work.find("title"))
        author = any(x.get("pid") == pid for x in work.findall("author"))
        editor = any(x.get("pid") == pid for x in work.findall("editor"))
        if (work.tag == "proceedings" or (editor and not author) or _FRONT_MATTER.search(title)
                or work.get("publtype") in {"editorial", "encyclopedia-entry", "withdrawn-editorial"}):
            excluded += 1
            continue
        if not author or not title or not work.get("key"):
            unassigned += 1
            continue
        venue = next((_text(work.find(k)) for k in ("journal", "booktitle", "publisher", "school")
                      if work.find(k) is not None), "")
        works.append({"title": title, "year": _text(work.find("year")), "venue": venue,
                      **_publication_links(work), "key": work.get("key"), "kind": work.tag})
    return {"name": name, "pid": pid, "affiliations": affiliations, "awards": awards,
            "aliases": aliases, "works": works, "total": len(entries),
            "excluded": excluded, "unassigned": unassigned}


def profile(pid):
    pid = _pid(pid)
    try:
        return _parse_profile(_read(_DBLP + "pid/" + pid + ".xml", 24 << 20), pid)
    except (OSError, http.client.HTTPException, ElementTree.ParseError, ValueError, TypeError, KeyError) as exc:
        raise RuntimeError("Unable to verify DBLP author record") from exc


def _date(event):
    parts = (event.get("updated") or {}).get("date-parts") or [[]]
    return "-".join(f"{int(v):02d}" for v in parts[0][:3] if v is not None)


def events(doi):
    """Look up update links, preserving their direction and source."""
    doi = _doi(doi)
    result = {"doi": doi, "state": "error", "items": [], "reason": ""}
    if not doi:
        return dict(result, reason="invalid-doi")
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")
    try:
        response = json.loads(_read(url, 8 << 20))
        work = response["message"]
        if response["status"] != "ok" or _doi(work.get("DOI")) != doi:
            return dict(result, reason="invalid-response")
        items = []
        for direction in ("updated-by", "update-to"):
            links = work.get(direction, [])
            if not isinstance(links, list):
                return dict(result, reason="invalid-response")
            for entry in links:
                kind = entry.get("type")
                if not isinstance(kind, str) or not kind:
                    return dict(result, reason="invalid-response")
                items.append({"type": kind, "doi": _doi(entry.get("DOI")), "date": _date(entry),
                              "source": entry.get("source") or "Crossref", "direction": direction})
        titles = work.get("title")
        if isinstance(titles, list) and titles and isinstance(titles[0], str):
            result["title"] = titles[0].strip()[:1000]
        return dict(result, state="found" if items else "none", items=items)
    except urllib.error.HTTPError as exc:
        return dict(result, reason="not-indexed" if exc.code == 404 else "network")
    except (OSError, http.client.HTTPException, RuntimeError):
        return dict(result, reason="network")
    except (KeyError, AttributeError, TypeError, ValueError, IndexError):
        return dict(result, reason="invalid-response")
