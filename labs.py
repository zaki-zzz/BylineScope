"""Look up ROR v2 organizations and trace their DBLP institution edges.

See https://ror.readme.io/docs/api-filtering and https://ror.readme.io/docs/identifier.
An affiliation is a source-linked lead, not proof of current employment.
"""
import http.client
import json
import re
import time
import threading
import unicodedata
from urllib.parse import urlencode
from urllib.error import HTTPError

import bibliography
import records
import regions

TYPES = ("education", "government", "facility", "company", "nonprofit", "healthcare",
         "archive", "funder", "other")
_API = "https://api.ror.org/v2/organizations"
_PREFIX = "https://ror.org/"
_CHINA = ("CN", "HK", "MO", "TW")
_REGIONS = {"HK":"香港特别行政区", "MO":"澳门特别行政区", "TW":"台湾省"}
_ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
_FAILURE = (ValueError, RuntimeError, TypeError, AttributeError, KeyError, OSError, http.client.HTTPException)
_GATE = threading.Lock()
_next = 0.0
_COUNT = 32
# Query translations only. The displayed organization name always comes from ROR.
_TRANSLATIONS = {
    "微软亚洲研究院": "Microsoft Research Asia", "华为": "Huawei", "腾讯": "Tencent",
    "阿里巴巴": "Alibaba", "百度": "Baidu", "英伟达": "NVIDIA", "英特尔": "Intel",
    "微软": "Microsoft", "微软研究院": "Microsoft Research", "谷歌": "Google",
    "谷歌深度思维": "Google DeepMind", "法国国家信息与自动化研究所": "Inria",
    "日本理化学研究所": "RIKEN", "马普信息学研究所": "Max Planck Institute for Informatics",
    "橡树岭国家实验室": "Oak Ridge National Laboratory", "加拿大国家研究委员会": "National Research Council Canada",
    "澳大利亚联邦科学与工业研究组织": "CSIRO", "艾伦图灵研究所": "The Alan Turing Institute",
}


def _request(url):
    """No credentials, redirects or retries. Space calls across concurrent tabs."""
    global _next
    with _GATE:
        delay = _next - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        _next = time.monotonic() + 0.65
    return json.loads(records._read(url, 3 << 20))


def _id(identifier):
    if not isinstance(identifier, str):
        raise ValueError("Expected ROR ID")
    key = identifier.removeprefix(_PREFIX)
    if not re.fullmatch(r"0[0-9a-hjkmnp-tv-z]{6}[0-9]{2}", key):
        raise ValueError("Invalid ROR ID")
    value = 0
    for ch in key[:-2]:
        value = value * 32 + _ALPHABET.index(ch)
    if int(key[-2:]) != 98 - (value * 100) % 97:
        raise ValueError("Invalid ROR checksum")
    return key


def _clean(s):
    return " ".join(s.split())[:240] if isinstance(s, str) else ""


def _params(raw):
    if not isinstance(raw, str) or len(raw) > 768:
        raise ValueError("Expected JSON query")
    values = json.loads(raw)
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError("Expected keyword, country code, type, page")
    text, country, kind, page = values
    if not all(isinstance(x,str) and x.isprintable() for x in values[:3]):
        raise ValueError("Invalid query fields")
    text = unicodedata.normalize("NFKC", text.strip())
    country, kind = country.upper(), kind.lower()
    if len(text) > 100 or (text and (not any(c.isalnum() for c in text) or
                                      not re.fullmatch(r"[\w\s,.'&’()+/·-]+",text))):
        raise ValueError("Invalid keyword")
    if country and not re.fullmatch(r"[A-Z]{2}",country):
        raise ValueError("Invalid country code")
    if kind and kind not in TYPES:
        raise ValueError("Invalid institution type")
    if type(page) is not int or not 0 <= page < 500:
        raise ValueError("Invalid ROR page")
    params = {"page":page+1}
    if text:
        text = _TRANSLATIONS.get(text,text)
        params["query"] = re.sub(r"([()+/-])", r"\\\1", text)
    countries = _CHINA if country=="CN" else (country,) if country else ()
    filters = ["country.country_code:"+c for c in countries]
    if kind:
        filters.append("types:"+kind)
    if filters:
        params["filter"] = ",".join(filters)
    return _API+"?"+urlencode(params), countries, kind, page


