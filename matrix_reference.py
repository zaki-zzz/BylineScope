"""Independent replay of the six keyed matrices using common-success counts."""

from hashlib import sha256
from itertools import combinations, combinations_with_replacement, product
import json
from math import comb
from pathlib import Path

TASKS = ("boolq", "gsm8k", "hellaswag", "imdb", "openbook_qa", "truthful_qa")


def p_grid(n):
    """Index by total disagreements d and smaller off-diagonal count k."""
    grid = []
    for d in range(n + 1):
        term, tail = 1, 0
        row = []
        for k in range(d // 2 + 1):
            tail += term
            # Double the inclusive binomial tail, round half up to thousandths.
            row.append(min(1000, (4000 * tail + 2**d) // 2**(d + 1)))
            term = term * (d - k) // (k + 1)
        grid.append(row)
    return grid


def project(n, a, b, c, x, y):
    """Given intervals for AB and AC hits, return the full interval of BC hits."""
    # Split BC by whether A succeeded. For fixed AB and AC the lower bound
    # depends only on their sum, the upper only on their difference. Optimizing
    # each gives these endpoints. A unit grid step moves either endpoint by at
    # most one, so the union of the integer intervals cannot skip a count.
    low = max(0, b + c - n, x[0] + y[0] - a, a + b + c - n - x[1] - y[1])
    high = min(b, c, b - x[0] + y[1], c - y[0] + x[1])
    return low, high


def self_check(grid):
    for d, row in enumerate(grid[:32]):
        for k, value in enumerate(row):
            tail = sum(comb(d, i) for i in range(k + 1))
            if value != min(1000, (2000 * tail + 2**d // 2) // 2**d):
                raise ArithmeticError("binomial tail")

    # Enumerate every feasible inside/outside overlap for small samples.
    for n in range(1, 7):
        for a, b, c in product(range(n + 1), repeat=3):
            xs = range(max(0, a + b - n), min(a, b) + 1)
            ys = range(max(0, a + c - n), min(a, c) + 1)
            for x in combinations_with_replacement(xs, 2):
                for y in combinations_with_replacement(ys, 2):
                    feasible = set()
                    for u in range(x[0], x[1] + 1):
                        for v in range(y[0], y[1] + 1):
                            inside = range(max(0, u + v - a), min(u, v) + 1)
                            outside = range(max(0, b + c - u - v - n + a), min(b - u, c - v) + 1)
                            feasible.update(s + t for s, t in product(inside, outside))
                    low, high = project(n, a, b, c, x, y)
                    if feasible != set(range(low, high + 1)):
                        raise ArithmeticError("overlap projection")


def pair(n, left, right, grid):
    a, b = len(left), len(right)
    observed = len(left & right)
    score = grid[a + b - 2 * observed][min(a, b) - observed]
    spans = {}
    for hits in range(max(0, a + b - n), min(a, b) + 1):
        p = grid[a + b - 2 * hits][min(a, b) - hits]
        low, high = spans.get(p, (hits, hits - 1))
        if high + 1 != hits:
            raise ArithmeticError("noncontiguous pair")
        spans[p] = low, hits
    edits = []
    for unit in (100, 10, 1):
        old = score // unit % 10
        edits.extend(score + (d - old) * unit for d in range(10) if d != old)
    return score, spans, edits


def classify(span, allowed):
    if span is None:
        return 1  # A pair fails.
    if span[0] > allowed[1] or span[1] < allowed[0]:
        return 2  # Only the joint test fails.
    return 3


def digest(n, successes, grid):
    # A two-place percentage determines a unique integer total at these sizes.
    names = sorted(successes)
    edges = {(i, j): pair(n, successes[i], successes[j], grid)
             for i, j in combinations(names, 2)}
    result = sha256()
    for i, j, k in combinations(names, 3):
        a, b, c = (len(successes[t]) for t in (i, j, k))
        scores, spans, edits = zip(edges[i, j], edges[i, k], edges[j, k])
        x, y, z = [s[p] for s, p in zip(spans, scores)]
        bounds = (project(n, c, a, b, y, z), project(n, b, a, c, x, z),
                  project(n, a, b, c, x, y))
        if any(classify(s, bound) != 3 for s, bound in zip((x, y, z), bounds)):
            raise ArithmeticError("original rejected")

        # 81 single-digit replacements followed by 3 swaps. Skip code is 0.
        events = bytearray()
        for table, changes, bound in zip(spans, edits, bounds):
            for p in changes:
                events.append(0 if p > 1000 else classify(table.get(p), bound))
        for u, v in combinations(range(3), 2):
            if scores[u] == scores[v]:
                events.append(0)
                continue
            changed = list(scores)
            changed[u], changed[v] = scores[v], scores[u]
            ab, ac, bc = [s.get(p) for s, p in zip(spans, changed)]
            if ab is None or ac is None:
                events.append(1)
            else:
                events.append(classify(bc, project(n, a, b, c, ab, ac)))
        result.update(events)
    return result.hexdigest()


def replay(root):
    inputs = {task: json.loads((root / f"{task}.json").read_bytes()) for task in TASKS}
    grid = p_grid(max(len(rows) for names, rows in inputs.values()))
    self_check(grid)
    result = {"rows": {}, "cols": {}}
    for task, (names, rows) in inputs.items():
        if not 3 <= len(names) <= 53 or len(names) != len(set(names)):
            raise ValueError(f"invalid model names in {task}")
        keyed = {}
        for key, bits in rows:
            if not key or key in keyed or len(bits) != len(names) or set(bits) - set("01-"):
                raise ValueError(f"invalid item in {task}")
            keyed[key] = bits

        complete = {key for key, bits in rows if "-" not in bits}
        columns = [j for j in range(len(names)) if all(bits[j] != "-" for _, bits in rows)]
        for mode, keys, cols in (("rows", complete, range(len(names))), ("cols", keyed, columns)):
            if not 1 <= len(keys) <= 5000 or len(cols) < 3:
                raise ValueError(f"insufficient complete data in {task}")
            successes = {names[j]: {key for key in keys if keyed[key][j] == "1"} for j in cols}
            result[mode][task] = digest(len(keys), successes, grid)
    return result


if __name__ == "__main__":
    print(json.dumps(replay(Path(__file__).resolve().parent / "evidence" / "matrices"), indent=2))
