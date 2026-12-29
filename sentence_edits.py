"""Count whole-sentence label edits without exporting sentence identifiers."""
from collections import Counter
import gzip
from pathlib import Path
import tarfile

from archive_counts import ARCHIVE, MEMBERS, alignment, dutch, pinned, require, rows


def histogram(before, after):
    """Return sorted [removed typed spans, added typed spans, sentences] bins."""
    # Reject changed duplicate keys before pooling differences by sentence.
    summary = alignment(before, after)
    old, new = dutch(before)[3], dutch(after)[3]

    def per_sentence(spans):
        return Counter(span[0] for span in spans.elements())

    losses = per_sentence(old - new)
    gains = per_sentence(new - old)
    bins = Counter((losses[key], gains[key]) for key in losses.keys() | gains.keys())
    require(bins.total() == summary["changed_sentences"], "unaccounted sentence changes")
    require(losses.total() == summary["old_only"] and gains.total() == summary["revised_only"],
            "span totals differ")
    return [[lost, gained, bins[lost, gained]] for lost, gained in sorted(bins)]


def read_histogram(path: Path):
    """Read only the two Dutch splits from the pinned local archive in memory."""
    def split(name):
        member = tf.getmember("ner/data/" + MEMBERS[name] + ".gz")
        require(member.isfile(), "expected regular member")
        with tf.extractfile(member) as stream, gzip.GzipFile(fileobj=stream) as gz:
            raw = gz.read(2_000_001)
        require(len(raw) <= 2_000_000, "oversize test split")
        return list(rows(raw, "latin-1"))

    with tarfile.open(fileobj=pinned(path, ARCHIVE), mode="r:gz") as tf:
        return histogram(split("old"), split("revised"))
