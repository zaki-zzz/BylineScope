"""Check a BylineScope BagIt 1.0 ZIP locally. Use a trusted copy of this script."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import sys
import zipfile


MIB = 1024 * 1024
ITEM_LIMIT = 64 * MIB
REPORT_LIMIT = 2 * MIB
ARCHIVE_LIMIT = ITEM_LIMIT + REPORT_LIMIT + MIB
TAGS = {"bagit.txt", "bag-info.txt", "manifest-sha256.txt"}
TAG_MANIFEST = "tagmanifest-sha256.txt"
REPORTS = {"data/review.json", "data/report.txt"}
ITEM = re.compile(r"data/items/[0-9]{3}\.(?:json|txt|csv|pdf|png|jpg|jpeg|bib|ris|md|zip)")


class Problem(ValueError):
    """A failure message that does not disclose the contents of the bundle."""


def _check(condition, message):
    if not condition:
        raise Problem(message)


def _directory(raw):
    # The browser writes ordinary, single-disk ZIP32 with no archive comment.
    # Bound the directory before ZipFile allocates an object for every member.
    _check(len(raw) >= 22, "truncated ZIP")
    sig, disk, start, entries, count, size, pos, comment = struct.unpack("<4s4H2IH", raw[-22:])
    _check(sig == b"PK\x05\x06" and disk == start == comment == 0 and
           entries == count and 7 <= count <= 30 and size <= 65536 and
           pos + size == len(raw) - 22, "invalid or unsupported ZIP directory")
    return pos, count


def _members(raw, archive, directory, count):
    names = {}
    headers = sorted(archive.infolist(), key=lambda entry: entry.header_offset)
    _check(len(headers) == count, "entry count mismatch")
    offset = 0
    for entry in headers:
        path = entry.orig_filename
        _check(path == entry.filename and (path in TAGS or path == TAG_MANIFEST or
               path in REPORTS or ITEM.fullmatch(path)), "unexpected member path")
        _check(path not in names, "duplicate member")
        _check(entry.compress_type == zipfile.ZIP_STORED and
               entry.file_size == entry.compress_size and
               entry.flag_bits in (0, 0x800) and
               stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG) and
               not (entry.external_attr & 0x10), "expected plain, stored files")
        # Check local records too. Central-directory names alone can hide extra
        # data, or disagree with what other readers see when streaming a ZIP.
        _check(entry.header_offset == offset, "unexpected ZIP offsets")
        sig, _, flags, method, _, _, crc, packed, size, n, extra = struct.unpack_from(
            "<4s5H3I2H", raw, offset)
        _check(sig == b"PK\x03\x04" and flags == entry.flag_bits and
               method == 0 and crc == entry.CRC and packed == size == entry.file_size and
               raw[offset+30:offset+30+n] == path.encode("ascii"), "ZIP header mismatch")
        offset += 30 + n + extra + size
        names[path] = size
    _check(offset == directory, "unexpected data before ZIP directory")
    _check(TAGS | {TAG_MANIFEST} | REPORTS <= names.keys(), "missing metadata or report")
    _check(max(names[k] for k in TAGS | {TAG_MANIFEST}) <= 65536, "tag too large")
    _check(sum(names[k] for k in REPORTS) <= REPORT_LIMIT, "reports exceed 2 MiB")
    items = sorted(names.keys() - TAGS - {TAG_MANIFEST} - REPORTS)
    _check(1 <= len(items) <= 24 and sum(names[k] for k in items) <= ITEM_LIMIT,
           "expected 1 to 24 attachments up to 64 MiB in total")
    for i, path in enumerate(items, 1):
        _check(path.startswith(f"data/items/{i:03d}."), "attachment numbering mismatch")
    return names, items


def _manifest(raw, expected):
    lines = raw.decode("utf-8").split("\n")
    _check(lines.pop() == "" and len(lines) == len(expected), "manifest length mismatch")
    result = {}
    for line in lines:
        match = re.fullmatch(r"([a-f0-9]{64})  ([a-z0-9./-]+)", line)
        _check(match and match[2] in expected and match[2] not in result,
               "invalid or duplicate manifest entry")
        result[match[2]] = match[1]
    return result


def _unique(pairs):
    result = dict(pairs)
    _check(len(result) == len(pairs), "duplicate key in review JSON")
    return result


def _invalid_constant(_):
    raise Problem("invalid number in review JSON")


def _check_bag(archive, names, items):
    tags = {k: archive.read(k) for k in TAGS | {TAG_MANIFEST}}
    for key, digest in _manifest(tags[TAG_MANIFEST], TAGS).items():
        _check(hashlib.sha256(tags[key]).hexdigest() == digest, f"checksum mismatch for {key}")
    _check(tags["bagit.txt"].decode("utf-8").splitlines() == [
        "BagIt-Version: 1.0", "Tag-File-Character-Encoding: UTF-8"
    ], "invalid bag declaration")
    payload = REPORTS | set(items)
    oxum = f"{sum(names[k] for k in payload)}.{len(payload)}"
    info = tags["bag-info.txt"].decode("utf-8").splitlines()
    _check([row for row in info if row.lower().startswith("payload-oxum:")]
           == ["Payload-Oxum: " + oxum], "Payload-Oxum mismatch")
    digests = _manifest(tags["manifest-sha256.txt"], payload)
    for key, digest in digests.items():
        with archive.open(key) as stream:
            h = hashlib.sha256()
            for block in iter(lambda: stream.read(128 * 1024), b""):
                h.update(block)
            actual = h.hexdigest()
        _check(actual == digest, f"checksum mismatch for {key}")
    review = json.loads(archive.read("data/review.json").decode("utf-8"),
                        object_pairs_hook=_unique, parse_constant=_invalid_constant)
    _check(isinstance(review, dict) and review.get("schema") == "bylinescope-bag/1",
           "unknown review schema")
    rows = review.get("items")
    _check(isinstance(rows, list) and len(rows) == len(items), "review item count mismatch")
    for path, row in zip(items, rows):
        _check(isinstance(row, dict) and row.get("path") == path and
               row.get("sha256") == digests[path] and type(row.get("bytes")) is int and
               row["bytes"] == names[path], f"review metadata mismatch for {path}")


def verify(path, sha256=None):
    """Return the ZIP digest and attachment count. Never extract or open nested ZIPs."""
    if sha256 is not None:
        _check(re.fullmatch(r"[0-9a-fA-F]{64}", sha256), "expected a 64-digit SHA-256 value")
    with Path(path).open("rb") as source:
        raw = source.read(ARCHIVE_LIMIT + 1)
    _check(len(raw) <= ARCHIVE_LIMIT, "ZIP exceeds 67 MiB")
    digest = hashlib.sha256(raw).hexdigest()
    _check(sha256 is None or sha256.lower() == digest, "external ZIP SHA-256 mismatch")
    try:
        directory, count = _directory(raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names, items = _members(raw, archive, directory, count)
            _check_bag(archive, names, items)
    except Problem:
        raise
    except (zipfile.BadZipFile, OSError, EOFError, ValueError, struct.error,
            RecursionError, RuntimeError, OverflowError) as error:
        raise Problem("unreadable ZIP, checksum, UTF-8 or review JSON") from error
    return digest, len(items)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="BylineScope ZIP to read")
    parser.add_argument("--sha256", help="expected ZIP SHA-256 received independently")
    args = parser.parse_args(argv)
    try:
        digest, count = verify(args.file, args.sha256)
    except Problem as error:
        print(f"BUNDLE FAILED - {error}", file=sys.stderr)
        return 1
    except OSError:
        print("BUNDLE FAILED - cannot read the selected file", file=sys.stderr)
        return 1
    scope = "external SHA-256 matched" if args.sha256 else "internal consistency only"
    print(f"BUNDLE OK - {scope} ({count} attachments)")
    print(f"ZIP SHA-256  {digest}")
    print("File checks do not establish authorship, dates or accuracy of the findings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
