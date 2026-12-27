"""Check pooled entity scores against a gold count using closed rounding bins."""
import re


# A half unit in the last displayed place is 0.005 percentage points.
SCALE = 20_000


def _bin(value):
    if type(value) is not str or not re.fullmatch(r"(?:0|[1-9][0-9]?|100)\.[0-9]{2}", value):
        raise ValueError("expected a percentage with two decimal places")
    center = 2 * int(value.replace(".", ""))
    if not 0 < center <= SCALE:
        raise ValueError("expected a positive percentage up to 100.00")
    return center - 1, min(center + 1, SCALE)


def _ceil(a, b):
    return (a + b - 1) // b


def check(gold, precision, recall, f1, *, pooled):
    """Return the first feasible [true positives, predictions] in lexical order.

    All ratios use the same integer scale S. Recall bounds t via S*t/gold.
    Fix t, then invert precision S*t/n and F1 2*S*t/(gold+n) to intersect
    the allowed integer ranges of n. At most 101 values of t need checking
    because the recall bin is at most 2 units wide and gold <= 1,000,000.
    """
    if type(gold) is not int or not 1 <= gold <= 1_000_000:
        raise ValueError("expected an integer gold count in 1..1000000")
    pl, ph = _bin(precision)
    rl, rh = _bin(recall)
    fl, fh = _bin(f1)
    if pooled is not True:
        return dict(state="unverified", witness=None, continuous=None)

    # The harmonic mean increases in both inputs. Cross-multiply at
    # opposite corners to test exact intersection with the displayed F1 bin.
    continuous = (2 * pl * rl <= fh * (pl + rl) and
                  2 * ph * rh >= fl * (ph + rh))
    witness = _witness(gold, (pl, ph, rl, rh, fl, fh))
    return dict(state="compatible" if witness else "difference",
                witness=witness, continuous=continuous)


def _witness(gold, bounds):
    pl, ph, rl, rh, fl, fh = bounds
    for t in range(_ceil(rl * gold, SCALE), rh * gold // SCALE + 1):
        a = SCALE * t
        lower = max(t, _ceil(a, ph), _ceil(2 * a, fh) - gold)
        upper = min(a // pl, 2 * a // fl - gold)
        if lower <= upper:
            return [t, lower]
    return None


def possible_totals(scores, cap):
    """Project one rounded score triple onto G, conditional on pooled counts."""
    if type(cap) is not int or not 1 <= cap <= 1_000_000:
        raise ValueError("expected a bounded search")
    if len(scores) != 3:
        raise ValueError("three scores required")
    bounds = tuple(x for score in scores for x in _bin(score))
    return {g for g in range(1, cap + 1) if _witness(g, bounds) is not None}
