"""Optional proof discovery. Verify every result with order_proof.py before use."""

import itertools
import json
import math
import sys
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import highspy as hs
import numpy as np

raw = (Path(__file__).resolve().parents[2] / "evidence" / "outputs03.json").read_bytes()
if sha256(raw).hexdigest() != "6f835875c0a745bc4a161e44e3cfca85003cfccea00e453df1f1d99d78dea130":
    raise ValueError("Unexpected numerical input")
projection = json.loads(raw)["projection"]
predicted = [row["predicted"] for row in projection["systems"]]
caps = np.array([row[-1] for row in projection["effects"]])


class Setting:
    def __init__(self, s, n):
        self.h = [r["hits"][s] for r in projection["systems"]]
        self.g = projection["gold"][s]
        self.effects = np.array([x[:-1] for x in projection["effects"]]) * (1 - 2 * s)
        self.rank = sorted(range(n), key=lambda i: Fraction(-self.h[i], self.g + predicted[i]))
        self.intervals = [tuple(self.ratio(i, sign) for sign in [-1, 1]) for i in range(n)]
        self.locks = set()
        for i, j in itertools.combinations(self.rank, 2):
            if (
                int(np.maximum(self.effects[:, j + 1] - self.effects[:, i + 1], 0) @ caps)
                + self.h[j]
                - self.h[i]
                < self.level(j, i)[0]
            ):
                self.locks.add((i, j))

    def ratio(self, i, sign):
        """Select increments by the sign of their linear residual at the current ratio."""
        h = self.h[i]
        d = predicted[i] + self.g
        r = Fraction(h, d)
        a, b = self.effects[:, i + 1], self.effects[:, 0]
        for _ in range(100):
            take = caps * (sign * (a * r.denominator - b * r.numerator) > 0)
            v = Fraction(h + int(a @ take), d + int(b @ take))
            if v == r:
                return v
            r = v
        raise ValueError

    def level(self, j, i):
        strict = self.rank.index(i) < self.rank.index(j)
        q = [z * (predicted[j] - predicted[i]) for z in self.intervals[i]]
        low = [math.floor(a) + 1 if strict else math.ceil(a) for a in q]
        return min(low), max(low), int(strict)

    def candidates(self, prefix=()):
        if len(prefix) == len(self.rank):
            yield prefix
        for j in self.rank:
            if j not in prefix and all(i in prefix for i, b in self.locks if b == j):
                yield from self.candidates(prefix + (j,))

    def constraints(self, order, fixed):
        gold_delta = self.effects[:, 0]
        rows = [(gold_delta, 0), (-gold_delta, 0)] if fixed else []
        alternatives = {}
        for k, (j, i) in enumerate(itertools.pairwise(order)):
            if (j, i) in self.locks:
                continue
            low, upper, strict = self.level(j, i)
            assert upper <= low + 1
            a = self.effects[:, j + 1] - self.effects[:, i + 1]
            b = low + self.h[i] - self.h[j]
            rows.append((a, b))
            if upper > low:
                gap = predicted[j] - predicted[i]
                alternatives[k] = (
                    (a, b + 1),
                    (
                        low * gold_delta - gap * self.effects[:, i + 1],
                        strict + gap * self.h[i] - low * (predicted[i] + self.g),
                    ),
                )
        return rows, alternatives

    def actual(self, x):
        d = self.effects.T @ x
        return tuple(
            sorted(
                self.rank,
                key=lambda i: Fraction(
                    self.h[i] + int(d[i + 1]), predicted[i] + self.g + int(d[0])
                ),
                reverse=True,
            )
        )


def optimize(rows, lo, hi, integer=False):
    n = len(hi)
    a, b = zip(*rows)
    h = hs.Highs()
    for k, v in [
        ("output_flag", False),
        ("threads", 1),
        ("mip_rel_gap", 0.0),
        ("presolve", "on" if integer else "off"),
    ]:
        h.setOptionValue(k, v)
    costs = [1.0] * len(caps) + [0.0] * (n - len(caps))
    h.addCols(n, costs, lo, hi, 0, [], [], [])
    h.addRows(
        len(rows),
        b,
        [hs.kHighsInf] * len(rows),
        n * len(rows),
        np.arange(len(rows)) * n,
        np.tile(np.arange(n), len(rows)),
        np.array(a).ravel(),
    )
    if integer:
        h.changeColsIntegrality(n, np.arange(n, dtype=np.int32), np.ones(n, dtype=np.uint8))
    else:
        h.setOptionValue("solver", "simplex")
    h.run()
    status = h.getModelStatus()
    if status == hs.HighsModelStatus.kOptimal:
        solution = h.getSolution()
        return np.array(solution.col_value), solution.row_dual
    if status != hs.HighsModelStatus.kInfeasible:
        raise ArithmeticError(status)
    if integer:
        return None, None
    _, ok, ray = h.getDualRay()
    assert ok
    return None, ray


