"""Independent inverse count replay for the bounded entity-table experiment."""
import re


def _inputs(scores, limit):
    if type(limit) is not int or not 1 <= limit <= 51_943:
        raise ValueError("expected a positive count up to 51943")
    if not isinstance(scores, (list, tuple)) or len(scores) != 3:
        raise ValueError("expected precision, recall and F1")
    centers = []
    for text in scores:
        if (not isinstance(text, str) or not re.fullmatch(r"[0-9]{2}\.[0-9]{2}", text)
                or not "20.00" <= text <= "99.00"):
            raise ValueError("expected a two-place percentage from 20.00 to 99.00")
        centers.append(2 * int(text.replace(".", "")))
    return centers


def _denominators(numerator, center):
    # One unit here is 0.005 percentage points. Include both endpoints.
    return (numerator + center) // (center + 1), numerator // (center - 1)


def possible(scores, cap: int) -> set[int]:
    """Return every compatible gold count in 1..cap in linear time and space."""
    p, r, f = _inputs(scores, cap)
    delta = [0] * (cap + 2)
    for tp in range(1, cap + 1):
        scaled = 20_000 * tp
        g0, g1 = _denominators(scaled, r)
        if g0 > cap:
            break
        if g0 > g1:
            continue
        n0, n1 = _denominators(scaled, p)
        s0, s1 = _denominators(2 * scaled, f)
        if n0 > n1 or s0 > s1:
            continue
        # For fixed tp, every integer prediction count n in [n0,n1] works
        # for precision. F1 bounds the sum G+n. Moving n by one shifts
        # [s0-n,s1-n] by one, leaving no holes even for a singleton sum.
        low, high = max(g0, s0 - n1), min(cap, g1, s1 - n0)
        if low <= high:
            delta[low] += 1
            delta[high + 1] -= 1
    active = 0
    totals = set()
    for gold in range(1, cap + 1):
        active += delta[gold]
        if active:
            totals.add(gold)
    return totals


def feasible(scores, gold: int) -> bool:
    """Enumerate count pairs directly for one fixed-gold control."""
    p, r, f = _inputs(scores, gold)
    for tp in range(1, gold + 1):
        scaled = 20_000 * tp
        if abs(scaled - r * gold) > gold:
            continue
        n0, n1 = _denominators(scaled, p)
        for predicted in range(n0, n1 + 1):
            total = gold + predicted
            if abs(2 * scaled - f * total) <= total:
                return True
    return False
