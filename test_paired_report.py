"""Direct table enumeration for small inputs and regressions on printed precision."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from math import comb

import paired_report as paired
from proof_case import paired_control


def printed(top, bottom, digits):
    return format((Decimal(top) / bottom).quantize(Decimal(1).scaleb(-digits),
                                                   rounding=ROUND_HALF_UP), "f")


def brute(n, places_a, places_b, places_p):
    by_margins = defaultdict(lambda: defaultdict(list))
    for both in range(n + 1):
        for x in range(n - both + 1):
            for y in range(n - both - x + 1):
                a = printed(100 * (both + x), n, places_a)
                b = printed(100 * (both + y), n, places_b)
                total = sum(comb(x + y, j) for j in range(min(x, y) + 1))
                den = 2**(x + y)
                prob = printed(min(den, 2 * total), den, places_p)
                by_margins[a, b][prob].append([both, x, y, n - both - x - y])
    return by_margins


class PairedReportTests(unittest.TestCase):
    def test_documented_cli_round_trip(self):
        cmd = [sys.executable, "-IB", str(Path(paired.__file__).resolve())]
        with TemporaryDirectory() as directory:
            for p, status, matches in (("0.010", "incompatible", 0), ("0.01", "compatible", 2)):
                with self.subTest(p=p):
                    args = ["100", "80", "90", p]
                    raw = subprocess.check_output([*cmd, *args], cwd=directory)
                    payload = json.loads(raw)["payload"]
                    self.assertEqual(payload["input"], args)
                    self.assertEqual((payload["status"], payload["matched"]), (status, matches))
                    (Path(directory)/"paired.json").write_bytes(raw)
                    output = subprocess.check_output([*cmd, "--verify", "paired.json"], cwd=directory)
                    self.assertEqual(output.split()[-1], status.encode())

    def test_direct_sums(self):
        self.assertEqual(paired_control(), dict(
            tables=11, printed=1001, bins=[2, 6, 13, 21, 31, 41, 52, 64, 76, 87, 99],
            range_false_accepts=87, range_false_rejects=0,
            discrete_false_accepts=0, discrete_false_rejects=0))

    def test_small_tables(self):
        for n in (1, 3, 8, 13, 16):
            for places in [(0, 0, 1), (2, 4, 6)]:
                for (a, b), values in brute(n, *places).items():
                    for p in values:
                        report = paired.check(str(n), a, b, p)
                        self.assertEqual(report["tables"], sum(map(len, values.values())))
                        self.assertEqual(report["matched"], len(values[p]))
                        self.assertEqual(report["hit"]["cells"], min(values[p]))
                        self.assertEqual(report["bins"], sorted(
                            [int(key.replace(".", "")), len(v)] for key, v in values.items()))

    def test_precision_and_witnesses(self):
        report = paired.check("100", "80", "90", "0.010")
        self.assertEqual(report["status"], "incompatible")
        self.assertEqual(report["lower"], dict(p="0.006", count=1, cells=[79, 1, 11, 9]))
        self.assertEqual(report["higher"], dict(p="0.013", count=1, cells=[78, 2, 12, 8]))
        self.assertEqual(paired.check("100", "80", "90", "0.01")["matched"], 2)
        self.assertEqual(paired.check("100", "90", "80", "0.013")["hit"]["cells"], [78, 12, 2, 8])
        self.assertEqual(paired.check("3", "50", "100", "0.5")["status"], "no-margins")
        self.assertEqual(paired.check("8", "13", "13", "1.0")["matched"], 2)
        self.assertEqual(paired.check("8", "12", "13", "1.0")["tables"], 0)
        self.assertEqual(paired.check("4", "75", "0", "0.3")["matched"], 1)
        self.assertEqual(paired.check("5000", "100.00", "0.00", "0.000000")["matched"], 1)
        self.assertEqual(paired.check("1", "0", "0", "1.000")["matched"], 1)

    def test_rounded_margins(self):
        # 995..1000 on each side, sum min(errors A, errors B) + 1.
        coarse = paired.check("1000", "100", "100", "1.0")
        self.assertEqual(coarse["tables"], sum(min(i, j) + 1 for i in range(6) for j in range(6)))
        self.assertEqual(paired.check("1000", "100.0", "100.0", "1.0")["tables"], 1)

    def test_input_and_receipt(self):
        args = ["100", "80", "90", "0.013"]
        for index, bad in [(0, "0"), (0, "5001"), (0, 2), (1, "-0"), (1, "０"),
                           (1, "080"), (2, "100.01"), (2, "3.00000"), (3, "1.1"),
                           (3, "1"), (3, ".5"), (3, "0.1000000"), (3, "0.5\n"), (3, "1e-5")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                paired.check(*args[:index], bad, *args[index + 1:])
        r = paired.receipt(*args)
        raw = paired.canonical(r)
        self.assertEqual(paired.verify(raw), r)
        for edited in [raw.replace(b"0.013", b"0.010"), raw.replace(b'"matched":1', b'"matched":true'),
                       b'{"payload":null,' + raw[1:], b'null', b'{}', b'{"payload":{"input":1}}']:
            with self.assertRaises(ValueError):
                paired.verify(edited)
        r["payload"]["tables"] = 99
        r["sha256"] = paired.hashlib.sha256(paired.canonical(r["payload"])).hexdigest()
        with self.assertRaises(ValueError):
            paired.verify(json.dumps(r))
