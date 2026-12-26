"""Exact arithmetic over displayed decimal values."""
from decimal import Decimal, localcontext
from fractions import Fraction
import re

DECIMAL=r"[+−-]?(?:[0-9]{1,12}(?:\.[0-9]{1,10})?|\.[0-9]{1,10})"
NUMBER=re.compile(DECIMAL)
CELL=re.compile(r"(?<![\w.+,−\-±])(?P<n>"+DECIMAL+r")(?P<unit>%?)(?P<unc>\s*±\s*"+DECIMAL+r"%?)?(?![\w.±%]|,[0-9])")
OPS={"mean","sum","difference","percent_change","percent_of"}


def tokens(line):
    if len(line)>1200:
        return []
    return [dict(text=m["n"],unit=m["unit"],uncertainty=m["unc"] or "",start=m.start(),end=m.end())
            for m in CELL.finditer(line)]


def interval(value):
    if type(value) is not str or not NUMBER.fullmatch(value):
        raise ValueError("decimal string required")
    nominal=Fraction(value.replace("−","-"))
    half=Fraction(1,2*10**len(value.partition(".")[2]))
    return nominal,nominal-half,nominal+half


def fmt(value):
    with localcontext() as ctx:
        ctx.prec=38
        return format(Decimal(value.numerator)/Decimal(value.denominator),".10f").rstrip("0").rstrip(".") or "0"



def witness(observations,n,lo,hi,tlo,thi):
    """Produce a strictly interior, rechecked decimal example for a sum or mean."""
    left,right=max(lo,tlo),min(hi,thi)
    if left>=right:return None
    target=(left+right)/2
    weight=(target-lo)/(hi-lo)
    digits=10**14
    def show(x):
        with localcontext() as ctx:
            ctx.prec=50
            return format(Decimal(x.numerator)/Decimal(x.denominator),".14f").rstrip("0").rstrip(".")
    values=[Fraction(round((a+(b-a)*weight)*digits),digits) for _,a,b in observations]
    if any(not a<v<b for v,(_,a,b) in zip(values,observations)):return None
    value=sum(values)/n
    if not tlo<value<thi or Fraction(show(value))!=value:return None
    return dict(inputs=[show(v) for v in values],value=show(value))

def measure(op,inputs,expected):
    if (not isinstance(op,str) or op not in OPS or not isinstance(inputs,list)
            or not 2<=len(inputs)<=40 or (op not in ("mean","sum") and len(inputs)!=2)):
        raise ValueError("operation or number of inputs")
    observations=[interval(x) for x in inputs]
    target,tlo,thi=interval(expected)
    if op in ("mean","sum"):
        n=len(inputs) if op=="mean" else 1
        x,lo,hi=[sum(values)/n for values in zip(*observations)]
    else:
        (a,al,ah),(b,bl,bh)=observations
        if op=="difference":
            x,lo,hi=b-a,bl-ah,bh-al
        else:
            if al<=0<=ah:
                raise ValueError("denominator interval includes zero")
            offset=100 if op=="percent_change" else 0
            x=100*b/a-offset
            bounds=[100*num/den-offset for num in (bl,bh) for den in (al,ah)]
            lo,hi=min(bounds),max(bounds)
    if x==target:
        status="exact"
    elif x in (tlo,thi):
        status="tie"
    elif tlo<x<thi:
        status="rounded"
    elif max(lo,tlo)<=min(hi,thi):
        status="possible"
    else:
        status="outside"
    example=None
    if op in ("mean","sum") and status in ("tie","possible"):
        example=witness(observations,n,lo,hi,tlo,thi)
    return dict(op=op,witness=example,inputs=inputs,expected=expected,value=fmt(x),fraction=str(x),
                range=[fmt(lo),fmt(hi)],reported_range=[fmt(tlo),fmt(thi)],
                error=fmt(abs(target-x)),status=status,
                assumption="Each displayed value rounded to the nearest displayed digit. Endpoints included conservatively. Uncertainty suffixes excluded.")


def from_positions(pages,op,positions):
    if not isinstance(positions,list) or not 3<=len(positions)<=41:
        raise ValueError("select at least two inputs and a reported output")
    selected=[]
    seen=set()
    for point in positions:
        if not isinstance(point,list) or len(point)!=3 or any(type(i) is not int or i<1 for i in point):
            raise ValueError("positions start at one")
        if tuple(point) in seen:
            raise ValueError("duplicate cell")
        seen.add(tuple(point))
        p,r,c=point
        try:
            item=tokens(pages[p-1][r-1])[c-1]
        except IndexError as e:
            raise ValueError("unknown cell") from e
        selected.append(item)
    if len({x["unit"] for x in selected[:-1]})!=1:
        raise ValueError("input units do not match")
    if op in ("mean","sum","difference") and selected[-1]["unit"]!=selected[0]["unit"]:
        raise ValueError("output units do not match")
    report=measure(op,[x["text"] for x in selected[:-1]],selected[-1]["text"])
    report.update(positions=positions,units=[x["unit"] for x in selected])
    return report
