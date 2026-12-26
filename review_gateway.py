"""Coordinate-only table review. A browser can never supply a model prompt or executable."""
from datetime import datetime, timezone
import json
import blind_table
import demo_paper
import evidence_pdf as pdf
import hashlib
import review_cli
import target_check

PROVIDERS = ("codex", "claude", "antigravity")
BASIC = {"action", "key", "page", "line", "cell"}
LIMIT = 32768


def unique(items):
    data = dict(items)
    if len(data) != len(items):
        raise ValueError("duplicate field")
    return data


def parse_reply(raw):
    if not isinstance(raw, str) or len(raw.encode()) > LIMIT:
        raise ValueError("reply size")
    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (RecursionError, ValueError):
        raise ValueError("reply format") from None


def process(req):
    action = req.get("action")
    if action == "preview":
        required = BASIC
    elif action == "invoke":
        required = BASIC | {"binding", "provider", "send"}
        if req.get("send") is not True or req.get("provider") not in PROVIDERS:
            raise ValueError("provider")
    elif action == "import":
        required = BASIC | {"binding", "reply"}
    else:
        raise ValueError("action")
    if set(req) != required or any(type(req[k]) is not int or req[k] < 1 for k in ("page", "line", "cell")):
        raise ValueError("task fields")

    doc = pdf.document(req["key"])
    task = blind_table.prepare(doc, req["page"], req["line"], req["cell"])
    # Only these two fields enter the provider call or a manual handoff.
    handoff = {"prompt": task["prompt"], "schema": task["schema"]}
    if action == "preview":
        return {"target": task["target"], "binding": task["binding"], "ticket": task["ticket"],
                "handoff": handoff, "layout": task["layout"], "available": review_cli.available()}
    if req["binding"] != task["binding"]:
        raise pdf.Problem("stale_review")
    if action == "invoke":
        provider = req["provider"]
        try:
            reply = review_cli.ask(provider, task["prompt"], task["schema"])
        except RuntimeError as exc:
            reason = str(exc)
            if reason not in ("unavailable", "timeout", "invalid_output"):
                reason = "failed"
            raise pdf.Problem("review_" + reason) from None
    else:
        provider = "import"
        reply = parse_reply(req["reply"])
    try:
        result = blind_table.evaluate(doc, task, reply)
    except ValueError:
        raise pdf.Problem("review_invalid_output") from None

    generated = datetime.now(timezone.utc).isoformat()
    demo = doc["sha"] == hashlib.sha256(demo_paper.build()).hexdigest()
    trace = {"schema": "blind-selection/1", "provider": provider, "generated": generated,
             "handoff": handoff, "proposal": reply, "binding": task["binding"], "ticket": task["ticket"]}
    report = {"schema": "blind-review/1", "state": "computed" if result else "abstained",
              "demo": demo, "generated": generated, "sha256": doc["sha"],
              "target": task["target"], "trace": trace, "result": result}
    if not result:
        return {"report": report}
    package = target_check.bundle(doc, task["target"], result, "blind-" + provider, trace=trace)
    report["checksum"] = package["checksum"]
    return {"report": report, "archive": package["archive"]}