def discover(rows, alternatives):
    """Use one binary variable per two-level threshold to find a candidate."""
    n = len(caps) + len(alternatives)

    def pad(a):
        return np.pad(a, (0, n - len(caps)))

    inequalities = [(pad(a), b) for a, b in rows]
    for k, ((a, b), (upper, v)) in enumerate(alternatives.values(), len(caps)):
        first = pad(a)
        second = pad(upper)
        first[k] = -1
        second[k] = max(0, v - int(np.minimum(upper, 0) @ caps))
        inequalities.extend([(first, b - 1), (second, v)])
    solution, _ = optimize(inequalities, np.zeros(n), np.r_[caps, np.ones(len(alternatives))], True)
    return None if solution is None else np.rint(solution[: len(caps)]).astype(np.int64)


def certify(rows, alternatives, lo, hi, cost, nodes):
    """Round dual weights, accept only a strict bound, or partition the choices."""
    nodes[0] += 1
    if nodes[0] > 100000:
        raise OverflowError("tree too large")
    solution, y = optimize(rows, lo, hi)
    if solution is None or (cost is not None and solution.sum() > cost - 1 + 1e-6):
        A, b = zip(*rows)
        for t in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 24, 60, 1000, 10**6, 10**9]:
            w = [max(0, round(t * z)) for z in y]
            d = 0 if solution is None else t
            r = np.array(w, dtype=object) @ np.array(A) - d
            bound = sum(q * v for q, v in zip(b, w)) - int(np.maximum(r * lo, r * hi).sum())
            if bound > (0 if d == 0 else d * (cost - 1)):
                divisor = math.gcd(d, *w)
                return ["dual", d // divisor, [v // divisor for v in w]]
        if solution is None:
            raise ValueError(("ray", y))

    for k, (low, r) in alternatives.items():
        if low[0] @ solution < low[1] - 1e-6 and r[0] @ solution < r[1] - 1e-6:
            rest = {a: b for a, b in alternatives.items() if a != k}
            return [
                "pair",
                k,
                certify(rows + [low], rest, lo, hi, cost, nodes),
                certify(rows + [r], rest, lo, hi, cost, nodes),
            ]
    k = int(np.argmax(abs(solution - np.rint(solution))))
    if abs(solution[k] - round(solution[k])) < 1e-6:
        raise ValueError(("no split", solution.sum(), cost))
    t = math.floor(solution[k])
    assert lo[k] <= t < hi[k]
    left = hi.copy()
    left[k] = t
    right = lo.copy()
    right[k] = t + 1
    return [
        "box",
        k,
        t,
        certify(rows, alternatives, lo, left, cost, nodes),
        certify(rows, alternatives, right, hi, cost, nodes),
    ]


def generate(destination):
    out = []
    for s, n in itertools.product([0, 1], [10, 12]):
        env = Setting(s, n)
        for fixed in [False, True]:
            rows = []
            for idx, order in enumerate(env.candidates()):
                inequalities, alternatives = env.constraints(order, fixed)
                x = discover(inequalities, alternatives)
                if x is not None:
                    assert env.actual(x) == order and (not fixed or env.effects[:, 0] @ x == 0)
                    assert min(x) >= 0 and min(caps - x) >= 0
                nodes = [0]
                try:
                    proof = certify(
                        inequalities,
                        alternatives,
                        caps * 0,
                        caps,
                        None if x is None else int(x.sum()),
                        nodes,
                    )
                except Exception:
                    print("error", s, n, fixed, idx, order, flush=True)
                    raise
                if nodes[0] > 41:
                    print("large", s, n, fixed, idx, nodes, flush=True)
                rows.append(
                    {
                        "order": [i + 1 for i in order],
                        "counts": None if x is None else x.tolist(),
                        "proof": proof,
                    }
                )
            out.append({"start": s, "files": n, "fixed": fixed, "rows": rows})
            print(
                s,
                n,
                fixed,
                len(rows),
                sum(row["counts"] is not None for row in rows),
                len(str(rows)),
                flush=True,
            )
    destination.write_text(
        json.dumps(out, separators=(",", ":")) + "\n", encoding="ascii", newline="\n"
    )


if __name__ == "__main__":
    if len(sys.argv) != 2 or Path(sys.argv[1]).exists():
        sys.exit("Supply a new output file. See ORDERS.md for the independent check.")
    generate(Path(sys.argv[1]))
