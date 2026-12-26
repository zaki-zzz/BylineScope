"""Public Europe PMC OA bylines only. JATS 1.4 corresp/equal-contrib and fn-type.

References: https://jats.nlm.nih.gov/publishing/tag-library/1.4/attribute/corresp.html
https://jats.nlm.nih.gov/publishing/tag-library/1.4/attribute/equal-contrib.html
https://jats.nlm.nih.gov/publishing/tag-library/1.4/attribute/fn-type.html
https://europepmc.org/RestfulWebService
"""
import json
import re
from http.client import HTTPException
from urllib.parse import urlencode, quote
from urllib.request import Request
from xml.etree import ElementTree as ET

import attribution
import records

_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
_MAX = 8 << 20
_SEARCH = 256 << 10
_ID = re.compile(r"PMC[1-9][0-9]{0,11}")
_FIELDS = {
    "cofirst": (r"\b(?:co[- ]?first authors?(?:hip)?|(?:share(?:d)?|joint|equal)\s+(?:the\s+)?first authors?(?:hip)?)\b|共同第一作者|并列第一作者|共同一作", "共同第一作者"),
    "colast": (r"\b(?:co[- ]?last authors?(?:hip)?|(?:share(?:d)?|joint|equal)\s+(?:the\s+)?last authors?(?:hip)?)\b|共同末位作者|共同最后作者|并列末位作者", "共同末位作者"),
    "cocorresponding": (r"\b(?:co[- ]?corresponding authors?|joint corresponding authors?|share(?:d)? corresponding authorship)\b|共同通[讯信]作者|并列通[讯信]作者", "共同通讯作者"),
    "equal": (r"\b(?:contribut(?:e|ed|ing) equally|equally contributed|made equal contributions?|equal contribution(?:s)?)\b|同等贡献|贡献相同|贡献均等", "同等贡献"),
    "corresponding": (r"\b(?:corresponding authors?|correspondence (?:should be addressed )?to)\b|通[讯信]作者", "通讯作者"),
}
_NEGATED = re.compile(r"\b(?:no|not|neither|without|unequal|except)\b|并非|未|不是|无同等", re.I)


def _doi(value):
    # The supplied identifier goes inside a quoted, single DOI search term.
    if not isinstance(value, str) or not re.fullmatch(r"10\.[0-9]{4,9}/[A-Za-z0-9._;()/:+-]{1,300}", value):
        return ""
    return records._doi(value) if not value.endswith("/") else ""


def _result(state, url="", items=None):
    return {"state":state, "url":url, "items":items or []}


def _text(elem):
    """Extract text from one allowlisted field, skipping contact elements."""
    if elem is None:
        return ""
    parts = [elem.text or ""]
    for child in elem:
        if child.tag in {"bold","italic","sup","sub","styled-content","p","surname","given-names",
                         "prefix","suffix","named-content","sc","underline","monospace"}:
            parts.append(_text(child))
        parts.append(child.tail or "")
    return " ".join(" ".join(parts).split())


def _name(author):
    for key in ("name", "string-name", "collab", "name-alternatives/name",
                "collab-alternatives/collab", "anonymous"):
        el = author.find(key)
        if el is None:
            continue
        if key == "anonymous":
            return "匿名署名"
        if el.find("surname") is not None:
            fields = ["given-names", "surname"]
            if el.get("name-style") == "eastern":
                fields.reverse()
            text = " ".join(s for s in [_text(el.find(k)) for k in ["prefix",*fields,"suffix"]] if s)
        else:
            text = _text(el)
        if text and not re.search(r"[@＠]|https?://|mailto:|[0-9]{7,}", text, re.I):
            return text[:200]
    return ""


def _roles(author, notes):
    roles = []
    conflict = False

    def add(kind, basis):
        nonlocal conflict
        if kind in ("corresponding", "cocorresponding") and author.get("corresp") == "no":
            conflict = True
            return
        if kind == "equal" and author.get("equal-contrib") == "no":
            conflict = True
            return
        pair = {"kind":kind,"basis":basis}
        if pair not in roles:
            roles.append(pair)

    if author.get("corresp") == "yes":
        add("corresponding", "contrib @corresp=yes")
    if author.get("equal-contrib") == "yes":
        add("equal", "contrib @equal-contrib=yes")
    linked = [(el,"作者内注") for el in author if el.tag in ("fn","corresp")]
    for ref in author.findall("xref"):
        typ = ref.get("ref-type","")
        if typ not in ("fn","corresp","author-notes",""):
            continue
        for rid in ref.get("rid","").split():
            el = notes.get(rid)
            if el is None:
                if typ in ("corresp","fn"):
                    conflict = True
                continue
            linked.append((el,"署名关联注释"))
    for note, basis in linked:
        tag = note.get("fn-type","")
        if note.tag == "corresp" or tag == "corresp":
            add("corresponding", basis + (" corresp" if note.tag=="corresp" else " fn-type=corresp"))
        if tag == "equal":
            add("equal", basis + " fn-type=equal")
        if tag not in ("","equal","corresp","other","custom","con"):
            continue
        text = _text(note)[:1000].casefold()
        text = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
        if _NEGATED.search(text):
            continue
        for kind, (pattern, label) in _FIELDS.items():
            if re.search(pattern, text):
                add(kind, basis+"明示"+label)
    # Collapse evidence for the same role, never merge different roles.
    by_kind = {}
    for row in roles:
        by_kind.setdefault(row["kind"], []).append(row["basis"])
    return [dict(kind=k,basis=" · ".join(v)) for k,v in by_kind.items()], conflict



