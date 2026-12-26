"""Check one supplied public repository's metadata, never fetch its contents."""
from datetime import date, datetime, timezone
import http.client
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request

from records import _opener  # redirects disabled

_LIMIT = 1 << 20
# Require an unambiguous public repository homepage. Never use an input URL
# directly as the network destination. Avoid silently dropping a path or query.
_ROOT = re.compile(
    r"https://(github\.com|huggingface\.co)/(?:((?:datasets|spaces))/)?"
    r"([A-Za-z0-9_][A-Za-z0-9_.-]{0,95})/([A-Za-z0-9_.-]{1,100})/?"
)
_HF_RESERVED = {"api", "datasets", "spaces", "models", "docs", "papers", "organizations",
                "settings", "collections", "users", "blog", "join"}
_HF_FLOOR = "2022-03-02T23:29:04Z"


def _target(raw):
    if not isinstance(raw, str) or not (m := _ROOT.fullmatch(raw.strip())):
        raise ValueError("url")
    host, group, owner, project = m.groups()
    if (not project.strip(".-") or project.lower().endswith(".git")
            or ".." in project or ".." in owner or owner.endswith(".")):
        raise ValueError("path")
    name = owner + "/" + project
    if host == "github.com":
        if group:
            raise ValueError("path")
        api = "https://api.github.com/repos/" + name
        kind = "github"
    else:
        if owner.lower() in _HF_RESERVED:
            raise ValueError("path")
        kind = group or "models"
        # Select only metadata fields. Hub returns id together with expanded fields.
        fields = ["createdAt", "lastModified", "private", "disabled", "sha"]
        if kind != "spaces":
            fields.append("gated")
        api = "https://huggingface.co/api/" + kind + "/" + name + "?" + urlencode(
            {"expand": fields}, doseq=True)
    return dict(kind=kind, name=name, url=raw.strip().rstrip("/"), source=api)


def _day(value):
    if value == "":
        return ""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("date")
    return date.fromisoformat(value).isoformat()


def _utc(value):
    if not isinstance(value, str) or len(value) > 40 or "T" not in value:
        return ""
    try:
        stamp = datetime.fromisoformat(value)
        if stamp.tzinfo is not None:
            return stamp.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    except (ValueError, OverflowError):
        pass
    return ""


def _fetch(url):
    headers = {"Accept": "application/json", "User-Agent": "BylineScope-local-artifact-check"}
    if url.startswith("https://api.github.com/"):
        headers["Accept"] = "application/vnd.github+json"
    try:
        with _opener.open(Request(url, headers=headers), timeout=10) as reply:
            if reply.status != 200 or reply.geturl() != url:
                return "unverified", None, None
            raw = reply.read(_LIMIT+1)
    except HTTPError as exc:
        with exc:
            if exc.code in (301, 302, 303, 307, 308):
                state = "redirect"
            elif exc.code == 429 or (exc.code == 403 and exc.headers and exc.headers.get("X-RateLimit-Remaining") == "0"):
                state = "rate_limited"
            elif exc.code in (401, 403, 404, 410, 451):
                state = "unavailable"
            else:
                state = "service_error"
            reset = exc.headers.get("X-RateLimit-Reset","") if exc.headers else ""
            if state == "rate_limited" and re.fullmatch("[1-9][0-9]{9}",reset):
                try:
                    return state, exc.code, datetime.fromtimestamp(
                        int(reset), timezone.utc).isoformat().replace("+00:00","Z")
                except (ValueError, OSError, OverflowError):
                    pass
            return state, exc.code, None
    except (OSError, http.client.HTTPException):
        return "network_error", None, None
    if len(raw) > _LIMIT:
        return "too_large", 200, None
    try:
        doc = json.loads(raw)
    except (ValueError, RecursionError):
        return "unverified", 200, None
    return "received", 200, doc


def _summarize(target, accepted, response, *, demo=False):
    state, status, data = response
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    report = dict(schema="artifact/1", demo=demo, checked_at=None if demo else stamp,
                  **target, accepted=accepted, state=state, http_status=status,
                  created="", modified="", last_push="", archived=None, disabled=None,
                  gated=None, revision="", relation="unknown", days=None)
    if state == "rate_limited" and data:
        report["quota_reset_utc"] = data
    if state != "received":
        return report
    github = target["kind"] == "github"
    key = "full_name" if github else "id"
    if (not isinstance(data, dict) or not isinstance(data.get(key), str) or
            data[key].lower() != target["name"].lower() or data.get("private") is not False
            or (github and data.get("visibility", "public") != "public")):
        report["state"] = "unverified"
        return report
    report["state"] = "metadata"
    if isinstance(data.get("disabled"), bool):
        report["disabled"] = data["disabled"]
    if github:
        if isinstance(data.get("archived"), bool):
            report["archived"] = data["archived"]
        report.update(created=_utc(data.get("created_at")), modified=_utc(data.get("updated_at")),
                      last_push=_utc(data.get("pushed_at")))
    else:
        if data.get("gated") is False or data.get("gated") in ("auto", "manual"):
            report["gated"] = data["gated"]
        report.update(created=_utc(data.get("createdAt")), modified=_utc(data.get("lastModified")))
        if isinstance(data.get("sha"), str) and re.fullmatch(r"[0-9a-fA-F]{40}", data["sha"]):
            report["revision"] = data["sha"]
    created = report["created"]
    if created and not github and created <= _HF_FLOOR:
        report["relation"] = "history_floor"
    elif accepted and created:
        delta = (date.fromisoformat(created[:10]) - date.fromisoformat(accepted)).days
        report.update(days=delta, relation="after" if delta > 0 else "before" if delta < 0 else "same_day")
    return report


def web(obj):
    """POST data only. An acceptance date is never sent to either provider."""
    if not isinstance(obj, dict):
        raise ValueError("object")
    if obj.get("demo") is True and len(obj) == 1:
        return _summarize(
            dict(kind="github", name="fictional-lab/glider", url="", source="synthetic"),
            "2025-04-02",
            ("received", None, dict(full_name="fictional-lab/glider", private=False,
                                    created_at="2025-04-09T12:00:00Z", updated_at="2025-06-15T12:00:00Z",
                                    pushed_at="2025-06-09T12:00:00Z", archived=True, disabled=False)),
            demo=True)
    if set(obj) - {"url", "accepted"}:
        raise ValueError("unexpected field")
    target = _target(obj.get("url"))
    accepted = _day(obj.get("accepted", ""))
    return _summarize(target, accepted, _fetch(target["source"]))
