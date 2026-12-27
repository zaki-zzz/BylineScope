"""Read-only BylineScope arithmetic via JSON or MCP stdio. Python 3.10+."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unicodedata

def _bundled(name):
    """Load a sibling of this script even in an isolated Python process."""
    spec = importlib.util.spec_from_file_location("_byline_" + name,
                                                  Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_engine = _bundled("tabcheck")
_counts = _bundled("count_bound")
LIMIT = 65536
PROTOCOL = "2025-11-25"
NAME = "byline_check"
DEMO = {"locator":"Synthetic Table 1, row A, columns 1-2 vs mean",
        "op":"mean", "inputs":["0.10","0.11"], "expected":"0.11"}
DECIMAL = {"type":"string", "pattern":"^" + _engine.DECIMAL + "$"}
TOOL = {
    "name":NAME,
    "description":"Recalculate displayed numbers in one identified table row. Use the printed "
                  "precision and matching units. difference is second minus first. "
                  "percent_of is 100 times second over first. No inference about a person.",
    "inputSchema":{"type":"object", "additionalProperties":False,
                   "properties":{"locator":{"type":"string","minLength":1,"maxLength":200},
                                 "op":{"type":"string","enum":sorted(_engine.OPS)},
                                 "inputs":{"type":"array","minItems":2,"maxItems":40,"items":DECIMAL},
                                 "expected":DECIMAL},
                   "required":["locator","op","inputs","expected"]},
    "annotations":{"readOnlyHint":True,"destructiveHint":False,
                   "idempotentHint":True,"openWorldHint":False}
}


COUNT_NAME = "byline_counts"
PERCENT = {"type":"string", "pattern":r"^(?:0\.(?:0[1-9]|[1-9][0-9])|[1-9][0-9]?\.[0-9]{2}|100\.00)$"}
COUNT_TOOL = {
    "name":COUNT_NAME,
    "description":"Check pooled P, R and F1 against a known gold entity count. "
                  "Give separate locations for the scores and the gold total. Use percentages "
                  "with two decimal places. Set pooled false unless a single set of counts "
                  "applies. Witness is [true positives, predictions]. A discrepancy is conditional.",
    "inputSchema":{"type":"object", "additionalProperties":False,
                   "properties":{"locator":{"type":"string","minLength":1,"maxLength":200},
                                 "gold_locator":{"type":"string","minLength":1,"maxLength":200},
                                 "gold":{"type":"integer","minimum":1,"maximum":1_000_000},
                                 "precision":PERCENT, "recall":PERCENT, "f1":PERCENT,
                                 "pooled":{"type":"boolean"}},
                   "required":["locator","gold_locator","gold","precision","recall","f1","pooled"]},
    "annotations":dict(TOOL["annotations"])
}


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",",":"),
                      sort_keys=True, allow_nan=False).encode("utf8")


def unique(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result


def invalid_number(value):
    raise ValueError("decimal strings required")


def parse(raw):
    if len(raw) > LIMIT:
        raise ValueError("input exceeds 64 KiB")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique,
                      parse_constant=invalid_number)


def _locator(loc):
    if (type(loc) is not str or not 1 <= len(loc) <= 200 or
            loc.strip().casefold() in {"","unknown","n/a","?","未查到","未知"} or
            any(unicodedata.category(c).startswith("C") for c in loc)):
        raise ValueError("provide a short printable source locator")


def counts(obj):
    if type(obj) is not dict or set(obj) != set(COUNT_TOOL["inputSchema"]["required"]):
        raise ValueError("expected score and gold locators, gold, precision, recall, f1 and pooled")
    _locator(obj["locator"])
    _locator(obj["gold_locator"])
    if type(obj["pooled"]) is not bool:
        raise ValueError("pooled must be a boolean")
    result = _counts.check(obj["gold"], obj["precision"], obj["recall"], obj["f1"],
                           pooled=obj["pooled"])
    body = dict(schema="bylinescope.counts.v1", request=dict(obj), calculation=result)
    return dict(body, sha256=hashlib.sha256(encode(body)).hexdigest())


def check(obj):
    if type(obj) is not dict or set(obj) != set(TOOL["inputSchema"]["required"]):
        raise ValueError("expected locator, op, inputs and expected")
    loc = obj["locator"]
    _locator(loc)
    result = _engine.measure(obj["op"],obj["inputs"],obj["expected"])
    body = {"schema":"bylinescope.table.v1","locator":loc,"calculation":result}
    return dict(body, sha256=hashlib.sha256(encode(body)).hexdigest())


def replay(obj):
    if type(obj) is not dict or type(obj.get("calculation")) is not dict:
        raise ValueError("expected a table receipt")
    if obj.get("schema") == "bylinescope.counts.v1":
        rebuilt = counts(obj.get("request"))
    else:
        data = {k:obj["calculation"].get(k) for k in ("op","inputs","expected")}
        rebuilt = check(dict(data,locator=obj.get("locator")))
    if encode(rebuilt) != encode(obj):
        raise ValueError("receipt differs from recomputation")
    return rebuilt


def rpc(request, state):
    ident = request.get("id") if type(request) is dict else None

    def error(code, message):
        return {"jsonrpc":"2.0","id":ident,"error":{"code":code,"message":message}}

    if type(ident) not in (str,int):
        ident = None
    if (type(request) is not dict or request.get("jsonrpc")!="2.0" or
            type(request.get("method")) is not str or ("id" in request and ident is None)):
        return error(-32600,"Invalid request")
    method = request["method"]
    params = request.get("params",{})
    if "id" not in request:
        if method=="notifications/initialized" and state.get("phase")=="negotiated":
            state["phase"] = "ready"
        return None
    if type(params) is not dict:
        return error(-32602,"Invalid params")
    if method=="ping":
        result = {}
    elif method=="initialize":
        if (state or type(params.get("protocolVersion")) is not str or
                type(params.get("clientInfo")) is not dict or
                type(params.get("capabilities")) is not dict):
            return error(-32602,"Invalid initialization")
        state["phase"] = "negotiated"
        result = {"protocolVersion":PROTOCOL,"serverInfo":{"name":"byline-mcp","version":"1.1.0"},
                  "capabilities":{"tools":{"listChanged":False}}}
    elif state.get("phase")!="ready":
        return error(-32002,"Initialize first")
    elif method=="tools/list":
        result = {"tools":[TOOL, COUNT_TOOL]}
    elif method=="tools/call":
        if params.get("name") not in (NAME, COUNT_NAME):
            return error(-32602,"Unknown tool")
        try:
            handler = counts if params["name"] == COUNT_NAME else check
            receipt = handler(params.get("arguments"))
        except ValueError as exc:
            result = {"isError":True,"content":[{"type":"text","text":str(exc)}]}
        else:
            result = {"isError":False,"structuredContent":receipt,
                      "content":[{"type":"text","text":encode(receipt).decode("utf8")}]}
    else:
        return error(-32601,"Method not found")
    return {"jsonrpc":"2.0","id":ident,"result":result}


def serve(source, sink):
    state = {}
    while True:
        frame = source.readline(LIMIT+1)
        if not frame:
            break
        try:
            if len(frame)>LIMIT:
                while frame and not frame.endswith(b"\n"):
                    frame = source.readline(LIMIT+1)
                raise ValueError("oversized frame")
            answer = rpc(parse(frame),state)
            if answer is None:
                continue
            body = encode(answer)
        except (ValueError,RecursionError):
            body = encode({"jsonrpc":"2.0","id":None,
                           "error":{"code":-32700,"message":"Invalid JSON or oversized frame"}})
        sink.write(body+b"\n")
        sink.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check","counts","replay","mcp","demo"))
    mode = parser.parse_args().mode
    if mode=="mcp":
        return serve(sys.stdin.buffer,sys.stdout.buffer)
    try:
        obj = DEMO if mode=="demo" else parse(sys.stdin.buffer.read(LIMIT+1))
        result = {"check":check, "counts":counts, "replay":replay, "demo":check}[mode](obj)
        sys.stdout.buffer.write(encode(result)+b"\n")
    except (ValueError,RecursionError) as exc:
        print("Invalid table request",str(exc),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
