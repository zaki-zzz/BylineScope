"""Volatile, host-scoped metadata credentials. Never return a configured value."""
import os
import re
from urllib.parse import urlsplit

_current = None
_KEY = re.compile(r"[A-Za-z0-9._~-]{8,256}")
_MAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def valid(key,contact):
    return (type(key) is str and type(contact) is str and len(contact)<=254 and
            (not key or _KEY.fullmatch(key)) and (not contact or _MAIL.fullmatch(contact)))


def active():
    if _current is not None:
        return _current
    key = os.getenv("BYLINESCOPE_OPENALEX_KEY","")
    mail = os.getenv("BYLINESCOPE_CROSSREF_MAILTO","")
    return (key if valid(key,"") else "", mail if valid("",mail) else "")


def settings(obj):
    global _current
    if obj=={"action":"status"}:
        pass
    elif obj=={"action":"clear"}:
        _current = ("","")
    elif (isinstance(obj,dict) and set(obj)=={"action","openalex","crossref"}
          and obj["action"]=="apply" and valid(obj["openalex"],obj["crossref"])):
        _current = (obj["openalex"],obj["crossref"])
    else:
        raise ValueError("invalid provider settings")
    key,mail = active()
    return {"openalex":bool(key),"crossref":bool(mail)}


def prepare(req):
    target = urlsplit(req.full_url)
    if (target.scheme!="https" or target.netloc not in ("api.openalex.org","api.crossref.org")
            or not (target.path=="/works" or target.path.startswith("/works/"))):
        return req
    key,mail = active()
    if target.netloc=="api.openalex.org" and key:
        req.add_unredirected_header("Authorization","Bearer "+key)
    if target.netloc=="api.crossref.org" and mail:
        req.remove_header("User-agent")
        req.add_unredirected_header("User-Agent",f"BylineScope/0.1 (mailto:{mail})")
    return req
