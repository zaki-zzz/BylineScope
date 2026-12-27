"""Test the evaluator itself, including a correct label justified by a wrong location."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import audit_table
import benchmark as b


class ScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, assets = b.dataset()
        cls.key = b.answer_key(cls.cases, assets)
        cls.pred = [dict(id=k,decision=g["expected"],coordinate=g["coordinate"])
                    for k,g in cls.key.items()]

    def test_id_integrity_and_required_evidence(self):
        count = len(self.pred)
        self.assertEqual(count,100)
        bad = deepcopy(self.pred)
        next(p for p in bad if p["coordinate"])["coordinate"] = []
        wrong = deepcopy(self.pred)
        wrong[0]["decision"] = "made_up"
        for rows in (self.pred[:99],self.pred+[self.pred[0]],bad,wrong):
            with self.assertRaises(ValueError):
                b.grade(self.cases,self.key,rows)
        with self.assertRaises(ValueError):
            b.load_lines(b'{"id":"x","id":"y"}')

    def test_right_label_wrong_location(self):
        pred = deepcopy(self.pred)
        hit = next(r for r in pred if r["decision"]=="difference" and r["coordinate"])
        hit["coordinate"][0] = "Decoy"
        report = b.grade(self.cases,self.key,pred[::-1])
        self.assertEqual(report["failures"],[hit["id"]])
        data = report["synthetic"]
        self.assertEqual(data["wrong_coordinate"],b.fraction(1,36))
        self.assertEqual(data["precision"],b.fraction(36,36))
        self.assertEqual(data["grounded_precision"],b.fraction(35,36))
        self.assertEqual(data["grounded_recall"],b.fraction(35,36))
        self.assertEqual(data["decision_and_location"],b.fraction(89,90))

    def test_unknown_forced_and_wrong_run_acceptance(self):
        pred = deepcopy(self.pred)
        trap = next(r for r in pred if self.key[r["id"]]["trap"])
        trap["decision"] = "compatible"
        unknown = next(r for r in pred if r["decision"]=="unverified" and
                       self.cases[r["id"]]["task"]=="metric")
        unknown["decision"] = "difference"
        data = b.grade(self.cases,self.key,pred)["synthetic"]
        self.assertEqual(data["unresolved_decided"],b.fraction(1,18))
        self.assertEqual(data["decoys_accepted"],b.fraction(1,18))
        self.assertEqual(data["grounded_precision"],b.fraction(35,36))
        self.assertEqual(data["error_when_decided"],b.fraction(2,73))

    def test_abstention_cannot_create_perfect_precision(self):
        rows = [dict(id=r["id"],decision="unverified") for r in self.pred]
        report = b.grade(self.cases,self.key,rows)
        self.assertEqual(report["synthetic"]["recall"],b.fraction(0,36))
        self.assertIsNone(report["synthetic"]["precision"]["rate"])
        self.assertIsNone(report["synthetic"]["error_when_decided"]["rate"])
        self.assertEqual(report["synthetic"]["decision_and_location"],b.fraction(18,90))
        self.assertEqual(report["correction_links"],b.fraction(0,10))

    def test_reversed_notice_is_not_an_event_on_the_paper(self):
        pred = deepcopy(self.pred)
        next(r for r in pred if r["decision"]=="linked")["coordinate"].reverse()
        report = b.grade(self.cases,self.key,pred)
        self.assertEqual(report["correction_links"],b.fraction(9,10))
        self.assertEqual(report["synthetic"]["n"],90)
        self.assertEqual(len(report["failures"]),1)

    def test_no_runtime_download_and_no_answer_key_in_prediction(self):
        with patch("socket.getaddrinfo",side_effect=AssertionError("network")):
            cases,assets = b.dataset()
            assets.pop("key.jsonl")
            self.assertEqual(len(b.predict(cases,assets,full=False)),60)

    def test_asset_drift(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)/"copy"
            shutil.copytree(b.DATA,root)
            p = next((root/"tables").glob("*.pdf"))
            p.write_bytes(p.read_bytes()+b" ")
            with patch.object(b,"DATA",root), self.assertRaisesRegex(ValueError,"asset mismatch"):
                b.dataset()

    @unittest.skipUnless(shutil.which("pdftotext") and shutil.which("node"), "Node and Poppler")
    def test_full_and_external(self):
        report,rows = b.run()
        self.assertEqual(report["failures"],[])
        self.assertEqual(report["total"],100)
        self.assertEqual(report["decoy_control"],dict(cases=18,any_row_accepted=18,selected_accepted=0))
        self.assertEqual(report["correction_links"],b.fraction(10,10))
        self.assertEqual(report["synthetic"]["abstention"],b.fraction(18,90))
        self.assertEqual(report["synthetic"]["tp"],36)
        self.assertEqual(report["synthetic"]["fp"],0)
        self.assertEqual(report["synthetic"]["wrong_coordinate"],b.fraction(0,36))
        external = b"\n".join(b.align.canonical(item) for item in rows)
        self.assertEqual(b.run(external=external)[0]["synthetic"],report["synthetic"])

    def test_saved_predictions_only_do_not_require_runtime_dependencies(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"predictions.jsonl"
            path.write_bytes(b"\n".join(b.align.canonical(x) for x in self.pred))
            proc = subprocess.run([sys.executable,"-B",b.__file__,"--score",str(path)],
                                  check=True,stdout=subprocess.PIPE,cwd=temp,timeout=20)
            result = json.loads(proc.stdout)
            self.assertEqual(result["mode"],"external")
            self.assertEqual(result["total"],100)
            self.assertNotIn("decoy_control", result)


def tex(body):
    return ("\\begin{tabular}{lrrr}\nMethod & A & B & Mean \\\\\n"+body+
            " \\\\\n\\end{tabular}\n").encode()


class BindingTests(unittest.TestCase):
    def check(self,body):
        return audit_table.check(tex(body),"tex","Row",["A","B","Mean"],"mean")

    def test_closed_endpoints_and_reordered_columns(self):
        for value in ("0.19","0.21"):
            r = self.check("Row & 0.10 & "+value+" & 0.15")
            self.assertEqual((r["state"],r["calculation"]["status"]),("compatible","tie"))
        raw = tex("Row & 3 & 8 & 5").replace(b"A & B & Mean",b"B & A & Delta")
        r = audit_table.check(raw,"tex","Row",["A","B","Delta"],"difference")
        self.assertEqual(r["positions"],[3,2,4])
        self.assertEqual(r["state"],"difference")
        self.assertEqual(r["calculation"]["fraction"],"-5")

    def test_untrusted_or_ambiguous_structure(self):
        for s in ("Row & 1 & 3 & 2 \\\\\nRow & 3 & 4 & 2",
                  "Other & 1 & 3 & 2", "Row & 1 & 3 & NA", "Row & 1 & 3",
                  r"Row & 1 & \multicolumn{2}{c}{3}",r"Row & 1 & 3 & \input{data}",
                  "Row & 1% & 3 & 2"):
            self.assertEqual(self.check(s)["state"],"unverified")
        with self.assertRaises(ValueError):
            audit_table.check(tex("Row & 1 & 3 & 2"),"tex","Row",["A","A","Mean"],"mean")

    def test_section_boundaries_do_not_hide_duplicate_labels(self):
        header = "Method A B Mean"
        good, bad = "Falcon 1 3 2", "Falcon 1 3 6"

        def check(pages, page=1):
            with patch.object(audit_table.recheck, "text_pages", return_value=(pages, False)):
                return audit_table.check(b"fixture", "pdf", "Falcon", ["A", "B", "Mean"],
                                         "mean", page=page)

        for gap in ("Group B", "Other - - -", "Other 1 3"):
            for first, last in ((good, bad), (bad, good)):
                with self.subTest(gap=gap, first=first):
                    result = check([[header, first, gap, last]])
                    self.assertEqual(result["state"], "unverified")
                    self.assertIsNone(result["coordinate"])
                    self.assertNotIn("calculation", result)
        pages = [[header, good, "Summary text"], [header, bad]]
        self.assertEqual(check(pages)["state"], "compatible")
        self.assertEqual(check(pages, 2)["state"], "difference")
        self.assertEqual(check([[header, good, "Falcon was selected"]])["state"], "unverified")

    def test_duplicate_or_unrelated_pdf_sections(self):
        rows = [["Method A B Mean","Row 1 3 2","Method A B Mean","Row 2 2 2"]]
        with patch.object(audit_table.recheck,"text_pages",return_value=(rows,False)):
            r = audit_table.check(b"fixture","pdf","Row",["A","B","Mean"],"mean")
        self.assertEqual(r["state"],"unverified")
        rows = [["Method A B Mean","Other 1 2 1.5","Different table","Row 2 2 2"]]
        with patch.object(audit_table.recheck,"text_pages",return_value=(rows,False)):
            r = audit_table.check(b"fixture","pdf","Row",["A","B","Mean"],"mean")
        self.assertEqual(r["state"],"unverified")
