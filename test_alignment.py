"""Static alignment respects both coordinates and never reads paths from a mapping."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from skills.bylinescope.scripts import align

SCRIPT = Path(__file__).resolve().parent / "skills/bylinescope/scripts/align.py"
TABLE = b"run,batch\ntrain,16\ntune,32\n"
CONFIG = b'{"train":{"batch":32},"tune":{"batch":16}}'


def plan(pointer="/train/batch", **kwargs):
    row = dict(row="train", column="batch", unit="items", pointer=pointer)
    row.update(kwargs)
    return json.dumps(dict(locator="Table 2", checks=[row])).encode()


def check(table=TABLE, config=CONFIG, mapping=None):
    return align.align(table, config, mapping or plan())["checks"][0]


class ParameterChecks(unittest.TestCase):
    def test_cross_scope_collisions(self):
        self.assertEqual(check()["status"], "difference")
        self.assertEqual(check(mapping=plan(row="tune"))["status"], "match")
        self.assertEqual(check(mapping=plan(column="train"))["reason"], "missing_cell")
        self.assertEqual(check(mapping=plan(row="Tune"))["reason"], "missing_cell")

    def test_exponents_and_precision(self):
        self.assertEqual(check(config=b'{"train":{"batch":1.60e1}}')["status"], "match")
        self.assertEqual(check(config=b'{"train":{"batch":16.000000000000000001}}')["status"],
                         "difference")
        self.assertEqual(check(config=b'{"train":{"batch":1e10000}}')["reason"],
                         "unsupported_number")

    def test_escaped_coordinates(self):
        obj = b'[{"a/b":{"~1":16}}]'
        self.assertEqual(check(config=obj, mapping=plan("/0/a~1b/~01"))["status"], "match")
        for path in ("/-1", "/00", "/1", "/0/a/b/~01", "/0/a~1b/~01/invalid"):
            self.assertEqual(check(config=obj, mapping=plan(path))["reason"], "missing_path")
        for path in ("a", "/~", "/~2", "/~01/~a"):
            with self.assertRaises(ValueError):
                check(mapping=plan(path))

    def test_abstain_and_keep_strings_out(self):
        for value in ('"16"', 'false', 'null', '[]', '{}', '"batch * 2"'):
            item = check(config=('{"train":{"batch":'+value+'}}').encode())
            self.assertEqual(item["status"], "unverified")
            self.assertIsNone(item["configured"])
        for text in (b"?", b"", b"=8+8", b"16%", b"-", b"16 ", b"1_6"):
            item = check(table=TABLE.replace(b"16", text))
            self.assertEqual(item["reason"], "non_numeric_cell")
            self.assertIsNone(item["reported"])

    def test_invalid_sources(self):
        for raw in (b'{}', b'[]', b'run,batch,batch\ntrain,1,2\n', TABLE+b"train,8\n",
                    TABLE+b"test,4,2\n", b"x,y\n a,2", b"x"*1048577):
            with self.assertRaises(ValueError):
                check(table=raw)
        for raw in (b'{"a":0,"a":1}', b'{"unused":NaN}', b'false', b'42'):
            with self.assertRaises(ValueError):
                check(config=raw)
        for raw in (plan(row=32), plan(unit=""), plan(pointer=17), plan(extra="run"),
                    b'{"checks":[],"locator":"x"}'):
            with self.assertRaises(ValueError):
                check(mapping=raw)
        obj = json.loads(plan())
        obj["checks"] *= 2
        with self.assertRaises(ValueError):
            check(mapping=json.dumps(obj).encode())

    def test_unicode_and_quoted_labels(self):
        obj = check(table='层,大小\n"甲,乙",16'.encode(), config=b'{"b":16}',
                    mapping=plan("/b", row="甲,乙", column="大小"))
        self.assertEqual(obj["status"], "match")

    def test_replay_rejects_input_and_result_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            files = [root / f for f in ("paper.csv","run.json","map.json")]
            sources = [TABLE, CONFIG, plan()]
            for path, raw in zip(files, sources):
                path.write_bytes(raw)
            spec = root / "reproduce_spec.json"
            (root / "sitecustomize.py").write_text("open('executed','w').close()")
            (root / "json.py").write_text("open('executed','w').close()")

            def run(*args):
                return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *files, *args],
                                      cwd=temp, capture_output=True, timeout=15)

            self.assertEqual(run("--out", spec).returncode, 0)
            raw = spec.read_bytes()
            self.assertEqual(run().stdout, raw)
            self.assertEqual(run("--out", spec).returncode, 2)
            self.assertEqual(spec.read_bytes(), raw)
            self.assertEqual(run("--verify", spec).returncode, 0)
            for path, original in zip(files, sources):
                path.write_bytes(b"\xef\xbb\xbf"+original)
                self.assertEqual(run("--verify", spec).returncode, 1)
                path.write_bytes(original)
            spec.write_bytes(raw.replace(b'difference', b'match'))
            self.assertEqual(run("--verify", spec).returncode, 1)
            self.assertFalse((root / "executed").exists())
            self.assertEqual([p.read_bytes() for p in files], sources)
