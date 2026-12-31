"""Replay the numerical comparison in DROP.md without rerunning a model."""
import argparse
from decimal import Decimal, localcontext
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

import exact_drop as exact

HASH = "8d184d5e8c1385599e7475d9fd317a4e2013c19c4b9dd8d0ae6bd990848fdb6c"


def span(n, text, closed=False):
    """Integer interval for a percentage printed to two decimal places."""
    twice = 2 * int(Decimal(text) * 100)
    low = max(0, (n * (twice - 1) + 19999) // 20000)
    high = min(n, (n * (twice + 1) - int(not closed)) // 20000)
    if high < low:
        raise ValueError("no compatible count")
    return [low, high]


def accuracy(tasks, pooled, closed=False):
    ranges = [span(n, value, closed) for n, value in tasks]
    lo, hi = map(sum, zip(*ranges))
    a, b = span(sum(n for n, _ in tasks), pooled, closed)
    return dict(tasks=ranges, total=[lo, hi], pooled=[a, b], gap=max(0, lo - b, a - hi))


def implications(n, summary):
    """Use only the displayed flip rate and pooled p to constrain b,c."""
    low, high = span(n, summary[-1])
    printed = Decimal(summary[3])
    scale = 10 ** -printed.as_tuple().exponent
    center = 2 * int(printed * scale)
    compatible, tested = [], 0
    for f in range(low, high + 1):
        outcomes = tail = 1 << f
        for b in range(f + 1):
            tested += 1
            if (center - 1) * outcomes <= 2 * scale * tail <= (center + 1) * outcomes:
                compatible.append([b, f - b])
            tail -= comb(f, b)
    return dict(flips=[low, high], tested=tested, pairs=compatible)


def combine(ps):
    """Fisher chi-square reference, evaluated by the integer-shape gamma tail."""
    with localcontext() as ctx:
        ctx.prec = 50
        q = -sum(x.ln() for x in ps)
        term = total = Decimal(1)
        for i in range(1, len(ps)):
            term *= q / i
            total += term
        return (-q).exp() * total


def binomial(b, c):
    return exact.probability((1 << (b + c)) - exact.prefix(b + c, b), b + c)


def printed_match(text, value):
    p = Decimal(text)
    if not p:
        return "printed-zero"
    step = Decimal(1).scaleb(p.as_tuple().exponent)
    return "within" if 2 * abs(p - value) <= step else "outside"


def prediction(p, samples=250000):
    """Central 99% count interval under the default simulation, via mode ratios."""
    with localcontext() as ctx:
        ctx.prec = 44
        if p == 0 or p == 1:
            return [int(p) * samples] * 2
        mode = int((samples + 1) * p)
        terms = {mode: Decimal(1)}
        for step, odds in ((-1, (1 - p) / p), (1, p / (1 - p))):
            k = mode
            while 0 <= k + step <= samples:
                i = k if step == -1 else samples - k
                mass = terms[k] * i * odds / (samples - i + 1)
                # Remaining weights decrease. Fewer than samples terms are omitted.
                if mass * samples < Decimal("1e-30"):
                    break
                k += step
                terms[k] = mass
        total = sum(terms.values())
        targets = [total / 200, total * 199 / 200]
        bounds = []
        partial = Decimal(0)
        for i in range(min(terms), max(terms) + 1):
            partial += terms[i]
            while targets:
                if abs(partial - targets[0]) < Decimal("1e-25"):
                    raise ArithmeticError("uncertain discrete quantile")
                if partial < targets[0]:
                    break
                bounds.append(i)
                targets.pop(0)
        return bounds


def simulation(text, p, samples=250000):
    lo, hi = prediction(p, samples)
    v = Decimal(text)
    half = Decimal(1).scaleb(v.as_tuple().exponent) / 2 if v else Decimal(0)
    # Intersect integer counts, rather than just overlapping two real intervals.
    a = int(((v - half) * samples).to_integral_value(rounding="ROUND_CEILING"))
    b = int(((v + half) * samples).to_integral_value(rounding="ROUND_FLOOR"))
    return dict(band=[lo, hi], compatible=max(lo, a) <= min(hi, b))


def compare(row):
    pairs = row["pairs"]
    _, _, _, pooled, maximum, fisher, _ = row["summary"]
    t = exact.counts(pairs)
    bp, cp = map(sum, zip(*pairs))
    pm = exact.probability(t["upper"], t["bits"])
    lower = exact.probability(t["lower"], t["bits"])
    pp = binomial(bp, cp)
    pf = combine([binomial(b, c) for b, c in pairs if b + c])
    same = [(Decimal(p) < Decimal(".05")) == (v < Decimal(".05"))
            for p, v in zip([pooled, maximum, fisher], [pp, pm, pf])]
    return dict(table=row["table"], name=row["name"], pooled=format(pp, ".11E"),
                fisher=format(pf, ".11E"), maximum=format(pm, ".11E"),
                lower=format(lower, ".11E"), tie=format(exact.probability(t["tie"], t["bits"]), ".11E"),
                pooled_match=printed_match(pooled, pp), fisher_match=printed_match(fisher, pf),
                same_decisions=sum(same), below_step=pm < Decimal(1) / 250000,
                upper_mc=simulation(maximum, pm), lower_mc=simulation(maximum, lower),
                opposite_decision=(lower < Decimal(".05")) != (Decimal(maximum) < Decimal(".05")))


def check_margins(entry, hits, tasks):
    if len(hits) != len(tasks):
        raise ValueError("missing tasks")
    for correct, (n, printed) in zip(hits, tasks):
        lo, hi = span(n, printed)
        if not lo <= correct <= hi:
            raise ValueError("inconsistent task accuracy")
    pooled = Decimal(100 * sum(hits)) / sum(n for n, _ in tasks)
    if printed_match(entry["summary"][0], pooled) != "within":
        raise ValueError("inconsistent pooled accuracy")


def check_effects(entry, tasks):
    n = sum(size for size, _ in tasks)
    b, c = map(sum, zip(*entry["pairs"]))
    se = (Decimal(b + c) - Decimal((b - c) ** 2) / n).sqrt()
    for i, x in [(1, b - c), (2, se), (6, b + c)]:
        if printed_match(entry["summary"][i], Decimal(100) * x / n) != "within":
            raise ValueError("inconsistent effect, standard error or flip rate")


def replay(pdf=None):
    raw = (ROOT / "evidence/drop.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != HASH:
        raise ValueError("changed transcription")
    data = json.loads(raw)
    if pdf is not None:
        import drop_source
        if drop_source.extract(pdf) != data:
            raise ValueError("local PDF does not match the numerical transcription")
    ranges, tests = [], []
    inferred = None
    baselines = {}
    task_cells = 0
    for row in data["rows"]:
        tasks = [(n, pct) for n, pct in zip(data["sizes"], row["task_pct"]) if pct is not None]
        summary = row["summary"]
        check = accuracy(tasks, summary[0])
        closed = accuracy(tasks, summary[0], closed=True)
        ranges.append(dict(table=row["table"], name=row["name"], total=check["total"],
                           pooled=check["pooled"], gap=check["gap"], closed_gap=closed["gap"]))
        if summary[1] is None:
            base, base_tasks = row, tasks
        elif "pairs" in row:
            left, right = ([d + pair[i] for d, pair in zip(row["both"], row["pairs"])]
                           for i in (0, 1))
            if baselines.setdefault(row["table"], left) != left:
                raise ValueError("inconsistent baseline counts")
            check_margins(base, left, base_tasks)
            check_margins(row, right, tasks)
            check_effects(row, tasks)
            task_cells += len(right)
            tests.append(compare(row))
        elif summary[1] is not None:
            inferred = implications(sum(n for n, _ in tasks), summary)
    task_cells += sum(map(len, baselines.values()))
    return dict(ranges=ranges, tests=tests, inferred=inferred, checked_task_cells=task_cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", help="verify the inputs with Poppler and a pinned local PDF")
    print(json.dumps(replay(parser.parse_args().pdf), indent=2))