def _org(row, countries=(), kind=""):
    if row.get("status") != "active":
        return None
    identifier = _id(row["id"])
    names = row["names"]
    name = next((_clean(x["value"]) for x in names if "ror_display" in x["types"]), "")
    zh = next((_clean(x["value"]) for x in names
               if (x.get("lang") or "").split("-")[0]=="zh" and "label" in x["types"]), "")
    types = [x for x in row["types"] if x in TYPES]
    if not name or (kind and kind not in types):
        return None
    for location in row["locations"]:
        place = location["geonames_details"]
        country = place.get("country_code","")
        if not re.fullmatch("[A-Z]{2}",country) or (countries and country not in countries):
            continue
        state = _clean(place.get("country_subdivision_name"))
        if country in _REGIONS:
            state = _REGIONS[country]
        elif country == "CN":
            state = regions._BY_STATE.get(state, state)
        return dict(id=identifier, name=name, zh=zh, country=country, city=_clean(place.get("name")),
                    province=state, types=types, source=_PREFIX+identifier)
    return None


def _availability(items):
    """Single page probe. No per-organization requests or fuzzy institution joins."""
    if not items:
        return
    values = " ".join("<" + org["source"] + ">" for org in items)
    query = ("SELECT DISTINCT ?ror WHERE { VALUES ?ror { " + values +
             " } ?inst d:ror ?ror . FILTER EXISTS { ?inst d:affiliates ?some } } LIMIT 21")
    try:
        linked = {row["ror"] for row in bibliography.query(query)}
    except _FAILURE:
        return
    for org in items:
        org["linked"] = org["source"] in linked


def search(raw):
    """JSON [keyword, country code, type, page]. ROR pages have 20 results."""
    url, countries, kind, page = _params(raw)
    result = dict(items=[], total=0, state="error", partial=True, source=url, page=page,
                  page_size=20, note="ROR 查询未完成，请稍后再试。")
    try:
        data = _request(url)
        total, rows = data["number_of_results"], data["items"]
        if type(total) is not int or total < 0 or not isinstance(rows,list) or len(rows)>20:
            return result
        items = {}
        for row in rows:
            try:
                value = _org(row,countries,kind)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            if value:
                items[value["id"]] = value
        _availability(list(items.values()))
        note = "ROR 搜索可返回相近机构，请核对名称和地区。地点为机构登记地。"
        translated = _TRANSLATIONS.get(json.loads(raw)[0].strip())
        if translated:
            note += " 本次检索词为 " + translated + "。"
        if not items:
            note = "本页没有符合条件且能核实地点的机构。可尝试官方英文名。"
        elif total>10000:
            note += "ROR 最多提供前 10,000 项，请进一步筛选。"
        return dict(result, total=total, items=list(items.values()), state="ok" if items else "empty",
                    partial=total>len(items) or len(rows)!=len(items), note=note)
    except HTTPError as exc:
        if exc.code == 429:
            result["note"] = "ROR 暂时限流，请稍后再试。"
    except _FAILURE:
        pass
    return result


def _institution(key):
    rows = bibliography.query(
        "SELECT DISTINCT ?inst ?label ?alias WHERE { ?inst d:ror <" + _PREFIX + key +
        "> ; d:primaryInstitutionName ?label . OPTIONAL { ?inst d:institutionName ?alias } } LIMIT 128")
    if not rows:
        return None
    ids = {r["inst"] for r in rows}
    if len(ids)!=1:
        raise ValueError("Ambiguous DBLP institution")
    inst = ids.pop()
    if not re.fullmatch(r"https://dblp\.org/inst/[0-9]+/[0-9]+",inst):
        raise ValueError("Invalid DBLP institution")
    labels = {_clean(row.get(k)).casefold() for row in rows for k in ("alias","label")} - {""}
    return inst, labels


