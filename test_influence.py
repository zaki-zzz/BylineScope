"""Deterministic, network-free checks for article-level citation lookups."""

from contextlib import ExitStack
import json
import unittest
import urllib.error
import urllib.parse
from unittest.mock import patch

import influence


def work(i):
    return dict(doi=f"10.1234/ref.{i}", title=f"Article {i}", year="2001", venue="Venue")


def row(i, count=0):
    return dict(id=f"https://openalex.org/W{i+1}", doi=f"https://doi.org/10.1234/REF.{i}",
                cited_by_count=count)


class InfluenceTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.profile = stack.enter_context(patch.object(influence.records, "profile"))
        self.read = stack.enter_context(patch.object(influence.records, "_read"))
        stack.enter_context(patch.object(influence.time, "sleep"))
        stack.enter_context(patch.object(influence, "_next_call", 0.0))

    def run_query(self, works):
        self.profile.return_value = {"works": works}
        result = influence.influence("x/ExampleAuthor")
        self.profile.assert_called_once_with("x/ExampleAuthor")
        return result

    def test_empty(self):
        result = self.run_query([{}, {"doi": None}, {"doi": "invalid"}])
        self.assertEqual((result["state"], result["total"]), ("empty", 0))
        self.assertEqual((result["annual"], result["eligible"]), ([], 0))
        self.read.assert_not_called()

    def test_annual_can_promote_a_work_outside_total_top_eight(self):
        self.read.return_value = json.dumps({"results": [row(i, 100-i) for i in range(9)]})
        with patch.object(influence, "datetime") as dt:
            dt.now.return_value.date.return_value.isoformat.return_value = "2026-12-26"
            result = self.run_query([work(i) for i in range(8)] + [dict(work(8), year="2026")])
        self.assertEqual(result["eligible"], 9)
        self.assertNotIn(work(8)["doi"], [w["doi"] for w in result["items"]])
        self.assertEqual(len(result["annual"]), 8)
        self.assertEqual(result["annual"][0]["doi"], work(8)["doi"])
        self.assertEqual([x["years"] for x in result["annual"]], [1]+[26]*7)
        self.read.assert_called_once()

    def test_invalid_and_conflicting_years_only_affect_annual_ranking(self):
        self.read.return_value = json.dumps({"results": [row(i, i) for i in range(6)]})
        works = [dict(work(i), year=y) for i, y in enumerate([2001, "", None, "202x", "9999", "1991"])]
        result = self.run_query(works+[dict(work(5), year="1992")])
        self.assertEqual((result["matched"], result["eligible"]), (6, 1))
        self.assertEqual(result["annual"][0]["citations"], 0)
        self.assertEqual(result["annual"][0]["doi"], work(0)["doi"])

    def test_annual_ranking_is_exact_before_rounding_with_deterministic_ties(self):
        items = [dict(work(i), year=str(2027-years), citations=count)
                 for i, (years, count) in enumerate([(74, 1), (73, 1), (2, 2), (1, 1)])]
        _, annual = influence._annual_candidates(list(reversed(items)), 2026, set())
        self.assertEqual([w["doi"] for w in annual], [work(i)["doi"] for i in [2, 3, 1, 0]])

    def test_no_author_record(self):
        self.profile.side_effect = RuntimeError("DBLP unavailable")
        self.assertEqual(influence.influence("x/Test")["state"], "error")
        self.read.assert_not_called()

    def test_exact_doi_and_counts(self):
        self.read.return_value = json.dumps({"results": [
            row(2, 9), row(1), row(2, 9), row(99, 9000),
            dict(row(0, 7), doi="https://elsewhere.invalid/10.1234/ref.0"),
            dict(row(3), id="https://openalex.org.evil.invalid/W4"),
            row(4, True), row(5, -1), row(6, "5"), row(7, None), row(8, 1.5),
            row(9, 6), dict(row(9, 12), id="https://openalex.org/W555"),
        ]})
        result = self.run_query([work(i) for i in range(10)] +
                                [dict(work(2), doi="10.1234/REF.2", title="duplicate")])
        self.assertEqual((result["state"], result["total"], result["matched"]), ("partial", 10, 2))
        self.assertEqual(result["items"][0], dict(work(2), citations=9, source=row(2)["id"]))
        self.assertEqual(result["items"][1]["citations"], 0)
        self.assertFalse(result["truncated"])

    def test_query_format(self):
        self.read.return_value = json.dumps({"results": [row(1)]})
        result = self.run_query([work(1), dict(work(2), doi="10.1234/ab,cd"),
                                 dict(work(3), doi="10.1234/v|other"), dict(work(4), doi='10.1234/x"')])
        self.assertEqual((result["total"], result["attempted"]), (4, 2))
        url = urllib.parse.urlsplit(self.read.call_args.args[0])
        self.assertEqual((url.scheme, url.netloc, url.path), ("https", "api.openalex.org", "/works"))
        params = urllib.parse.parse_qs(url.query)
        self.assertEqual(params["filter"], ['doi:https://doi.org/10.1234/ref.1|"https://doi.org/10.1234/ab,cd"'])
        self.assertEqual(set(params), {"filter", "per_page", "select"})

    def test_sampling_and_limit(self):
        seen = []

        def reply(url, _):
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
            ids = [int(d.rsplit(".", 1)[1]) for d in params["filter"][0].split("|")]
            self.assertLessEqual(len(ids), 40)
            seen.extend(ids)
            return json.dumps({"results": [row(i, i) for i in reversed(ids)]})
        self.read.side_effect = reply
        result = self.run_query([work(i) for i in range(405)])
        self.assertEqual((result["state"], result["total"], result["attempted"], result["matched"]),
                         ("partial", 405, 200, 200))
        self.assertEqual((self.read.call_count, len(set(seen)), min(seen), max(seen)), (5, 200, 0, 404))
        self.assertTrue(result["truncated"])
        self.assertEqual([i["citations"] for i in result["items"]], sorted(seen, reverse=True)[:8])

    def test_all_matched(self):
        self.read.return_value = json.dumps({"results": [row(4, 1), row(3, 1)]})
        result = self.run_query([work(4), work(3)])
        self.assertEqual((result["state"], result["matched"]), ("ok", 2))
        self.assertEqual([i["doi"] for i in result["items"]], [work(3)["doi"], work(4)["doi"]])

    def test_throttled_batch(self):
        self.read.side_effect = [
            json.dumps({"results": [row(0, 123)]}),
            urllib.error.HTTPError("https://api.openalex.org/works", 429, "slow down", {}, None)]
        result = self.run_query([work(i) for i in range(121)])
        self.assertEqual((result["state"], result["attempted"], result["matched"]), ("partial", 80, 1))
        self.assertEqual(self.read.call_count, 2)

    def test_incomplete_page(self):
        self.read.return_value = json.dumps({"meta": {"count": 2}, "results": [row(0)]})
        result = self.run_query([work(0)])
        self.assertEqual((result["state"], result["matched"], result["items"]), ("error", 0, []))

    def test_no_match_is_not_zero_citations(self):
        self.read.return_value = '{"results":[]}'
        result = self.run_query([work(0)])
        self.assertEqual((result["state"], result["matched"], result["items"]), ("partial", 0, []))


if __name__ == "__main__":
    unittest.main()
