import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import records


class RecordTests(unittest.TestCase):
    def search(self, hits):
        payload = {"result": {"status": {"@code": "200"}, "hits": hits}}
        with patch.object(records, "_read", return_value=json.dumps(payload)):
            return records.search("Lin Example")

    def test_no_matches(self):
        self.assertEqual(self.search({"@total": "0"}), {"total": 0, "items": []})

    def test_separate_candidates(self):
        hits = [{"info": {"author": "Lin Example", "url": "https://dblp.org/pid/22/" + suffix,
                          "notes": {"note": {"@type": "affiliation", "text": suffix}}}}
                for suffix in ("10", "20")]
        results = self.search({"@total": "50", "hit": hits})
        self.assertEqual(results["total"], 50)
        self.assertEqual([x["pid"] for x in results["items"]], ["22/10", "22/20"])
        self.assertEqual([x["affiliation"] for x in results["items"]], ["10", "20"])

    def test_authorship_and_inline_markup(self):
        fixture = b"""
        <dblpperson pid="22/10" n="5" name="A"><person>
        <author pid="22/10">A</author><author pid="22/10">Alias</author>
        <note type="affiliation">Example Center</note>
        <note type="award" label="2001">Prize</note></person>
        <r><article key="a"><author pid="22/10">A</author>
        <title>Caf&eacute; &amp; A<sup>2</sup>.</title><journal>J</journal>
        <ee>https://example.org/invalid</ee><ee>https://doi.org/bad</ee>
        <ee>https://doi.org/10.1111%2FA.1</ee><ee>https://doi.org/10.1111/B</ee>
        <year>2001</year></article></r>
        <r><article key="b"><author pid="22/20">A</author><title>Other</title></article></r>
        <r><proceedings key="c"><editor pid="22/10">A</editor><title>Edited</title></proceedings></r>
        <r><article key="d"><author pid="22/10">Alias</author><title>Message from the Chairs</title></article></r>
        <r><book key="e"><author pid="22/10">Alias</author><title>Notes</title></book></r>
        </dblpperson>"""
        with patch.object(records, "_read", return_value=fixture):
            person = records.profile("22/10")
            with self.assertRaises(RuntimeError):
                records.profile("22/20")
        self.assertEqual(person["excluded"], 2)
        self.assertEqual(person["unassigned"], 1)
        self.assertEqual(person["aliases"], ["Alias"])
        self.assertEqual(person["awards"], ["2001 Prize"])
        self.assertEqual(person["works"][0], {"title": "Café & A2.", "year": "2001",
                         "venue": "J", "doi": "10.1111/a.1", "key": "a", "kind": "article", "paper_url":"https://doi.org/10.1111/a.1", "pdf_url":""})
        self.assertEqual(person["works"][1]["doi"], "")

    def test_reject_external_entities(self):
        fixture = b'<!DOCTYPE a [<!ENTITY x SYSTEM "https://example.org/">]><a>&x;</a>'
        with patch.object(records, "_read", return_value=fixture):
            with self.assertRaises(RuntimeError):
                records.profile("22/10")

    def test_boundaries(self):
        with patch.object(records, "_read") as http:
            for name in ("", "https://example.com", "a?b", "\n"):
                with self.assertRaises(ValueError):
                    records.search(name)
            for pid in ("../1", "a/../../b", "https://example.com", "b/x?name=1"):
                with self.assertRaises(ValueError):
                    records.profile(pid)
            for doi in ("", "https://doi.org/10.1234/abc", "10.1234/../target"):
                self.assertEqual(records.events(doi)["reason"], "invalid-doi")
            http.assert_not_called()

    def crossref(self, **fields):
        obj = {"status": "ok", "message": {"DOI": "10.1234/abc", **fields}}
        with patch.object(records, "_read", return_value=json.dumps(obj)):
            return records.events("10.1234/ABC")

    def test_direction(self):
        notice = {"DOI": "10.1234/C", "type": "correction", "source": "publisher",
                  "updated": {"date-parts": [[2025, 8, 6]]}}
        for key in ("updated-by", "update-to"):
            result = self.crossref(**{key: [notice]})
            self.assertEqual(result["state"], "found")
            self.assertEqual(result["items"], [{"direction": key, "doi": "10.1234/c",
                              "type": "correction", "source": "publisher", "date": "2025-08-06"}])

    def test_coverage(self):
        self.assertEqual(self.crossref()["state"], "none")
        self.assertEqual(self.crossref(**{"updated-by": {}})["state"], "error")
        self.assertEqual(self.crossref(DOI="10.1234/def")["state"], "error")
        for code, reason in [(404, "not-indexed"), (429, "network"), (500, "network")]:
            with patch.object(records, "_read", side_effect=HTTPError("", code, "", None, None)):
                result = records.events("10.1234/example")
                self.assertEqual((result["state"], result["reason"]), ("error", reason))


if __name__ == "__main__":
    unittest.main()
