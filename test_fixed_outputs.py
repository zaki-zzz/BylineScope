"""Public numerical evidence and exhaustive small examples for fixed predictions."""
from collections import Counter
from itertools import combinations, product
from fractions import Fraction
import json
from pathlib import Path
import random
import shutil
import subprocess
import unittest

from fixed_inputs import bio, flat, spans, tokens
from fixed_outputs import load, pair, replay, summary

ROOT = Path(__file__).resolve().parent


def literal(gold, left, right, changes):
    def f1(g, p, h):
        return Fraction(2*h, g+p)

    p, a = left
    q, b = right
    before = f1(gold, p, a) - f1(gold, q, b)
    counts = Counter()
    least = {}
    for flags in product((0, 1), repeat=len(changes)):
        g, x, y = gold, a, b
        for picked, (dg, dx, dy) in zip(flags, changes):
            if picked:
                g += dg
                x += dx
                y += dy
        diff = before * (f1(g, p, x) - f1(g, q, y))
        label = "tie" if not diff else "reverse" if diff < 0 else "retained"
        counts[label] += 1
        least[label] = min(least.get(label, len(flags)), sum(flags))
    return [(counts[key], least.get(key)) for key in ("reverse", "tie")]


class Subsets(unittest.TestCase):
    def test_exhaustive_small(self):
        rng = random.Random(20261231)
        for i in range(180):
            p, q = rng.randint(28, 32), rng.randint(28, 32)
            a, b = rng.randint(12, 17), rng.randint(12, 17)
            if a*(q+33) == b*(p+33):
                continue
            edits = [tuple(rng.randint(-1, 1) for _ in range(3)) for _ in range(i % 10)]
            args = (33, (p, a), (q, b), edits)
            result = pair(*args)
            self.assertEqual([(result[k]["count"], result[k]["minimum"]) for k in
                              ("reverse", "tie")], literal(*args))

    def test_zero_effects_multiply_exactly(self):
        r = pair(30, (30, 12), (30, 11), [(0, -1, 1)] + [(0, 0, 0)] * 100)
        self.assertEqual(r["reverse"]["count"], 2**100)
        self.assertEqual(r["reverse"]["minimum"], 1)

    def test_relaxed_subsets_cannot_be_used_as_a_shared_witness(self):
        r = pair(30, (30, 12), (30, 11), [(0, 2, 2)])
        self.assertTrue(r["separate"])
        self.assertFalse(r["reverse"]["count"])

    def test_strict_start(self):
        with self.assertRaisesRegex(ValueError, "strict"):
            pair(5, (5, 4), (5, 4), [])

    def test_conll_readers(self):
        self.assertEqual(bio(["I-ORG", "I-ORG", "I-LOC", "O"]),
                         ({(0, 2, "ORG"), (2, 3, "LOC")}, 2))
        self.assertEqual(list(tokens("X O B-LOC\nY O I-LOC")),
                         [(("X", "Y"), set(), {(0, 2, "LOC")}, 0)])
        seq = list(spans("X Y\tX:: 0,1:: LOC:: PER\tX Y:: 0,2:: O:: ORG"))
        self.assertFalse(flat(seq[0][2]))
        with self.assertRaisesRegex(ValueError, "tokens"):
            list(spans("X Y\tY:: 0,1:: LOC:: ORG"))
        with self.assertRaisesRegex(ValueError, "invalid"):
            list(spans("X\tX:: 0,1:: O:: LOC\tX:: 0,1:: O:: LOC"))


class RealOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()["projection"]
        cls.pairs = replay(cls.data)

    def test_controls(self):
        self.assertEqual((self.data["sentences"], self.data["tokens"]), (3453, 46435))
        for k, s in enumerate(self.data["systems"]):
            self.assertEqual(s["gold_diff"], 0 if k < 10 else 26)
            self.assertEqual(s["nonflat"], ([0]*10 + [33, 38])[k])
        self.assertEqual(summary(self.pairs, 10), dict(pairs=45, endpoints=0, shared=5,
                         separate=25, ties=0, slices=2522, refined=1))
        self.assertEqual(summary(self.pairs), dict(pairs=66, endpoints=2, shared=13,
                         separate=41, ties=3, slices=4005, refined=4))
        self.assertEqual(self.pairs["2/9"]["reverse"]["minimum"], 2)
        self.assertEqual(self.pairs["2/9"]["refined"], [-16])

    def test_changed_numerical_cell(self):
        data = load()["projection"]
        data["effects"][0][1] += 1
        with self.assertRaisesRegex(ValueError, "endpoint"):
            replay(data)

    @unittest.skipUnless(shutil.which("node"), "browser equivalence requires Node.js")
    def test_viewer(self):
        job = subprocess.run(["node", "fixed_check.cjs"], cwd=ROOT, capture_output=True, check=True)
        js = json.loads(job.stdout)
        d = self.data
        self.assertEqual(js["input"]["effects"], d["effects"])
        self.assertEqual(js["input"]["systems"], [[s["predicted"], *s["hits"]] for s in d["systems"]])
        self.assertEqual(js["input"]["gold"], d["gold"])
        self.assertEqual(set(js["cases"]), set(self.pairs))
        for key, result in self.pairs.items():
            self.assertEqual(js["input"]["minima"][key],
                             [result[k]["minimum"] for k in ("reverse", "tie")])
            self.assertEqual(js["input"]["examples"].get(key, []), result["reverse"]["effects"])
            i, j = map(int, key.split("/"))
            p, a, _ = js["input"]["systems"][i-1]
            q, b, _ = js["input"]["systems"][j-1]
            g = d["gold"][0]
            start = a*(q+g) - b*(p+g)
            changes = [(r[0], r[i], r[j]) for r in d["effects"] for _ in range(r[-1])]
            totals = []
            for k in (1, 2):
                rows = [dict(cases=0, ties=0, flips=0) for _ in range(2)]
                for selected in combinations(changes, k):
                    dg, dx, dy = map(sum, zip(*selected))
                    order = start*((a+dx)*(q+g+dg) - (b+dy)*(p+g+dg))
                    for row in rows[:1 if dg else 2]:
                        row["cases"] += 1
                        row["flips"] += int(order < 0)
                        row["ties"] += int(order == 0)
                totals.extend(rows)
            self.assertEqual(totals, js["cases"][key])
        self.assertEqual([r["flips"] for r in js["cases"]["2/9"]], [0, 0, 105, 63])
        self.assertEqual([r["cases"] for r in js["cases"]["2/9"]], [186, 99, 17205, 6024])
