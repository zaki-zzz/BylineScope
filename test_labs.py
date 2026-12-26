"""Synthetic institution, author and error responses. Never access external services."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import labs

# A valid identifier is only a fixture key. All test metadata below is fabricated.
KEY = "02mhbdp94"
INST = "https://dblp.org/inst/9/990"
PERSON = "https://dblp.org/pid/0/000"


def org(place="CN", **updates):
    return {**dict(id=labs._PREFIX+KEY,status="active",types=["facility","government"],
                   names=[dict(value="Example Research",lang="en",types=["ror_display"]),
                          dict(value="示例研究院",lang="zh",types=["label"])],
                   locations=[dict(geonames_details=dict(country_code=place,
                                  name="Beijing",country_subdivision_name="Beijing"))]), **updates}


def person(**fields):
    return dict({"pid":PERSON,"name":"A. Example","aff":"Example Research, Lab","alias":"甲乙"},**fields)


class Directory(unittest.TestCase):
    def setUp(self):
        self.get = self.enterContext(patch.object(labs, "_request",return_value=org()))
        self.query = self.enterContext(patch.object(labs.bibliography, "query"))
        self.mapping = [dict(inst=INST,label="Example Research",alias="示例研究院")]

    def test_filters(self):
        self.get.return_value = {"number_of_results":46,"items":[org()]}
        page=labs.search(json.dumps(["示例研究院","cn","government",1]))
        query=parse_qs(urlsplit(self.get.call_args.args[0]).query)
        self.assertEqual(query["query"],["示例研究院"])
        self.assertEqual(query["page"],["2"])
        self.assertIn("types:government",query["filter"][0])
        self.assertTrue(page["partial"])
        self.assertEqual(page["total"],46)
        self.assertEqual(page["items"][0]["zh"],"示例研究院")
        self.assertEqual(page["items"][0]["province"],"北京市")

    def test_translation_and_affiliation_hint(self):
        self.get.return_value = dict(number_of_results=1,items=[org("US",types=["company"])])
        self.query.return_value = [{"ror": labs._PREFIX+KEY}]
        row = labs.search('["微软","US","company",0]')
        self.assertEqual(parse_qs(urlsplit(row["source"]).query)["query"],["Microsoft"])
        self.assertTrue(row["items"][0]["linked"])
        self.assertEqual(row["items"][0]["name"],"Example Research")
        self.query.side_effect = TimeoutError()
        self.assertNotIn("linked",labs.search('["微软","US","company",0]')["items"][0])

    def test_country_group_and_subdivisions(self):
        for code,province in [("CN","北京市"),("HK","香港特别行政区"),("MO","澳门特别行政区"),("TW","台湾省")]:
            self.get.return_value=dict(number_of_results=1,items=[org(code)])
            d=labs.search('["","CN","",0]')
            self.assertIn("country.country_code:"+code,parse_qs(urlsplit(d["source"]).query)["filter"][0])
            self.assertEqual(d["items"][0]["province"],province)
            self.assertEqual(d["items"][0]["country"],code)
            self.assertFalse(d["partial"])

    def test_reject_mismatched_results(self):
        self.get.return_value=dict(number_of_results=5, items=[
            org("US"),org(id="https://example.org/"+KEY),org(status="inactive"),
            org(types=["company"]),org(locations=[])])
        self.assertEqual(labs.search('["","CN","facility",0]')["items"],[])

    def test_invalid_input(self):
        for s in ["{}", "[]", '["","US","",true]', '["x","US","",500]', '["x","US","",-1]',
                  '["x","US,UK","",0]', '["x","US","bad",0]', '["x?","US","",0]']:
            with self.assertRaises(ValueError):labs.search(s)
        for key in [None,"https://invalid.example/"+KEY,KEY[:-1]+"3", KEY+"../a",KEY+"/",
                    "0i0000000","https://ror.org/"+KEY+"#x", "anything"]:
            with self.assertRaises(ValueError):labs.people(key)
        self.get.assert_not_called()
        self.query.assert_not_called()

    def test_alias_and_pid(self):
        self.query.side_effect=[self.mapping,[person(),person(alias="Alias"),person(pid=PERSON+"-1"),
                                              person(pid="https://example.org/pid/1/234")]]
        result=labs.people(labs._PREFIX+KEY)
        self.assertEqual(len(result["items"]),2)
        first=result["items"][0]
        self.assertEqual(first["aliases"],["甲乙","Alias"])
        self.assertEqual(first["source"],PERSON+".html")
        self.assertEqual(first["affiliation"],"Example Research, Lab")
        self.assertEqual(first["institution_url"],INST)

    def test_wrong_raw_employer_hidden(self):
        self.query.side_effect=[self.mapping,[person(aff="Some Other Organization")]]
        d=labs.people(KEY)
        self.assertEqual(d["items"][0]["affiliation"],"")
        self.assertEqual(d["items"][0]["institution"],"Example Research")

    def test_publication_fallback(self):
        paper="https://dblp.org/rec/conf/test/Example"
        self.query.side_effect=[self.mapping,[],[person(pub=paper),person(pub="https://not-dblp.invalid/")]]
        d=labs.people(KEY)
        self.assertEqual(len(d["items"]),1)
        self.assertEqual(d["items"][0]["paper_url"],paper)
        self.assertIn("signatureInstitution",self.query.call_args.args[0])

    def test_unrelated_record(self):
        self.get.return_value=org(id="https://ror.org/034t30j35")
        self.assertEqual(labs.people(KEY)["state"],"error")
        self.query.assert_not_called()

    def test_invalid_institution_uri(self):
        self.query.return_value=[dict(inst=INST+"> .",label="Example")]
        self.assertEqual(labs.people(KEY)["state"],"error")
        self.assertEqual(self.query.call_count,1)

    def test_unlinked_empty_and_http429(self):
        self.query.return_value=[]
        self.assertEqual(labs.people(KEY)["state"],"empty")
        self.get.side_effect=HTTPError(labs._API,429,"Busy",{},None)
        self.assertIn("限流",labs.people(KEY)["note"])
        self.assertIn("限流",labs.search('["test","","",0]')["note"])
        self.assertEqual(self.query.call_count,1)


if __name__ == "__main__":
    unittest.main()
