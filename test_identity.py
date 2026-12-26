"""Identity evidence, search limits and untrusted directory field regression checks."""
import unittest
from unittest.mock import patch
import faculty,identity as api,public_history

A="0000-0003-0746-1494"
B="0000-0003-2497-9519"
PID="x/Example"

def row(oid=A,pid=PID,**more):
    return {**dict(oid="https://orcid.org/"+oid if oid else "",pid=api.BASE+pid,label="Test Name",
                   matched="Test Name",home="https://uni.example/people/test/",aff="University, Dept"),**more}


class TestIdentity(unittest.TestCase):
    def setUp(self):
        self.entry=dict(name="Test Name 0001",source="http://uni.example/people/test",line=10,
                        institution="University",orcid=A)
        self.lookup=self.enterContext(patch.object(api.bibliography,"query",return_value=[row()]))
        self.directory=self.enterContext(patch.object(faculty,"load",return_value=[self.entry]))
        self.cv=self.enterContext(patch.object(public_history,"read",return_value={
            "items":[],"oid":A,"source":"https://orcid.org/"+A,"state":"empty"}))

    def find(self,rows):
        self.lookup.return_value=rows
        return api.candidates("10")["items"]

    def test_orcid_in_source(self):
        r=faculty.build([dict(institution="Example",countryabbrv="us",homepage="")],
                        [dict(affiliation="Example",name="Test",homepage="",orcid=v)
                         for v in (A,"0000-0000-0000-0000","NOT_AN_ID","")])
        self.assertEqual([p["orcid"] for p in r],[A,"","",""])

    def test_separate_people(self):
        items=self.find([row(B,"x/two"),row("","x/one"),row()])
        self.assertEqual([a["state"] for a in items],["aligned","homepage","conflict"])
        self.assertEqual(items[0]["pid"],PID)
        self.assertTrue(items[0]["same_home"])
        self.assertTrue(items[0]["same_org"])
        q=self.lookup.call_args.args[0]
        self.assertIn(A,q)
        self.assertIn('"Test Name"',q)
        self.assertNotIn('Test Name 0001',q)

    def test_no_shared_id_binding(self):
        items=self.find([row(A,"x/another"),row()])
        self.assertEqual([p["state"] for p in items],["shared","shared"])

    def test_multiple_ids_same_pid(self):
        self.assertEqual(self.find([row(),row(B)])[0]["state"],"multiple")

    def test_bad_source_id_never_helps(self):
        self.assertEqual(self.find([row("bad")])[0]["state"],"multiple")

    def test_wrong_name_one_identifier(self):
        self.assertEqual(self.find([row(label="Another Person",matched="")])[0]["state"],"different_name")

    def test_homepage_institution_insufficient(self):
        self.entry.update(orcid="")
        self.assertEqual(self.find([row()])[0]["state"],"homepage")
        self.assertEqual(self.find([row(home="https://uni.example/")])[0]["state"],"institution")
        self.assertEqual(self.find([row(home="",aff="Other")])[0]["state"],"unconfirmed")
        self.assertIsNone(api.page_key("https://uni.example/"))
        self.assertIsNone(api.page_key("javascript:broken()"))

    def test_no_truncated_resolution(self):
        with patch.object(api,"LIMIT",1):
            self.assertEqual(self.find([row(),row()])[0]["state"],"partial")

    def test_same_name_after_position_20(self):
        items=self.find([row("",f"p/{i}") for i in range(35)]+[row()])
        self.assertEqual(len(items),36)
        self.assertEqual(items[0]["pid"],PID)

    def test_directory_inputs(self):
        for value in ["bad","-1","1","10/1","1.0",None,[],100]:
            with self.assertRaises(ValueError):api.candidates(value)
        self.lookup.assert_not_called()

    def test_pid_orcid_routes(self):
        for s in (PID,api.BASE+PID+".html","DBLP "+PID,A,"https://orcid.org/"+A):
            self.assertEqual(api.search(s)["items"][0]["pid"],PID)
        for s in ("https://evil.example/"+PID,A[:-1]+"0","https://orcid.org/"+A+"?q=x",
                  api.BASE+PID+"/extra","https://dblp.org/pid/../../hidden"):
            self.assertIsNone(api.identifier(s))

    def test_direct_identifier_scope(self):
        self.lookup.return_value=[row(B,"x/two"),row()]
        for s in (A,PID):
            self.assertEqual([a["pid"] for a in api.search(s)["items"]],[PID])

    def test_direct_numbered_name(self):
        with patch.object(api.names,"search",return_value={"total":0,"items":[]}) as search:
            self.assertIn("编号",api.search("Test Name 0001")["hints"][0])
            search.assert_called_once_with("Test Name")

    def test_history_reverse(self):
        h=api.history(PID)
        self.assertEqual(h["state"],"empty")
        self.assertEqual(h["orcids"],[A])
        self.assertEqual(self.lookup.call_count,2)
        self.cv.assert_called_once_with(A)

    def test_unlinked_history(self):
        for initial,state in [([],"unavailable"),([row("")],"unknown"),([row(),row(B)],"multiple"),
                              ([row(A,"x/two")],"unavailable")]:
            self.lookup.return_value=initial
            self.assertEqual(api.history(PID)["state"],state)
        self.cv.assert_not_called()

    def test_shared_or_moved_history(self):
        for rev in ([],[row(),row(A,"x/two")],[row(B)],[row(A,"x/moved")]):
            self.lookup.side_effect=[[row()],rev]
            self.assertEqual(api.history(PID)["state"],"shared")
        self.cv.assert_not_called()

    def test_foreign_record_not_shown(self):
        self.cv.return_value={"oid":B,"items":[{"role":"foreign"}]}
        self.assertEqual(api.history(PID)["items"],[])

    def test_literal_escaping(self):
        self.entry["name"]='x"} UNION {'
        self.find([])
        self.assertIn(r'"x\"} UNION {"',self.lookup.call_args.args[0])

if __name__=="__main__":
    unittest.main()
