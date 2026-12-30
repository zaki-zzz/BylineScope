import json
import shutil
import subprocess
import unittest

import design_gate
from panel_page import DATA, TARGET, replay
from subrankings import EVIDENCE


class PanelPage(unittest.TestCase):
    def test_data_and_page(self):
        self.assertEqual(replay()["rows"], [219, 228, 228, 228])
        docs = DATA.parent
        page = (docs / "panels.html").read_text("utf8")
        self.assertIn("connect-src 'none'", page)
        for file in ("panels.css", "panels_data.js", "panels_lookup.js", "panels_view.js"):
            self.assertIn('"' + file + '"', page)
        self.assertEqual(design_gate.check_stylesheets(docs), [])

    @unittest.skipUnless(shutil.which("node"), "Node required for the page lookup")
    def test_every_selection(self):
        program = r"""
const fs = require("node:fs");
const vm = require("node:vm");
const context = vm.createContext({});
for (const file of ["panels_data.js", "panels_lookup.js"]) {
    vm.runInContext(fs.readFileSync(file, "utf8"), context);
}
const result = vm.runInContext(`records.map((_, i) =>
    Array.from({length: 4096}, (_, mask) => {
        const selected = new Set(target.filter(x => mask & (1 << (x-1))));
        const [, , index] = solve(i, selected) || [];
        return index ?? null;
    }))`, context);
process.stdout.write(JSON.stringify(result));
"""
        result = subprocess.check_output(["node", "-e", program], cwd=DATA.parent, timeout=30)
        actual = json.loads(result)
        atlas = json.loads((EVIDENCE / "orders03.json").read_bytes())
        cases = {(c["start"], c["fixed"]): c for c in atlas if c["files"] == 12}
        masks = {x: 1 << (x-1) for x in TARGET}
        for case, chosen in zip(((0, True), (0, False), (1, True), (1, False)), actual, strict=True):
            rows = cases[case]["rows"]
            ordered = sorted((sum(r["counts"]), r["order"], i)
                             for i, r in enumerate(rows, 1) if r["counts"] is not None)
            self.assertEqual(len(chosen), 4096)
            for mask, index in enumerate(chosen):
                wanted = [x for x in TARGET if mask & masks[x]]
                expected = next((i for _, order, i in ordered
                                 if [x for x in order if mask & masks[x]] == wanted), None)
                self.assertEqual(index, expected, (case, mask))


if __name__ == "__main__":
    unittest.main()
