"""Exact sensitivity of Dutch pooled F1 rankings to whole-sentence edits."""
import argparse
from itertools import combinations
import json
from math import gcd
from pathlib import Path

import archive_counts
import revision_bounds
from archive_counts import require
from sentence_edits import read_histogram

# (old-only, revised-only, number of changed sentences). No sentence IDs.
EDITS = [[0, 1, 10], [1, 0, 5], [1, 1, 22], [2, 0, 1], [2, 1, 1]]


def states(edits):
    """Keep one witness per triple, including every possible exact cost."""
    plans = {(0, 0, 0): []}
    for r, a, count in edits:
        require(r >= 0 and a >= 0 and r + a and count > 0, "invalid edit group")
        plans = {(k + n, old + n * r, new + n * a): plan + [n]
                 for (k, old, new), plan in plans.items() for n in range(count + 1)}
    return sorted((*key, plan) for key, plan in plans.items())


def compare(rows, gold, removed, added):
    """A tie needs integer hits proportional to the reduced denominator pair."""
    for (i, t, n), (j, u, m) in combinations(rows, 2):
        d, e = gold + n, gold + m
        common = gcd(d, e)
        left, right = d // common, e // common
        low = max((t - removed + left - 1) // left, (u - removed + right - 1) // right)
        high = min((t + added) // left, (u + added) // right)
        yield (i, j), (t - removed) * e < (u + added) * d, low <= high


def strict(rows, gold, removed, added):
    """Try each strict order once, taking the largest legal hit count per position."""
    maximum, witness, count = -1, [], 0
    pool = [(i, t - removed, t + added, n + gold) for i, t, n in rows]

    def visit(left, prefix, numerator, denominator, inversions):
        nonlocal maximum, witness, count
        if not left:
            count += 1
            if inversions > maximum:
                maximum, witness = inversions, prefix
            return
        for i, lo, hi, d in left:
            h = min(hi, (numerator * d - 1) // denominator)
            if h < lo or any(j != i and floor * d >= h * e for j, floor, _, e in left):
                continue
            visit([x for x in left if x[0] != i], prefix + [[i, h]], h, d,
                  inversions + sum(j > i for j, _ in prefix))

    visit(pool, [], 1, 1, 0)
    return count, maximum, witness


def analyse(rows, original, edits):
    cap = sum(n for _, _, n in edits)
    loss, gain = (sum(g[k] * g[2] for g in edits) for k in (0, 1))
    require(all(loss <= t <= original - loss and n - t >= gain
                for _, t, n in rows), "integer hit domain needs more slack")
    require(all(i < j and t * (m + original) > u * (n + original)
                for (i, t, n), (j, u, m) in combinations(rows, 2)), "old order")
    scenarios = states(edits)
    first, tied, cache = {}, {}, {}
    relaxed, capped, exact, ties = ([set() for _ in range(cap + 1)] for _ in range(4))
    max_r, max_a = (max(x[i] for x in edits) for i in (0, 1))
    joint = [None] * (cap + 1)
    for k, r, a, plan in scenarios:
        gold = original - r + a
        for pair, flip, tie in compare(rows, gold, r, a):
            if flip:
                first.setdefault(pair, [*pair, k, r, a, plan])
                exact[k].add(pair)
            if tie:
                tied.setdefault(pair, [*pair, k, r, a, plan])
                ties[k].add(pair)
        # Give the aggregate-only control the same attainable gold sizes.
        bound = min(loss, gain + r - a) if k else 0
        for pair, flip, tie in compare(rows, gold, bound, bound + a - r):
            if flip or tie:
                relaxed[k].add(pair)
        # A stronger control knows the largest single-sentence edits per side.
        upper = min(bound, k * max_r, k * max_a + r - a)
        for pair, flip, tie in compare(rows, gold, upper, upper + a - r):
            if flip or tie:
                capped[k].add(pair)
        if (r, a) not in cache:
            cache[r, a] = strict(rows, gold, r, a)
        count, inv, order = cache[r, a]
        require(count > 0, "no strict order")
        if not joint[k] or inv > joint[k]["maximum"]:
            joint[k] = dict(k=k, removed=r, added=a, plan=plan, maximum=inv, order=order)

    def cumulative(sets):
        seen, sizes = set(), []
        for item in sets:
            seen.update(item)
            sizes.append(len(seen))
        return sizes

    unresolved = [f | t for f, t in zip(exact, ties)]
    require(all(x <= y <= z for x, y, z in zip(unresolved, capped, relaxed)), "invalid relaxation")
    frontier = []
    for item in joint:
        if not frontier or item["maximum"] > frontier[-1]["maximum"]:
            frontier.append(item)
    count, maximum, _ = cache[loss, gain]
    return dict(gold=original, rows=rows, edits=edits, states=len(cache), costs=len(scenarios),
                first=sorted(first.values()), ties=sorted(tied.values()),
                tie_budgets=[[k, sorted(map(list, s))] for k, s in enumerate(ties) if s],
                exact_flips=list(map(len, exact)), exact_max=[x["maximum"] for x in joint],
                frontier=frontier, full=dict(orders=count, maximum=maximum),
                unrestricted=cumulative(relaxed), capped=cumulative(capped), unresolved=cumulative(unresolved))


def replay(path=None, *, prior=None):
    archive = archive_counts.replay(path)
    if path is not None:
        require(read_histogram(path) == EDITS, "sentence projection differs")
    require(sum(n for _, _, n in EDITS) == archive["alignment"]["changed_sentences"],
            "sentence count mismatch")
    if prior is None:
        prior = revision_bounds.replay(path)
    require([sum(g[k] * g[2] for g in EDITS) for k in (0, 1)] == prior["span"]["limits"],
            "span totals mismatch")
    rows = []
    for item in prior["feasible"]:
        require(len(item["witnesses"]) == 1, "needs a unique old count vector")
        hits, predicted = item["witnesses"][0]
        rows.append([item["row"], sum(hits), sum(predicted)])
    result = analyse(rows, sum(archive["cases"]["old"]["gold"]), EDITS)
    require(result["full"] == dict(orders=prior["orders"]["count"],
                                   maximum=prior["orders"]["maximum"]), "endpoint changed")
    return result


def comparison(report):
    """Unresolved pair-budget cells over the 38 intermediate budgets."""
    return tuple(sum(report[key][1:-1]) for key in ("capped", "unresolved"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = replay(args.archive)
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print("First possible strict reversal (rows, sentences):", [x[:3] for x in result["first"]])
    print("Exact tie budgets:", result["tie_budgets"])
    print("Budget, maximum joint reversals:", [(x["k"], x["maximum"]) for x in result["frontier"]])
    print("Aggregate control:", sum(result["unrestricted"][1:-1]))
    print("Unresolved pair-budget cells (capped, exact):", comparison(result))
    print("Fixed hypothetical predictions. Archive checked:", args.archive is not None)


if __name__ == "__main__":
    main()
