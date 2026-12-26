"""Offline checks of author coverage, metadata provenance and citation formats."""
from io import BytesIO
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import citations as c

DOI = "10.1234/test"
KEY = "conf/test/Example21"
BASE = dict(key=KEY, title="A test.", doi=DOI)


def author(i, name, **fields):
    return {**dict(pub=c._BASE + KEY, title="A test.", doi="https://doi.org/" + DOI.upper(),
                   i=str(i), n="2", name=name, year="2021", kind="example#Inproceedings",
                   venue="Test & Study", pages="33-55"), **fields}


def crossref(**fields):
    work = {**dict(DOI=DOI, title=["A test", "中文题名"], type="journal-article",
                   author=[dict(family="Li", given="X"), dict(family="沈", given="明")],
                   published={"date-parts":[[2020]]}, page="7-9", volume="10"), **fields}
    return BytesIO(json.dumps(dict(status="ok", message=work)).encode())


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.query = self.enterContext(patch.object(c.bibliography, "query"))
        self.query.return_value = [author(2, "Sam Doe 0002"), author(1, "王芳")]
        self.open = self.enterContext(patch.object(c.records._opener, "open", return_value=crossref()))

    def run_case(self, items=None, fmt="bib"):
        return c.export(dict(format=fmt, items=[BASE] if items is None else items))

    def test_ordered_bib(self):
        result = self.run_case([dict(BASE, authors=["Injected Author"])])
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["items"][0]["authors"], ["王芳","Sam Doe"])
        self.assertIn("王芳 and Sam Doe",result["text"])
        self.assertIn("@inproceedings",result["text"])
        self.assertIn("33--55",result["text"])
        self.assertIn(r"Test \& Study",result["text"])
        self.assertNotIn("Injected",result["text"])
        self.open.assert_not_called()

    def test_ordered_ris_without_doi(self):
        for x in self.query.return_value:
            x.pop("doi")
        result = self.run_case([dict(key=KEY)], "ris")
        text = result["text"]
        self.assertIn("AU  - 王芳\r\nAU  - Sam Doe",text)
        self.assertIn("SP  - 33\r\nEP  - 55",text)
        self.assertNotIn("DO  -",text)
        self.assertTrue(text.endswith("ER  -\r\n"))
        self.assertIn(c._BASE+KEY,text)

    def test_same_name_distinct_positions(self):
        self.query.return_value = [author(1,"A B 0002"),author(2,"A B 0003")]
        self.assertEqual(self.run_case()["items"][0]["authors"], ["A B", "A B"])

    def test_author_number_in_profile_name_preserved(self):
        self.query.return_value=[author(1,"Team 2001",canonical="Team 2001"),author(2,"Ada Doe 0003",canonical="Ada Doe")]
        self.assertEqual(self.run_case()["items"][0]["authors"],["Team 2001","Ada Doe"])

    def test_failure_retains_title_and_skips_truncated_name(self):
        self.open.return_value = crossref(author=[dict(name="A Scholar et al.")])
        d = self.run_case([dict(title="No identifier"), dict(doi=DOI)])
        self.assertEqual(d["items"][0]["title"],"No identifier")
        self.assertEqual(d["matched"],0)
        self.assertEqual(self.open.call_count,1)

    def test_missing_or_conflicting_slot_is_rejected(self):
        for rows in ([author(1,"A")], [author(1,"A"),author(1,"B")],
                     [author(1,"A"),author(3,"C")], [author(1,""),author(2,"C")],
                     [author(1,"A"),author(2,"et al.")]):
            self.query.return_value = rows
            self.assertEqual(self.run_case()["matched"],0)

    def test_ambiguous_identity(self):
        for field in ["title","doi","pub"]:
            with self.subTest(field=field):
                self.query.return_value = [author(1,"A"),author(2,"B",**{field:"other"})]
                self.assertEqual(self.run_case()["text"],"")

    def test_doi_and_title_must_match(self):
        for row in [dict(BASE,doi=DOI+"b"),dict(BASE,title="A different article")]:
            d = self.run_case([row])
            self.assertTrue(d["items"][0]["reason"])
            self.assertEqual(d["text"],"")
        self.open.assert_not_called()

    def test_crossref_chinese_variant_and_print_year(self):
        self.open.return_value = crossref(**{"published-print":{"date-parts":[[2021]]}})
        result = self.run_case([dict(doi=DOI,title="中文题名")], "ris")
        self.assertEqual(result["matched"],1)
        self.assertIn("TI  - 中文题名",result["text"])
        self.assertIn("PY  - 2021",result["text"])
        self.assertIn("AU  - Li, X\r\nAU  - 沈, 明",result["text"])
        self.assertTrue(result["items"][0]["source"].startswith("https://api.crossref.org/works/"))
        self.query.assert_not_called()

    def test_crossref_missing_author_or_wrong_doi(self):
        for metadata in [dict(author=[]),dict(author=[dict(given="NoSurname")]),
                         dict(author=[dict(name="A"),{}]),dict(DOI="10.1234/other"),dict(title=[])]:
            self.open.return_value=crossref(**metadata)
            result=self.run_case([dict(doi=DOI)])
            self.assertEqual(result["text"],"")
            self.assertEqual(result["items"][0]["state"],"error")

    def test_batch_and_duplicates(self):
        items=[BASE,dict(doi=DOI),dict(key=KEY),dict(key="conf/test/Other")]
        d=self.run_case(items)
        self.query.assert_called_once()
        self.open.assert_not_called()
        self.assertEqual((d["matched"],d["total"]),(1,4))
        self.assertEqual([x["state"] for x in d["items"]],["ok","error","error","error"])

    def test_rate_limit(self):
        error=HTTPError("https://api.crossref.org/",429,"Rate",{},None)
        self.open.side_effect = error
        d=self.run_case([dict(doi=DOI),dict(doi=DOI+"2")])
        self.assertEqual(self.open.call_count,1)
        self.assertIn("429",d["items"][0]["reason"])
        self.assertIn("限流",d["items"][1]["reason"])
        self.query.side_effect=error
        self.run_case([BASE,dict(doi=DOI)])
        self.assertEqual(self.open.call_count,1)

    def test_invalid_items_no_url_fetch(self):
        result=self.run_case([{},None,dict(doi="https://example.org"),dict(key="https://example.org"),
                              dict(key="conf/../etc"),dict(key='conf/test>'),dict(key="conf/%2f")])
        self.assertEqual(result["matched"],0)
        self.open.assert_not_called()
        self.query.assert_not_called()

    def test_escape(self):
        self.open.return_value=crossref(title=[r"a{b}\input{example}% #$&_"],author=[dict(name="A and B")])
        t=self.run_case([dict(doi=DOI)])["text"]
        self.assertNotIn(r"\input",t)
        self.assertIn(r"\%",t)
        self.assertIn("author = {{A and B}}",t)
        self.open.return_value=crossref(title=["Example\nAU  - Intruder"])
        t=self.run_case([dict(doi=DOI)],"ris")["text"]
        self.assertEqual(t.count("\r\nAU  - "),2)

    def test_request_limits(self):
        for x in ({},None,dict(format="bib",items=[]),dict(format="csv",items=[BASE]),
                  dict(format="ris",items=[BASE]*9)):
            with self.assertRaises(ValueError):
                c.export(x)
        self.open.assert_not_called()
        self.query.assert_not_called()


if __name__ == "__main__":
    unittest.main()
