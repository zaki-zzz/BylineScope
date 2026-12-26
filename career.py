"""Public education, employment and honours for a DBLP-confirmed Wikidata item."""

from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from http.client import HTTPException
import json
import re
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request
from xml.etree import ElementTree

import records

_QID = re.compile(r"Q[1-9][0-9]{0,12}")
_LINK = re.compile(r"https?://(?:www\.)?wikidata\.org/(?:entity|wiki)/(Q[1-9][0-9]{0,12})/?")
_WIKI = "https://www.wikidata.org/wiki/"
_FILE = "https://commons.wikimedia.org/wiki/File:"
_MEDIA = "https://upload.wikimedia.org"
_TYPES = {"P69": "education", "P108": "work", "P166": "award"}
_ERRORS = (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError,
           RuntimeError, ElementTree.ParseError, IndexError, UnicodeError)


def _load(url, size=6 << 20):
    request = Request(url, headers={"User-Agent": "BylineScope/0.1"})
    with records._opener.open(request, timeout=7) as response:
        body = response.read(size + 1)
    if len(body) > size:
        raise ValueError("Response too large")
    return body


def _get(url):
    return json.loads(_load(url))


def _entity_id(pid):
    raw = _load(records._DBLP + "pid/" + pid + ".xml", 24 << 20).decode("utf-8-sig")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", raw, re.I):
        raise ValueError("XML declarations with external dependencies not accepted")
    root = ElementTree.fromstring(re.sub(r"&([a-zA-Z][a-zA-Z0-9]*);", records._entity, raw))
    if root.tag != "dblpperson" or root.get("pid") != pid:
        return ""
    ids = {match.group(1) for node in root.findall("person/url")
           if (match := _LINK.fullmatch(records._text(node)))}
    return ids.pop() if len(ids) == 1 else ""


def _statements(claims, prop):
    for entry in claims.get(prop, []):
        if entry.get("rank") == "deprecated":
            continue
        value = entry.get("mainsnak", {}).get("datavalue", {}).get("value")
        if value is not None:
            yield value, entry.get("qualifiers", {})


def _year(qualifiers):
    def year(prop):
        years = set()
        for statement in qualifiers.get(prop, []):
            value = statement.get("datavalue", {}).get("value", {})
            m = re.fullmatch(r"\+([0-9]{4})-.*", value.get("time", ""))
            if m and value.get("precision", 0) >= 9:
                years.add(m.group(1))
        return years.pop() if len(years) == 1 else ""

    at = year("P585")
    if at:
        return at
    first, last = year("P580"), year("P582")
    if first and last:
        return first if first == last else first + "–" + last
    # A lone start date does not imply the position is still current.
    return f"始于 {first}" if first else f"截至 {last}" if last else ""


def _labels(ids):
    labels = {}
    for i in range(0, len(ids), 45):
        params = urlencode({"action": "wbgetentities", "ids": "|".join(ids[i:i + 45]),
                            "props": "labels", "languages": "zh|zh-hans|en", "format": "json"})
        data = _get("https://www.wikidata.org/w/api.php?" + params)["entities"]
        for qid in ids[i:i + 45]:
            options = data.get(qid, {}).get("labels", {})
            def value(lang):
                return options.get(lang, {}).get("value") or ""
            zh, en = value("zh-hans") or value("zh"), value("en")
            if zh or en:
                labels[qid] = " · ".join(records._unique([zh, en]))
    return labels


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def _credit(markup):
    if not isinstance(markup, str):
        return ""
    p = _Text()
    p.feed(markup)
    p.close()
    text = " ".join("".join(p.parts).split())
    # Some Commons Flickr imports append the photographer's home city.
    text = re.sub(r" from [^,]+,[^,]+, [^,]+$", "", text)
    return text if 0 < len(text) <= 240 and text.lower() not in {
        "anonymous", "unknown", "unknown author", "own work", "n/a"} else ""


def _license(meta):
    short = meta.get("LicenseShortName", "")
    link = meta.get("LicenseUrl", "").rstrip("/")
    code = meta.get("License", "")
    match = re.fullmatch(r"CC (BY(?:-SA)?) (1\.0|2\.0|2\.5|3\.0|4\.0)", short, re.I)
    if match:
        kind, version = match.groups()
        canonical = f"https://creativecommons.org/licenses/{kind.lower()}/{version}"
        if link.replace("http://", "https://") == canonical:
            return short, canonical + "/"
    if short in {"CC0", "CC0 1.0"} and code in {"cc-zero", "cc0", "cc0-1.0"}:
        return short, "https://creativecommons.org/publicdomain/zero/1.0/"
    if short == "Public domain" and code in {"pd", "pd-old", "public-domain"}:
        return short, "https://commons.wikimedia.org/wiki/Commons:Public_domain"
    return "", ""


