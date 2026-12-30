"""Read the pinned CoNLL-03 text files. No model loading or downloads."""
from collections import Counter
from pathlib import Path

from archive_counts import pinned, require

TYPES = {"LOC", "MISC", "ORG", "PER"}


def bio(tags):
    """Typed half-open spans, starting a span on a discontinuous I tag."""
    spans = set()
    active = None
    repairs = 0
    for i, tag in enumerate([*tags, "O"]):
        prefix, _, kind = tag.partition("-")
        require(tag == "O" or (prefix in {"B", "I"} and kind in TYPES), "unknown BIO tag")
        if prefix == "I" and active == kind:
            continue
        if active:
            spans.add((start, i, active))
        repairs += int(prefix == "I")
        active = kind or None
        start = i
    return spans, repairs


def tokens(text, reference=False):
    sentence = []
    for line in [*text.splitlines(), ""]:
        if line.strip():
            fields = line.split()
            require(len(fields) == (4 if reference else 3), "wrong column count")
            sentence.append(fields)
        elif sentence:
            words = tuple(row[0] for row in sentence)
            gold, bad = bio([row[-1 if reference else 1] for row in sentence])
            require(not bad, "unexpected discontinuous gold")
            pred, repairs = (set(), 0) if reference else bio([row[-1] for row in sentence])
            yield words, gold, pred, repairs
            sentence = []


def spans(text):
    for line in text.splitlines():
        surface, *entries = line.split("\t")
        words = tuple(surface.split())
        require(words, "empty sentence")
        gold, pred = set(), set()
        for entry in entries:
            if not entry:
                continue
            name, offsets, old, guess = entry.split(":: ")
            start, end = map(int, offsets.split(","))
            require(0 <= start < end <= len(words), "bad span endpoints")
            require(tuple(name.split()) == words[start:end], "span tokens differ")
            for tag, target in ((old, gold), (guess, pred)):
                if tag != "O":
                    span = start, end, tag
                    require(tag in TYPES and span not in target, "invalid typed span")
                    target.add(span)
        yield words, gold, pred, 0


def read(folder, source):
    name = Path(source["filename"]).name
    text = pinned(folder / name, source["sha256"]).read().decode("utf-8")
    if name.startswith("conll03_spanNER_"):
        stream = spans(text)
    else:
        stream = tokens(text, name in {"test.txt", "conllpp_test.txt"})
    result = []
    for words, gold, pred, repairs in stream:
        if words == ("-DOCSTART-",):
            require(not (gold or pred or repairs), "labelled document marker")
        else:
            require("-DOCSTART-" not in words, "marker inside a sentence")
            result.append((words, gold, pred, repairs))
    return result


def flat(seq):
    ordered = sorted(seq)
    return all(a[1] <= b[0] for a, b in zip(ordered, ordered[1:]))


def project(folder, sources):
    """Pool identical sentence effects without exporting alignments or labels."""
    require(len(sources) == 14, "wrong source count")
    original, updated = (read(folder, source) for source in sources[-2:])
    n = len(original)
    changes = {}
    for i, ((words, old, *_), (other, new, *_)) in enumerate(zip(original, updated, strict=True)):
        require(words == other and flat(old) and flat(new), "unaligned or overlapping reference")
        if old != new:
            changes[i] = [len(new) - len(old)]
    systems = []
    for source in sources[:-2]:
        rows = read(folder, source)
        n_pred = before = after = gold_diff = overlap = repairs = 0
        for i, (words, embedded, pred, bad) in enumerate(rows):
            require(i < n and words == original[i][0], "prediction tokens differ")
            old = original[i][1]
            left = len(old & pred)
            right = len(updated[i][1] & pred)
            n_pred += len(pred)
            before += left
            after += right
            repairs += bad
            overlap += int(not flat(pred))
            gold_diff += int(old != embedded)
            if i in changes:
                changes[i].append(right - left)
        require(len(rows) == n, "prediction sentences missing")
        systems.append(dict(predicted=n_pred, hits=[before, after], gold_diff=gold_diff,
                            nonflat=overlap, discontinuous=repairs))
    effects = Counter(map(tuple, changes.values()))
    return dict(sentences=n, tokens=sum(len(row[0]) for row in original),
                gold=[sum(len(row[1]) for row in which) for which in (original, updated)],
                systems=systems, effects=[[*delta, count] for delta, count in sorted(effects.items())])
