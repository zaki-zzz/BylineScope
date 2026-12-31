"""Invert two rounded accuracies and a printed exact conditional McNemar p."""
import argparse
import hashlib
import json
import re
from pathlib import Path

SCHEMA = "bylinescope.paired.v1"


def decimal_units(text, percent=False):
    if not isinstance(text, str) or not re.fullmatch(
            r"(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,4})?" if percent else r"[01]\.[0-9]{1,6}", text):
        raise ValueError("Use plain percentages (0–4 decimal places) and p (1–6 decimal places)")
    digits = len(text.partition(".")[2])
    units = int(text.replace(".", ""))
    if units > (100 if percent else 1) * 10**digits:
        raise ValueError("Percentages must be in [0,100] and p in [0,1]")
    return units, digits


def margins(n, text):
    units, digits = decimal_units(text, percent=True)
    # Solve (2u-1)n <= 200 * scale * count < (2u+1)n.
    factor = 200 * 10**digits
    left = ((2 * units - 1) * n + factor - 1) // factor
    right = ((2 * units + 1) * n - 1) // factor
    return max(0, left), min(n, right)


def tails(d, limit, scale):
    """p bins for discordant cells k and k+d, from k=0 through limit."""
    m = d
    total = edge = 1  # sum C(m,0..k) and C(m,k)
    den = 1 << d
    for k in range(limit + 1):
        yield (min(den, 2 * total) * scale + den // 2) // den
        if k == limit:
            break
        # Two Pascal steps move from (m,k) to (m+2,k+1).
        total = 4 * total + edge * (m - k) // (k + 1) - edge
        edge = edge * (m + 2) * (m + 1) // ((k + 1) * (m + 1 - k))
        den *= 4
        m += 2


def check(size, a, b, printed):
    if not isinstance(size, str) or not re.fullmatch(r"[1-9][0-9]{0,3}", size) or int(size) > 5000:
        raise ValueError("N must be an integer from 1 through 5000")
    n = int(size)
    al, ah = margins(n, a)
    bl, bh = margins(n, b)
    target, digits = decimal_units(printed)
    scale = 10**digits
    counts = {}
    examples = {}
    for delta in range(al - bh, ah - bl + 1):
        # Group by the signed difference in totals. s is the smaller total.
        d = abs(delta)
        extra_a, extra_b = max(delta, 0), max(-delta, 0)
        lo = max(al - extra_a, bl - extra_b)
        hi = min(ah - extra_a, bh - extra_b)
        if lo > hi:
            continue
        limit = min(hi, n - d - lo, (n - d) // 2)
        for k, p in enumerate(tails(d, limit, scale)):
            first, last = max(k, lo), min(n - d - k, hi)
            counts[p] = counts.get(p, 0) + last - first + 1
            cells = [first - k, k + extra_a, k + extra_b, n - d - k - first]
            if p not in examples or cells < examples[p]:
                examples[p] = cells

    def entry(p):
        if p is None:
            return None
        return dict(p=f"{p // scale}.{p % scale:0{digits}d}", count=counts[p], cells=examples[p])

    support = sorted(counts)
    matched = counts.get(target, 0)
    return dict(schema=SCHEMA, input=[size, a, b, printed], tables=sum(counts.values()),
                matched=matched, bins=[[p, counts[p]] for p in support],
                status="compatible" if matched else "incompatible" if counts else "no-margins",
                lower=entry(max((p for p in support if p < target), default=None)),
                hit=entry(target) if matched else None,
                higher=entry(min((p for p in support if p > target), default=None)))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def receipt(*args):
    payload = check(*args)
    return dict(payload=payload, sha256=hashlib.sha256(canonical(payload)).hexdigest())


def unique_pairs(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON key")
    return result


def verify(raw):
    try:
        data = json.loads(raw, object_pairs_hook=unique_pairs)
        args = data["payload"]["input"]
        if not isinstance(args, list) or len(args) != 4:
            raise ValueError("Expected four inputs")
        actual = receipt(*args)
        if canonical(data) != canonical(actual):
            raise ValueError("Receipt does not match the recomputation")
        return actual
    except (KeyError, TypeError, RecursionError) as exc:
        raise ValueError("Invalid receipt structure") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("values", nargs="*", metavar="VALUE", help="N A_percent B_percent p")
    parser.add_argument("--verify", type=Path, help="recompute a saved JSON report")
    args = parser.parse_args()
    try:
        if args.verify and not args.values:
            result = verify(args.verify.read_bytes())
            print("Verified", result["sha256"], result["payload"]["status"])
        elif not args.verify and len(args.values) == 4:
            print(json.dumps(receipt(*args.values), indent=2))
        else:
            parser.error("give N A_percent B_percent p, or --verify FILE")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
