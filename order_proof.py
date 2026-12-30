"""Check shared-label ranking certificates with integer arithmetic. Python 3.10+."""

import hashlib
import json
import math
from fractions import Fraction
from itertools import combinations, pairwise, product
from pathlib import Path

DIGEST = "6f835875c0a745bc4a161e44e3cfca85003cfccea00e453df1f1d99d78dea130"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate object key")
    return data


def integer(x):
    require(type(x) is int, "integer required")
    return x


def fields(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()), f"expected {names}")


def vector(xs, size):
    require(type(xs) is list and len(xs) == size, f"expected {size} integers")
    return tuple(map(integer, xs))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def extrema(h, den, changes, gold, caps):
    """Exact ratio extrema. At the optimum, support of H - ratio*D is zero."""
    require(den + sum(min(0, a)*n for a, n in zip(gold, caps)) > 0, "denominator")
    for sign in (-1, 1):
        ratio = Fraction(h, den)
        while True:
            a, b = ratio.numerator, ratio.denominator
            chosen = [n if sign*(b*x - a*y) > 0 else 0
                      for x, y, n in zip(changes, gold, caps)]
            new = Fraction(h + dot(changes, chosen), den + dot(gold, chosen))
            if new == ratio:
                yield ratio
                break
            require(sign*(new - ratio) > 0, "ratio did not improve")
            ratio = new


def extensions(remaining, locks):
    """Each unlocked first choice starts a disjoint family of orders."""
    if not remaining:
        yield ()
    for first in remaining:
        if not any((j, first) in locks for j in remaining):
            for tail in extensions(remaining - {first}, locks):
                yield (first,) + tail


class Table:
    def __init__(self, data, start, files):
        systems = data["systems"][:files]
        self.ids = set(range(1, files + 1))
        self.p = [0] + [r["predicted"] for r in systems]
        self.caps = tuple(row[-1] for row in data["effects"])
        self.h = [data["gold"][start]] + [r["hits"][start] for r in systems]
        self.delta = [tuple((1 - 2*start)*row[i] for row in data["effects"])
                      for i in range(files + 1)]
        other = [data["gold"][1-start]] + [r["hits"][1-start] for r in systems]
        require(sum(self.caps) == 186 and self.totals(self.caps) == other, "endpoints")
        scores = self.scores(self.h)
        require(len(set(scores.values())) == files, "starting tie")
        self.base = tuple(sorted(self.ids, key=scores.get, reverse=True))
        self.bounds = {i: tuple(extrema(self.h[i], self.p[i]+self.h[0], self.delta[i],
                                        self.delta[0], self.caps)) for i in self.ids}
        self.locks = set()
        for i, j in combinations(self.base, 2):
            best = self.h[j] - self.h[i] + sum(
                n*max(0, y-x) for n, x, y in zip(self.caps, self.delta[i], self.delta[j]))
            if best < self.thresholds(j, i, True)[0]:
                self.locks.add((i, j))

    def totals(self, counts):
        return [h + dot(row, counts) for h, row in zip(self.h, self.delta)]

    def scores(self, totals):
        return {i: Fraction(totals[i], self.p[i]+totals[0]) for i in self.ids}

    def witness(self, counts, order, fixed):
        if counts is None:
            return None
        x = vector(counts, len(self.caps))
        require(all(0 <= y <= cap for y, cap in zip(x, self.caps)), "count range")
        totals = self.totals(x)
        require(not fixed or totals[0] == self.h[0], "gold changed")
        scores = self.scores(totals)
        # Stable sort preserves the starting order within every tie.
        require(tuple(sorted(self.base, key=scores.get, reverse=True)) == order,
                "witness order")
        return sum(x)

    def thresholds(self, j, i, strict):
        values = [(self.p[j] - self.p[i])*r for r in self.bounds[i]]
        return sorted(math.floor(v)+1 if strict else math.ceil(v) for v in values)

    def constraints(self, order, fixed):
        rows, splits = [], {}
        dg = self.delta[0]
        if fixed:
            rows.extend([(dg, 0), (tuple(-v for v in dg), 0)])
        for k, (j, i) in enumerate(pairwise(order)):
            if (j, i) in self.locks:
                continue
            strict = self.base.index(j) > self.base.index(i)
            low, high = self.thresholds(j, i, strict)
            require(high <= low+1, "threshold range too large")
            a = tuple(y-x for y, x in zip(self.delta[j], self.delta[i]))
            b = low - self.h[j] + self.h[i]
            rows.append((a, b))
            if high > low:
                diff = self.p[j] - self.p[i]
                c = tuple(low*g - diff*t for g, t in zip(dg, self.delta[i]))
                rhs = int(strict) + diff*self.h[i] - low*(self.p[i] + self.h[0])
                splits[k] = ((a, b+1), (c, rhs))
        return rows, splits


