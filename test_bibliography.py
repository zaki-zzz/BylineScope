import unittest
from unittest.mock import patch
from http.client import RemoteDisconnected
import bibliography as bib

class GraphTest(unittest.TestCase):
    def test_fallback(self):
        identity=[dict(name="A",alias="样例",aff="School")]
        record=dict(pub="https://dblp.org/rec/conf/iclr/AAA",title="A & B",year="2024",venue="ICLR",
                    doi="https://doi.org/10.1234/aaa",link="https://proceedings.iclr.cc/paper_files/paper/2024/hash/123.html")
        with patch.object(bib.records,"_read",side_effect=RemoteDisconnected()),patch.object(bib,"query",side_effect=[identity,[record,record]]):
            data=bib.profile("a/Test")
        self.assertEqual(len(data["works"]),1)
        self.assertEqual(data["works"][0]["paper_url"],record["link"])
        self.assertEqual(data["aliases"],["样例"])
        self.assertEqual(data["source"],"DBLP SPARQL")
        self.assertFalse(data["partial"])

    def test_no_guess_on_identity_failure(self):
        with patch.object(bib,"query",return_value=[{"name":"A"},{"name":"B"}]):
            with self.assertRaises(ValueError):bib.from_graph("a/Test")
        with patch.object(bib,"query") as fetch:
            with self.assertRaises(ValueError):bib.from_graph("a/../X")
            fetch.assert_not_called()

    def test_duplicate_wikidata(self):
        matches=[dict(id="https://www.wikidata.org/entity/Q"+q) for q in ["1","2"]]
        with patch.object(bib,"query",return_value=matches):
            self.assertEqual(bib.entity_id("a/Test"),"")

    def test_no_rebinding_on_malformed_profile(self):
        with patch.object(bib.records,"_read",return_value=b'<dblpperson pid="a/Other" name="Other"/>'),patch.object(bib,"query") as fetch:
            with self.assertRaises(RuntimeError):bib.profile("a/Test")
            fetch.assert_not_called()

if __name__=="__main__":unittest.main()
