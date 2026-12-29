"""CoNLL-2002 archive follow-up. Runs offline and never exports corpus text."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
from io import BytesIO
from itertools import chain, product
import json
from pathlib import Path
import tarfile
import zipfile

from typed_counts import CAP, TYPES, load, triples

PIN = "fc6218bd55c3ce451c1a5cd0e33ff26bfcdad052b0d771662cd1558b27d38454"
ARCHIVE = "809fa05db418adf61a76a1eff79b98c3f81f15067d4f6f3955eafac51224b4d0"
MIRROR = "64440e49236d0d393e08e0b266284966d68e2d2a82a50cc41b8e96d98c03b5c8"
MEMBERS = {"old": "OldFiles/ned.testb", "revised": "ned.testb", "spanish": "esp.testb"}
RECORD = Path(__file__).with_name("evidence") / "archive02.json"


def require(value, reason):
    if not value:
        raise ValueError(reason)


def pinned(path, digest):
    with path.open("rb") as f:
        raw = f.read(8_000_001)
    require(len(raw) <= 8_000_000 and sha256(raw).hexdigest() == digest, "unrecognized input")
    return BytesIO(raw)


def rows(raw, encoding):
    for line in raw.decode(encoding).splitlines():
        fields = line.split()
        if not fields:
            yield None
        else:
            require(len(fields) in (2, 3), "unexpected column count")
            yield fields[0], fields[-1]


def count(lines):
    starts, ends, orphan = Counter(), Counter(), Counter()
    active = None
    for item in lines:
        tag = "O" if item is None else item[1]
        if tag == "O":
            if active:
                ends[active] += 1
            active = None
            continue
        prefix, _, kind = tag.partition("-")
        require(prefix in ("B", "I") and kind in TYPES, "invalid entity tag")
        if prefix == "B" or kind != active:
            if active:
                ends[active] += 1
            (starts if prefix == "B" else orphan)[kind] += 1
        active = kind
    if active:
        ends[active] += 1
    require(ends == starts + orphan, "inconsistent span counts")
    return {k: [counts[t] for t in TYPES] for k, counts in
            (("explicit", starts), ("orphan", orphan), ("entities", ends))}


def dutch(lines):
    # The archive attaches the document marker to the first sentence, which
    # may change when sentences are reordered. Exclude it from the token key.
    lines = list(lines)
    sentences, tagged, spans = Counter(), Counter(), Counter()
    doc = 0
    tokens, labels = [], []
    for item in chain(lines, (None,)):
        if item:
            word, tag = item
            if word == "-DOCSTART-":
                require(not tokens and tag == "O", "unexpected marker")
                doc += 1
            else:
                tokens.append(word)
                labels.append(tag)
        elif tokens:
            key = (doc, tuple(tokens))
            sentences[key] += 1
            tagged[key, tuple(labels)] += 1
            for i, tag in enumerate(labels):
                if tag.startswith("B-"):
                    end = i + 1
                    while end < len(labels) and labels[end] == "I-" + tag[2:]:
                        end += 1
                    spans[key, i, end, tag[2:]] += 1
            tokens, labels = [], []
    require(not any(count(lines)["orphan"]), "alignment needs explicit Dutch starts")
    return doc, sentences, tagged, spans


def alignment(old, revised):
    docs, keys, before, left = dutch(old)
    other, revised_keys, after, right = dutch(revised)
    require(docs == other and keys == revised_keys, "sentence multiset changed")
    changed = before - after
    require(all(keys[k] == 1 for k, labels in changed), "ambiguous changed duplicate")
    replacements = {key: tags for key, tags in after - before}
    changed_labels = sum(x != y for key, tags in changed
                         for x, y in zip(tags, replacements[key], strict=True))
    removed, added = left - right, right - left
    # With no changed duplicate key, matching boundaries identify a unique type change.
    old_bounds = {x[:3] for x in removed}
    new_bounds = {x[:3] for x in added}
    return dict(documents=docs, sentences=keys.total(), distinct_keys=len(keys),
                duplicate_keys=sum(v > 1 for v in keys.values()), changed_sentences=changed.total(),
                changed_labels=changed_labels, kept=(left & right).total(), old_only=removed.total(), revised_only=added.total(),
                retyped=len(old_bounds & new_bounds), old_only_boundaries=len(old_bounds - new_bounds),
                revised_only_boundaries=len(new_bounds - old_bounds))


def verify_archive(path, nltk=None):
    material, data = {}, {}
    with tarfile.open(fileobj=pinned(path, ARCHIVE), mode="r:gz") as tf:
        for key, filename in MEMBERS.items():
            member = tf.getmember("ner/data/" + filename + ".gz")
            require(member.isfile(), "expected regular member")
            with tf.extractfile(member) as f, gzip.GzipFile(fileobj=f) as gz:
                raw = gz.read(2_000_001)
            require(len(raw) <= 2_000_000, "oversize test split")
            lines = list(rows(raw, "latin-1"))
            material[key] = raw
            data[key] = dict(sha256=sha256(raw).hexdigest(), **count(lines))
        for name in ("ner/data/000README", "ner/bin/conlleval.txt"):
            with tf.extractfile(name) as f:
                data[name] = sha256(f.read()).hexdigest()
    data["alignment"] = alignment(*(list(rows(material[k], "latin-1")) for k in ("old", "revised")))
    if nltk:
        with zipfile.ZipFile(pinned(nltk, MIRROR)) as z:
            revised = z.read("conll2002/ned.testb")
            spanish = z.read("conll2002/esp.testb")
        require(material["revised"].decode("latin-1").encode("utf-8") == revised, "Dutch text differs")
        require(list(rows(material["spanish"], "latin-1")) + [None] == list(rows(spanish, "utf-8")),
                "Spanish sequence differs")
    return data


def supporting_panels(panels, split, vector):
    matches = []
    for p in panels:
        if p["split"] != split or not p["row"]:
            continue
        choices = [[v for v in triples(p["rows"][tag], g) if v[0] == g]
                   for tag, g in zip((*TYPES, "ALL"), (*vector, sum(vector)), strict=True)]
        if any(tuple(map(sum, zip(*v))) in choices[-1] for v in product(*choices[:-1])):
            matches.append(p["row"])
    return matches


def compare(source, data):
    a = data["alignment"]
    require(a["old_only"] + a["kept"] == sum(data["old"]["entities"]) and
            a["revised_only"] + a["kept"] == sum(data["revised"]["entities"]), "span totals")
    require(a["old_only_boundaries"] + a["retyped"] == a["old_only"] and
            a["revised_only_boundaries"] + a["retyped"] == a["revised_only"], "boundary totals")
    result = {}
    for key, split, field in (("old", "ned", "entities"), ("revised", "ned", "entities"),
                              ("spanish", "esp", "entities"), ("explicit", "esp", "explicit")):
        row = data["spanish" if key == "explicit" else key]
        require([x + y for x, y in zip(row["explicit"], row["orphan"], strict=True)] == row["entities"],
                "invalid label totals")
        vector = row[field]
        supporting = supporting_panels(source["panels"], split, vector)
        result[key] = dict(gold=vector, total=sum(vector), support=supporting,
                           at_least_ten=sum(vector) <= CAP and len(supporting) >= 10)
    return dict(cases=result, alignment=a)


def replay(archive=None, nltk=None):
    raw = RECORD.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == PIN, "archive projection changed")
    data = json.loads(raw)
    if nltk and not archive:
        raise ValueError("--nltk needs --archive")
    if archive:
        require(verify_archive(archive, nltk) == data, "archive and projection disagree")
    return compare(load(), data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="original local ner.tgz")
    parser.add_argument("--nltk", type=Path, help="optional local conll2002.zip")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = replay(args.archive, args.nltk)
    result.update(archive_verified=args.archive is not None, nltk_verified=args.nltk is not None)
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print("CoNLL-2002 | LOC MISC ORG PER | gold total | compatible participant panels")
    for label, case in result["cases"].items():
        print(f"{label:10}", case["gold"], case["total"], str(len(case["support"])) + "/12")
    print("Dutch sentence and span comparison", result["alignment"])
    print("Archive read:", result["archive_verified"], "| NLTK read:", result["nltk_verified"])


if __name__ == "__main__":
    main()
