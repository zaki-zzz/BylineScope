"""Keep catalog order, secondary metadata and explicit publication notes separate."""
from collections import defaultdict
from datetime import datetime,timezone
import http.client,json,re
import bibliography,influence,records

PREFIX="https://dblp.org/rec/"
CAP=12000


def positions(pid):
    pid=records._pid(pid)
    who="<https://dblp.org/pid/"+pid+">"
    q=("SELECT DISTINCT ?pub ?slot ?cnt ?name WHERE { ?pub d:authoredBy "+who+
       " ; d:hasSignature ?s ; d:numberOfCreators ?cnt . ?s a d:AuthorSignature ; d:signatureCreator "+
       who+" ; d:signatureOrdinal ?slot ; d:signatureDblpName ?name . "+who+" a d:Person . "
       "FILTER NOT EXISTS { ?pub d:hasSignature ?e . ?e a d:EditorSignature } } LIMIT "+str(CAP+1))
    return summarize(pid,bibliography.query(q))


def summarize(pid,rows):
    items=defaultdict(set)
    errors=set()
    for row in rows[:CAP]:
        url=row.get("pub","")
        if not url.startswith(PREFIX):continue
        key=url[len(PREFIX):]
        n,pos=row.get("cnt",""),row.get("slot","")
        name=row.get("name","")
        if not (re.fullmatch("[1-9][0-9]{0,5}",n) and re.fullmatch("[1-9][0-9]{0,5}",pos)
                and int(pos)<=int(n) and name):
            errors.add(key)
            continue
        items[key].add((int(n),int(pos),name))
    out={}
    for key,values in items.items():
        if key in errors or len(values)!=1:continue
        n,pos,name=values.pop()
        out[key]=dict(count=n,position=pos,name=name)
    return dict(pid=pid,items=out,partial=len(rows)>CAP,checked=datetime.now(timezone.utc).date().isoformat())


def corresponding(dois):
    """Return flagged work bylines only. No fallback to first or last author."""
    out={doi:dict(state="unsupported",url="",items=[]) for doi in dois}
    for batch in influence._batches(dois):
        try:
            data=influence._request(batch,fields="id,doi,authorships",size=10<<20)
        except (ValueError,OSError,http.client.HTTPException,RuntimeError,KeyError,TypeError,AttributeError):
            for doi in batch:out[doi]=dict(state="error",url="",items=[])
            break
        for doi in batch:out[doi]["state"]="empty"
        seen=set()
        for work in data:
            if not isinstance(work,dict):continue
            doi=records._doi(str(work.get("doi")).lower().removeprefix("https://doi.org/"))
            url=work.get("id")
            if doi not in batch or not isinstance(url,str) or not influence._WORK.fullmatch(url):continue
            if doi in seen:
                out[doi]=dict(state="ambiguous",url="",items=[])
                continue
            seen.add(doi)
            authors=work.get("authorships")
            if not isinstance(authors,list) or any(not isinstance(r,dict) for r in authors):continue
            flagged=[]
            for i,author in enumerate(authors,1):
                if author.get("is_corresponding") is not True:continue
                name=author.get("raw_author_name")
                flagged.append(dict(position=i,name=name.strip()[:240] if isinstance(name,str) else "",
                                    roles=[dict(kind="corresponding",basis="OpenAlex · is_corresponding")]))
            out[doi]=dict(state="partial" if len(authors)>=100 else "ok",url=url,
                          items=flagged,count=len(authors))
    return out


def orders(req):
    import author_order
    data=author_order.lookup(req)
    dois=list(dict.fromkeys(row["doi"] for row in data["items"] if row.get("doi")))
    sources=corresponding(dois)
    for row in data["items"]:
        row["openalex"]=sources.get(row.get("doi"))
    return data


def article(doi):
    import jats_roles
    doi=records._doi(doi)
    if not doi:raise ValueError("DOI required")
    result=jats_roles.read(doi)
    return dict(result,doi=doi)
