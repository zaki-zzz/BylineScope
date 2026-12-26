"""Look up 1-based DBLP author order in a single graph query per page."""
import re
from urllib.parse import quote_plus

import bibliography
import citations
import records


_SCHEMA = "https://dblp.org/rdf/schema#"
_PID = "https://dblp.org/pid/"
_LIMIT = 4096
# numberOfCreators includes editors. Fetch the role on each signature before
# interpreting it as the author count. See https://dblp.org/rdf/docu/
_QUERY = """SELECT DISTINCT ?pub ?n ?s ?i ?pid ?name ?canonical ?role ?kind ?doi WHERE {
 VALUES ?pub { %s }
 ?pub d:numberOfCreators ?n ; d:hasSignature ?s .
 ?s a ?role ; d:signatureOrdinal ?i ; d:signatureDblpName ?name ; d:signatureCreator ?pid .
 VALUES ?role { d:AuthorSignature d:EditorSignature }
 ?pid a ?kind .
 VALUES ?kind { d:Person d:Group d:AmbiguousCreator }
 OPTIONAL { ?pid d:primaryCreatorName ?canonical }
 OPTIONAL { ?pub d:doi ?doi }
} LIMIT """ + str(_LIMIT + 1)


def _batches(keys):
    # bibliography.query uses HTTP GET. Keep even long keys within a typical
    # 8 KiB request line while handling a normal 40-paper page in one trip.
    group, size = {}, 0
    for key in dict.fromkeys(keys):
        iri = "<" + citations._BASE + key + ">"
        width = len(quote_plus(iri)) + 1
        if size + width > 6400:
            yield group
            group, size = {}, 0
        group[key] = iri
        size += width
    yield group


def _empty(key, state, reason):
    return dict(key=key, state=state, positions=[], count=0, authors=[], doi="",
                url=citations._BASE + key, reason=reason)


def _item(key, pid, rows):
    if not rows:
        return _empty(key, "missing", "DBLP 未返回该作品的署名。")
    out = _empty(key, "partial", "DBLP 署名字段不完整。")
    dois = {records._doi(r["doi"].removeprefix("https://doi.org/"))
            for r in rows if r.get("doi")}
    if len(dois) == 1:
        out["doi"] = dois.pop()
    roles = {r["role"] for r in rows}
    if roles == {_SCHEMA + "EditorSignature"}:
        out.update(state="missing", reason="仅有编者署名，没有作者序位。")
        return out
    if roles != {_SCHEMA + "AuthorSignature"}:
        out["reason"] = "署名角色混合，无法确认作者总数。"
        return out
    counts = {int(r["n"]) for r in rows}
    if len(counts) != 1 or not 1 <= (n := counts.pop()) <= _LIMIT:
        out["reason"] = "DBLP 署名总数冲突或超出查询上限。"
        return out
    slots, signatures, kinds = {}, {}, {}
    for r in rows:
        pos, signature = int(r["i"]), r["s"]
        if not 1 <= pos <= n or not signature or not r["pid"].startswith(_PID):
            return out
        creator = records._pid(r["pid"][len(_PID):])
        kind = r["kind"]
        name = citations._clean(r["name"])
        if kind == _SCHEMA + "Person" and name != citations._clean(r.get("canonical")):
            name = re.sub(r" [0-9]{4}$", "", name)
        if not name:
            return out
        # A DOI join can repeat one signature. A different signature using
        # the same ordinal (even for the same PID) is a real conflict.
        slot = (signature, creator, name, kind)
        if (slots.setdefault(pos, slot) != slot or
                signatures.setdefault(signature, pos) != pos):
            out["reason"] = "同一署名或序位对应多条冲突记录。"
            return out
        kinds[creator] = kind
    if len(slots) != n:
        out["reason"] = "返回的署名序位与总数不符。"
        return out
    out["authors"] = [dict(position=i, pid=slots[i][1], name=slots[i][2])
                      for i in range(1, n + 1)]
    out["count"] = n
    if len(kinds) != n:
        out["reason"] = "同一 PID 出现在多个署名位置，请核对原文。"
    elif pid not in kinds:
        out.update(state="missing", reason="作者署名中未找到该 PID。")
    elif kinds[pid] != _SCHEMA + "Person":
        out["reason"] = "该 PID 为团体或身份未明确，无法确认个人序位。"
    else:
        reason = "已按 DBLP 署名和 PID 核实。"
        if _SCHEMA + "Group" in kinds.values():
            reason = "已按 DBLP 署名和 PID 核实，团体按一个署名计。"
        out.update(state="ok", positions=[i for i, slot in slots.items() if slot[1] == pid],
                   reason=reason)
    return out


def lookup(req):
    """Preserve request order. Only complete, unique personal matches are ok."""
    if not isinstance(req, dict):
        raise ValueError("Expected an object")
    pid = records._pid(req.get("pid"))
    keys = req.get("keys")
    if not isinstance(keys, list) or not 1 <= len(keys) <= 40:
        raise ValueError("Expected one to forty DBLP keys")
    if not all(citations._valid({"key": k}) for k in keys):
        raise ValueError("Invalid DBLP key")
    result = {}
    for group in _batches(keys):
        by_pub = {citations._BASE + k: [] for k in group}
        try:
            rows = bibliography.query(_QUERY % " ".join(group.values()))
            if len(rows) > _LIMIT:
                for k in group:
                    result[k] = _empty(k, "partial", "署名条数超限，请缩小查询范围。")
                continue
            for row in rows:
                by_pub[row["pub"]].append(row)
        except citations._ERRORS:
            for k in group:
                result[k] = _empty(k, "error", "DBLP 查询失败或返回异常，请重试。")
            continue
        for k in group:
            try:
                result[k] = _item(k, pid, by_pub[citations._BASE + k])
            except (ValueError, KeyError, AttributeError, TypeError):
                result[k] = _empty(k, "partial", "DBLP 署名字段缺失或无效。")
    items = [result[k] for k in keys]
    return dict(items=items, total=len(items), matched=sum(r["state"] == "ok" for r in items))
