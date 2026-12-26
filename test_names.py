"""Public alias and exact-identity search, without contacting outside services."""
from unittest import TestCase
from unittest.mock import patch
import json
import urllib.parse

import names


def direct(pid, org="Institute A"):
    return dict(person="https://dblp.org/pid/" + pid, alias="示例", display="Lin Example", org=org)


def link(pid, alias="示例"):
    return dict(entity="http://www.wikidata.org/entity/Q123", alias=alias, pid=pid, display="Lin Example")


class NameTests(TestCase):
    def results(self, dblp=(), wiki=(), name="示例"):
        def reply(endpoint, query):
            rows = {_DBLP: dblp, _WIKI: wiki}[endpoint]
            if isinstance(rows, Exception):
                raise rows
            return rows

        _DBLP, _WIKI = names._DBLP, names._WIKI
        with patch.object(names, "_rows", side_effect=reply):
            return names.search(name)

    def test_same_name_never_merges_people(self):
        r = self.results([direct("10/123"), direct("10/123", "Institute B"), direct("10/456")],
                         [link("10/123"), link("10/789")])
        self.assertEqual(r["total"], 3)
        self.assertEqual([x["pid"] for x in r["items"]], ["10/123", "10/456", "10/789"])
        self.assertEqual(r["items"][0]["affiliation"], "Institute A · Institute B")
        self.assertEqual(r["items"][0]["source"], "https://dblp.org/pid/10/123")
        self.assertEqual(r["items"][-1]["source"], "https://www.wikidata.org/wiki/Q123")

    def test_unsafe_or_unrelated_bindings_are_dropped(self):
        r = self.results([direct("../pid"), dict(direct("10/123"), person="https://example.org/pid/10/123"),
                          dict(direct("10/123"), alias="王小伟")],
                         [link("10/123", "示例明"), link("../p"), dict(link("10/123"), entity="Q123")])
        self.assertEqual(r["total"], 0)
        self.assertIn("拼音", r["hints"][-1])

    def test_variant_retains_exact_alias_and_source(self):
        with patch.object(names, "_variants", return_value=["周志华", "周志華"]):
            hit = dict(link("z/ZhiHuaZhou","周志華"), display="Zhi-Hua Zhou")
            r = self.results(wiki=[hit], name="周志华")
        self.assertIn("周志華", r["items"][0]["via"])
        self.assertIn("P2456", r["items"][0]["via"])

    def test_english_prefix_unchanged(self):
        with patch.object(names.records, "search", return_value={"total": 1231, "items": []}) as prefix:
            with patch.object(names, "_rows") as rows:
                self.assertEqual(names.search("Lin Example")["total"], 1231)
                prefix.assert_called_once_with("Lin Example")
                rows.assert_not_called()

    def test_english_fallback_is_labelled_and_limited(self):
        with patch.object(names.records, "search", side_effect=RuntimeError()):
            r = self.results([dict(direct(f"10/{i}"), alias="Lin Example") for i in range(22)], name="Lin Example")
        self.assertEqual((r["mode"], r["total"], len(r["items"])), ("exact", 22, 20))
        self.assertIn("前缀", r["hints"][0])

    def test_single_source_and_outage(self):
        r = self.results([direct("10/123")], TimeoutError())
        self.assertEqual(r["total"], 1)
        self.assertIn("Wikidata", r["hints"][-1])
        r = self.results(ConnectionError(), [link("10/123")])
        self.assertEqual(r["total"], 1)
        self.assertIn("DBLP", r["hints"][-1])
        with self.assertRaises(RuntimeError):
            self.results(TimeoutError(), TimeoutError())
        with patch.object(names.records, "search", side_effect=RuntimeError()):
            with self.assertRaises(RuntimeError):
                self.results(TimeoutError(), name="Lin Example")

    def test_input_and_query_encoding(self):
        with patch.object(names.records, "_read") as read:
            for bad in [None, " ", "姓名\n", "中/" , "中" * 111, "A#", "作者\\"]:
                with self.assertRaises(ValueError):
                    names.search(bad)
            read.assert_not_called()
            read.return_value = json.dumps({"results":{"bindings":[]}})
            names.search('王" 待核')
            self.assertEqual(read.call_count, 2)
            for call in read.call_args_list:
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(call.args[0]).query)["query"][0]
                self.assertIn('王\\" 待核', query)
