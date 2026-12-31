"""Exercise the built single-file browser worker against the CLI receipts."""
import base64
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import design_gate
import joint_report

PAGE = Path(__file__).parent / "docs/joint.html"


class JointPageTests(unittest.TestCase):
    def test_local_page(self):
        page = PAGE.read_text(encoding="utf-8")
        css = page.split("<style>")[1].split("</style>")[0]
        js = page.split("<script>")[1].split("</script>")[0]
        for label, text in (("style", css), ("script", js)):
            code = base64.b64encode(sha256(text.encode()).digest()).decode()
            self.assertIn(label + "-src 'sha256-" + code + "'", page)
        for limit in ("default-src 'none'", "connect-src 'none'", "worker-src blob:",
                      "form-action 'none'", "base-uri 'none'"):
            self.assertIn(limit, page)
        self.assertNotRegex(page, r"<script[^>]*\bsrc=|unsafe-inline|unsafe-eval")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "style.css").write_text(css, encoding="utf-8")
            self.assertEqual(design_gate.check_stylesheets(Path(tmp)), [])

    @unittest.skipUnless(shutil.which("node"), "worker parity needs Node")
    def test_embedded_solver_and_digest(self):
        outer = "0.125 0.219 0.289 0.344 0.388 0.424 0.454".split()
        middle = "0.008 0.021 0.039 0.057 0.077 0.096 0.115".split()
        inputs = [["20", "30", "50", "70", *ps] for ps in product(outer, middle, outer)]
        inputs.extend(s.split() for s in (
            "8 12.5 37.5 25 0.6 1.0 1.0", "200 1 3 4 0.3 0.0 0.6",
            "201 48 49 51 0.85 0.67 0.77", "200 1 2 4 0.6 0.0 0.5",
            "3 10 100 100 1.0 1.0 1.0", "20 30 50 70 0.126 0.115 0.125",
            "1 0 0 0 1.0 1.0 1.0", "5000 0.0000 100 100 0.000000 0.000000 1.0"))
        invalid = [inputs[0][:i] + [value] + inputs[0][i+1:]
                   for i, value in [(0, "5001"), (1, "1e2"), (2, "100.001"),
                                    (4, "0.1 "), (5, "0.0000000"), (6, "00.1")]]
        script = """
const fs = require('node:fs'), vm = require('node:vm'), crypto = require('node:crypto');
const page = fs.readFileSync(process.argv[1], 'utf8');
const script = page.split('id="worker">')[1].split('</script>')[0];
const receiver = {postMessage(data) {
  console.log(data.error ? 'invalid' :
    crypto.createHash('sha256').update(JSON.stringify(data.payload)).digest('hex'));
}};
vm.runInNewContext(script, {self:receiver});
for (const data of JSON.parse(fs.readFileSync(0,'utf8'))) receiver.onmessage({data});
"""
        result = subprocess.check_output(["node", "-e", script, str(PAGE)],
                                         input=json.dumps(inputs + invalid).encode(), timeout=30)
        self.assertEqual(result.decode().splitlines(),
                         [joint_report.receipt(*row)["sha256"] for row in inputs] +
                         ["invalid"]*len(invalid))


if __name__ == "__main__":
    unittest.main()
