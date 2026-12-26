"""Resolve public directory entries against DBLP without automatically joining people."""
from datetime import datetime,timezone
import json,re,unicodedata
from urllib.parse import urlsplit
import attribution,bibliography,faculty,names,records

BASE="https://dblp.org/pid/"
LIMIT=600


def day():
    return datetime.now(timezone.utc).date().isoformat()


def text(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())


def page_key(value):
    try:
        url=urlsplit(faculty.safe(value))
        if not url.hostname or url.port is not None or url.path.rstrip("/")=="":return None
        return url.hostname,url.path.rstrip("/"),url.query,url.fragment
    except ValueError:
        return None


def _rows(*,pid="",oid="",name=""):
    parts=[]
    if pid:parts.append("{ BIND(<"+BASE+records._pid(pid)+"> AS ?pid) }")
    if oid:
        if attribution._orcid(oid)!=oid:raise ValueError("Invalid ORCID")
        parts.append("{ ?pid d:orcid <https://orcid.org/"+oid+"> . }")
    if name:
        parts.append("{ ?pid d:creatorName "+json.dumps(name,ensure_ascii=False)+" . }")
    if not parts:raise ValueError("Missing lookup")
    # A directory number once attached to a name need not occur in d:creatorName.
    # Query by the entire public ID as well as the name, without guessing a PID.
    query=("SELECT DISTINCT ?pid ?label ?oid ?aff ?home ?matched WHERE { "+
        " UNION ".join(parts)+" ?pid d:primaryCreatorName ?label . "
        "OPTIONAL { ?pid d:orcid ?oid } OPTIONAL { ?pid d:primaryAffiliation ?aff } "
        "OPTIONAL { ?pid d:primaryHomepage ?home } "+
        (("OPTIONAL { ?pid d:creatorName ?matched . FILTER (?matched = "+
          json.dumps(name,ensure_ascii=False)+") } ") if name else "")+
        "} LIMIT "+str(LIMIT+1))
    return bibliography.query(query)


def _group(rows):
    entries={}
    for r in rows:
        url=r.get("pid","")
        if not url.startswith(BASE):continue
        pid=url[len(BASE):]
        if not records._PID.fullmatch(pid) or not r.get("label"):continue
        item=entries.setdefault(pid,dict(pid=pid,name=r["label"],source=url,affiliations=set(),
                                         homepages=set(),orcids=set(),matched=False,invalid=False))
        if r["label"]!=item["name"]:item["invalid"]=True
        if r.get("matched"):item["matched"]=True
        if r.get("aff"):item["affiliations"].add(r["aff"])
        if r.get("home") and faculty.safe(r["home"]):item["homepages"].add(r["home"])
        if r.get("oid"):
            oid=attribution._orcid(r["oid"])
            if oid:item["orcids"].add(oid)
            else:item["invalid"]=True
    for item in entries.values():
        for k in ["affiliations","homepages","orcids"]:item[k]=sorted(item[k])
        item["affiliation"]=" · ".join(item["affiliations"])
    return list(entries.values())


def _score(item,record,limited,shared):
    oid=record["orcid"]
    links=item["orcids"]
    home=page_key(record["source"])
    same_home=bool(home and any(page_key(x)==home for x in item["homepages"]))
    org=text(record["institution"])
    same_org=bool(org and any(text(x).partition(",")[0].strip()==org for x in item["affiliations"]))
    exact=item["matched"] or text(item["name"])==text(record["name"])
    if item["invalid"] or len(links)>1:state="multiple"
    elif oid and links and oid not in links:state="conflict"
    elif oid and oid in links:
        if shared:state="shared"
        elif not exact:state="different_name"
        elif limited:state="partial"
        else:state="aligned"
    elif limited:state="partial"
    elif same_home and exact:state="homepage"
    elif same_org and exact:state="institution"
    else:state="unconfirmed"
    item.update(state=state,same_home=same_home,same_org=same_org,same_name=exact)
    return item