def leaf(d, weights, rows, lo, hi, cost):
    require(integer(d) >= 0 and (d == 0 or cost is not None), "invalid dual scale")
    w = vector(weights, len(rows))
    require(all(v >= 0 for v in w), "negative multiplier")
    # For every feasible x, d*sum(x) >= w*b - max_box((w*A-d)*x).
    z = [-d]*len(lo)
    bound = 0
    for factor, (a, b) in zip(w, rows):
        if factor:
            bound += factor*b
            z = [v + factor*t for v, t in zip(z, a, strict=True)]
    bound -= sum(v*(u if v > 0 else l) for v, l, u in zip(z, lo, hi, strict=True))
    require(bound > (d*(cost-1) if d else 0), "insufficient bound")


def tree(node, rows, splits, lo, hi, cost):
    match node:
        case ["dual", d, w]:
            leaf(d, w, rows, lo, hi, cost)
        case ["pair", k, left, right]:
            require(integer(k) in splits, "invalid pair")
            a, b = splits[k]
            tree(left, rows + [a], splits, lo, hi, cost)
            tree(right, rows + [b], splits, lo, hi, cost)
        case ["box", k, t, left, right]:
            require(0 <= integer(k) < len(lo) and lo[k] <= integer(t) < hi[k], "box")
            tree(left, rows, splits, lo, hi[:k] + (t,) + hi[k+1:], cost)
            tree(right, rows, splits, lo[:k] + (t+1,) + lo[k+1:], hi, cost)
        case _:
            raise ValueError("invalid proof node")


def verify(folder: Path):
    raw = (folder / "outputs03.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == DIGEST, "input digest")
    data = json.loads(raw)["projection"]
    atlas = json.loads((folder / "orders03.json").read_bytes(), object_pairs_hook=unique,
                       parse_float=integer, parse_constant=integer)
    require(type(atlas) is list, "atlas array")
    settings = set(product((0, 1), (10, 12), (False, True)))
    for case in atlas:
        fields(case, "start files fixed rows")
        s, n, fixed = integer(case["start"]), integer(case["files"]), case["fixed"]
        require(type(fixed) is bool and (s, n, fixed) in settings, "unexpected setting")
        settings.remove((s, n, fixed))
        table = Table(data, s, n)
        pending = set(extensions(table.ids, table.locks))
        require(type(case["rows"]) is list, "rows array")
        for row in case["rows"]:
            fields(row, "order counts proof")
            order = vector(row["order"], n)
            require(order in pending, "duplicate or invalid order")
            pending.remove(order)
            try:
                cost = table.witness(row["counts"], order, fixed)
                rows, splits = table.constraints(order, fixed)
                tree(row["proof"], rows, splits, (0,)*len(table.caps), table.caps, cost)
            except ValueError as err:
                raise ValueError(f"{s=} {n=} {fixed=} {order=} {err}") from err
        require(not pending, "missing order")
    require(not settings, "missing setting")
    return atlas
