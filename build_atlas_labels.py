"""Optional, independent Chinese search labels. Never merge organization IDs."""
from __future__ import annotations
import argparse
import io
from pathlib import Path
from collections import defaultdict
from base64 import b64encode
import gzip
from hashlib import sha256
import re
import xml.etree.ElementTree as ET
import zipfile

from build_atlas import HASH, BASENAME, ROOT, clean, organizations, pack

QUERY = """SELECT ?id ?organization (LANG(?label) AS ?lang) ?label WHERE {
 ?organization wdt:P6782 ?id.
 ?organization rdfs:label ?label.
 FILTER(LANG(?label) IN ("zh","zh-hans","zh-hant","zh-hk","zh-tw","zh-cn"))
}"""
LANGS = ("zh-hans", "zh-cn", "zh", "zh-hant", "zh-hk", "zh-tw")
ASSET = ROOT / "atlas_labels.min.js"


def index(xml):
    mapping = defaultdict(lambda: defaultdict(set))
    reverse = defaultdict(set)
    if len(xml)>32 << 20 or b"<!DOCTYPE" in xml.upper():
        raise ValueError("Unexpected label file")
    for _, elem in ET.iterparse(io.BytesIO(xml), events=("end",)):
        if elem.tag.endswith("}result"):
            rec = {x.attrib["name"]: x[0].text for x in elem}
            k, uri, lang, label = (rec[x] or "" for x in ("id", "organization", "lang", "label"))
            q = uri.rsplit("/", 1)[-1]
            if (lang in LANGS and re.fullmatch(r"0[0-9a-z]{6}[0-9]{2}", k)
                    and re.fullmatch(r"https?://www\.wikidata\.org/entity/Q\d+", uri)):
                mapping[k][q].add((LANGS.index(lang), clean(label)))
                reverse[q].add(k)
            elem.clear()
    return {key:(qid, sorted(entities[qid])) for key, entities in mapping.items()
            if len(entities)==1 for qid in entities if len(reverse[qid])==1}


def label_for(org, mapping):
    if org["status"]!="active":
        return None
    k = org["id"].rsplit("/", 1)[-1]
    if k not in mapping:
        return None
    qid, entries = mapping[k]
    foreign = {v for row in org["external_ids"] if row["type"]=="wikidata" for v in row["all"]}
    if foreign!={qid}:
        return None
    names = {clean(x["value"]) for x in org["names"]}
    extra = list(dict.fromkeys(s for _,s in entries if s not in names and 1<=len(s)<=250
                              and re.search(r"[\u3400-\u9fff]", s)))
    return [k,qid,extra] if extra else None


def compile_labels(archive, xml):
    if sha256(archive).hexdigest() != HASH:
        raise ValueError("Archive differs from the pinned ROR release")
    mapping = index(xml)
    out = []
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        with io.TextIOWrapper(z.open(BASENAME+".json"), encoding="utf8") as f:
            for org in organizations(f):
                row = label_for(org, mapping)
                if row:
                    out.append(row)
    return sorted(out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, required=True)
    cli.add_argument("--xml", type=Path, required=True, help="Wikidata SPARQL XML results")
    cli.add_argument("--write", action="store_true", help="Replace the reviewed label snapshot")
    args = cli.parse_args()
    xml = args.xml.read_bytes()
    entries = compile_labels(args.archive.read_bytes(), xml)
    raw = pack(entries)
    print("Input", sha256(xml).hexdigest())
    print("Labels", len(entries), sum(len(r[2]) for r in entries), sha256(raw).hexdigest())
    if args.write:
        if not entries:
            raise ValueError("Unexpected empty data")
        encoded = b64encode(gzip.compress(raw, compresslevel=7, mtime=0)).decode("ascii")
        ASSET.write_text('globalThis.AtlasLabels57="'+encoded+'";\n', encoding="ascii", newline="\n")
