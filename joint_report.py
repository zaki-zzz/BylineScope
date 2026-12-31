"""Check three rounded accuracies and three raw exact McNemar p values on one sample."""
import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from paired_report import canonical, decimal_units, margins, tails, unique_pairs

SCHEMA = "bylinescope.joint.v1"
REASONS = ("perimeter", "AB", "AC", "BC")


def pair_ranges(n, left, right, printed):
    """Map each pair of totals to the inclusive step-two interval of disagreements."""
    target, digits = decimal_units(printed)
    groups = {}
    for a, b in product(left, right):
        # Discordant counts are k and k + |a-b|. Shared right and wrong
        # counts have to stay nonnegative as k increases.
        limit = min(a, b, n - a, n - b)
        groups.setdefault(abs(a - b), []).append((a, b, limit))

    ranges = {}
    for d, pairs in groups.items():
        first = None
        # For fixed d the exact p is nondecreasing in k, even after rounding.
        limit = max(bound for _, _, bound in pairs)
        for k, p in enumerate(tails(d, limit, 10**digits)):
            if p > target:
                break
            if p == target:
                if first is None:
                    first = k
                last = k
        if first is not None:
            for a, b, bound in pairs:
                if first <= bound:
                    ranges[a, b] = (d + 2 * first, d + 2 * min(last, bound))
    return ranges


def exclusion(n, ab, ac, bc):
    if ab[0] + ac[0] + bc[0] > 2 * n:
        return 0
    if ab[0] > ac[1] + bc[1]:
        return 1
    if ac[0] > ab[1] + bc[1]:
        return 2
    if bc[0] > ab[1] + ac[1]:
        return 3
    return None


def example(n, a, b, c, ranges):
    distances = [lo for lo, _ in ranges]
    longest = max(distances)
    deficit = 2 * longest - sum(distances)
    if deficit > 0:
        # The excess is even by pair parity. Equalizing gives perimeter
        # 2 * longest <= 2N. The exclusion checks guarantee enough slack.
        skip = distances.index(longest)
        for i, (lo, hi) in enumerate(ranges):
            if i != skip:
                step = min(deficit, hi - lo)
                distances[i] += step
                deficit -= step

    ab = (a + b - distances[0]) // 2
    ac = (a + c - distances[1]) // 2
    bc = (b + c - distances[2]) // 2
    xyz = max(0, ab + ac - a, ab + bc - b, ac + bc - c)
    cells = [n - a - b - c + ab + ac + bc - xyz, c - ac - bc + xyz,
             b - ab - bc + xyz, bc - xyz, a - ab - ac + xyz, ac - xyz, ab - xyz, xyz]
    return dict(totals=[a, b, c], distances=distances, cells=cells)


def check(size, a, b, c, ab, ac, bc):
    if not isinstance(size, str) or not re.fullmatch(r"[1-9][0-9]{0,3}", size) or int(size) > 5000:
        raise ValueError("N must be an integer from 1 through 5000")
    n = int(size)
    totals = [range(lo, hi + 1) for lo, hi in (margins(n, s) for s in (a, b, c))]
    x, y, z = totals
    xy = pair_ranges(n, x, y, ab)
    xz = pair_ranges(n, x, z, ac)
    yz = pair_ranges(n, y, z, bc)
    pair_counts = [len(xy), len(xz), len(yz)]
    shared = feasible = 0
    excluded = [0] * len(REASONS)
    witness = conflict = None
    for i, j, k in product(x, y, z):
        if (i, j) not in xy or (i, k) not in xz or (j, k) not in yz:
            continue
        shared += 1
        ranges = (xy[i, j], xz[i, k], yz[j, k])
        cause = exclusion(n, *ranges)
        if cause is None:
            feasible += 1
            if witness is None:
                witness = example(n, i, j, k, ranges)
        else:
            excluded[cause] += 1
            if conflict is None:
                conflict = dict(totals=[i, j, k], ranges=list(map(list, ranges)), reason=REASONS[cause])
    if not all(totals):
        status = "no-margins"
    elif not all(pair_counts):
        status = "pair-impossible"
    elif not shared:
        status = "totals-conflict"
    elif not feasible:
        status = "joint-conflict"
    else:
        status = "compatible"
    return dict(schema=SCHEMA, input=[size, a, b, c, ab, ac, bc], status=status,
                pair_counts=pair_counts, shared=shared, feasible=feasible, excluded=excluded,
                witness=witness, conflict=conflict)


def receipt(*args):
    payload = check(*args)
    return dict(payload=payload, sha256=hashlib.sha256(canonical(payload)).hexdigest())


def verify(raw):
    try:
        data = json.loads(raw, object_pairs_hook=unique_pairs)
        args = data["payload"]["input"]
        if not isinstance(args, list) or len(args) != 7:
            raise ValueError("Expected seven inputs")
        actual = receipt(*args)
        if canonical(data) != canonical(actual):
            raise ValueError("Receipt does not match the recomputation")
        return actual
    except (KeyError, TypeError, RecursionError) as exc:
        raise ValueError("Invalid receipt structure") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("values", nargs="*", metavar="VALUE", help="N A_percent B_percent C_percent pAB pAC pBC")
    parser.add_argument("--verify", type=Path, help="recompute a saved JSON report")
    args = parser.parse_args()
    try:
        if args.verify and not args.values:
            result = verify(args.verify.read_bytes())
            print("Verified", result["sha256"], result["payload"]["status"])
        elif not args.verify and len(args.values) == 7:
            print(json.dumps(receipt(*args.values), indent=2))
        else:
            parser.error("give N A_percent B_percent C_percent pAB pAC pBC, or --verify FILE")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
