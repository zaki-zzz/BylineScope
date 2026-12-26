"""Discover DBLP-linked authors through institution locations, not names or citizenship.

Schema: https://blog.dblp.org/2026/09/21/institutions-as-first-class-citizens-introducing-affiliations-in-dblp/
Two bounded SPARQL requests. A person–institution edge does not establish a job title.
"""
import http.client
import json
import re
import unicodedata

import bibliography
import records

_SOURCE = "https://sparql.dblp.org/"
_CN = "People's Republic of China"
_COUNTRIES = {
    "中国": _CN, "美国": "United States of America", "英国": "United Kingdom",
    "新加坡": "Singapore", "加拿大": "Canada", "澳大利亚": "Australia",
    "日本": "Japan", "韩国": "South Korea", "德国": "Germany", "法国": "France",
    "瑞士": "Switzerland", "荷兰": "Netherlands", "瑞典": "Sweden", "意大利": "Italy",
    "西班牙": "Spain", "葡萄牙": "Portugal", "芬兰": "Finland", "爱尔兰": "Republic of Ireland",
    "挪威": "Norway", "丹麦": "Denmark", "印度": "India", "马来西亚": "Malaysia",
    "新西兰": "New Zealand", "奥地利": "Austria", "比利时": "Belgium", "俄罗斯": "Russian Federation",
    "阿联酋": "United Arab Emirates", "沙特阿拉伯": "Saudi Arabia", "以色列": "Israel",
    "巴西": "Brazil", "南非": "South Africa", "泰国": "Thailand", "波兰": "Poland",
}
_STATES = {
    "北京市": "Beijing", "天津市": "Tianjin", "河北省": "Hebei", "山西省": "Shanxi",
    "内蒙古自治区": "Inner Mongolia", "辽宁省": "Liaoning", "吉林省": "Jilin",
    "黑龙江省": "Heilongjiang", "上海市": "Shanghai", "江苏省": "Jiangsu", "浙江省": "Zhejiang",
    "安徽省": "Anhui", "福建省": "Fujian", "江西省": "Jiangxi", "山东省": "Shandong",
    "河南省": "Henan", "湖北省": "Hubei", "湖南省": "Hunan", "广东省": "Guangdong",
    "广西壮族自治区": "Guangxi", "海南省": "Hainan", "重庆市": "Chongqing",
    "四川省": "Sichuan", "贵州省": "Guizhou", "云南省": "Yunnan", "西藏自治区": "Tibet",
    "陕西省": "Shaanxi", "甘肃省": "Gansu", "青海省": "Qinghai", "宁夏回族自治区": "Ningxia",
    "新疆维吾尔自治区": "Xinjiang",
}
# DBLP stores these as countryName, with finer subdivisions in stateName.
_REGIONS = {"中国香港": "Hong Kong", "中国澳门": "Macao", "中国台湾": "Taiwan"}
_BY_STATE = {v: k for k, v in _STATES.items()}
_BY_REGION = {v: k for k, v in _REGIONS.items()}
_SCHOOLS = 8
_MAX = 32
_SYNONYMS = {
    "北大": "Peking University", "清华": "Tsinghua University", "清华大学": "Tsinghua University",
    "北京大学": "Peking University", "浙大": "Zhejiang University", "上交": "Shanghai Jiao Tong University",
    "中科大": "University of Science and Technology of China", "华科": "Huazhong University of Science",
    "斯坦福": "Stanford University", "斯坦福大学": "Stanford University",
    "哈佛大学": "Harvard University", "麻省理工学院": "Massachusetts Institute of Technology",
    "牛津大学": "University of Oxford", "剑桥大学": "University of Cambridge",
    "新加坡国立大学": "National University of Singapore", "南洋理工大学": "Nanyang Technological University",
    "港大": "University of Hong Kong", "港中文": "Chinese University of Hong Kong",
    "港科大": "Hong Kong University of Science and Technology",
    "mit": "Massachusetts Institute of Technology", "nus": "National University of Singapore",
}


def options():
    """Chinese labels mapped to available province selectors. Empty list = country only."""
    return {country: [*_STATES, *_REGIONS] if country == "中国" else [] for country in _COUNTRIES}


def _parse(raw):
    if not isinstance(raw, str) or raw.count("|") != 2 or len(raw) > 140 or not raw.isprintable():
        raise ValueError("Expected country|province|institution")
    country, province, term = (s.strip() for s in raw.split("|"))
    if country not in _COUNTRIES or (province and province not in options()[country]):
        raise ValueError("Unsupported location")
    term = unicodedata.normalize("NFKC", term).casefold()
    if len(term) > 80 or (term and (not any(t.isalnum() for t in term) or
                                   not re.fullmatch(r"[\w '&.,()\-·]+", term))):
        raise ValueError("Invalid school keyword")
    return country, province, _SYNONYMS.get(term, term).casefold()


def _zones(country, province):
    if country != "中国":
        return [_COUNTRIES[country]]
    if province in _REGIONS:
        return [_REGIONS[province]]
    return [_CN] if province else [_CN, *_REGIONS.values()]