def _media(url, thumb=False):
    parsed = urlsplit(url)
    allowed_hosts = {"upload.wikimedia.org"}
    if thumb:
        allowed_hosts.add("thumb.wikimedia.org")
    if parsed.scheme != "https" or parsed.netloc not in allowed_hosts:
        return ""
    path = parsed.path
    if not path.startswith("/wikipedia/commons/") or "/../" in path:
        return ""
    if thumb and not path.startswith("/wikipedia/commons/thumb/"):
        return ""
    return _MEDIA + path


def _photo(filename):
    if not isinstance(filename, str) or not re.fullmatch(
            r"[^|\\/#?\x00-\x1f]{1,220}\.(?:jpg|jpeg|png|webp)", filename, re.I):
        return None
    params = urlencode({"action": "query", "format": "json", "prop": "imageinfo",
                        "iiprop": "url|extmetadata|mime", "iiurlwidth": "330",
                        "titles": "File:" + filename, "formatversion": "2"})
    pages = _get("https://commons.wikimedia.org/w/api.php?" + params)["query"]["pages"]
    if len(pages) != 1 or pages[0].get("title", "").replace("_", " ") != "File:" + filename.replace("_", " "):
        return None
    info = pages[0]["imageinfo"][0]
    if info.get("mime") not in {"image/jpeg", "image/png", "image/webp"}:
        return None
    meta = {key: entry.get("value", "") for key, entry in info["extmetadata"].items()}
    credit = _credit(meta.get("Attribution")) or _credit(meta.get("Artist"))
    license_name, license_url = _license(meta)
    source = _FILE + quote(filename.replace(" ", "_"), safe="().,-_")
    original = _media(info["url"])
    if not (original and credit and license_url) or meta.get("Restrictions"):
        return None
    url = _media(info.get("thumburl", ""), True) or original
    return {"url": url, "original": original, "source": source, "credit": credit,
            "license": license_name, "license_url": license_url}

def career(pid):
    """Return sourced claims only after a unique DBLP ↔ Wikidata identity check."""
    result = {"entity": "", "photo": None, "items": [], "state": "unknown"}
    try:
        pid = records._pid(pid)
        try:
            qid = _entity_id(pid)
        except (OSError,HTTPException):
            import bibliography
            qid = bibliography.entity_id(pid)
            if not qid:raise
        if not qid:
            return result
        entity = _get(_WIKI + "Special:EntityData/" + qid + ".json")["entities"][qid]
        claims = entity["claims"]
        if (entity["id"] != qid or {value for value, _ in _statements(claims, "P2456")} != {pid}
                or not any(v.get("id") == "Q5" for v, _ in _statements(claims, "P31"))):
            return result
        result["entity"] = _WIKI + qid
        pictures = [value for value, _ in _statements(claims, "P18")]
        raw = []
        for prop, kind in _TYPES.items():
            for value, qualifiers in _statements(claims, prop):
                item = value.get("id", "")
                if _QID.fullmatch(item):
                    raw.append((prop, kind, item, _year(qualifiers)))
        ids = list(dict.fromkeys(row[2] for row in raw))
        partial = len(ids) > 90
        with ThreadPoolExecutor(2) as workers:
            labels_future = workers.submit(_labels, ids[:90])
            photo_future = workers.submit(_photo, pictures[0]) if pictures else None
            try:
                labels = labels_future.result()
            except _ERRORS:
                labels = {}
                partial = True
            if photo_future:
                try:
                    result["photo"] = photo_future.result()
                except _ERRORS:
                    partial = True
                partial |= result["photo"] is None
        for prop, kind, item, year in dict.fromkeys(raw):
            if item not in labels:
                partial = True
                continue
            result["items"].append({"kind": kind, "name": labels[item], "year": year,
                                    "source": result["entity"] + "#" + prop})
        result["state"] = "partial" if partial else "ok"
    except _ERRORS:
        result["state"] = "error"
    return result
