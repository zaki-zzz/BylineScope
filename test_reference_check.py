"""Only fictional references and mocked Crossref payloads."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import reference_check as ref


DOI = "10.0000/imaginary"


def payload(msg):
    return json.dumps({"status": "ok", "message": msg}).encode()


def work(**fields):
    base = {"DOI": DOI.upper(), "title": ["<i>Leaf</i> &amp; Kite"],
            "author": [{"family": "Example", "given": "Kai"}],
            "published-print": {"date-parts": [[2022, 1]]},
            "published-online": {"date-parts": [[2021, 12]]}}
    return {**base, **fields}


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        reader = patch.object(ref.records, "_read", return_value=payload(work()))
        self.read = reader.start()
        self.addCleanup(reader.stop)
        delay = patch.object(ref.time, "sleep")
        self.sleep = delay.start()
        self.addCleanup(delay.stop)

    def run_rows(self, *items, search=False):
        return ref.web({"rows": list(items), "search_titles": search})["rows"]

    def test_demo_offline(self):
        report = ref.web({"demo": True})
        self.read.assert_not_called()
        self.assertEqual(report["summary"]["requests"], 0)
        self.assertEqual([x["state"] for x in report["rows"]],
                         ["matched", "different", "not_indexed", "ambiguous", "candidate"])
        self.assertTrue(all(not x["source"] for x in report["rows"]))
        self.assertNotIn("https://", json.dumps(report))

    def test_validate_before_query(self):
        good = dict(doi=DOI)
        for item in [None, {}, {"rows": []}, {"rows": [good]*13}, {"rows": [good, {"year": 2020}]},
                     {"rows": [good, {"doi": "a"*513}]}, {"rows": [good, {"unexpected": ""}]},
                     {"rows": [good], "search_titles": 1}, {"rows": [good], "demo": True},
                     {"rows": [good, {"title": "\ud800"}]}, {"demo": 1}]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                ref.web(item)
        self.read.assert_not_called()

    def test_only_doi_sent(self):
        report = ref.web({"rows": [{"doi": "doi: "+DOI.upper(), "title": "PRIVATE",
                                    "author": "LOCAL", "year": "1999"}], "search_titles": True})
        url = ref.BASE+"/"+DOI
        self.read.assert_called_once_with(url, ref.MAX_BYTES)
        entry = report["rows"][0]
        self.assertEqual(entry["checks"], dict(title="different", author="different", year="different"))
        self.assertEqual(entry["source"], url)
        self.assertEqual(entry["candidates"][0]["url"], "https://doi.org/"+DOI)
        self.assertEqual(entry["candidates"][0]["authors"], ["Kai Example"])

    def test_same_source_separate_checks(self):
        items = self.run_rows({"doi": "https://doi.org/"+DOI, "year": "2021", "author": "Example"},
                              {"doi": DOI.upper(), "year": "2022", "author": "Example, Kai"},
                              {"doi": DOI, "author": "Kai Example", "title": "  LEAF   & Kite."},
                              {"doi": DOI, "year": "2010"}, {"doi": DOI})
        self.assertEqual([r["state"] for r in items],
                         ["matched", "matched", "matched", "different", "partial"])
        self.assertEqual(items[0]["candidates"][0]["years"], ["2021", "2022"])
        self.assertEqual(items[0]["checks"]["title"], "omitted")
        self.read.assert_called_once()

    def test_no_title_default_even_with_public_fields(self):
        rows = ref.web({"rows": [{"title": "Keep local"}, {"author": "Private"}, {}]})["rows"]
        self.assertTrue(all(row["state"] == "skipped" and not row["source"] for row in rows))
        self.read.assert_not_called()

    def test_bad_doi_does_not_become_search(self):
        invalid = ["https://doi.org@bad.invalid/"+DOI, "https://doi.org/"+DOI+"?q=1",
                   "https://doi.org/10.0000/%2e%2e/id", "10.0000/../id",
                   "https://doi.org/10.0000/%252e%252e/id", DOI+" test", DOI+"/", DOI+"@x"]
        rows = self.run_rows(*[dict(doi=value, title="Valid title") for value in invalid], search=True)
        self.assertTrue(all(row["state"] == "invalid" for row in rows))
        self.read.assert_not_called()

    def test_invalid_fields_stay_local(self):
        rows = self.run_rows({"doi": DOI, "year": "abcd"}, {"title": "Private@example.invalid"},
                             {"title": "http://example.invalid"}, {"title": "!!!"}, search=True)
        self.assertEqual([r["state"] for r in rows], ["invalid"]*4)
        self.read.assert_not_called()

    def test_legacy_suffixes_stay_complete(self):
        value = "10.1002/(SICI)1521-3951(199911)216:1<135::AID-PSSB135>3.0.CO;2-#"
        encoded = "10.1002/%28SICI%291521-3951%28199911%29216%3A1%3C135%3A%3AAID-PSSB135%3E3.0.CO%3B2-%23"
        self.read.return_value = payload(work(DOI=value))
        rows = self.run_rows({"doi": value}, {"doi": "https://doi.org/"+encoded})
        self.read.assert_called_once_with(ref.BASE+"/"+ref.quote(value.lower(), safe="/"), ref.MAX_BYTES)
        for row in rows:
            self.assertEqual(row["state"], "partial")
            self.assertEqual(row["candidates"][0]["doi"], value.lower())
            self.assertTrue(row["source"].endswith("%3E3.0.co%3B2-%23"))

    def test_malformed_angle_suffix_is_not_a_shorter_lookup(self):
        for suffix in ["old<1::", "old<note>", "old<1::AID-s>3.0.CO;2-#<note>", "abc>"]:
            row, = self.run_rows({"doi": "10.1234/"+suffix, "title": "Test"}, search=True)
            self.assertEqual(row["state"], "invalid")
        self.read.assert_not_called()

    def test_doi_path_encoding(self):
        raw = "10.0000/A?b&c#D"
        self.read.return_value = payload(work(DOI=raw))
        entry, = self.run_rows({"doi": raw, "year": "2021"})
        self.assertEqual(entry["state"], "matched")
        self.assertTrue(entry["source"].endswith("/10.0000/a%3Fb%26c%23d"))

    def test_unknown_not_a_difference(self):
        self.read.return_value = payload({"DOI": DOI, "created": {"date-parts": [[1998]]}})
        r, = self.run_rows(dict(doi=DOI, author="Sample", year="1998", title="Unlisted"))
        self.assertEqual(r["state"], "partial")
        self.assertEqual(set(r["checks"].values()), {"unknown"})

    def test_missing_or_long_author_lists(self):
        self.read.return_value = payload(work(author=[{"name": "Synthetic Lab"}]*80+
                                                [{"family": "Example"}]))
        a, b = self.run_rows(dict(doi=DOI, author="Example"), dict(doi=DOI, author="Synthetic Lab"))
        self.assertTrue(a["candidates"][0]["authors_incomplete"])
        self.assertEqual(a["checks"]["author"], "unknown")
        self.assertEqual(b["checks"]["author"], "match")

    def test_chinese_author(self):
        self.read.return_value = payload(work(author=[{"family": "示", "given": "例甲"}]))
        r, = self.run_rows(dict(doi=DOI, author="示例甲"))
        self.assertEqual(r["state"], "matched")

    def test_title_only_opt_in(self):
        title = "Leaf & Kite"
        self.read.return_value = payload({"items": [work()]})
        a, b = self.run_rows(dict(title=title, author="Confidential", year="2002"),
                             dict(title=title, year="2021"), search=True)
        self.assertEqual((a["state"], b["state"]), ("candidate", "candidate"))
        self.assertEqual(a["checks"]["title"], "unknown")
        self.assertEqual(a["candidates"][0]["checks"]["author"], "different")
        self.assertEqual(b["candidates"][0]["checks"]["year"], "match")
        self.assertEqual(parse_qs(urlsplit(a["source"]).query),
                         {"query.bibliographic": [title], "rows": ["3"]})
        self.read.assert_called_once()

    def test_empty_search_and_ambiguous_search(self):
        self.read.side_effect = [payload({"items": []}),
                                 payload({"items": [work(), work(DOI=DOI+"-v2")]})]
        a, b = self.run_rows(dict(title="Uno"), dict(title="Dos"), search=True)
        self.assertEqual((a["state"], b["state"]), ("no_candidate", "ambiguous"))
        self.sleep.assert_called_once_with(ref.SPACING)

    def test_not_indexed_only_for_doi(self):
        self.read.side_effect = HTTPError("", 404, "", {}, None)
        a, b = self.run_rows(dict(doi=DOI), dict(title="Test reference"), search=True)
        self.assertEqual((a["state"], b["state"]), ("not_indexed", "unavailable"))

    def test_bad_response_stops_new_requests(self):
        for response in [HTTPError("", 429, "", {}, None), TimeoutError(), b"unparseable",
                         payload(work(DOI="10.0000/unrelated")), payload({}), b'{"status":"error"}']:
            with self.subTest(response=response):
                self.read.side_effect = [payload(work()), response]
                rows = self.run_rows(dict(doi=DOI), dict(doi=DOI+"2"), dict(doi=DOI+"3"), dict(doi=DOI))
                self.assertEqual([r["state"] for r in rows],
                                 ["partial", "unavailable", "skipped", "partial"])
                self.assertFalse(rows[2]["source"])

    def test_csv(self):
        self.assertEqual(ref._csv(b"\xef\xbb\xbfdoi,title\n10.0000/a,\"F, G\"\n"),
                         [{"doi":"10.0000/a", "title":"F, G"}])
        for raw in [b"doi,doi\nx,x", b"notes,title\nprivate,T", b"a"*524289]:
            with self.assertRaises(ValueError):
                ref._csv(raw)


if __name__ == "__main__":
    unittest.main()
