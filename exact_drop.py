"""Exact inclusive tails for the maximum standardized one-sided accuracy drop."""
import argparse
from decimal import Decimal, localcontext
from functools import lru_cache
from fractions import Fraction
import json


def score_key(difference, flips):
    """Signed square preserves the order of difference / sqrt(flips)."""
    return Fraction(difference * abs(difference), flips)


@lru_cache(maxsize=256)
def prefix(n, stop):
    """Number of binary outcomes with fewer than stop successes."""
    if stop <= 0:
        return 0
    if stop > n:
        return 1 << n
    if stop * 2 > n + 1:
        return (1 << n) - prefix(n, n - stop + 1)
    total = 0
    term = 1
    for i in range(stop):
        total += term
        term = term * (n - i) // (i + 1)
    return total


def cutoff(n, observed, *, strict):
    """First k with z(k,n) > observed, or >= observed when strict is false."""
    lo, hi = 0, n + 1
    while lo < hi:
        mid = (lo + hi) // 2
        gap = 2 * mid - n
        left = gap * abs(gap) * observed.denominator
        right = n * observed.numerator
        if left < right or (strict and left == right):
            lo = mid + 1
        else:
            hi = mid
    return lo


def counts(pairs):
    """Count outcomes in each tail, or abstain if no task has flips."""
    if not isinstance(pairs, (list, tuple)) or not 1 <= len(pairs) <= 64:
        raise ValueError("expected 1 to 64 task pairs")
    tasks = []
    total = 0
    for i, pair in enumerate(pairs):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2 or any(
            type(x) is not int or x < 0 for x in pair
        ):
            raise ValueError("expected nonnegative integer pairs")
        b, c = pair
        total += b + c
        if total > 20000:
            raise ValueError("at most 20000 disagreements")
        if b + c:
            tasks.append((i, b + c, score_key(b - c, b + c)))
    if not tasks:
        return None
    observed = max(score for _, _, score in tasks)
    below = at_most = 1
    for _, n, _ in tasks:
        below *= prefix(n, cutoff(n, observed, strict=False))
        at_most *= prefix(n, cutoff(n, observed, strict=True))
    return dict(bits=total, active=len(tasks),
                winners=[i for i, _, x in tasks if x == observed],
                upper=(1 << total) - below, lower=at_most, tie=at_most - below)


def probability(numerator, bits):
    with localcontext() as ctx:
        ctx.prec = 32
        return Decimal(numerator) / Decimal(1 << bits)


def report(pairs):
    result = counts(pairs)
    if result is None:
        return {"status": "no-disagreements"}
    bits = result["bits"]
    out = dict(status="ok", denominator_power=bits, active=result["active"],
               winners=result["winners"])
    for tail in ("upper", "lower", "tie"):
        v = result[tail]
        out[tail] = dict(events_hex=hex(v), p=format(probability(v, bits), ".11E") if v else "0")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", nargs="+", metavar="B,C",
                        help="baseline-only correct,variant-only correct for one task")
    args = parser.parse_args()
    try:
        rows = [[int(value) for value in pair.split(",")] for pair in args.pairs]
        print(json.dumps(report(rows), indent=2))
    except ValueError as error:
        parser.error(str(error))
