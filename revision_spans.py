"""Optional archive check. Construct anonymous hypothetical predictions in memory."""
from collections import Counter
from gzip import decompress
import tarfile

from archive_counts import ARCHIVE, MEMBERS, TYPES, alignment, dutch, pinned, require, rows


def aligned_spans(before, after):
    """Use contiguous integer token positions, only after checking sentence alignment."""
    summary = alignment(before, after)
    # Repeated keys have identical tag multisets. Sorting the tag variants
    # gives a bijection without assigning a historical order to duplicates.
    def project(lines):
        tagged = dutch(lines)[2]
        pos, spans, outside = 0, set(), set()
        for _, tags in sorted(tagged.elements()):
            for i, tag in enumerate(tags):
                if tag == "O":
                    outside.add(pos + i)
                if tag.startswith("B-"):
                    j = i + 1
                    while j < len(tags) and tags[j] == "I-" + tag[2:]:
                        j += 1
                    spans.add((pos + i, pos + j, tag[2:]))
            pos += len(tags)
        return spans, outside

    old, old_o = project(before)
    new, new_o = project(after)
    require(len(old & new) == summary["kept"], "alignment count mismatch")
    return old, new, sorted(old_o & new_o)


def read_archive(path):
    def split(tf, name):
        member = tf.getmember("ner/data/" + MEMBERS[name] + ".gz")
        require(member.isfile(), "not a regular split")
        with tf.extractfile(member) as stream:
            return list(rows(decompress(stream.read()), "latin-1"))

    with tarfile.open(fileobj=pinned(path, ARCHIVE), mode="r:gz") as tf:
        return aligned_spans(split(tf, "old"), split(tf, "revised"))


def counts(spans):
    by_type = Counter(tag for _, _, tag in spans)
    return [by_type[tag] for tag in TYPES]


def projection(old, new, outside):
    return dict(shared=counts(old & new), removed=counts(old - new),
                added=counts(new - old), outside=len(outside))


def construct(old, new, outside, hits, predicted):
    """One realization of every hit delta. Never select both sides of an edit."""
    shared, removed, added = old & new, sorted(old - new), sorted(new - old)
    common = [[s for s in sorted(shared) if s[2] == tag] for tag in TYPES]
    for shift in range(-len(removed), len(added) + 1):
        losses = removed[:-shift] if shift < 0 else []
        gains = added[:shift] if shift > 0 else []
        chosen = set(losses + gains)
        used = 0
        for tag, pool, t, n, lose, gain in zip(
                TYPES, common, hits, predicted, counts(losses), counts(gains), strict=True):
            need, fill = t - lose, n - t - gain
            require(0 <= need <= len(pool) and 0 <= fill <= len(outside) - used, "no construction")
            chosen.update(pool[:need])
            chosen.update((p, p + 1, tag) for p in outside[used:used + fill])
            used += fill
        ordered = sorted(chosen)
        require(all(a[1] <= b[0] for a, b in zip(ordered, ordered[1:])), "overlap")
        require(counts(chosen & old) == hits and counts(chosen) == predicted, "old counts")
        require(len(chosen & new) == sum(hits) + shift, "revised hits")
        yield shift
