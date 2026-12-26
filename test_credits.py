"""Catalog authorship, explicit contribution flags and notice direction, offline."""
import json
import unittest
from unittest.mock import patch

import credits
import records

KEY = "conf/mock/Example"
DOI = "10.1111/example"

def position(n="2", count="4"):
    return dict(pub=credits.PREFIX+KEY, name="A. Example", cnt=count, slot=n)

def reference(value=False):
    return dict(doi="https://doi.org/"+DOI,id="https://openalex.org/W123",
                authorships=[{"raw_author_name":"A. First"},
                             {"raw_author_name":"B. Example","is_corresponding":value},
                             {"raw_author_name":"C. Last"}])

class Roles(unittest.TestCase):
    def test_repeated_join(self):
        r = credits.summarize("a/1", [position(),position()])
        self.assertEqual(r["items"][KEY],dict(name="A. Example", count=4, position=2))
        self.assertFalse(r["partial"])

    def test_conflict(self):
        for alt in [position("1"),position("2","1"),position("0"),position("x"),position("2","5")]:
            self.assertEqual(credits.summarize("a/1",[position(),alt])["items"],{})

    @patch("credits.bibliography.query")
    def test_query(self,query):
        query.return_value=[position()]
        self.assertEqual(credits.positions("a/1")["items"][KEY]["position"],2)
        self.assertIn("d:EditorSignature", query.call_args.args[0])

    def author(self,*items):
        with patch("credits.influence._request",return_value=list(items)):
            return credits.corresponding([DOI])[DOI]

    def test_explicit(self):
        flagged=self.author(reference(True))
        self.assertEqual(flagged["count"],3)
        self.assertEqual([r["position"] for r in flagged["items"]],[2])

    def test_no_inferred_role(self):
        for v in [False,None,0,1,"true","false"]:
            self.assertEqual(self.author(reference(v))["items"],[])

    def test_other_doi_or_duplicate(self):
        ref=reference(True)
        self.assertEqual(self.author(ref,ref)["state"],"ambiguous")
        ref["doi"]+="x"
        self.assertEqual(self.author(ref)["items"],[])

    def test_metadata_outage(self):
        with patch("credits.influence._request",side_effect=TimeoutError):
            self.assertEqual(credits.corresponding([DOI])[DOI]["state"],"error")

    def test_link_and_title(self):
        doc={"status":"ok","message":{"DOI":DOI,"title":["Demo work"],
             "updated-by":[{"DOI":DOI+".2","type":"correction"}]}}
        with patch("records._read",return_value=json.dumps(doc)):
            r=records.events(DOI)
        self.assertEqual(r["title"],"Demo work")
        self.assertEqual(r["items"][0]["direction"],"updated-by")
