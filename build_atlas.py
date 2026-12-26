"""Rebuild a local institution index from the pinned public ROR v2 archive."""
from __future__ import annotations

import argparse
from base64 import b64decode, b64encode
from collections import Counter
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen
import zipfile

import labs
import regions


VERSION = "v2.17"
DATE = "2026-12-14"
DOI = "10.5281/zenodo.25205091"
BASENAME = f"{VERSION}-{DATE}-ror-data"
URL = f"https://zenodo.org/api/records/25205091/files/{BASENAME}.zip/content"
HASH = "7811484f69ecc2db94d1ecf2f74a7a6e82d0103722295c36094cda9c996392e8"
ROOT = Path(__file__).resolve().parent
FILE = ROOT / "atlas_data.min.js"
HEAD = ROOT / "atlas_meta.js"
DATA = 'globalThis.AtlasSnapshot57="'
INFO = "const AtlasInfo57="
SPECIAL = {"HK": "中国香港", "MO": "中国澳门", "TW": "中国台湾"}


def organizations(stream):
    """Iterate complete objects in the upstream JSON array without loading it all."""
    decode = json.JSONDecoder().raw_decode
    prefix = re.compile(r"\s*([,\[\]])?\s*")
    buf = ""
    seen = False
    end = False
    while True:
        block = stream.read(1 << 19)
        buf += block
        pos = 0
        while pos < len(buf):
            token = prefix.match(buf, pos)
            start = token.end()
            sep = token[1]
            if sep == "]":
                if not seen or buf[start:].strip() or stream.read().strip():
                    raise ValueError("Unexpected array end")
                end = True
                break
            if start >= len(buf):
                break
            if sep != ("," if seen else "[") or buf[start] != "{":
                raise ValueError("Expected a record in the JSON array")
            try:
                obj, pos = decode(buf, start)
            except json.JSONDecodeError:
                if not block or len(buf)-pos > (8 << 20):
                    raise
                break
            seen = True
            yield obj
        if end:
            return
        if not block:
            raise ValueError("Truncated registry")
        buf = buf[pos:]


def clean(value):
    return " ".join((value or "").split())


def project(record):
    if record["status"] != "active":
        return None
    key = labs._id(record["id"])
    names = record["names"]
    name = next(clean(x["value"]) for x in names if "ror_display" in x["types"])
    zh = next((clean(x["value"]) for x in names if (x.get("lang") or "").split("-")[0]=="zh"
               and "label" in x["types"]), "")
    aliases = list(dict.fromkeys(s for s in (clean(x["value"]) for x in names)
                                 if s and s not in {name, zh}))
    places = []
    for address in record["locations"]:
        g = address["geonames_details"]
        country = g["country_code"]
        region = clean(g.get("country_subdivision_name"))
        if country == "CN":
            region = regions._BY_STATE.get(region, region)
        if not re.fullmatch("[A-Z]{2}", country):
            raise ValueError("Expected a location code")
        place = [country, SPECIAL.get(country, region), clean(g.get("name"))]
        if place not in places:
            places.append(place)
    parents = list(dict.fromkeys(labs._id(x["id"]) for x in record["relationships"]
                                 if x["type"] == "parent"))
    if not name or not places or not record["types"] or set(record["types"])-set(labs.TYPES):
        raise ValueError(f"Unexpected organization fields for {key}")
    return [key, name, zh, aliases, record["types"], places, parents]


def pack(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def build(blob):
    if sha256(blob).hexdigest() != HASH:
        raise ValueError("Archive differs from the pinned ROR release")
    rows, status, places, types = [], Counter(), Counter(), Counter()
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        member = archive.getinfo(BASENAME+".json")
        if member.file_size > 450 << 20:
            raise ValueError("Unexpected registry size")
        with io.TextIOWrapper(archive.open(member), encoding="utf-8") as stream:
            for obj in organizations(stream):
                status[obj["status"]] += 1
                row = project(obj)
                if row:
                    rows.append(row)
                    places.update({place[0] for place in row[5]})
                    types.update(set(row[4]))
    keys = {x[0] for x in rows}
    if len(keys) != len(rows) or len(keys) != 149903 or sum(status.values()) != 153858:
        raise ValueError("Unexpected count or duplicate identifiers")
    rows.sort(key=lambda x: (x[1].casefold(), x[0]))
    content = pack(rows)
    info = {"version": VERSION, "date": DATE, "doi": DOI, "source": HASH,
            "cn": {**regions._STATES, **regions._REGIONS},
            "status": dict(sorted(status.items())), "locations": dict(sorted(places.items())),
            "types": dict(sorted(types.items())), "sha256": sha256(content).hexdigest(),
            "bytes": len(content)}
    return info, content


def unpack():
    raw = FILE.read_text(encoding="ascii").strip()
    prefix = HEAD.read_text(encoding="utf-8").strip()
    if not raw.startswith(DATA) or not raw.endswith('";') or not prefix.startswith(INFO):
        raise ValueError("Missing registry wrapper")
    info = json.loads(prefix[len(INFO):].removesuffix(";"))
    content = gzip.decompress(b64decode(raw[len(DATA):-2], validate=True))
    if len(content) != info["bytes"] or sha256(content).hexdigest() != info["sha256"]:
        raise ValueError("Unpacked index mismatch")
    return info, content


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, help="Previously downloaded ROR ZIP")
    cli.add_argument("--check", action="store_true", help="Compare decompressed output without writing")
    args = cli.parse_args()
    if args.archive:
        source = args.archive.read_bytes()
    else:
        headers = {"User-Agent": "BylineScope/0.9 (+https://github.com/zaki-zzz/BylineScope)"}
        with urlopen(Request(URL, headers=headers), timeout=180) as r:
            source = r.read(50 << 20)
    meta, decoded = build(source)
    if not args.check:
        body = b64encode(gzip.compress(decoded, compresslevel=7, mtime=0)).decode("ascii")
        FILE.write_text(DATA+body+'";\n', encoding="ascii", newline="\n")
        HEAD.write_bytes(INFO.encode()+pack(meta)+b";\n")
    if (meta, decoded) != unpack():
        raise SystemExit("Directory content differs from the official snapshot")
    print(VERSION, meta["status"], len(meta["locations"]), meta["bytes"], FILE.stat().st_size)
