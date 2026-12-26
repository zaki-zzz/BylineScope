"""Ask for coordinates on one public page. The model supplies no result text."""
import json,re
import evidence_pdf as pdf
import review,tabcheck

def obj(**props):
    return dict(type='object',additionalProperties=False,properties=props,required=list(props))

POINT=obj(line=dict(type='integer'),cell=dict(type='integer'))
CHECK=obj(op=dict(type='string',enum=sorted(tabcheck.OPS)),points=dict(type='array',items=POINT))
SCHEMA=obj(checks=dict(type='array',items=CHECK))
WORDS=re.compile(r"\b(?:avg|average|mean|total|sum|change|increase|gain|relative|baseline|latency|delta|diff|ratio|speedup)\b|均值|平均|合计|总计|增幅|基线|占比|变化|时延|差值|Δ",re.I)


def packet(doc,page):
    if not doc.get("url"):
        raise pdf.Problem("local_only")
    data=[]
    for row in pdf.page_read(doc,page):
        cells=row["cells"]
        words=WORDS.findall(row["text"])[:8]
        if 2<=len(cells)<=25 and len([x for x in data if x["cells"]])<20:
            values=[c["text"]+c["unit"] for c in cells]
        elif words and len(cells)<2:
            values=[]
        else:
            continue
        data.append(dict(line=row["number"],hints=words,cells=values))
        if len(data)==28:
            break
    return data


def validate(doc,page,data,response):
    permitted={row["line"]:len(row["cells"]) for row in data}
    checks=response.get("checks") if isinstance(response,dict) else None
    if not isinstance(checks,list) or len(checks)>4:
        raise pdf.Problem("no_suggestions")
    results=[]
    for candidate in checks:
        try:
            points=candidate["points"]
            if not isinstance(points,list) or not 3<=len(points)<=41:continue
            if any(type(t["line"])!=int or type(t["cell"])!=int or
                   not 1<=t["cell"]<=permitted.get(t["line"],0) for t in points):continue
            coords=[[page,t["line"],t["cell"]] for t in points]
            check=tabcheck.from_positions(doc["pages"],candidate["op"],coords)
            if check not in results:results.append(check)
        except (ValueError,KeyError,TypeError):
            continue
    return results


def suggest(doc,page):
    data=packet(doc,page)
    if not any(row["cells"] for row in data):return []
    binary=review.executable()
    if not binary:raise pdf.Problem("need_codex")
    msg="""只在给定公开论文的一页内提出零到四个可手动复核的算式。不使用工具、网络、文件和外部资料。
列表按文本行序排列。hints 仅含少数表头关键词，cells 是同一行内预选的数字列表，参数量和正负误差已过滤。
只给出有表头或明确列结构支持的候选。没有根据时返回空数组。不按偏差大小选例。行号 line 使用提供的值，cell 是该行 cells 列表从 1 开始的位置。
每条 points 先列所有输入位置，最后一个为报告值位置。Avg 表头下优先用同一行除最后一项以外的所有指标 mean，最后一项为报告值。
sum 为求和，difference 为 B-A，percent_change 为 100*(B-A)/A，percent_of 为 100*B/A。不要猜测未知基线。
"""+json.dumps(data,ensure_ascii=False)
    return validate(doc,page,data,review.generate(binary,SCHEMA,msg))
