"""Check the installed counts command, replay and stdio from a clean directory."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_byline_skill import INIT, READY, SKILL, lines, message


ROW = dict(locator="表 5 · row 2", gold_locator="表 2 · test",
           gold=32, precision="3.12", recall="3.13", f1="3.12", pooled=True)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def receipt(request, state, witness, continuous):
    body = dict(schema="bylinescope.counts.v1", request=request,
                calculation=dict(state=state, witness=witness, continuous=continuous))
    return canonical(dict(body, sha256=sha256(canonical(body)).hexdigest())) + b"\n"


def counts(obj):
    return message("tools/call", name="byline_counts", arguments=obj)


class CountsSkill(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cwd = directory.name
        shutil.copytree(SKILL, Path(self.cwd, "tool"))

    def invoke(self, mode, data, code=0):
        command = [sys.executable, "-I", "-B", "tool/scripts/byline.py", mode]
        run = subprocess.run(command, cwd=self.cwd, input=data, capture_output=True, timeout=20)
        self.assertEqual(run.returncode, code, run.stderr)
        return run.stdout

    def test_receipt_and_replay(self):
        for row, state, witness, continuous in (
            (ROW, "compatible", [1, 32], True),
            (dict(ROW, gold=31), "difference", None, True),
            (dict(ROW, f1="3.20"), "difference", None, False),
            (dict(ROW, pooled=False), "unverified", None, None),
        ):
            result = self.invoke("counts", canonical(row))
            self.assertEqual(result, receipt(row, state, witness, continuous))
            self.assertEqual(self.invoke("replay", result), result)

    def test_replay_requires_recomputation_after_rehash(self):
        # Even values comparing equal in Python (True and 1) differ on the wire.
        for fake in (receipt(ROW, "compatible", [1, 33], True),
                     receipt(ROW, "compatible", [True, 32], True),
                     receipt(ROW, "compatible", [1, 32], 1),
                     receipt(dict(ROW, gold=31), "compatible", [1, 32], True)):
            self.assertEqual(self.invoke("replay", fake, 2), b"")
        changed = json.loads(receipt(ROW, "compatible", [1, 32], True))
        changed["request"]["gold_locator"] = "Table 1"
        self.assertEqual(self.invoke("replay", canonical(changed), 2), b"")

    def test_counts_tool_and_frame_recovery(self):
        incomplete = [{k: v for k, v in ROW.items() if k != field} for field in ROW]
        invalid = [dict(ROW, **change) for change in (
            dict(pooled=1), dict(pooled="true"), dict(pooled=None), dict(gold=True),
            dict(gold="32"), dict(gold=32.0), dict(f1=3.12), dict(precision="3.1"),
            dict(locator="\n"), dict(gold_locator=" "), dict(gold_locator="A\tB"),
            dict(extra="unsupported"))]
        stream = (lines(INIT, READY, message("tools/list"))
                  + b'{"broken":\n'
                  + lines(*(counts(row) for row in incomplete + invalid), counts(ROW)))
        init, listing, broken, *replies = map(json.loads, self.invoke("mcp", stream).splitlines())
        self.assertIn("result", init)
        tool, = [t for t in listing["result"]["tools"] if t["name"] == "byline_counts"]
        self.assertIs(tool["annotations"]["readOnlyHint"], True)
        self.assertEqual(set(tool["inputSchema"]["required"]), set(ROW))
        self.assertEqual(broken["error"]["code"], -32700)
        self.assertEqual(len(replies), len(incomplete) + len(invalid) + 1)
        for reply in replies[:-1]:
            self.assertIs(reply["result"]["isError"], True)
            self.assertNotIn("structuredContent", reply["result"])
        last = replies[-1]["result"]
        self.assertIs(last["isError"], False)
        self.assertEqual(canonical(last["structuredContent"]) + b"\n",
                         self.invoke("counts", canonical(ROW)))


if __name__ == "__main__":
    unittest.main()
