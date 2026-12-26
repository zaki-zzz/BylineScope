"""Read two public ORCID sections. An organization source need not be the employer."""
from datetime import date
from email.utils import parsedate_to_datetime
from http.client import HTTPException
import json
import re
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request

import attribution
import records

_ROOT = "https://pub.orcid.org/v3.0"
_MAX_BYTES = 1 << 20
_MAX_ITEMS = 30  # per section
_lock = threading.Lock()
_retry_at = 0.0


def _pause(headers):
    global _retry_at
    raw = (headers or {}).get("Retry-After", "")
    try:
        seconds = int(raw) if raw.isdecimal() else parsedate_to_datetime(raw).timestamp() - time.time()
    except (AttributeError, TypeError, ValueError, OverflowError, OSError):
        seconds = 60
    with _lock:
        _retry_at = max(_retry_at, time.monotonic() + max(1, min(86400, seconds)))


def _get(path):
    with _lock:
        if time.monotonic() < _retry_at:
            raise OSError("rate limited")
    url = _ROOT + path
    request = Request(url, headers={"Accept": "application/json",
                                    "User-Agent": "BylineScope/0.1"})
    try:
        # The project's anonymous HTTP opener refuses redirect requests.
        with records._opener.open(request, timeout=9) as response:
            if response.status == 429:
                _pause(response.headers)
            if response.status != 200 or response.geturl() != url:
                raise OSError("unexpected response")
            mime = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if mime not in ("application/json", "application/vnd.orcid+json"):
                raise ValueError("unexpected content type")
            raw = response.read(_MAX_BYTES + 1)
    except HTTPError as exc:
        if exc.code == 429:
            _pause(exc.headers)
        exc.close()
        raise
    if len(raw) > _MAX_BYTES:
        raise ValueError("section too large")
    return json.loads(raw)


def _field(obj, key):
    return obj.get(key) if isinstance(obj, dict) else None


def _text(value):
    return attribution._text(value)


def _date(obj):
    # Never infer an unknown month, day or the fact a position is current.
    values = [_field(_field(obj, k), "value") for k in ("year", "month", "day")]
    year, month, day = values
    if not isinstance(year, str) or not re.fullmatch("[0-9]{4}", year) or year == "0000":
        return ""
    if not isinstance(month, str) or not re.fullmatch("0?[1-9]|1[012]", month):
        return year
    partial = year + "-" + month.zfill(2)
    if isinstance(day, str) and re.fullmatch("[0-9]{1,2}", day):
        try:
            return date(int(year), int(month), int(day)).isoformat()
        except ValueError:
            pass
    return partial


def _origin(source, oid):
    # An explicit assertion origin takes priority over the service that deposited it.
    prefix = "assertion-origin" if any(
        _field(source, "assertion-origin-" + key) for key in ("orcid", "client-id", "name")
    ) else "source"
    provider = _text(_field(_field(source, prefix + "-name"), "value"))
    person = _field(source, prefix + "-orcid")
    client = _field(source, prefix + "-client-id")
    if person and not client:
        ids = [_field(person, field) for field in ("path", "uri") if _field(person, field)]
        valid = {attribution._orcid(i) for i in ids}
        if len(valid) == 1 and "" not in valid and _field(person, "host") in (None, "orcid.org"):
            return provider, "self" if oid in valid else "other"
    if client and not person:
        key = _field(client, "path")
        uri = _field(client, "uri")
        if (isinstance(key, str) and re.fullmatch(r"APP-[A-Za-z0-9]{6,64}", key)
                and _field(client, "host") in (None, "orcid.org")
                and uri in (None, "https://orcid.org/"+key, "http://orcid.org/"+key)):
            return provider, "organization"
    return provider, "unknown"


def _section(oid, kind):
    path = f"/{oid}/{kind}s"
    data = _get(path)
    identifier = _field(data, "orcid-identifier")
    if identifier is not None and _field(identifier, "path") != oid:
        raise ValueError("ORCID mismatch")
    groups = _field(data, "affiliation-group")
    if _field(data, "path") != path or not isinstance(groups, list):
        raise ValueError("section identity")
    items = {}
    complete = True
    for group in groups:
        summaries = _field(group, "summaries")
        if not isinstance(summaries, list):
            complete = False
            continue
        for summary in summaries:
            item = _field(summary, kind + "-summary")
            if not isinstance(item, dict):
                complete = False
                continue
            if item.get("visibility") not in ("public", "PUBLIC"):
                continue
            code = item.get("put-code")
            name = _text(_field(item.get("organization"), "name"))
            if (type(code) is not int or code < 1 or not name
                    or item.get("path") != f"/{oid}/{kind}/{code}"):
                complete = False
                continue
            if code in items:
                continue
            if len(items) == _MAX_ITEMS:
                return list(items.values()), False
            provider, origin = _origin(item.get("source"), oid)
            items[code] = dict(kind=kind, name=name,
                               department=_text(item.get("department-name")),
                               role=_text(item.get("role-title")),
                               start=_date(item.get("start-date")),
                               end=_date(item.get("end-date")),
                               source=_ROOT + item["path"], provider=provider, origin=origin)
    return list(items.values()), complete


def read(oid):
    """Return only public affiliation summaries, each linked by its validated put-code."""
    if not isinstance(oid, str) or not oid or attribution._orcid(oid) != oid:
        raise ValueError("invalid ORCID")
    items = []
    good = complete = 0
    for kind in ("employment", "education"):
        try:
            rows, ok = _section(oid, kind)
        except (OSError, HTTPException, ValueError, RecursionError):
            continue
        items.extend(rows)
        good += 1
        complete += int(ok)
    state = ("error" if not good else "partial" if complete != 2
             else "ok" if items else "empty")
    return dict(state=state, oid=oid, source="https://orcid.org/" + oid, items=items)
