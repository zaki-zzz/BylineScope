"""Discover candidates by exact public name variants, keeping distinct DBLP PIDs."""

from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import re
import sys
import urllib.parse

import records


_HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U000323af]")
_PID_URL = "https://dblp.org/pid/"
_DBLP = "https://sparql.dblp.org/sparql"
_WIKI = "https://query.wikidata.org/sparql"
_ERRORS = (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError)


def _variants(name):
    """Windows supplies traditional/simplified search variants. No surname guesses."""
    if re.fullmatch(r"[\u3400-\u9fff ]+", name):
        name = name.replace(" ", "")
    choices = [name]
    if sys.platform == "win32":
        import ctypes

        for flag in (0x04000000, 0x02000000):  # Traditional, simplified Chinese
            output = ctypes.create_unicode_buffer(4 * len(name) + 1)
            if ctypes.windll.kernel32.LCMapStringW(0x0804, flag, name, -1, output, len(output)):
                choices.append(output.value)
    return list(dict.fromkeys(choices))


def _rows(endpoint, query):
    url = endpoint + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    rows = json.loads(records._read(url, 512 << 10))["results"]["bindings"]
    if not isinstance(rows, list):
        raise ValueError("Invalid name search")
    return [{k: v["value"] for k, v in row.items()} for row in rows]


def _literal(value):
    # Escaped RDF string literal. Never interpolate a raw user query in SPARQL.
    return json.dumps(value, ensure_ascii=False)


def _direct(choices):
    values = " ".join(map(_literal, choices))
    rows = _rows(_DBLP, """
        PREFIX d: <https://dblp.org/rdf/schema#>
        SELECT ?person ?alias ?display ?org WHERE {
          VALUES ?alias { """ + values + """ }
          ?person a d:Person; d:creatorName ?alias; d:primaryCreatorName ?display .
          OPTIONAL { ?person d:affiliation ?org }
        } LIMIT 160""")
    items = {}
    for row in rows:
        uri = row["person"]
        if not uri.startswith(_PID_URL) or row["alias"] not in choices:
            continue
        pid = uri.removeprefix(_PID_URL)
        if not records._PID.fullmatch(pid) or not row["display"]:
            continue
        item = items.setdefault(pid, dict(pid=pid, name=row["display"], source=uri,
                                         via="DBLP 署名 · " + row["alias"], orgs=[]))
        if row.get("org") and row["org"] not in item["orgs"]:
            item["orgs"].append(row["org"])
    for item in items.values():
        item["affiliation"] = " · ".join(item.pop("orgs"))
    return items, len(rows) == 160


def _linked(choices):
    values = " ".join(_literal(x)+"@"+lang for x in choices for lang in ("zh", "zh-hans", "zh-hant"))
    rows = _rows(_WIKI, """
        SELECT DISTINCT ?entity ?alias ?pid ?display WHERE {
          VALUES ?alias { """ + values + """ }
          VALUES ?label { rdfs:label skos:altLabel }
          ?entity ?label ?alias; wdt:P31 wd:Q5; wdt:P2456 ?pid .
          OPTIONAL { ?entity rdfs:label ?display . FILTER (LANG(?display)="en") }
        } LIMIT 40""")
    items = {}
    for row in rows:
        match = re.fullmatch(r"https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)", row["entity"])
        pid = row["pid"]
        if not match or not records._PID.fullmatch(pid) or row["alias"] not in choices:
            continue
        items.setdefault(pid, dict(
            pid=pid, name=row.get("display") or row["alias"], affiliation="",
            via="Wikidata 署名 · " + row["alias"] + " · P2456",
            source="https://www.wikidata.org/wiki/" + match[1]))
    return items, len(rows) == 40


def search(name):
    """Keep the DBLP prefix API for international names; never select a PID automatically."""
    if not isinstance(name, str) or not _HAN.search(name):
        try:
            return records.search(name)
        except RuntimeError:
            choices = [name.strip()]
            if choices[0].islower():
                choices.append(choices[0].title())
            try:
                candidates, limited = _direct(choices)
            except _ERRORS as exc:
                raise RuntimeError("Author search unavailable") from exc
            mode = "exact"
            hints = ["DBLP 前缀检索暂不可用，已按完整署名查 DBLP 图谱。"]
    else:
        if (not name.isprintable() or not 1 <= len(name.strip()) <= 110
                or any(c in name for c in "/\\:#?&|=*%")):
            raise ValueError("Enter an author name")
        mode = "han"
        choices = _variants(name.strip())
        hints = ["中文名按公开署名和别名匹配，可能遗漏只登记了外文名的作者。"]
        candidates, limited, failures = {}, False, 0
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [("DBLP", pool.submit(_direct, choices)),
                     ("Wikidata", pool.submit(_linked, choices))]
            for label, future in tasks:
                try:
                    items, cut = future.result()
                except _ERRORS:
                    failures += 1
                    hints.append(label + " 暂不可用。")
                    continue
                for pid, item in items.items():
                    candidates.setdefault(pid, item)
                limited |= cut
        if failures == 2:
            raise RuntimeError("Author search unavailable")
        if not candidates:
            hints.append("请试用论文中的英文署名或拼音。")
    if limited:
        hints.append("来源返回的记录已达上限，数量只统计本次取得的不同 PID。")
    if len(candidates) > 20:
        hints.append("结果较多，仅展示前 20 个候选。")
    return dict(mode=mode, hints=hints, total=len(candidates), items=list(candidates.values())[:20])