def _candidates(inst, signatures):
    if signatures:
        # The paper URL traces exactly which byline supplied this relationship.
        edge = ("?sig a d:AuthorSignature ; d:signatureInstitution <"+inst+
                "> ; d:signatureCreator ?pid ; d:signaturePublication ?pub .")
        fields = "?pid ?pub"
        extra = ""
    else:
        edge = "<"+inst+"> d:affiliates ?pid ."
        fields = "?pid"
        extra = " OPTIONAL { ?pid d:affiliation ?aff } "
    return bibliography.query(
        "SELECT ?pid ?name ?alias ?aff ?pub WHERE { { SELECT DISTINCT "+fields+
        " WHERE { "+edge+" } LIMIT 100 } ?pid d:primaryCreatorName ?name . " +
        " OPTIONAL { ?pid d:creatorName ?alias } "+extra+" } LIMIT 500")


def _authors(org, inst, labels, signatures):
    found = {}
    for row in _candidates(inst, signatures):
        url = row.get("pid","")
        if not isinstance(url,str) or not url.startswith("https://dblp.org/pid/"):
            continue
        try:
            pid = records._pid(url.removeprefix("https://dblp.org/pid/"))
        except ValueError:
            continue
        name = _clean(row.get("name"))
        if not name:
            continue
        aff, pub = "", ""
        if signatures:
            pub = row.get("pub", "")
            if not re.fullmatch(r"https://dblp\.org/rec/[a-zA-Z0-9._+:/-]+",pub) or ".." in pub:
                continue
        else:
            # The profile may list several unrelated employers. Show only an
            # exact organization label within a comma-delimited statement.
            raw = _clean(row.get("aff"))
            if "@" not in raw and (raw.casefold() in labels or
                    any(part.strip().casefold() in labels for part in raw.split(","))):
                aff = raw
        person = found.setdefault(pid,dict(
            pid=pid,name=name,aliases=[],affiliation=aff,institution=org["name"],
            country=org["country"],province=org["province"],city=org["city"],
            source=url+".html",location_source=org["source"],institution_url=inst,
            paper_url=pub,kind="DBLP 论文署名关联" if signatures else "DBLP 机构关联作者"))
        if aff and not person["affiliation"]:
            person["affiliation"] = aff
        alias = _clean(row.get("alias"))
        if alias and alias!=name and alias not in person["aliases"] and len(person["aliases"])<6:
            person["aliases"].append(alias)
    return sorted(found.values(),key=lambda r:not r["affiliation"])[:_COUNT]


def people(identifier):
    key = _id(identifier)
    result = dict(items=[], state="error", source=_PREFIX+key, partial=True,
                  note="未完成 ROR 与 DBLP 交叉查询，请稍后再试。")
    try:
        org = _org(_request(_API+"/"+key))
        if not org or org["id"]!=key:
            return dict(result,note="机构记录未核实，可能已合并、停用或缺少地点。")
        result["organization"] = org
        resolved = _institution(key)
        if resolved is None:
            return dict(result,state="empty",note="DBLP 未返回此 ROR 编号对应的机构。")
        inst, labels = resolved
        result["institution_url"] = inst
        items = _authors(org,inst,labels,False)
        if not items:
            items = _authors(org,inst,labels,True)
        if not items:
            return dict(result,state="empty",note="DBLP 已列此机构，本次未获取可核实的作者关联。")
        return dict(result,state="ok",items=items,
                    note="按 ROR 编号关联 DBLP，最多展示 32 名作者。机构登记地不等于个人工作地，关联可能来自历史记录，职称与现职待核。")
    except HTTPError as exc:
        if exc.code==429:
            result["note"]="数据源暂时限流，请稍后再试。"
    except _FAILURE:
        pass
    return result
