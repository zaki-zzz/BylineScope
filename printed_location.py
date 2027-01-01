"""Replay recorded query and source-page observations. No PDF or network access."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

DATA = Path(__file__).with_name("evidence") / "printed-location.json"


def require(value, why):
    if not value:
        raise ValueError(why)


def overlaps(box, marks, width, height):
    """A4 Poppler points and browser pixels, both with a top-left origin."""
    left, top, right, bottom = box
    require(0 <= left < right <= 596 and 0 <= top < bottom <= 842, "invalid text box")
    return any(x < right * width / 595.276 and x + w > left * width / 595.276
               and y < bottom * height / 841.89 and y + h > top * height / 841.89
               for x, y, w, h in marks)


def compare(data):
    docs = data["documents"]
    counts = Counter()
    views = {}
    for name, (pdf, pages, rows, batches, before, after) in docs.items():
        require(re.fullmatch(r"jose\.\d{5}", name) and pages > 0 and rows >= 0, "paper identity")
        require(all(re.fullmatch("[0-9a-f]{64}", x) for x in (pdf, before, after)), "digest")
        require(before == after, "form changed")
        counts.update(pages=pages, rows=rows, batches=batches)
    for name, row, old, page, width, height, marks in data["views"]:
        key = name, row
        require(key not in views and 1 <= row <= docs[name][2], "duplicate or unknown row")
        require(1 <= page <= docs[name][1] and (width, height) == (1273, 1800), "page geometry")
        require(old == 0 and len(marks) == 2 and marks[0] != marks[1], "expected two new marks")
        for x, y, w, h in marks:
            require(0 <= x < x + w <= width and 0 <= y < y + h <= height, "off-page mark")
        views[key] = page, width, height, marks
        counts.update(no_page_before=int(old == 0), no_page_after=int(not marks), opened=1)

    checked = set()

    def check(name, row, page, *boxes):
        key = name, row
        require(key in views and key not in checked, "missing view or double count")
        checked.add(key)
        seen, width, height, marks = views[key]
        if page is None:
            require(not boxes, "unresolved page has a label")
            counts.update(unresolved=1)
            return
        require(seen == page, "wrong source page")
        require(boxes and all(overlaps(b, marks, width, height) for b in boxes), "missed text region")
        counts.update(supported=1)

    links, changed = set(), set()
    for name, page, doi, kind, old, new, row, box in data["links"]:
        key = name, page, doi
        require(key not in links and 1 <= page <= docs[name][1], "link identity")
        links.add(key)
        counts.update(wrapped=int(kind != "single"))
        if row is not None:
            require(old[1] and doi.lower().startswith(old[1].lower()) and
                    len(old[1]) < len(doi) and new == ["", ""], "prefix transition")
            check(name, row, page, box)
            changed.add(name)
            counts.update(short_to_held=1)
        else:
            require(old == new and box is None, "unexpected transition")
            if isinstance(old, list):
                require(old[1].lower() == doi.lower(), "not an exact preview")
                counts.update(exact=1)
            else:
                require(old in ("ambiguous", "missing"), "invalid link outcome")
                counts[old] += 1
    hosts = set()
    for name, row, digits, old, new, page, first, host, number in data["footers"]:
        require(old == "10.21105/" + name and new == "" and str(page) == digits, "footer control")
        check(name, row, page, host, number)
        hosts.add(name)
        counts.update(footers=1, first_pass=int(first))
    for name, row, method, matches, page, box in data["other"]:
        if matches == 1:
            require(page is not None and method in ("two_printed_lines", "footer_number"), "extra label")
            check(name, row, page, box)
        else:
            require(matches > 1 and method == "interrupted_footer" and
                    page is None and box is None, "ambiguous footer assigned")
            check(name, row, None)
    require(checked == views.keys(), "unaccounted view")
    counts.update(papers=len(docs), links=len(links), affected=len(changed), host_papers=len(hosts),
                  opened_papers=len({k[0] for k in views}), other=len(data["other"]))
    return dict(counts)


def replay():
    raw = DATA.read_bytes().replace(b"\r\n", b"\n")
    record = json.loads((DATA.parent / "claim.json").read_bytes())
    require(sha256(raw).hexdigest() == record["inputs"]["evidence/printed-location.json"], "data changed")
    return compare(json.loads(raw))


if __name__ == "__main__":
    result = replay()
    print("Printed source / JOSE (offline replay)")
    print(json.dumps(result, sort_keys=True, indent=2))
