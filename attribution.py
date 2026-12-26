"""Inspect one work and one DBLP PID. Keep work identifiers and profile hints apart."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import http.client
import json
import re
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote

import bibliography
import records

_LIMIT = 20
_ERRORS = (OSError, http.client.HTTPException, RuntimeError, ValueError, KeyError, TypeError, AttributeError)


def _text(value):
    return " ".join(value.split())[:240] if isinstance(value, str) else ""


def _orcid(value):
    m = re.fullmatch(r"(?:https?://orcid\.org/)?((?:[0-9]{4}-){3}[0-9]{3}[0-9X])",
                     _text(value), re.I | re.ASCII)
    if not m:
        return ""
    key = m[1].upper()
    digits = key.replace("-", "")
    total = 0
    for digit in digits[:-1]:
        total = (total + int(digit)) * 2
    return key if digits[-1] == "0123456789X"[(12 - total % 11) % 11] else ""


def _parts(value):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold())


def _name_match(name, aliases):
    tokens = _parts(name)
    if not tokens:
        return ""
    matches = [_parts(a) for a in aliases]
    if tokens in matches:
        return "exact"
    if len(tokens) == 2 and tokens[::-1] in matches:
        return "reversed"
    for alias in matches:
        if (len(tokens) >= 2 and len(alias) >= 2 and tokens[-1] == alias[-1]
                and len(tokens[-1]) > 1 and tokens[0][0] == alias[0][0]
                and min(len(tokens[0]), len(alias[0])) == 1):
            return "initials"
    return ""


def _dblp(pid, doi):
    result = dict(url="https://dblp.org/pid/" + pid + ".html", state="error",
                  name="", aliases=[], orcids=[], positions=[], records=[], listed=None)
    # The name may exist while the work is absent. The DOI is a quoted string,
    # never an IRI or user-supplied SPARQL clause.
    query = ("SELECT DISTINCT ?name ?alias ?orcid ?pub ?slot WHERE { "
             "VALUES ?pid { <https://dblp.org/pid/" + pid + "> } "
             "?pid d:primaryCreatorName ?name . "
             "OPTIONAL { ?pid d:creatorName ?alias } OPTIONAL { ?pid d:orcid ?orcid } "
             "OPTIONAL { ?pub d:authoredBy ?pid ; d:doi ?id . "
             "FILTER(LCASE(STR(?id)) = " + json.dumps("https://doi.org/" + doi, ensure_ascii=False) + ") "
             "OPTIONAL { ?pub d:hasSignature ?sig . "
             "?sig d:signatureCreator ?pid ; d:signatureOrdinal ?slot } } } LIMIT 501")
    try:
        rows = bibliography.query(query)
        if not rows:
            return dict(result, state="empty")
        names = {_text(r["name"]) for r in rows}
        if len(names) != 1 or "" in names or len(rows) > 500:
            return result
        name = names.pop()
        aliases = sorted({_text(r.get("alias")) for r in rows} - {"", name})
        orcids = sorted({_orcid(r.get("orcid")) for r in rows} - {""})
        pubs = {r["pub"] for r in rows if r.get("pub")}
        if any(not p.startswith("https://dblp.org/rec/") for p in pubs):
            return result
        positions = sorted({int(r["slot"]) for r in rows if r.get("pub") and
                            re.fullmatch(r"[1-9][0-9]{0,5}", str(r.get("slot")))})
        return dict(result, state="ok", name=name, aliases=aliases, orcids=orcids,
                    positions=positions, listed=bool(pubs), records=sorted(pubs))
    except _ERRORS:
        return result


def _source(doi, oa):
    encoded = quote(doi, safe="/")
    url = ("https://api.openalex.org/works/https://doi.org/" + encoded + "?select=id,doi,authorships"
           if oa else "https://api.crossref.org/works/" + encoded)
    result = dict(state="error", url=url, total=0, items=[], truncated=False)
    try:
        payload = json.loads(records._read(url, 4 << 20))
        if oa:
            actual = payload["doi"].removeprefix("https://doi.org/")
            authors = payload.get("authorships", [])
        else:
            actual = payload["message"]["DOI"]
            authors = payload["message"].get("author", [])
        if records._doi(actual) != doi or not isinstance(authors, list):
            return result
        if any(not isinstance(a, dict) or (oa and not isinstance(a.get("author") or {}, dict))
               for a in authors):
            return result
        # OpenAlex may truncate lists at 100 authors.
        return dict(result, state="ok" if authors else "empty", total=len(authors),
                    truncated=oa and len(authors) >= 100, items=authors)
    except HTTPError as exc:
        return dict(result, state="empty" if exc.code == 404 else "error")
    except _ERRORS:
        return result


def _item(row, position, graph, oa):
    known = graph["orcids"]
    aliases = [graph["name"], *graph["aliases"]]
    if oa:
        profile = row.get("author") or {}
        name = _text(row.get("raw_author_name"))
        raw = _orcid(row.get("raw_orcid"))
        profile_id = _orcid(profile.get("orcid"))
        display = _text(profile.get("display_name"))
        url = _text(profile.get("id"))
        if not re.fullmatch(r"https://openalex\.org/A[1-9][0-9]*", url):
            url = ""
    else:
        name = _text(row.get("name")) or " ".join(filter(None, (_text(row.get("given")), _text(row.get("family")))))
        raw = _orcid(row.get("ORCID"))
        display = url = profile_id = ""
    reason = _name_match(name, aliases)
    if not reason:
        if raw in known:
            reason = "orcid"
        elif position in graph["positions"]:
            reason = "position"
        elif profile_id in known or _name_match(display, aliases):
            reason = "profile"
        elif graph["name"]:
            return None
        else:
            reason = "unknown"
    # A positional neighbour alone may be a completely different person.
    linked = graph["listed"] and reason in {"exact", "reversed", "orcid"}
    conflict = bool((raw and profile_id and raw != profile_id) or
                    (linked and known and any(x and x not in known for x in (raw, profile_id))))
    return dict(position=position, name=name, raw_orcid=raw, profile_orcid=profile_id,
                profile_name=display, profile_url=url, match=reason, conflict=conflict)


def _state(graph, cr, oa):
    sources = (cr, oa)
    items = cr["items"] + oa["items"]
    if graph["state"] != "ok":
        return "partial"
    if not graph["listed"]:
        return "unconfirmed"
    if (len(graph["positions"]) > 1 or len(graph["orcids"]) > 1 or
            len(graph.get("records", [])) > 1 or
            any(len(s["items"]) > 1 for s in sources)):
        return "ambiguous"
    if (any(x["conflict"] for x in items) or
            len({x["raw_orcid"] for x in items if x["raw_orcid"] and
                 x["match"] in {"exact", "reversed", "orcid"}}) > 1):
        return "conflict"
    if any(s["state"] != "ok" or s["truncated"] for s in sources):
        return "partial"
    if len(items) != 2:
        return "unconfirmed"
    if any(x["match"] != "exact" for x in items):
        return "unconfirmed"
    if len(set(graph["positions"] + [x["position"] for x in items])) != 1:
        return "ambiguous"
    if any(x["raw_orcid"] in graph["orcids"] for x in items):
        return "aligned"
    return "unconfirmed"


def lookup(raw):
    """Check a single PID|DOI pair. Return only candidate slots, never merge people."""
    if not isinstance(raw, str) or raw.count("|") != 1 or len(raw) > 512:
        raise ValueError("Expected PID|DOI")
    left, right = raw.split("|")
    pid = records._pid(left)
    doi = records._doi(right)
    if not doi or not raw.isprintable() or any(c in doi for c in '<>"'):
        raise ValueError("Invalid DOI")
    with ThreadPoolExecutor(max_workers=3) as pool:
        db = pool.submit(_dblp, pid, doi)
        cross = pool.submit(_source, doi, False)
        alex = pool.submit(_source, doi, True)
        graph, cr, oa = db.result(), cross.result(), alex.result()
    for src in (cr, oa):
        candidates = [x for pos, row in enumerate(src["items"], 1)
                      if (x := _item(row, pos, graph, src is oa))]
        src["items"] = candidates[:_LIMIT]
        src["truncated"] |= len(candidates) > _LIMIT
    return dict(pid=pid, doi=doi, checked=datetime.now(timezone.utc).date().isoformat(),
                state=_state(graph, cr, oa), dblp=graph, crossref=cr, openalex=oa)
