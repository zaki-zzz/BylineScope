"""Synthetic records only. No outbound requests."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import attribution as api

A = "0000-0000-0000-001X"
B = "0000-0000-0000-0028"
DOI = "10.1234/pilot"
KEY = "t/TestPerson|" + DOI


def record(name="Ari Doe", work=None, profile=None, display=None):
    return dict(raw_author_name=name, raw_orcid=work, author={
        "display_name": display or name, "orcid": profile, "id": "https://openalex.org/A1234"})


class AttributionTest(unittest.TestCase):
    def setUp(self):
        self.graph = [dict(name="Ari Doe", alias="艾朵", orcid="https://orcid.org/" + A,
                           slot="2", pub="https://dblp.org/rec/conf/test/Example")]
        self.pub = dict(DOI=DOI.upper(), author=[dict(name="Other Person", ORCID=B),
                        dict(given="Ari", family="Doe", ORCID="https://orcid.org/" + A)])
        self.oa = dict(doi="https://doi.org/" + DOI, authorships=[
            record("Other Person", B, B), record(profile=A)])
        self.query = self.enterContext(patch.object(api.bibliography, "query", return_value=self.graph))
        self.read = self.enterContext(patch.object(api.records, "_read", side_effect=self.metadata))

    def metadata(self, url, limit):
        if url.startswith("https://api.openalex.org/works/"):
            return json.dumps(self.oa).encode()
        if url.startswith("https://api.crossref.org/works/"):
            return json.dumps(dict(message=self.pub)).encode()
        raise AssertionError(url)

    def test_aligned(self):
        d = api.lookup(KEY)
        self.assertEqual(d["state"], "aligned")
        self.assertTrue(d["dblp"]["listed"])
        self.assertEqual(d["dblp"]["positions"], [2])
        self.assertEqual(d["dblp"]["aliases"], ["艾朵"])
        self.assertEqual(d["crossref"]["total"], 2)
        self.assertEqual(len(d["crossref"]["items"]), 1)
        self.assertEqual(d["crossref"]["items"][0]["raw_orcid"], A)
        self.assertEqual(d["openalex"]["items"][0]["position"], 2)
        self.assertEqual(d["openalex"]["items"][0]["raw_orcid"], "")
        self.assertEqual(d["openalex"]["items"][0]["profile_orcid"], A)
        self.assertEqual(self.read.call_count, 2)
        self.assertEqual(self.query.call_count, 1)

    def test_profile_orcid_alone_never_confirms(self):
        self.pub["author"][1].pop("ORCID")
        self.assertEqual(api.lookup(KEY)["state"], "unconfirmed")

    def test_same_name_conflicting_profile(self):
        self.pub["author"][1].pop("ORCID")
        self.oa["authorships"][1] = record(profile=B)
        d = api.lookup(KEY)
        self.assertEqual(d["state"], "conflict")
        item = d["openalex"]["items"][0]
        self.assertEqual(item["raw_orcid"], "")
        self.assertEqual(item["profile_orcid"], B)
        self.assertTrue(item["conflict"])

    def test_publisher_and_raw_metadata_survive_disagreement(self):
        self.oa["authorships"][1] = record(work=B, profile=A)
        d = api.lookup(KEY)
        self.assertEqual(d["state"], "conflict")
        self.assertEqual(d["crossref"]["items"][0]["raw_orcid"], A)
        self.assertEqual(d["openalex"]["items"][0]["raw_orcid"], B)

    def test_multiple_candidates_are_not_collapsed(self):
        self.oa["authorships"].append(record(work=B))
        d = api.lookup(KEY)
        self.assertEqual(d["state"], "ambiguous")
        self.assertEqual([x["position"] for x in d["openalex"]["items"]], [2, 3])

    def test_homonym_alias_reversed_or_initial(self):
        for name, reason in [("Doe Ari", "reversed"), ("A. Doe", "initials"), ("艾朵", "exact")]:
            self.oa["authorships"][1] = record(name)
            d = api.lookup(KEY)
            self.assertEqual(d["openalex"]["items"][0]["match"], reason)
            if reason != "exact":
                self.assertEqual(d["state"], "unconfirmed")

    def test_other_author_has_profile_id(self):
        self.oa["authorships"][0] = record("Other Person", profile=A)
        d = api.lookup(KEY)
        self.assertEqual(d["state"], "ambiguous")
        self.assertEqual(d["openalex"]["items"][0]["match"], "profile")

    def test_unrelated_display_name_is_not_raw_name(self):
        self.oa["authorships"][1] = record("Unrelated Author", display="Ari Doe")
        self.assertEqual(api.lookup(KEY)["state"], "unconfirmed")
        self.oa["authorships"][1] = record(None, display="Ari Doe")
        item = api.lookup(KEY)["openalex"]["items"][0]
        self.assertEqual(item["name"], "")
        self.assertEqual(item["profile_name"], "Ari Doe")

    def test_missing_pid_and_missing_work_are_different(self):
        self.graph[0].pop("pub")
        d = api.lookup(KEY)
        self.assertFalse(d["dblp"]["listed"])
        self.assertEqual(d["state"], "unconfirmed")
        self.graph.clear()
        d = api.lookup(KEY)
        self.assertIsNone(d["dblp"]["listed"])
        self.assertEqual(d["state"], "partial")

    def test_same_position_other_name_and_orcid_is_not_a_match(self):
        self.oa["authorships"][1] = record("Unrelated Author", B, B)
        d = api.lookup(KEY)
        self.assertEqual(d["openalex"]["items"][0]["match"], "position")
        self.assertFalse(d["openalex"]["items"][0]["conflict"])
        self.assertEqual(d["state"], "unconfirmed")

    def test_unlisted_work_does_not_flag_namesake(self):
        self.graph[0].pop("pub")
        self.oa["authorships"][1] = record(profile=B)
        d = api.lookup(KEY)
        self.assertFalse(d["openalex"]["items"][0]["conflict"])
        self.assertEqual(d["state"], "unconfirmed")

    def test_graph_down(self):
        self.query.side_effect = OSError()
        d = api.lookup(KEY)
        self.assertEqual(d["dblp"]["state"], "error")
        self.assertEqual(d["state"], "partial")
        self.assertEqual(d["crossref"]["items"][0]["match"], "unknown")

    def test_unverified_doi_does_not_supply_authors(self):
        self.oa["doi"] += "-other"
        self.pub["DOI"] += "-other"
        d = api.lookup(KEY)
        self.assertEqual(d["state"], "partial")
        self.assertEqual(d["crossref"]["items"], [])
        self.assertEqual(d["openalex"]["items"], [])

    def test_truncated_author_list(self):
        self.oa["authorships"] += [record("Different Author")] * 98
        d = api.lookup(KEY)
        self.assertEqual(d["state"], "partial")
        self.assertTrue(d["openalex"]["truncated"])

    def test_missing_and_rate_limit(self):
        for code, state in [(404, "empty"), (429, "error")]:
            self.read.side_effect = HTTPError("https://example.org/", code, "", {}, None)
            d = api.lookup(KEY)
            self.assertEqual(d["crossref"]["state"], state)
            self.assertEqual(d["state"], "partial")
            self.assertEqual(d["openalex"]["state"], state)

    def test_bad_identifiers(self):
        for text in ["", None, {}, KEY + "|", KEY + '"', KEY + "/../x", KEY + "\n",
                     "PID|" + DOI, "x/y|https://doi.org/" + DOI]:
            with self.assertRaises(ValueError):
                api.lookup(text)
        self.query.assert_not_called()
        self.read.assert_not_called()

    def test_invalid_orcid_check_digit_or_host(self):
        for key in [None, "", A[:-1]+"9", "https://example.org/"+A, "http://orcid.org.invalid/"+A]:
            self.assertEqual(api._orcid(key), "")


if __name__ == "__main__":
    unittest.main()
