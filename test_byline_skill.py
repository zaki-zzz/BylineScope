"""Test the installable copy and both entry points in isolated interpreters."""
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import tabcheck
from skills.bylinescope.scripts import byline as app

BASE = Path(__file__).resolve().parent
SKILL = BASE/"skills/bylinescope"
INIT = {"jsonrpc":"2.0","id":"i","method":"initialize","params":{
        "protocolVersion":app.PROTOCOL,"capabilities":{},"clientInfo":{"name":"client","version":"1"}}}
READY = {"jsonrpc":"2.0","method":"notifications/initialized"}


def message(method, **params):
    return dict(jsonrpc="2.0",id=2,method=method,params=params)


def lines(*items):
    return b"".join(app.encode(x)+b"\n" for x in items)


class Skill(unittest.TestCase):
    def test_engine_matches_root(self):
        self.assertEqual((BASE/"tabcheck.py").read_text(encoding="utf8"),
                         (SKILL/"scripts/tabcheck.py").read_text(encoding="utf8"))

    def test_installable(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(SKILL,Path(d,"tool"))
            command = [sys.executable,"-I","-B","tool/scripts/byline.py"]
            receipt = subprocess.check_output(command+["demo"],cwd=d)
            self.assertEqual(app.parse(receipt)["calculation"]["status"],"tie")
            replayed = subprocess.check_output([sys.executable,"-I","-B",BASE/"byline.py","replay"],
                                                input=receipt,cwd=d)
            self.assertEqual(receipt,replayed)
            self.assertEqual(receipt,subprocess.check_output(command+["check"],cwd=d,
                                                             input=app.encode(app.DEMO)))

    def test_parity(self):
        for op in tabcheck.OPS:
            for target in ("5.00","1.50","1.49"):
                arg = dict(locator="第 2 页 表 3 甲、乙",op=op,inputs=["1.00","2.00"],expected=target)
                self.assertEqual(app.check(arg)["calculation"],tabcheck.measure(op,arg["inputs"],target))

    def test_recomputed_even_when_digest_rewritten(self):
        for field in ("status","fraction","witness"):
            forged = deepcopy(app.check(app.DEMO))
            forged["calculation"][field]="forged"
            del forged["sha256"]
            forged["sha256"]=app.hashlib.sha256(app.encode(forged)).hexdigest()
            with self.assertRaises(ValueError):
                app.replay(forged)

    def test_invalid(self):
        for change in (dict(inputs=[1,2]),dict(locator=" "),dict(locator="未查到"),
                       dict(locator="A\nB"),dict(expected="NaN"),dict(op="exec"),
                       dict(inputs=["0.0","2"],op="percent_of"),dict(path="report.txt")):
            with self.assertRaises(ValueError):
                app.check(dict(app.DEMO,**change))
        for raw in (b'{"op":"sum","op":"mean"}', b'NaN', b"0"*65537):
            with self.assertRaises(ValueError):
                app.parse(raw)

    def test_stdio(self):
        call = message("tools/call",name=app.NAME,arguments=app.DEMO)
        data = lines(call,INIT,READY,message("ping"),message("tools/list"),call,
                     message("tools/call",name="read_file"),
                     message("tools/call",name=app.NAME,arguments={}),message("other"))
        result = subprocess.check_output([sys.executable,"-I","-B",BASE/"byline-mcp"],input=data)
        early, init, ping, listed, answer, unknown, invalid, other = map(json.loads,result.splitlines())
        self.assertIn("error",early)
        self.assertEqual(init["result"]["protocolVersion"],app.PROTOCOL)
        self.assertEqual(ping["result"],{})
        self.assertEqual(listed["result"]["tools"],[app.TOOL, app.COUNT_TOOL])
        self.assertEqual(answer["result"]["structuredContent"],app.check(app.DEMO))
        self.assertEqual(unknown["error"]["code"],-32602)
        self.assertTrue(invalid["result"]["isError"])
        self.assertEqual(other["error"]["code"],-32601)

    def test_bad_frame_recovery(self):
        out = io.BytesIO()
        app.serve(io.BytesIO(b"x"*80000+b"\n\xff\n"+lines(message("ping"))),out)
        large, broken, ok = map(json.loads,out.getvalue().splitlines())
        self.assertEqual(large["error"]["code"],-32700)
        self.assertEqual(broken["error"]["code"],-32700)
        self.assertEqual(ok["result"],{})


if __name__=="__main__":
    unittest.main()
