"""Find one printed number, constrain coordinates and replay the arithmetic."""
import base64,io,json,re,zipfile
from pathlib import Path
import evidence_pdf as pdf
import numeric_review,recheck,review,tabcheck

ROOT=Path(__file__).resolve().parent
Problem=pdf.Problem


def bundle(doc,target,result,engine,*,trace=None):
    body=dict(schema="table/1",pdf_sha256=doc["sha"],source=doc["url"],selection=engine,
              target=target,result=result)
    if trace is not None:
        body["trace"]=trace
    receipt=dict(calculation=body,checksum=recheck.digest(body))
    data=io.BytesIO()
    with zipfile.ZipFile(data,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("receipt.json",json.dumps(receipt,ensure_ascii=False,indent=2).encode())
        names=["recheck.py","tabcheck.py"]
        if trace is not None:
            names.append("blind_table.py")
        for name in names:
            z.writestr(name,(ROOT/name).read_bytes())
        z.writestr("README.txt",(
            "解压到空目录，用相同 PDF 离线复算。需要 Python 3.10+ 及 Poppler pdftotext。\n"
            "核对脚本再运行。仅校验原文指纹、坐标和算术，不能验证公式选择、认定责任或证明来源签名。\n"
            "Review the scripts. Run with the same PDF using Python 3.10+ and Poppler pdftotext.\n"
            "Checksums detect changes. They are not digital signatures. Table arithmetic only.\n"
            "python -B -X utf8 recheck.py paper.pdf\n").encode())
    return dict(checksum=receipt["checksum"],archive=base64.b64encode(data.getvalue()).decode())


def packet(rows,line):
    # Restrict model input to bounded printed cells and enumerated keywords.
    data=[]
    for row in sorted(rows,key=lambda x:abs(x["number"]-line)):
        hints=numeric_review.WORDS.findall(row["text"])[:8]
        cells=row["cells"]
        if not (1<=len(cells)<=25):
            if row["number"]==line:return []
            if not hints:continue
            cells=[]
        data.append(dict(line=row["number"],hints=hints,cells=[x["text"]+x["unit"] for x in cells]))
        if len(data)==20:break
    return sorted(data,key=lambda x:x["line"])


def propose(doc,rows,target,op):
    page,line,cell=target
    data=packet(rows,line)
    if not data:return [],False
    binary=review.executable()
    if not binary:raise Problem("need_codex")
    msg="""只根据公开论文的一页数字表，给指定的一个报告值选择一个有依据的复算公式和坐标，或返回空 checks。
禁止调用工具、网络和文件。不要输出数字计算结果。行号使用所给 line，cell 是该行 cells 的序号，从 1 开始。
points 先列出每个输入的坐标，最后必须是给定的 target。不要根据结果是否接近来选公式。
Avg 表头的最后一个数字通常是该行前面各项的等权 mean。sum 为总和。difference 为 B-A。
percent_change 为 100*(B-A)/A，percent_of 为 100*B/A。缺失基准、权重或列关系不清时给空数组。
operation 指定时仅检验该公式，auto 表示自行选择。只提交一个有表头或明确表格结构支持的候选。
"""+json.dumps(dict(operation=op,target=dict(line=line,cell=cell),rows=data),ensure_ascii=False)
    response=review.generate(binary,numeric_review.SCHEMA,msg)
    checks=numeric_review.validate(doc,page,data,response)
    matches=[x for x in checks if x["positions"][-1]==target and (op=="auto" or x["op"]==op)]
    return (matches if len(matches)==1 else []),True


def check(req):
    value=req.get("value")
    anchor=req.get("anchor","")
    page=req.get("page")
    engine=req.get("engine","local")
    op=req.get("op","mean")
    point=req.get("point")
    if (not isinstance(value,str) or not re.fullmatch(tabcheck.DECIMAL+"%?",value)
            or type(page)!=int or not 1<=page<=pdf.PAGE_LIMIT
            or not isinstance(anchor,str) or len(anchor)>96
            or engine not in ("local","codex") or not isinstance(op,str)
            or op not in ({"mean","sum"} if engine=="local" else tabcheck.OPS|{"auto"})
            or (point is not None and (not isinstance(point,list) or len(point)!=2
                or any(type(i)!=int or i<1 for i in point)))):
        raise Problem("invalid")
    if ("key" in req)==("id" in req):raise Problem("invalid")
    key=req["key"] if "key" in req else pdf.public_pdf(req["id"])["key"]
    doc=pdf.document(key)
    if engine=="codex" and not doc["url"]:raise Problem("local_only")
    rows=pdf.page_read(doc,page)
    response=dict(key=key,sha=doc["sha"],url=doc["url"],page=page,engine=engine,model_called=False)
    hits=[]
    normalized=lambda s:" ".join(s.casefold().split())
    for row in rows:
        if normalized(anchor) not in normalized(row["text"]):continue
        for k,item in enumerate(row["cells"],1):
            if (item["text"]+item["unit"]).replace("−","-")!=value.replace("−","-"):continue
            if point is not None and point!=[row["number"],k]:continue
            hits.append(dict(line=row["number"],cell=k,text=row["text"].strip(),count=len(row["cells"])))
    if len(hits)!=1:
        return dict(response,state="ambiguous" if hits else "absent",hits=hits[:24],total=len(hits))
    hit=hits[0]
    target=[page,hit["line"],hit["cell"]]
    checks=[]
    if engine=="codex":
        checks,response["model_called"]=propose(doc,rows,target,op)
    elif hit["cell"]==hit["count"] and 3<=hit["cell"]<=41:
        coords=[[page,hit["line"],j] for j in range(1,hit["cell"]+1)]
        try:
            checks=[tabcheck.from_positions(doc["pages"],op,coords)]
        except ValueError:
            pass
    if not checks:return dict(response,state="unresolved",hits=hits)
    result=checks[0]
    used={r for p,r,c in result["positions"]}
    excerpts=[dict(line=row["number"],text=row["text"].strip()) for row in rows if row["number"] in used]
    return dict(response,state="computed",result=result,hits=hits,excerpts=excerpts,
                **bundle(doc,target,result,engine))