class _Front:
    """Do not retain contact elements, affiliations, abstracts, body or references."""
    _omit = {"email","address","phone","fax","uri","ext-link","aff","aff-alternatives",
             "abstract","trans-abstract","funding-group","permissions","custom-meta-group"}

    def __init__(self):
        self.tree = ET.TreeBuilder()
        self.depth = self.ignore = self.count = 0

    def start(self, tag, attrs):
        self.depth += 1
        if self.depth > 96:
            raise ValueError("nesting")
        local = tag.rsplit("}",1)[-1]
        if (self.ignore or local in self._omit or
                self.depth==2 and local!="front" or
                self.depth==3 and local!="article-meta" or
                self.depth==4 and local not in {"article-id","author-notes","contrib-group","fn","fn-group","corresp"}):
            self.ignore += 1
            return
        self.count += 1
        if self.count>50000:
            raise ValueError("front matter too large")
        self.tree.start(tag, {k:v for k,v in attrs.items() if k in {
            "id","rid","pub-id-type","contrib-id-type","contrib-type","name-style","ref-type",
            "fn-type","equal-contrib","corresp"}})

    def data(self, data):
        if not self.ignore:
            self.tree.data(data)

    def end(self, tag):
        if self.ignore:
            self.ignore -= 1
        else:
            self.tree.end(tag)
        self.depth -= 1

    def close(self):
        return self.tree.close()


def parse(raw, doi, url=""):
    """Only inspect this article's front matter. No XML-provided links are opened."""
    key = _doi(doi)
    if not key:
        return _result("error")
    fallback = "https://doi.org/" + quote(key, safe="/")
    if not isinstance(raw,bytes) or not raw or len(raw)>_MAX or b"\x00" in raw:
        return _result("error",fallback)
    # Allow an external JATS doctype declaration, but never entity definitions or internal subsets.
    if re.search(br"<!\s*(?:ENTITY|ATTLIST)\b|<!DOCTYPE[^>]*\[",raw,re.I):
        return _result("error",fallback)
    try:
        root = ET.fromstring(raw.decode("utf-8-sig"), parser=ET.XMLParser(target=_Front()))
    except (UnicodeError,ET.ParseError,ValueError):
        return _result("error",fallback)
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"
        for el in root.iter():
            if el.tag.startswith(ns):
                el.tag = el.tag[len(ns):]
    metadata = root.findall("front/article-meta")
    if root.tag != "article" or len(metadata)!=1:
        return _result("error",fallback)
    meta = metadata[0]
    ids = {_doi(_text(el)) for el in meta.findall("article-id") if el.get("pub-id-type","").lower()=="doi"}
    if ids!={key}:
        return _result("error",fallback)
    pmcs = {_text(el) for el in meta.findall("article-id") if el.get("pub-id-type")=="pmcid"}
    if len(pmcs)>1:
        return _result("error",fallback)
    pid = next(iter(pmcs),"")
    trusted = _BASE + pid + "/fullTextXML" if _ID.fullmatch(pid) else ""
    if url and url!=trusted:
        return _result("error",fallback)
    source = trusted or fallback
    notes = {}
    for parent in [meta,*meta.findall("contrib-group")]:
        for path in ("author-notes/corresp","author-notes/fn","fn","corresp","fn-group/fn"):
            for el in parent.findall(path):
                id_ = el.get("id")
                if id_:
                    notes[id_] = el if id_ not in notes else None
    incomplete = False
    items = []
    for author in meta.findall("contrib-group/contrib"):
        typ = author.get("contrib-type")
        if not typ:
            incomplete = True
        if typ != "author":
            continue
        name = _name(author)
        labels = {attribution._orcid(_text(x)) for x in author.findall("contrib-id")
                  if x.get("contrib-id-type","").lower()=="orcid"}
        oid = next(iter(labels)) if len(labels)==1 else ""
        roles, conflict = _roles(author,notes)
        if conflict or not name or (labels and not oid):
            incomplete = True
        items.append(dict(name=name,position=len(items)+1,orcid=oid,roles=roles))
    return _result("partial" if incomplete else "ok" if items else "empty", source, items)


def _get(url, limit, mime):
    request = Request(url, headers={"User-Agent":"BylineScope/0.1","Accept":mime})
    with records._opener.open(request,timeout=12) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("unexpected response")
        raw = response.read(limit+1)
        if len(raw)>limit:
            raise ValueError("response too large")
        return raw


def read(doi):
    """Resolve a unique OA PMCID via Europe PMC and check the DOI again in JATS."""
    key = _doi(doi)
    if not key:
        return _result("error")
    fallback = "https://doi.org/" + quote(key, safe="/")
    params = urlencode(dict(query=f'DOI:"{key}" AND OPEN_ACCESS:Y',format="json",pageSize=8))
    try:
        result = json.loads(_get(_BASE+"search?"+params,_SEARCH,"application/json"))
        rows = result["resultList"]["result"]
        if not isinstance(rows,list) or type(result["hitCount"])!=int or result["hitCount"]<len(rows):
            raise ValueError("malformed search")
        if result["hitCount"]!=len(rows):
            return _result("partial",fallback)
        exact = [r for r in rows if _doi(r.get("doi"))==key]
        if rows and not exact:
            return _result("error",fallback)
        eligible = [r for r in exact if r.get("isOpenAccess")=="Y"]
        if not eligible:
            return _result("empty",fallback)
        codes = {r.get("pmcid") for r in eligible}
        if len(codes)!=1:
            return _result("partial",fallback)
        code = next(iter(codes))
        if not code:
            return _result("empty",fallback)
        if not isinstance(code,str) or not _ID.fullmatch(code):
            return _result("error",fallback)
        url = _BASE+code+"/fullTextXML"
        return parse(_get(url,_MAX,"application/xml"),key,url)
    except (HTTPException,OSError,TypeError,ValueError,KeyError,AttributeError,RecursionError):
        return _result("error",fallback)
