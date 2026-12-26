"""Inspect two arXiv bylines and optionally a separate Crossref record."""
import argparse
from collections import Counter
from hashlib import sha256
from http.client import HTTPException
import json
import re
import sys
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote

import papers
import records

_MAX_AUTHORS = 1000
_SCOPE = "比较公开署名文本和记录标识。姓名相同不证明同一人，拼写差异不能证明人员变化。"


def _source(url, operation):
    try:
        return operation()
    except HTTPError as exc:
        reason = "rate_limited" if exc.code==429 else "not_found" if exc.code==404 else "network"
    except (OSError, HTTPException):
        reason = "network"
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, IndexError):
        reason = "unconfirmed_metadata"
    return dict(state="error", reason=reason, url=url, source_url=url, authors=[])


def _record(raw, title, names, **fields):
    if not isinstance(title,str) or not title.strip():
        raise ValueError()
    row = dict(state="ok",reason="",title=title,authors=names,sha256=sha256(raw).hexdigest(),**fields)
    if not names or any(not name or len(name)>300 for name in names) or len(names)>_MAX_AUTHORS:
        row.update(state="partial",reason="missing_or_incomplete_byline" if len(names)<=_MAX_AUTHORS else "author_limit",
                   authors=[])
    return row



class _Page(papers._Citations):
    """Only accept DOI links in the arXiv journal DOI field, not abstract links."""
    def __init__(self):
        super().__init__()
        self.journal_cell=False

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag,attrs)
        info=dict(attrs)
        if tag=="meta" and (info.get("name") or info.get("property"))=="citation_author" and not (info.get("content") or "").strip():
            self.fields["citation_author"].append("")
        if tag=="td":
            self.journal_cell="doi" in (info.get("class") or "").split()
        elif tag=="a" and (self.journal_cell or info.get("id")=="journal-doi-link"):
            link=info.get("href") or ""
            if re.fullmatch(r"https?://(?:dx\.)?doi\.org/10\.[^\s?#]+",link,re.I):
                self.fields["citation_doi"].append(link)

    def handle_endtag(self, tag):
        if tag=="td":
            self.journal_cell=False


def _preprint(base, version):
    prefix = "https://arxiv.org/abs/" + base
    link = prefix + version
    def fetch():
        raw = papers._read(link, arxiv=True)
        parser = _Page()
        parser.feed(raw.decode("utf-8"))
        parser.close()
        f = parser.fields
        if f["citation_arxiv_id"] != [base] or len(f["og:url"])!=1 or len(f["citation_title"])!=1:
            raise ValueError()
        url = f["og:url"][0]
        revision = url.removeprefix(prefix)
        if (url != prefix+revision or not re.fullmatch(r"v[1-9][0-9]{0,4}",revision)
                or version and revision!=version):
            raise ValueError()
        # Page-level DOI metadata can be updated independently of an old PDF.
        external = set()
        for entry in f["citation_doi"]:
            doi = records._doi(re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)","",entry,flags=re.I))
            if doi and not doi.startswith("10.48550/arxiv."):
                external.add(doi)
        return _record(raw, f["citation_title"][0], f["citation_author"],
                       source="arXiv", version=revision, id=base+revision,
                       url=url, source_url=link, listed_dois=sorted(external))
    return _source(link,fetch)


def _publication(doi):
    encoded = quote(doi,safe="/")
    link = "https://api.crossref.org/works/" + encoded
    def fetch():
        raw = papers._read(link)
        data = json.loads(raw)
        work = data["message"]
        if data.get("status")!="ok" or records._doi(work.get("DOI"))!=doi:
            raise ValueError()
        names = []
        for row in work.get("author") or []:
            name = papers._first(row.get("name")) or " ".join(
                papers._first(row.get(f)) for f in ("given","family")).strip()
            names.append(name)
        return _record(raw, papers._first(work.get("title")), names, source="Crossref",
                       id=doi, version="", url="https://doi.org/"+encoded, source_url=link)
    return _source(link,fetch)


def _key(text, name=True):
    text = " ".join(unicodedata.normalize("NFKC",text).casefold().split())
    if name and text.count(",")==1:
        family,given = text.split(",")
        if family.strip() and given.strip():
            text=given.strip()+" "+family.strip()
    return text


def _tokens(key):
    folded="".join(c for c in unicodedata.normalize("NFKD",key) if not unicodedata.combining(c))
    return re.findall(r"[^\W_]+",folded)


def _variant(a,b):
    if not a or not b:
        return False
    if sorted(a)==sorted(b) or "".join(a)=="".join(b):
        return True
    if min(len(a),len(b))<2:
        return False
    def similar(x,y):
        return x==y or (min(len(x),len(y))==1 and x[0]==y[0])
    return any(similar(a[0],x) and similar(a[-1],y) for x,y in [(b[0],b[-1]),(b[-1],b[0])])


