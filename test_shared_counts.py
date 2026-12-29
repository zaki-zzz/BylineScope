"""Exact pooled tables, tied explanations, counterexamples and receipt replay."""
import copy
from hashlib import sha256
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

import linked_counts
import shared_counts as shared
import shared_study
from skills.bylinescope.scripts import byline


def cli(*args, data=b""):
    return subprocess.run([sys.executable, "-B", str(Path(shared.__file__)), *args],
                          input=data, capture_output=True, timeout=30)


def witness_ok(row, g, t, n):
    return 1 <= t <= min(n, g) and all(
        2 * abs(10000 * a - int(row[field].replace(".", "")) * b) <= b
        for field, a, b in (("precision", t, n), ("recall", t, g), ("f1", 2*t, n+g)))


class SharedCounts(unittest.TestCase):
    def solutions(self, req):
        full = shared.receipt(req)
        self.assertEqual(shared.replay(json.loads(byline.encode(full))), full)
        result = full["calculation"]
        rows = {x["row"]: x for x in req["rows"]}
        groups = {}
        for choice in result["explanations"]:
            omitted = tuple(choice["omitted"])
            self.assertNotIn(omitted, groups)
            groups[omitted] = choice["totals"]
            self.assertEqual(len(omitted), result["minimum_omissions"])
            self.assertEqual(min(choice["totals"]), choice["witness_gold"])
            self.assertEqual([v["row"] for v in choice["retained"]], sorted(rows.keys()-set(omitted)))
            for v in choice["retained"]:
                self.assertTrue(witness_ok(rows[v["row"]], choice["witness_gold"],
                                           v["matches"], v["predictions"]))
        return result, groups

    def test_every_pair_agrees_but_not_the_three(self):
        data = shared.demo()
        result, groups = self.solutions(data)
        self.assertEqual(result["state"], "difference")
        self.assertEqual(result["individually_feasible"], [1, 2, 3])
        self.assertEqual(groups, {(1,): [5001], (2,): [5000], (3,): [4999]})
        self.assertEqual(result["conflict"]["rows"], [1, 2, 3])
        for v in result["conflict"]["after_omission"]:
            self.assertEqual(groups[(v["row"],)], [v["gold"]])
        data["rows"].reverse()
        self.assertEqual(shared.analyze(data), result)
        data["rows"][1]["precision"] = "79.97"
        result, groups = self.solutions(data)
        self.assertIsNone(result["conflict"])
        self.assertEqual(groups, {(): [5000]})

    def test_holes_and_wider_counterexample(self):
        _, groups = self.solutions(dict(shared.demo(), gold=[4994, 5006]))
        self.assertEqual(groups, {(1,): [4996, 5001, 5006], (2,): [4995, 5000, 5005],
                                  (3,): [4994, 4999, 5004]})
        result, groups = self.solutions(dict(shared.demo(), gold=[4999, 5779]))
        self.assertEqual(groups, {(): [5779]})
        self.assertEqual(result["state"], "compatible")

    def test_two_omissions_and_empty_retained_set(self):
        data = shared.demo()
        for v, (p, f) in zip(data["rows"], [("80.01", "80.00"), ("79.97", "79.98"),
                                          ("79.99", "80.00")], strict=True):
            v.update(precision=p, f1=f)
        result, groups = self.solutions(data)
        self.assertEqual(groups, {(1, 2): [5001], (1, 3): [5000], (2, 3): [4999]})
        self.assertEqual(result["conflict"]["rows"], [1, 2])
        result, groups = self.solutions(dict(data, gold=[1, 2]))
        self.assertEqual(groups, {(1, 2, 3): [1, 2]})
        self.assertEqual(result["conflict"]["rows"], [1])
        self.assertFalse(result["individually_feasible"])

    def test_mask_search_against_removing_every_subset(self):
        # Exhaust all 8^3 support patterns, including non-contiguous and empty sets.
        domain = range(1, 4)
        subsets = [s for r in range(4) for s in itertools.combinations(domain, r)]
        for sets in itertools.product(subsets, repeat=3):
            allowed = dict(zip(domain, map(set, sets), strict=True))
            def keep(ids):
                return set(domain).intersection(*(allowed[i] for i in ids))
            valid = {s: sorted(keep(set(domain)-set(s))) for s in subsets}
            minimum = min(len(k) for k in valid if valid[k])
            goals = {k: v for k, v in valid.items() if len(k) == minimum and v}
            self.assertEqual(shared.optimal(domain, allowed), (minimum, goals))
            core = shared.conflict(domain, allowed)
            if not minimum:
                self.assertIsNone(core)
                continue
            self.assertFalse(keep(core["rows"]))
            self.assertEqual([v["row"] for v in core["after_omission"]], core["rows"])
            for v in core["after_omission"]:
                self.assertEqual(v["gold"], min(keep(set(core["rows"])-{v["row"]})))

    def test_abstain_and_limits(self):
        req = shared.demo()
        response = shared.analyze(dict(req, pooled=False))
        self.assertEqual(response["state"], "unverified")
        self.assertNotIn("explanations", response)
        entries = req["rows"]
        for change in [dict(gold=[0, 1]), dict(gold=[1, 4097]), dict(gold=[True, 1]),
                       dict(gold=[2, 1]), dict(gold=[1, 1_000_001]), dict(gold=[1.0, 2]),
                       dict(pooled=0), dict(extra=[]), dict(locator=" "), dict(locator="\n"),
                       dict(rows=[]), dict(rows=entries*2), dict(rows=[1]),
                       dict(rows=[dict(entries[0], row=i+1) for i in range(33)]),
                       dict(rows=[dict(entries[0], row=False)]),
                       dict(rows=[dict(entries[0], precision="80.0")], pooled=False),
                       dict(rows=[dict(entries[0], f1=80.00)]),
                       dict(rows=[dict(entries[0], recall="100.01")])]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                shared.receipt(dict(req, **change))
        data = dict(req, rows=[dict(row=42, precision="100.00", recall="100.00", f1="100.00")],
                    gold=[995905, 1000000])
        result, groups = self.solutions(data)
        self.assertEqual(groups[()], list(range(995905, 1000001)))

    def test_reject_rehashed_change_and_type_substitution(self):
        obj = shared.receipt(shared.demo())
        for what in ("witness", "type", "omission", "locator"):
            altered = copy.deepcopy(obj)
            solution = altered["calculation"]["explanations"][0]
            if what == "witness":
                solution["retained"][0]["matches"] += 1
            elif what == "type":
                altered["calculation"]["minimum_omissions"] = True
            elif what == "locator":
                altered["request"]["locator"] = " "
            else:
                solution["omitted"] = [2]
            altered.pop("sha256")
            altered["sha256"] = sha256(byline.encode(altered)).hexdigest()
            with self.assertRaises(ValueError):
                shared.replay(altered)

    def test_cli(self):
        req = dict(shared.demo(), locator="第 2 页 表 1")
        res = cli("--input", "-", data=byline.encode(req))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), shared.receipt(req))
        self.assertEqual(cli("--replay", "-", data=res.stdout).stdout, res.stdout)
        for raw in [b'{"x":1,"x":2}', b'{"x":NaN}', b'\xff',
                    byline.encode(req).replace(b'"row":1', b'"row":1,"row":1'),
                    byline.encode(req) + b" " * 65536]:
            self.assertNotEqual(cli("--input", "-", data=raw).returncode, 0)

    def test_ties_must_precede_full_compatibility(self):
        choices = [(15, 2), (13, 4), (7, 3), (9, 5)]
        eligible = {7, 13, 15}
        self.assertEqual(shared_study.first_tie(choices, eligible, 10, 3), (None, []))
        for ceiling in (4, None):
            self.assertEqual(shared_study.first_tie(choices, eligible, 10, ceiling),
                             (3, [[3, 7], [4, 13]]))

    def test_real_coordinates_and_counterexample(self):
        source = linked_counts.load()
        def request(high):
            return shared_study.example(source, "English", 9, "precision", 1, 5648, high)
        # The edited row works at 5649. The other rows preclude that total.
        result, groups = self.solutions(request(8553))
        self.assertEqual(groups, {(9,): [5648]})
        self.assertEqual(len(result["individually_feasible"]), 17)
        self.assertEqual(self.solutions(request(8554))[1], {(1,): [8554], (9,): [5648]})
        self.assertEqual(self.solutions(request(9054))[1],
                         {(1,): [8554], (5,): [8935], (9,): [5648]})
        _, groups = self.solutions(request(9055))
        self.assertEqual(groups, {(): [9055]})
        self.assertEqual(shared_study.nearest({56, 58, 60}, 57), (1, [56, 58]))
        self.assertEqual(shared_study.nearest(set(), 12), (None, []))
        for a, b in [(0, 2), (3, 2), (1, 4097)]:
            with self.assertRaises(ValueError):
                shared_study.example(source, "English", 9, "precision", 1, a, b)
