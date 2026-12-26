"""Offline fixtures for DBLP signature resolution."""
import unittest
from unittest.mock import patch

import author_order as order

KEY = "conf/test/One24"
PID = "01/5"
DB = "https://dblp.org/"
SCHEMA = DB + "rdf/schema#"


def signature(i, /, **changes):
    return {**dict(pub=DB + "rec/" + KEY, n="2", i=str(i), s="sig" + str(i),
                   role=SCHEMA + "AuthorSignature", kind=SCHEMA + "Person",
                   name="同名 000" + str(i), pid=DB + "pid/01/" + str(i),
                   doi="https://doi.org/10.1234/ExAMPLE"), **changes}


class AuthorOrderTests(unittest.TestCase):
    def setUp(self):
        self.query = self.enterContext(patch.object(order.bibliography, "query"))

    def one(self, *rows, pid=PID):
        self.query.return_value = rows
        return order.lookup({"pid": pid, "keys": [KEY]})["items"][0]

    def test_pid_not_name_and_arbitrary_position(self):
        for i in (1, 2, 3, 4, 5, 6):
            rows = [signature(j, n="6") for j in range(6, 0, -1)]
            item = self.one(*rows, pid=f"01/{i}")
            self.assertEqual(item["positions"], [i])
            self.assertEqual(item["count"], 6)
            self.assertEqual(item["doi"], "10.1234/example")
            self.assertEqual(item["url"], DB + "rec/" + KEY)
            self.assertEqual(item["authors"], [
                dict(name="同名", position=j, pid=f"01/{j}") for j in range(1, 7)])
        item = self.one(*rows, pid="01/9")
        self.assertEqual((item["state"], item["positions"]), ("missing", []))
        self.assertEqual(len(item["authors"]), 6)

    def test_ordered_page_one_request(self):
        keys = [f"journals/t/{i}" for i in range(40)]
        self.query.return_value = [signature(5, pub=DB + "rec/" + k, i="1", n="1")
                                   for k in reversed(keys[1:])]
        data = order.lookup(dict(pid=PID, keys=keys))
        self.assertEqual((data["total"], data["matched"]), (40, 39))
        self.assertEqual(keys, [r["key"] for r in data["items"]])
        self.assertEqual(data["items"][0]["state"], "missing")
        self.query.assert_called_once()
        query = self.query.call_args.args[0]
        for token in ("d:signatureCreator", "d:signatureOrdinal", "d:AuthorSignature",
                      "d:EditorSignature", "d:numberOfCreators"):
            self.assertIn(token, query)

    def test_roles_and_identity(self):
        first = signature(1)
        second = signature(2)
        for kind in ("Group", "AmbiguousCreator"):
            flagged = dict(first, kind=SCHEMA + kind)
            item = self.one(flagged, second, pid="01/1")
            self.assertEqual((item["state"], item["positions"]), ("partial", []))
            item = self.one(flagged, second, pid="01/2")
            self.assertEqual(item["positions"], [2])
            self.assertEqual(item["authors"][0]["name"], first["name"])
        editor = dict(first, role=SCHEMA + "EditorSignature", n="1")
        self.assertEqual(self.one(editor, pid="01/1")["state"], "missing")
        mixed = self.one(dict(editor, n="2"), second, pid="01/2")
        self.assertEqual((mixed["state"], mixed["positions"]), ("partial", []))

    def test_missing_slots_conflicts_and_repeated_pid(self):
        a, b = signature(1), signature(2)
        for rows in ([a], [a, dict(b, i="0")], [a, dict(b, n="3")],
                     [a, dict(b, s=a["s"])], [a, dict(b, i="1")],
                     [a, dict(b, pid=a["pid"])], [a, b, dict(a, s="other")],
                     [a, b, dict(a, pid=b["pid"])], [a, dict(b, pid="01/2")],
                     [a, dict(b, name=" ")], [a, dict(b, i="bad")]):
            with self.subTest(rows=rows):
                item = self.one(*rows, pid="01/1")
                self.assertEqual((item["state"], item["positions"]), ("partial", []))

    def test_doi_join_does_not_duplicate_authors(self):
        a = signature(1, n="1", canonical="同名 0001")
        item = self.one(a, dict(a, doi="https://doi.org/10.1234/other"), pid="01/1")
        self.assertEqual((item["positions"], item["count"], item["doi"]), ([1], 1, ""))
        self.assertEqual(item["authors"][0]["name"], "同名 0001")
        a.pop("doi")
        self.assertEqual(self.one(a, pid="01/1")["doi"], "")

    def test_reject_bad_input_before_network(self):
        for keys in ([], [KEY] * 41, [None], ["conf/a/../b"], ["conf/a> ?x ?y"],
                     [KEY + "X" * 200], KEY, [{"key": KEY}]):
            with self.assertRaises(ValueError):
                order.lookup(dict(pid=PID, keys=keys))
        for pid in (None, "", "https://dblp.org/pid/01/1", "x/>"):
            with self.assertRaises(ValueError):
                order.lookup(dict(pid=pid, keys=[KEY]))
        self.query.assert_not_called()

    def test_too_many_rows_network_error_and_mismatched_work(self):
        self.assertEqual(self.one(*([signature(1)] * 4097))["state"], "partial")
        self.assertEqual(self.one(signature(1, pub=DB + "rec/conf/other"))["state"], "error")
        self.query.side_effect = TimeoutError("internal")
        item = self.one()
        self.assertEqual(item["state"], "error")
        self.assertNotIn("internal", item["reason"])

    def test_failures_are_isolated(self):
        other = "conf/test/Other"
        self.query.return_value = [signature(1, i=None),
                                   signature(5, pub=DB + "rec/" + other, i="1", n="1")]
        data = order.lookup(dict(pid=PID, keys=[KEY, other, KEY]))
        self.assertEqual([r["state"] for r in data["items"]], ["partial", "ok", "partial"])
        self.assertEqual(self.query.call_args.args[0].count(DB + "rec/" + KEY), 1)

    def test_long_keys_are_split_before_http_limit(self):
        keys = ["conf/" + ":" * 190 + str(i) for i in range(40)]
        self.query.return_value = []
        self.assertEqual(order.lookup(dict(pid=PID, keys=keys))["total"], 40)
        self.assertGreater(self.query.call_count, 1)
        for call in self.query.call_args_list:
            self.assertLess(len(order.quote_plus(call.args[0])), 8000)


if __name__ == "__main__":
    unittest.main()
