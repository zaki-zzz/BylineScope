"""Locate numeric cells in PDF text layers, with bounded in-memory sessions."""
from pathlib import Path
import hashlib,json,re,secrets,threading,time,urllib.parse
from collections import OrderedDict
from urllib import request
import tabcheck,records,recheck

ROOT=Path(__file__).resolve().parent
MAX_FILE=recheck.MAX_FILE
PAGE_LIMIT=recheck.PAGE_LIMIT
DOCUMENTS=OrderedDict()
GUARD=threading.Lock()
LIFETIME=900
ARXIV=re.compile(r'(?:(?:[0-9]{4}\.[0-9]{4,5})|(?:[a-z-]+(?:\.[A-Za-z]+)?/[0-9]{7}))(?:v[1-9][0-9]{0,3})?')
CAPTION=re.compile(r"^\s*(?:Table\s+[A-Za-z]?\d+|表\s*\d+)\b",re.I)


from recheck import Problem


def public_pdf(identifier):
    return parse(*fetch_pdf(identifier))


def fetch_pdf(identifier):
    """Only resolve a known arXiv ID or a trusted metadata lookup, never arbitrary URLs."""
    if not isinstance(identifier,str) or len(identifier)>512:
        raise Problem("bad_id")
    explicit,pdf=records._edition(identifier)
    if pdf and explicit and identifier==explicit:
        url=explicit
    elif ARXIV.fullmatch(identifier):
        url="https://arxiv.org/pdf/"+identifier
    else:
        import papers
        data=papers.lookup(identifier)
        if data.get("state")!="ok":
            raise Problem("no_pdf")
        url=data.get("pdf_url") or ""
    candidate=urllib.parse.urlsplit(url)
    if (candidate.scheme!="https" or
            candidate.netloc not in records._OPEN_HOSTS|{"arxiv.org","openreview.net"} or
            candidate.fragment or not candidate.path.startswith("/") or
            ".." in urllib.parse.unquote(candidate.path).split("/") or
            "\\" in url or len(url)>1600):
        raise Problem("no_pdf")
    req=request.Request(url,headers={"User-Agent":"BylineScope/0.1","Accept":"application/pdf"})
    with records._opener.open(req,timeout=20) as result:
        if result.status!=200 or result.geturl()!=url:
            raise Problem("no_pdf")
        raw=result.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:raise Problem("size")
    if not raw.startswith(b"%PDF-"):raise Problem("not_pdf")
    return raw,url


def text_pages(raw):
    return recheck.text_pages(raw,PAGE_LIMIT)


def expire():
    cutoff=time.monotonic()-LIFETIME
    for key in list(DOCUMENTS):
        if DOCUMENTS[key]["stamp"]<cutoff:
            del DOCUMENTS[key]


def document(key):
    with GUARD:
        expire()
        if not isinstance(key,str) or key not in DOCUMENTS:
            raise Problem("expired")
        doc=DOCUMENTS[key]
        doc["stamp"]=time.monotonic()
        DOCUMENTS.move_to_end(key)
        return doc


def forget(key):
    if not isinstance(key,str):
        raise Problem("expired")
    with GUARD:
        DOCUMENTS.pop(key,None)
    return {"closed":True}


def parse(raw,url=""):
    pages,truncated=text_pages(raw)
    sha=hashlib.sha256(raw).hexdigest()
    summary=[]
    for p,page in enumerate(pages,1):
        summary.append(dict(number=p,lines=len(page),rows=sum(len(tabcheck.tokens(line))>=3 for line in page),
                            tables=[i for i,line in enumerate(page,1) if CAPTION.match(line)]))
    key=secrets.token_urlsafe(24)
    with GUARD:
        expire()
        while len(DOCUMENTS)>=3:
            DOCUMENTS.popitem(last=False)
        DOCUMENTS[key]=dict(stamp=time.monotonic(),pages=pages,url=url,sha=sha)
    return dict(key=key,sha=sha,url=url,pages=summary,truncated=truncated)


def page_read(doc,page):
    if type(page) is not int or page<1 or page>len(doc["pages"]):raise Problem("bad_page")
    return [{"number":i,"text":line,"cells":tabcheck.tokens(line)}
            for i,line in enumerate(doc["pages"][page-1],1) if line.strip()]


def search_document(doc,term):
    if not isinstance(term,str) or not 1<=len(term.strip())<=96:
        raise Problem("bad_query")
    keyword=term.strip().casefold()
    hits=[]
    for p,page in enumerate(doc["pages"],1):
        for i,line in enumerate(page,1):
            pos=line.casefold().find(keyword)
            if pos>=0:
                hits.append(dict(page=p,line=i,text=line[max(0,pos-36):pos+120]))
    return dict(total=len(hits),items=hits[:80])


def action(req):
    kind=req.get("action")
    if kind=="public":return public_pdf(req.get("id"))
    if kind=="forget":return forget(req.get("key"))
    doc=document(req.get("key"))
    if kind=="page":return page_read(doc,req.get("page"))
    if kind=="search":return search_document(doc,req.get("term"))
    if kind=="compute":
        try:
            return tabcheck.from_positions(doc["pages"],req.get("op"),req.get("positions"))
        except ValueError as exc:
            raise Problem("bad_math") from exc
    if kind=="suggest":
        if not doc["url"]:raise Problem("local_only")
        import numeric_review
        return numeric_review.suggest(doc,req.get("page"))
    raise Problem("bad_action")
