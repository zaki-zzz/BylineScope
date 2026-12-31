"""Independent eight-cell enumeration for the synthetic three-report comparison."""
from collections import defaultdict
from itertools import combinations, product
from math import comb

import paired_report


def printed(left, right, digits):
    """Round the capped two-sided binomial sum directly, including no discordance."""
    m = left + right
    den = 1 << m
    num = min(den, 2 * sum(comb(m, j) for j in range(min(left, right) + 1)))
    scale = 10**digits
    units = (2 * scale * num + den) // (2 * den)
    return f"{units // scale}.{units % scale:0{digits}d}"


def tables(n, a, b, c):
    """Split the AB cells by C in all ways with exactly c successes."""
    for both in range(max(0, a + b - n), min(a, b) + 1):
        groups = (n - a - b + both, b - both, a - both, both)
        for first in product(*(range(k + 1) for k in groups[:3])):
            last = c - sum(first)
            if 0 <= last <= both:
                yield tuple(v for k, yes in zip(groups, (*first, last)) for v in (k - yes, yes))


def discordances(cells):
    """Count directed disagreements directly from 000, 001, ... , 111."""
    for x, y in combinations((4, 2, 1), 2):
        yield (sum(v for i, v in enumerate(cells) if i & x and not i & y),
               sum(v for i, v in enumerate(cells) if i & y and not i & x))


def control():
    import joint_report

    totals = (6, 10, 14)
    percentages = ("30", "50", "70")
    truth = defaultdict(list)
    for cells in tables(20, *totals):
        values = tuple(printed(x, y, 3) for x, y in discordances(cells))
        truth[values].append(cells)
    supports = []
    for a, b in combinations(totals, 2):
        supports.append(sorted({printed(a - i, b - i, 3)
                                for i in range(max(0, a + b - 20), min(a, b) + 1)}))

    results = dict(tables=sum(map(len, truth.values())), reports=0, feasible=len(truth),
                   paired_false_accepts=0, paired_false_rejects=0,
                   joint_false_accepts=0, joint_false_rejects=0)
    for ps in product(*supports):
        results["reports"] += 1
        separate = [paired_report.check("20", a, b, p)["status"] == "compatible"
                    for (a, b), p in zip(combinations(percentages, 2), ps)]
        report = joint_report.check("20", *percentages, *ps)
        expected = ps in truth
        joint = report["status"] == "compatible"
        for name, acceptance in (("paired", all(separate)), ("joint", joint)):
            results[name + "_false_accepts"] += int(acceptance and not expected)
            results[name + "_false_rejects"] += int(not acceptance and expected)

        if report["pair_counts"] != [1, 1, 1] or report["shared"] != 1:
            raise ValueError(f"Missing individually attainable pair for {ps}")
        if report["feasible"] != int(expected):
            raise ValueError(f"Wrong number of feasible totals for {ps}")
        if expected:
            # At this precision the seven overlaps have distinct p values on each edge.
            cells = min(truth[ps], key=lambda row: row[7])
            distances = [x + y for x, y in discordances(cells)]
            witness = dict(totals=list(totals), distances=distances, cells=list(cells))
            if report["witness"] != witness or report["conflict"] is not None:
                raise ValueError(f"Wrong joint table for {ps}")
        elif report["witness"] is not None or report["conflict"] is None:
            raise ValueError(f"Missing joint conflict for {ps}")
    if (results["joint_false_accepts"] >= results["paired_false_accepts"]
            or results["joint_false_rejects"] or results["paired_false_rejects"]):
        raise ValueError("Synthetic control failed")
    return results
