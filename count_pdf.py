"""Read a numeric projection of Tables 1, 2 and 5 from one pinned ACL PDF."""
from hashlib import sha256
import re

import recheck


PDF_SHA256 = "2090e80f6285b8e29fc7c999255bedecd940379d6f5f889d71395bd185285e7b"
_LANGUAGES = ("English", "German")
_DATA = re.compile(r"^\s*(English|German)\s+data\s+Articles\s+Sentences\s+(Tokens)\s+"
                   r"\1\s+data\s+(LOC)\s+(MISC)\s+(ORG)\s+(PER)\s*$")
_SPLIT = re.compile(r"^\s*(Training|Development|Test)\s+set\s+[0-9]{3}\s+[0-9]{1,2},[0-9]{3}\s+"
                    r"([0-9]{2,3},[0-9]{3})\s+\1\s+set\s+([0-9]{3,4})\s+"
                    r"([0-9]{3,4})\s+([0-9]{3,4})\s+([0-9]{3,4})\s*$")
_RESULTS = re.compile(r"\b(English|German)\s+test\s+(Precision)\s+(Recall)\s+(Fβ=1)\s*$")
_SCORE = re.compile(r"(?<!\S)([0-9]{2}\.[0-9]{2})%\s+([0-9]{2}\.[0-9]{2})%\s+"
                    r"([0-9]{2}\.[0-9]{2})\s*±\s*[0-9]\.[0-9]\s*$")


def _blocks(page, pattern, caption, size):
    indices = [(i, m) for i, line in enumerate(page) if (m := pattern.search(line))]
    if [head[1] for _, head in indices] != list(_LANGUAGES):
        raise ValueError("missing, repeated or reordered table header")
    ends = [i for i, line in enumerate(page) if re.search(caption, line)]
    if len(ends) != 1 or ends[0] <= indices[1][0]:
        raise ValueError("missing or misplaced caption")
    for (start, head), stop in zip(indices, (indices[1][0], ends[0])):
        # Table 5 shares its page with unrelated references on the left.
        rows = [line for line in page[start + 1:stop] if line[head.start():].strip()]
        if len(rows) != size:
            raise ValueError("unexpected table length")
        yield head, rows


def _test_counts(head, rows):
    for split, line in zip(("Training", "Development", "Test"), rows, strict=True):
        match = _SPLIT.fullmatch(line)
        if not match or match[1] != split or any(
                abs(match.start(i) - head.start(i)) > 3 for i in range(2, 7)):
            raise ValueError("unexpected data split or count column")
        if split == "Test":
            return int(match[2].replace(",", "")), list(map(int, match.groups()[2:]))


def _points(head, rows):
    scores = []
    for i, line in enumerate(rows):
        match = _SCORE.search(line)
        if not match or any(abs(match.start(j) - head.start(j + 1)) > 3 for j in (1, 2, 3)):
            raise ValueError("unexpected score column or number format")
        label = line[head.start():match.start()].strip()
        # Both blocks are in descending order of two-digit F1, baseline last.
        if (not label or (label == "Baseline") != (i == 16)
                or (scores and match[3] >= scores[-1][2])):
            raise ValueError("unexpected result order")
        scores.append(list(match.groups()))
    return scores


def extract(raw: bytes):
    """Reject changed sources before calling Poppler. Keep point estimates only."""
    digest = sha256(raw).hexdigest()
    if digest != PDF_SHA256:
        raise ValueError("expected the pinned W03-0419.pdf")
    pages, truncated = recheck.text_pages(raw)
    if truncated or len(pages) != 6:
        raise ValueError("unexpected page count")
    counts = _blocks(pages[1], _DATA, r"\bTable\s+1:.*\bTable\s+2:", 3)
    results = _blocks(pages[5], _RESULTS, r"\bTable\s+5:", 17)
    groups = []
    for (head, rows), (columns, lines) in zip(counts, results, strict=True):
        tokens, entities = _test_counts(head, rows)
        groups.append(dict(language=head[1], tokens=tokens, counts=entities,
                           scores=_points(columns, lines)))
    return dict(sha256=digest, groups=groups)
