"""Synthetic repository records, entirely offline."""
import io
import json
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import artifact_check as ac


NAME = "fictional-lab/glider"
GH = "https://github.com/" + NAME
HF = "https://huggingface.co/"
REPO = dict(full_name=NAME, private=False, created_at="2025-02-14T18:15:00-08:00",
            updated_at="2025-04-01T01:23:45Z", pushed_at="2025-03-02T09:00:00Z", archived=True,
            owner={"login":"ignored"}, temp_clone_token="ignore-this-field")
MODEL = dict(id=NAME, private=False, gated="manual", createdAt="2023-03-02T00:00:00Z",
             sha="a"*40, lastModified="2025-03-02T10:00:00Z")


class MetadataTests(TestCase):
    def setUp(self):
        patcher = patch.object(ac._opener, "open")
        self.addCleanup(patcher.stop)
        self.request = patcher.start()
        self.response = self.request.return_value.__enter__.return_value
        self.response.status = 200
        self.response.geturl.side_effect = lambda: self.request.call_args.args[0].full_url

    def run_example(self, data, url=GH, accepted="2025-02-10"):
        self.response.read.return_value = json.dumps(data).encode()
        return ac.web(dict(url=url, accepted=accepted))

    def test_demo(self):
        report = ac.web({"demo": True})
        self.assertEqual(report["days"], 7)
        self.assertTrue(report["demo"])
        self.assertIsNone(report["checked_at"])
        self.assertFalse(report["url"])
        self.request.assert_not_called()

    def test_github_details(self):
        report = self.run_example(REPO, GH.upper().replace("HTTPS://GITHUB.COM/", "https://github.com/")+"/")
        self.assertEqual(report["state"], "metadata")
        self.assertEqual(report["days"], 5)
        self.assertEqual(report["relation"], "after")
        self.assertEqual(report["created"], "2025-02-15T02:15:00Z")
        self.assertEqual(report["last_push"], REPO["pushed_at"])
        self.assertTrue(report["archived"])
        self.assertIsNone(report["disabled"])
        self.assertNotIn("ignore-this-field",str(report))
        self.assertNotIn("owner",str(report))
        self.request.assert_called_once()
        req = self.request.call_args.args[0]
        self.assertEqual(req.full_url, "https://api.github.com/repos/"+NAME.upper())
        self.assertNotIn("Authorization",req.headers)
        self.assertEqual(req.get_method(),"GET")

    def test_hub_routes(self):
        for kind,prefix in [("models",""), ("datasets","datasets/"), ("spaces","spaces/")]:
            r = self.run_example(MODEL, HF+prefix+NAME)
            self.assertEqual(r["kind"],kind)
            self.assertEqual(r["state"],"metadata")
            self.assertEqual(r["revision"],MODEL["sha"])
            self.assertEqual(r["modified"],MODEL["lastModified"])
            self.assertEqual(r["relation"],"before")
            self.assertLess(r["days"],0)
            url=urlsplit(self.request.call_args.args[0].full_url)
            self.assertEqual(url.hostname,"huggingface.co")
            self.assertEqual(url.path,"/api/"+kind+"/"+NAME)
            fields=parse_qs(url.query)["expand"]
            self.assertIn("private",fields)
            self.assertNotIn("author",fields)
            self.assertEqual("gated" in fields,kind!="spaces")
            self.assertNotIn("2025-02-10",r["source"])

    def test_hub_creation_floor(self):
        r=self.run_example(dict(MODEL,createdAt="2022-03-02T23:29:04.000Z"),HF+NAME)
        self.assertEqual(r["relation"],"history_floor")
        self.assertIsNone(r["days"])

    def test_same_day_and_unknown(self):
        self.assertEqual(self.run_example(REPO,accepted="2025-02-15")["relation"],"same_day")
        r=self.run_example(REPO,accepted="")
        self.assertEqual(r["relation"],"unknown")
        self.assertIsNone(r["days"])
        for bad in [None,True,{},2,"2024-01-01","2024-01-01T00:00:00","bad"]:
            r=self.run_example(dict(REPO,created_at=bad))
            self.assertEqual(r["relation"],"unknown")
            self.assertFalse(r["created"])

    def test_invalid_inputs_send_nothing(self):
        bad=[{}, [], {"url":GH,"path":"x"}, {"demo":True,"url":GH}]
        bad.extend(dict(url=GH,accepted=d) for d in [None,[],1,"2025-02-29","20250309","2026-W01-2"])
        bad.extend(dict(url=s) for s in [None,7,[],False,"", GH+"?token=sample", GH+"#section",
                    GH+"/tree/main", GH+".git", GH+"/..",GH+"\n"+GH,"http://github.com/a/b",
                    "https://github.com:443/a/b","https://github.com.evil.invalid/x/y",
                    "https://github.com@evil.invalid/x/y","https://github.com/a/..",
                    "https://github.com/a/%2F","https://github.com/datasets/a/b",
                    "https://github.com/a/b\\c",HF+"api/models",HF+"datasets/a",HF+"spaces/a"])
        for item in bad:
            with self.subTest(item=item), self.assertRaises(ValueError):
                ac.web(item)
        self.request.assert_not_called()

    def test_ambiguous_or_private(self):
        for data in [[],{},dict(REPO,full_name="unrelated/repo"),dict(REPO,private=True),
                     dict(REPO,visibility="internal"),dict(REPO,private=0)]:
            r=self.run_example(data)
            self.assertEqual(r["state"],"unverified")
            self.assertFalse(r["created"])
            self.assertIsNone(r["days"])

    def test_response_failures(self):
        for status,state in [(301,"redirect"),(404,"unavailable"),(401,"unavailable"),
                             (429,"rate_limited"),(500,"service_error")]:
            self.request.side_effect=HTTPError(GH,status,"unavailable",{},io.BytesIO(b"untrusted"))
            r=ac.web(dict(url=GH))
            self.assertEqual(r["state"],state)
            self.assertEqual(r["http_status"],status)
            self.assertNotIn("untrusted",str(r))
        self.request.side_effect=TimeoutError()
        self.assertEqual(ac.web({"url":GH})["state"],"network_error")
        self.assertEqual(self.request.call_count,6)

    def test_registered_reset(self):
        headers={"X-RateLimit-Remaining":"0","X-RateLimit-Reset":"1704067200"}
        self.request.side_effect=HTTPError(GH,403,"limited",headers,io.BytesIO())
        r=ac.web({"url":GH})
        self.assertEqual(r["state"],"rate_limited")
        self.assertEqual(r["quota_reset_utc"],"2024-01-01T00:00:00Z")
        self.assertFalse(r["created"])

    def test_body_limit(self):
        self.response.read.return_value=b"x"*(ac._LIMIT+1)
        self.assertEqual(ac.web({"url":GH})["state"],"too_large")
        self.response.read.assert_called_once_with(ac._LIMIT+1)
        self.response.read.return_value=b"!"
        self.assertEqual(ac.web({"url":GH})["state"],"unverified")
        self.response.geturl.side_effect=lambda:"https://other.invalid/"
        self.assertEqual(ac.web({"url":GH})["state"],"unverified")