def _delta(a,b):
    # No person resolution. Restrict rank comparisons to unique spellings on both sides.
    left,right = a["authors"],b["authors"]
    la,lb = [[_key(n) for n in side] for side in (left,right)]
    ca,cb=Counter(la),Counter(lb)
    repeated={k for k in ca.keys()|cb.keys() if ca[k]>1 or cb[k]>1}
    shared=(ca.keys()&cb.keys())-repeated
    ia={k:i for i,k in enumerate(la) if k in shared}
    ib={k:i for i,k in enumerate(lb) if k in shared}
    ranks_a={k:i for i,k in enumerate(ia)}
    ranks_b={k:i for i,k in enumerate(ib)}
    order=[dict(name=left[i],before=i+1,after=ib[k]+1) for k,i in ia.items() if ranks_a[k]!=ranks_b[k]]
    duplicates=[dict(left=[i+1 for i,v in enumerate(la) if v==k],
                     right=[i+1 for i,v in enumerate(lb) if v==k]) for k in sorted(repeated)]
    resolved=shared|repeated
    ax={i:_tokens(k) for i,k in enumerate(la) if k not in resolved}
    bx={i:_tokens(k) for i,k in enumerate(lb) if k not in resolved}
    def row(names,i):
        return {"position":i+1,"name":names[i]}
    variants=[]
    pending_a,pending_b=set(),set()
    limit=len(ax)*len(bx)>10000
    if not limit:
        for i,tokens in ax.items():
            for j,other in bx.items():
                if _variant(tokens,other):
                    pending_a.add(i);pending_b.add(j)
                    if len(variants)<80:
                        variants.append(dict(left=row(left,i),right=row(right,j)))
                    else:
                        limit=True
                        break
            if limit:break
    return dict(left=a["id"],right=b["id"],unique_shared=len(shared),
                added=[] if limit else [row(right,j) for j in bx if j not in pending_b],
                removed=[] if limit else [row(left,i) for i in ax if i not in pending_a],
                reordered=order, duplicates=duplicates, variants=variants, limited=limit,
                title_changed=_key(a["title"],False)!=_key(b["title"],False))


def compare(arxiv, doi=""):
    base,pinned=papers._parse(arxiv)
    if pinned is None:
        raise ValueError("arXiv 编号无效")
    if doi!="":
        doi,revision=papers._parse(doi)
        if revision is not None or doi.startswith("10.48550/") or any(c in doi for c in "?#"):
            raise ValueError("请使用单独的出版 DOI")
    first=_preprint(base,"v1")
    target=first.copy() if pinned=="v1" else _preprint(base,pinned)
    article=_publication(doi) if doi else None
    notes=[]
    for name,record in (("first",first),("target",target),("publication",article)):
        if record and record["state"]!="ok":
            notes.append(name+" / "+record["reason"])
    delta=published=None
    relation="not_requested"
    drift="insufficient"
    if first["state"]==target["state"]=="ok":
        delta=_delta(first,target)
        f,t=first["listed_dois"],target["listed_dois"]
        if f and t:
            drift="same" if f==t else "different"
        elif f or t:
            drift="missing_on_one_page"
        if first["id"]==target["id"]:
            notes.append("仅确认同一个版本，未形成跨版对照。")
    if article:
        relation="insufficient"
        if article["state"]==target["state"]=="ok":
            linked=target["listed_dois"]
            if len(linked)>1:
                relation="multiple_listed_dois"
                notes.append("页面列出多个 DOI，无法唯一关联，已跳过跨源比较。")
            elif linked and doi not in linked:
                relation="doi_conflict"
                notes.append("所给 DOI 与目标页面列出的 DOI 不符，已跳过跨源比较。")
            elif doi in linked:
                relation="listed_on_arxiv"
            elif _key(article["title"],False)==_key(target["title"],False):
                relation="same_title_unverified"
                notes.append("题名匹配但跨源关系未确认。出版记录仅作候选对照。")
            else:
                relation="unverified"
                notes.append("题名不同，且无同一 DOI 佐证，跳过跨源比较。")
            if relation in ("listed_on_arxiv","same_title_unverified"):
                published=_delta(target,article)
    if drift=="different":
        notes.append("两个 arXiv 页面列出的 DOI 不同，需核对出版记录。")
    for d in (delta,published):
        if d and (d["limited"] or d["variants"] or d["duplicates"]):
            notes.append(d["right"]+" 存在重复署名、拼写变体或候选过多，需查看原始署名。")
    return dict(state="error" if not delta and not published else "partial" if notes else "ok",
                base=base, mode="pinned" if pinned else "latest", first=first,target=target,
                publication=article, diff=delta, publication_diff=published, doi_relation=relation,
                doi_metadata=drift,notes=notes,scope=_SCOPE)


def summary(report):
    lines=[report["base"]+" · "+report["state"]+" · "+report["mode"],report["scope"]]
    for label,field in (("初版","first"),("目标版","target"),("出版候选","publication")):
        r=report[field]
        if r:
            lines.append(f"{label} {r['url']}  {r.get('title','')}")
            lines.append(" / ".join(f"{i}. {name}" for i,name in enumerate(r["authors"],1)) or "署名不可用")
    lines.append(f"页面 DOI 比对 {report['doi_metadata']} · 出版关系 {report['doi_relation']}")
    for d in (report["diff"],report["publication_diff"]):
        if not d:continue
        lines.append(d["left"]+" → "+d["right"])
        for key,label in (("added","右侧独有"),("removed","左侧独有"),("reordered","相对顺序改变"),
                          ("duplicates","重复待核"),("variants","变体候选")):
            if d["limited"] and key in ("added","removed"):
                lines.append(label+"　已停止匹配")
            else:
                lines.append(label+"　"+(json.dumps(d[key],ensure_ascii=False) if d[key] else "无"))
    return "\n".join(lines+report["notes"])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arxiv")
    p.add_argument("--doi",default="")
    p.add_argument("--json",action="store_true",help="Write a JSON report to stdout")
    args=p.parse_args()
    try:
        result=compare(args.arxiv,args.doi)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2) if args.json else summary(result))
    return int(result["state"]=="error")


if __name__=="__main__":
    sys.exit(main())
