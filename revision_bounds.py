"""Exact possible rescorings on the aligned Dutch CoNLL-2002 test split."""
import argparse
from bisect import bisect_left
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from math import comb
import json
from pathlib import Path

import archive_counts as archive
from archive_counts import TYPES, require
from revision_spans import construct, projection, read_archive
from typed_counts import load, triples

# Counts in LOC, MISC, ORG, PER order. Regenerate from the pinned source
# with --archive. Outside counts positions tagged O in both versions.
OVERLAP = dict(shared=[768, 1173, 870, 1097], removed=[3, 14, 7, 7],
               added=[6, 14, 12, 1], outside=63109)


def changes(errors, net):
    """Limits on old-only and new-only counts from token mismatches."""
    require(errors >= 0 and abs(net) <= errors, "invalid IOB2 count difference")
    # At most two spans per side, and at most three in total per changed tag.
    old = min(2 * errors, 2 * errors - net)
    joint = (3 * errors - net) // 2
    return (old, old + net), (joint, joint + net)


def witnesses(panel, old):
    choices = [[(t, n) for g, t, n in triples(panel["rows"][tag], size) if g == size]
               for tag, size in zip((*TYPES, "ALL"), (*old, sum(old)), strict=True)]
    for cells in product(*choices[:-1]):
        hits, predictions = map(list, zip(*cells))
        if (sum(hits), sum(predictions)) in choices[-1]:
            yield hits, predictions


def sufficient(hits, predictions, overlap):
    """Sufficient for attaining every integer delta by using one edit side."""
    require(sum(predictions) - sum(hits) <= overlap["outside"], "insufficient O positions")
    for t, n, keep, remove, add in zip(hits, predictions, overlap["shared"],
                                        overlap["removed"], overlap["added"], strict=True):
        require(0 <= remove <= t <= keep and 0 <= add <= n - t, "insufficient class slack")


def ranks(values):
    """Count distinct strict orders once, even when a row admits many scores."""
    require(all(values.values()) and values, "empty domain")
    scores = {row: sorted(set(vals)) for row, vals in values.items()}
    rows = sorted(scores)
    positions = {r: set() for r in rows}
    hist = Counter()
    example = []

    def visit(order, ceiling, inversions):
        if len(order) == len(rows):
            if not hist or inversions > max(hist):
                example[:] = order
            hist[inversions] += 1
            for i, row in enumerate(order, 1):
                positions[row].add(i)
            return
        for r in rows:
            if r in order:
                continue
            nums = scores[r]
            # For a proposed next row choose the highest score strictly
            # below the preceding one. Any smaller choice can only restrict
            # the remaining suffix. Do not relax gaps between discrete scores.
            i = len(nums) if ceiling is None else bisect_left(nums, ceiling)
            if i and all(minimum < nums[i - 1] for other, minimum in floors.items()
                         if other != r and other not in order):
                visit(order + [r], nums[i - 1], inversions + sum(x > r for x in order))

    floors = {r: nums[0] for r, nums in scores.items()}
    visit([], None, 0)
    # Keep a compact checkable witness for the largest inversion count.
    points = []
    for r in example:
        i = bisect_left(scores[r], points[-1]) if points else len(scores[r])
        require(i > 0, "example has no strict realization")
        points.append(scores[r][i - 1])
    return dict(count=hist.total(), inversions={str(i): hist[i] for i in sorted(hist)},
                maximum=max(hist, default=None), example=example, scores=list(map(str, points)),
                positions={str(k): sorted(v) for k, v in positions.items()})


def pairs(values):
    unresolved, reversals, ties = [], [], []
    for i, j in combinations(sorted(values), 2):
        a, b = min(values[i]), max(values[j])
        if a <= b:
            unresolved.append([i, j])
        if a < b:
            reversals.append([i, j])
        if not set(values[i]).isdisjoint(values[j]):
            ties.append([i, j])
    return dict(unresolved=unresolved, reversals=reversals, ties=ties)


def envelope(t, n, size, limit):
    lost, gained = limit
    return (Fraction(200 * max(0, t - lost), n + size),
            Fraction(200 * min(t + gained, n, size), n + size))


def replay(path=None):
    prior = archive.replay(path)
    old, new = (prior["cases"][name]["gold"] for name in ("old", "revised"))
    source = read_archive(path) if path is not None else None
    if source is not None:
        require(projection(*source) == OVERLAP, "overlap projection changed")
    a = prior["alignment"]
    for key, field, total in (("removed", "old_only", old), ("added", "revised_only", new)):
        require(sum(OVERLAP[key]) == a[field] and
                [x + y for x, y in zip(OVERLAP["shared"], OVERLAP[key], strict=True)] == total,
                "invalid span projection")

    size = sum(new)
    token, joint = changes(a["changed_labels"], size - sum(old))
    span = (a["old_only"], a["revised_only"])
    require(all(x <= y <= z for x, y, z in zip(span, joint, token)), "relation of bounds")
    old_scores, revised, loose, stronger = {}, {}, {}, {}
    records, abstain = [], []
    for panel in load()["panels"]:
        r = panel["row"]
        if not r or panel["split"] != "ned":
            continue
        choices = list(witnesses(panel, old))
        if not choices:
            abstain.append(r)
            continue
        old_scores[r], revised[r], loose[r], stronger[r] = set(), set(), set(), set()
        for hits, predictions in choices:
            sufficient(hits, predictions, OVERLAP)
            t, n = sum(hits), sum(predictions)
            shifts = range(-span[0], span[1] + 1)
            if source is not None:
                require(list(construct(*source, hits, predictions)) == list(shifts), "coverage")
            old_scores[r].add(Fraction(200 * t, sum(old) + n))
            revised[r].update(Fraction(200 * (t + k), size + n) for k in shifts)
            loose[r].update(envelope(t, n, size, token))
            stronger[r].update(envelope(t, n, size, joint))
        records.append(dict(row=r, witnesses=[[t, n] for t, n in choices],
                            values=len(revised[r]), low=str(min(revised[r])), high=str(max(revised[r]))))
    require(sorted(revised) == prior["cases"]["old"]["support"], "inconsistent old support")
    require(not pairs(old_scores)["unresolved"], "old order is ambiguous")
    result = pairs(revised)
    orders = ranks(revised)
    require(orders["count"] > 0, "no strict order")
    return dict(feasible=records, abstain=abstain, assessed=comb(len(revised), 2),
                abstained_pairs=comb(len(revised) + len(abstain), 2) - comb(len(revised), 2),
                token=dict(limits=list(token), unresolved=pairs(loose)["unresolved"]),
                joint=dict(limits=list(joint), unresolved=pairs(stronger)["unresolved"]),
                span=dict(limits=list(span), **result), orders=orders)


def comparison(result):
    return tuple(len(result[method]["unresolved"]) for method in ("token", "span"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, help="verify and construct examples from a local ner.tgz")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    result = replay(args.archive)
    if args.json:
        print(json.dumps(dict(result, archive_verified=args.archive is not None), indent=2))
        return
    print("Dutch archive | comparisons:", result["assessed"], "| abstained rows:", result["abstain"])
    for name in ("token", "joint", "span"):
        print(name, result[name]["limits"], "uncertain pairs", len(result[name]["unresolved"]))
    print("Possible strict reversals:", result["span"]["reversals"])
    print("Possible exact ties:", result["span"]["ties"])
    print("Orders by simultaneous reversals:", result["orders"]["inversions"])
    print("Archive and in-memory constructions checked:", args.archive is not None)
    print("Hypothetical fixed predictions only. Original predictions are unknown.")


if __name__ == "__main__":
    main()
