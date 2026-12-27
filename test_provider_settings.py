import json
import unittest
from unittest.mock import patch
from urllib.request import Request

import provider_settings as p


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.old = p._current
        self.addCleanup(setattr,p,"_current",self.old)
        self.apply = dict(action="apply",openalex="syntheticTestKey-123",crossref="lab@example.invalid")
        p.settings(self.apply)

    def test_destinations_and_public_url(self):
        cases = {
            "https://api.openalex.org/works?filter=doi%3Aexample":(True,False),
            "https://api.crossref.org/works/10.1234/example":(False,True),
            "https://api.dblp.org/works":(False,False),
            "https://api.openalex.org.example.invalid/works":(False,False),
            "https://api.crossref.org@other.invalid/works":(False,False),
            "http://api.openalex.org/works":(False,False),
            "https://api.openalex.org/other":(False,False),
        }
        for url,flags in cases.items():
            with self.subTest(url=url):
                req = p.prepare(Request(url,headers={"User-Agent":"BylineScope"}))
                self.assertEqual(url,req.full_url)
                private = repr(req.unredirected_hdrs)
                self.assertEqual(tuple(v in private for v in list(self.apply.values())[1:]),flags)
                for v in list(self.apply.values())[1:]:
                    self.assertNotIn(v,repr(req.headers))

    def test_invalid_replacement_is_atomic(self):
        for request in (dict(self.apply,crossref="x\r\nX-Header: abc"),
                        dict(self.apply,openalex="key?leak"),
                        dict(self.apply,openalex=True),dict(self.apply,secret="new")):
            with self.assertRaises(ValueError):
                p.settings(request)
        self.assertEqual(p.active(),tuple(list(self.apply.values())[1:]))
        self.assertEqual(p.settings({"action":"status"}),dict(openalex=True,crossref=True))

    def test_environment_and_clear(self):
        p._current = None
        with patch.dict("os.environ",BYLINESCOPE_OPENALEX_KEY="test_token",BYLINESCOPE_CROSSREF_MAILTO=""):
            self.assertEqual(p.active(),("test_token",""))
            self.assertEqual(p.settings({"action":"clear"}),dict(openalex=False,crossref=False))
            self.assertEqual(p.active(),("",""))
