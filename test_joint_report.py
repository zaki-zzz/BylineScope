"""Black-box tests for three rounded McNemar reports on shared items."""
import hashlib
import json
import subprocess
import sys
import unittest
from collections import defaultdict
from itertools import combinations, permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory

import joint_report
from joint_control import control, discordances, printed


def reference_eight():
    """Every way to distribute eight items into eight correctness patterns."""
    truth = defaultdict(lambda: defaultdict(set))
    for bars in combinations(range(15), 7):
        cells = tuple(b - a - 1 for a, b in zip((-1, *bars), (*bars, 15)))
        totals = tuple(sum(v for i, v in enumerate(cells) if i & bit) for bit in (4, 2, 1))
        ps = tuple(printed(x, y, 3) for x, y in discordances(cells))
        truth[totals][ps].add(cells)
    return truth


class JointReportTests(unittest.TestCase):
    def test_frozen_control(self):
        self.assertEqual(control(), dict(
            tables=328, reports=343, feasible=223, paired_false_accepts=120,
            paired_false_rejects=0, joint_false_accepts=0, joint_false_rejects=0))

    def test_all_eight_item_reports_passing_pair_checks(self):
        checked = successes = 0
        for totals, options in reference_eight().items():
            percentages = [f"{125*k // 10}.{125*k % 10}" for k in totals]
            for ps in product(*(set(column) for column in zip(*options))):
                args = ["8", *percentages, *ps]
                report = joint_report.check(*args)
                checked += 1
                self.assertEqual(report["pair_counts"], [1, 1, 1], args)
                self.assertEqual(report["shared"], 1, args)
                self.assertEqual(report["feasible"], int(ps in options), args)
                if ps in options:
                    successes += 1
                    self.assertEqual(report["status"], "compatible", args)
                    w = report["witness"]
                    self.assertEqual(w["totals"], list(totals))
                    self.assertIn(tuple(w["cells"]), options[ps], args)
                    self.assertEqual(w["distances"], [x+y for x, y in discordances(w["cells"])])
                    self.assertEqual(report["excluded"], [0, 0, 0, 0])
                    self.assertIsNone(report["conflict"])
                else:
                    self.assertEqual(report["status"], "joint-conflict", args)
                    self.assertEqual(sum(report["excluded"]), 1)
                    self.assertIsNone(report["witness"])
                    self.assertEqual(report["conflict"]["totals"], list(totals))
        self.assertEqual((checked, successes), (2913, 2745))

    def test_model_permutations(self):
        # AB and BC disagree on four items, AC on all twenty.
        p = {(0, 1): "0.125", (0, 2): "0.115", (1, 2): "0.125"}
        for perm in permutations(range(3)):
            percentages = [("30", "50", "70")[i] for i in perm]
            ps = [p[tuple(sorted(pair))] for pair in combinations(perm, 2)]
            report = joint_report.check("20", *percentages, *ps)
            problem = ps.index("0.115")
            self.assertEqual(report["status"], "joint-conflict")
            self.assertEqual(report["excluded"], [0] + [int(i == problem) for i in range(3)])
            self.assertEqual(report["conflict"], dict(
                totals=[(6, 10, 14)[i] for i in perm],
                ranges=[[20, 20] if i == problem else [4, 4] for i in range(3)],
                reason=("AB", "AC", "BC")[problem]))

    def test_perimeter(self):
        report = joint_report.check("20", "30", "50", "70", "0.454", "0.115", "0.454")
        self.assertEqual(report["excluded"], [1, 0, 0, 0])
        self.assertEqual(report["conflict"], dict(
            totals=[6, 10, 14], ranges=[[16, 16], [20, 20], [16, 16]], reason="perimeter"))

    def test_first_witness_under_ties(self):
        # AC and BC have room to expand. The required order expands AC first.
        report = joint_report.check("8", "12.5", "37.5", "25", "0.6", "1.0", "1.0")
        self.assertEqual(report["witness"], dict(
            totals=[1, 3, 2], distances=[4, 3, 1], cells=[4, 0, 1, 2, 1, 0, 0, 0]))

    def test_rounded_totals(self):
        many = joint_report.check("200", "1", "2", "4", "0.6", "0.1", "0.3")
        self.assertEqual(many["pair_counts"], [2, 3, 3])
        self.assertEqual((many["shared"], many["feasible"]), (3, 3))
        self.assertEqual(many["witness"]["totals"], [1, 3, 7])
        none = joint_report.check("200", "1", "2", "4", "0.6", "0.0", "0.5")
        self.assertEqual(none["pair_counts"], [2, 3, 1])
        self.assertEqual((none["shared"], none["feasible"]), (0, 0))
        self.assertEqual(none["status"], "totals-conflict")
        self.assertIsNone(none["conflict"])
        mixed = joint_report.check("200", "1", "3", "4", "0.3", "0.0", "0.6")
        self.assertEqual(mixed["status"], "compatible")
        self.assertEqual((mixed["shared"], mixed["feasible"]), (2, 1))
        self.assertEqual(mixed["excluded"], [0, 0, 0, 1])
        self.assertEqual(mixed["witness"], dict(
            totals=[2, 6, 8], distances=[8, 6, 4], cells=[191, 1, 1, 5, 0, 2, 0, 0]))
        self.assertEqual(mixed["conflict"], dict(
            totals=[2, 5, 8], ranges=[[3, 3], [6, 6], [13, 13]], reason="BC"))

    def test_missing_pair_and_missing_margin(self):
        missing = joint_report.check("3", "10", "100", "100", "1.0", "1.0", "1.0")
        self.assertEqual(missing["status"], "no-margins")
        self.assertEqual(missing["pair_counts"], [0, 0, 1])
        pair = joint_report.check("1", "0", "0", "0", "0.0", "1.0", "1.0")
        self.assertEqual(pair["status"], "pair-impossible")
        self.assertEqual(pair["pair_counts"], [0, 1, 1])
        for r in missing, pair:
            self.assertEqual((r["shared"], r["feasible"]), (0, 0))
            self.assertIsNone(r["witness"])
            self.assertIsNone(r["conflict"])

    def test_invalid_inputs(self):
        args = ["20", "30", "50", "70", "0.125", "0.115", "0.125"]
        for index, bad in [(0, "01"), (0, "0"), (0, "5001"), (0, 20), (1, "+30"),
                           (1, "030"), (2, "50."), (2, "-1"), (3, "100.01"),
                           (3, "70.00000"), (4, "１.０"), (4, "0.0000001"), (5, ".1"),
                           (5, "1.1"), (5, "0.1\n"), (6, "1"), (6, "1e-2"), (6, True)]:
            with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                joint_report.check(*args[:index], bad, *args[index+1:])

    def test_cli_recomputes_after_rehash(self):
        cmd = [sys.executable, "-IB", str(Path(__file__).with_name("joint_report.py").resolve())]
        args = ["20", "30", "50", "70", "0.125", "0.008", "0.125"]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "joint.json"
            raw = subprocess.check_output([*cmd, *args], cwd=tmp)
            data = json.loads(raw)
            self.assertEqual(data, joint_report.receipt(*args))
            self.assertEqual(data["payload"]["schema"], "bylinescope.joint.v1")
            self.assertEqual(data["payload"]["input"], args)
            self.assertEqual(data, joint_report.verify(raw))
            path.write_bytes(raw)
            subprocess.check_output([*cmd, "--verify", path], cwd=tmp)
            data["payload"]["witness"]["cells"][0] += 1
            edited = json.dumps(data["payload"], sort_keys=True, separators=(",", ":")).encode("ascii")
            data["sha256"] = hashlib.sha256(edited).hexdigest()
            path.write_text(json.dumps(data), encoding="ascii")
            result = subprocess.run([*cmd, "--verify", path], cwd=tmp, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            with self.assertRaises(ValueError):
                joint_report.verify(path.read_bytes())


if __name__ == "__main__":
    unittest.main()