def candidates(line):
    if not isinstance(line,str) or not re.fullmatch("[1-9][0-9]{0,6}",line):
        raise ValueError("Invalid entry")
    with faculty.LOCK:
        row=next((r for r in faculty.load() if r["line"]==int(line)),None)
    if not row:raise ValueError("No such entry")
    name=re.sub(r" [0-9]{4}$","",row["name"])
    oid=row["orcid"]
    rows=_rows(name=name,oid=oid)
    limited=len(rows)>LIMIT
    items=_group(rows)
    shared=bool(oid and sum(oid in x["orcids"] for x in items)>1)
    for it in items:_score(it,row,limited,shared)
    order=["aligned","shared","different_name","homepage","institution","partial","unconfirmed","multiple","conflict"]
    items.sort(key=lambda a:(order.index(a["state"]),not a["same_home"],not a["same_org"],a["pid"]))
    hints=["点击前先核对 ORCID、主页、机构和作品。"]
    if limited:hints.append("数据源已达查询上限，无法确认标识唯一。")
    if len(items)>20:hints.append("可输入机构、编号或主页关键词进一步筛选。")
    return dict(mode="directory",total=len(items),items=items,limited=limited,hints=hints,
                edition=faculty.REF,checked=day())


def identifier(raw):
    if not isinstance(raw,str):return None
    s=raw.strip()
    oid=attribution._orcid(s)
    if oid:return {"oid":oid}
    pid=re.fullmatch(r"(?:(?:https://(?:www\.)?dblp\.org/pid/)|(?:[Dd][Bb][Ll][Pp][ :]+))?([A-Za-z0-9-]{1,12}/[A-Za-z0-9_-]{1,100})(?:\.html)?",s)
    if pid:return {"pid":records._pid(pid[1])}
    return None


def search(raw):
    key=identifier(raw)
    if not key:
        if isinstance(raw,str) and re.fullmatch(r".+ [0-9]{4}",raw.strip()):
            whole=raw.strip()
            result=names.search(whole[:-5])
            result.setdefault("hints",[]).append("姓名末尾含四位编号，按基础署名检索。编号未用于绑定身份，可从地区目录查原记录。")
            return result
        return names.search(raw)
    rows=_rows(**key)
    items=_group(rows)
    if "oid" in key:items=[r for r in items if key["oid"] in r["orcids"]]
    if "pid" in key:items=[r for r in items if r["pid"]==key["pid"]]
    hints=["仅显示 DBLP 中直接关联该标识的档案。"]
    if len(items)>1 or len(rows)>LIMIT:hints.append("关联有多项或查询不完整，需分别核对。")
    return dict(mode="identifier",total=len(items),hints=hints,items=items,checked=day())


def history(pid):
    import public_history
    pid=records._pid(pid)
    rows=_rows(pid=pid)
    people=_group(rows)
    base=dict(pid=pid,checked=day(),source=BASE+pid,orcids=[],homepages=[],items=[],state="unknown")
    if len(rows)>LIMIT or len(people)!=1 or people[0]["pid"]!=pid or people[0]["invalid"]:
        return dict(base,state="unavailable")
    p=people[0]
    base.update(name=p["name"],orcids=p["orcids"],homepages=p["homepages"])
    if not p["orcids"]:return base
    if len(p["orcids"])!=1:return dict(base,state="multiple")
    oid=p["orcids"][0]
    # Require an unambiguous reverse link before importing a public CV.
    related=_rows(oid=oid)
    owners=_group(related)
    if (len(related)>LIMIT or len(owners)!=1 or owners[0]["pid"]!=pid
            or owners[0]["orcids"]!=[oid] or owners[0]["invalid"]):
        return dict(base,state="shared")
    cv=public_history.read(oid)
    if cv.get("oid")!=oid:return dict(base,state="unavailable")
    return dict(base,items=cv["items"],state=cv["state"],profile=cv["source"])