def _schools(country, province, term):
    zones = _zones(country, province)
    countries = " ".join(map(json.dumps, zones))
    state = "OPTIONAL { ?loc d:stateName ?state }"
    if province in _STATES:
        state = "VALUES ?state { " + json.dumps(_STATES[province]) + " } ?loc d:stateName ?state ."
    keyword = ""
    if term:
        keyword = ("?inst d:institutionName ?label . FILTER(CONTAINS(LCASE(STR(?label)), "
                   + json.dumps(term, ensure_ascii=False) + ")) ")
    query = (
        "SELECT DISTINCT ?inst ?school ?country ?state ?city ?ror WHERE { "
        "VALUES ?country { " + countries + " } ?loc d:countryName ?country . " + state +
        " ?inst d:hasLocation ?loc ; d:primaryInstitutionName ?school . " + keyword +
        'FILTER(REGEX(STR(?school),"universi|institute of technology|polytechnic|college|'
        'universit|universid|hochschule|école|academy of sciences|大学|學院","i")) '
        "FILTER EXISTS { ?inst d:affiliates ?some } OPTIONAL { ?loc d:cityName ?city } OPTIONAL { ?inst d:ror ?ror } } LIMIT 48")
    found = {}
    for row in bibliography.query(query):
        inst = row["inst"]
        if not re.fullmatch(r"https://dblp\.org/inst/[0-9]+/[0-9]+", inst):
            continue
        zone = row.get("country")
        name = row.get("school", "").strip()
        if zone not in zones or not name:
            continue
        region = _BY_REGION.get(zone, "")
        if zone == _CN:
            region = _BY_STATE.get(row.get("state"), "")
            if not region:
                continue
        if province and region != province:
            continue
        ror = row.get("ror", "")
        source = ror if re.fullmatch(r"https://ror\.org/0[a-z0-9]{8}", ror) else inst
        found.setdefault(inst, dict(country=country, province=region, institution=name,
                                    location_source=source, institution_url=inst, city=row.get("city", "")))
    return dict(list(found.items())[:_SCHOOLS])


def _people(schools):
    # Take a small, balanced sample from each linked institution. Only validated
    # DBLP institution IRIs from the first response are interpolated here.
    limit = (_MAX + len(schools) - 1) // len(schools)
    parts = ["{ SELECT ?inst ?pid ?aff WHERE { VALUES ?inst { <" + inst +
             "> } ?inst d:affiliates ?pid ; d:primaryInstitutionName ?school . "
             "?pid d:primaryAffiliation ?aff . FILTER(STRSTARTS(STR(?aff), STR(?school))) "
             "} LIMIT " + str(limit*2) + " }" for inst in schools]
    query = ("SELECT ?inst ?pid ?name ?alias ?aff WHERE { " + " UNION ".join(parts) +
             " ?pid d:primaryCreatorName ?name . OPTIONAL { ?pid d:creatorName ?alias } } LIMIT 256")
    groups = {i: {} for i in schools}
    for row in bibliography.query(query):
        inst = row["inst"]
        identifier = row.get("pid", "")
        if inst not in schools or not identifier.startswith("https://dblp.org/pid/"):
            continue
        try:
            pid = records._pid(identifier.removeprefix("https://dblp.org/pid/"))
        except ValueError:
            continue
        name = row.get("name", "").strip()
        aff = row.get("aff", "")
        school = schools[inst]
        prefix = school["institution"]
        if not name or not (aff == prefix or aff.startswith(prefix + ",")):
            continue
        # A multi-campus institution's primary location can differ from the
        # affiliation. Require province or city corroboration in mainland China.
        if school["province"] in _STATES:
            places = [school["city"], _STATES[school["province"]]]
            parts = {s.strip().casefold() for s in aff[len(prefix):].split(",")}
            if not any(p and p.casefold() in parts for p in places):
                continue
        cs = re.search(r"\b(comput(er|ing)|data science|software|artificial intelligence|informatics|machine learning)\b",
                       aff[len(prefix):], re.I)
        person = groups[inst].setdefault(pid, dict(
            **schools[inst], pid=pid, name=name, aliases=[], source=identifier + ".html",
            kind="DBLP 计算机相关院系线索" if cs else "DBLP 机构关联作者"))
        alias = row.get("alias", "").strip()
        if alias and alias != name and alias not in person["aliases"] and len(person["aliases"]) < 6:
            person["aliases"].append(alias)
    # Preserve distinct affiliations; never merge authors by display name.
    batches = [sorted(group.values(), key=lambda p: "院系" not in p["kind"]) for group in groups.values()]
    return [group[i] for i in range(limit) for group in batches if i < len(group)][:_MAX]


def lookup(raw):
    """country|province|school keyword. Every successful result is a sample."""
    country, province, term = _parse(raw)
    result = dict(state="error", partial=True, items=[], source=_SOURCE,
                  note="DBLP 机构或作者查询未完成，请稍后重试。")
    try:
        schools = _schools(country, province, term)
        people = _people(schools) if schools else []
    except (ValueError, KeyError, TypeError, RuntimeError, OSError, http.client.HTTPException, AttributeError):
        return result
    if not people:
        return dict(result, state="empty", note="本次未找到有明确地点和作者关联的机构。可尝试学校英文名或放宽地区。")
    return dict(result, state="ok", items=people,
                note="按 DBLP 机构地点和主要关联取样，最多 8 所、32 条。院系提示按关键词生成，职称与现职待核。地点不代表国籍。")
