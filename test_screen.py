"""All identifiers and reports are fictional. Fail on any actual network read."""

import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import call, patch

import screen


def links(*events):
    return dict(state="found" if events else "none", items=list(events), reason="")


def event(target="a", direction="updated-by", kind="correction", source="publisher"):
    return dict(doi="10.0000/" + target if target else "", direction=direction,
                type=kind, source=source, date="2000-01-01")


def rows(data):
    return screen.read_rows(io.StringIO(data))


class ParserIntegration(unittest.TestCase):
    def test_synthetic_response_through_real_crossref_parser(self):
        message = {"DOI": "10.0000/gamma", "updated-by": [
            {"DOI": "10.0000/u", "type": "retraction", "updated": {"date-parts": [[2000, 1, 2]]}}],
            "update-to": [{"DOI": "10.0000/previous", "type": "erratum"}]}
        with patch("records._read", return_value=json.dumps({"status": "ok", "message": message})) as read:
            run = screen.screen(rows("tag,pid,doi\nsecret,xx/mock,10.0000/gamma\n"))
        self.assertEqual(read.call_args.args[0], "https://api.crossref.org/works/10.0000/gamma")
        row = run["works"][0]
        self.assertEqual((row["incoming"], row["outgoing"]), (1, 1))
        self.assertEqual([e["type_zh"] for e in row["events"]], ["撤稿", "勘误"])
        self.assertEqual(row["events"][0]["date"], "2000-01-02")


class Batch(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("records._read", side_effect=AssertionError("No actual network allowed")))
        self.lookup = self.enterContext(patch("records.events", return_value=links()))
        self.profile = self.enterContext(patch("bibliography.profile"))
        self.sleep = self.enterContext(patch("screen.time.sleep"))
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "results"

    def test_web_offline_in_memory(self):
        with patch("screen.write_report", side_effect=AssertionError("must not write files")):
            data = screen.web({"demo": True})
        self.lookup.assert_not_called()
        self.profile.assert_not_called()
        self.assertIn("示例", data["works"][0]["title"])
        self.assertIn("updated-by", data["csv"]["events"])
        self.assertIn("update-to", data["csv"]["events"])
        self.assertEqual(len(list(csv.DictReader(io.StringIO(data["csv"]["works"])))), 3)

    def test_web_rejects_invalid_payload_before_lookups(self):
        for obj in (None, [], {"demo": 1}, {"demo": True, "csv": "doi\n10.0000/s"},
                    {"csv": "doi\n10.0000/s", "path": "local.csv"}, {"csv": None},
                    {"csv": "pid\nxx/test", "per_pid": True}, {"csv": "pid\nxx/test", "per_pid": 6},
                    {"csv": "pid\nxx/one\nxx/two", "per_pid": 5}, {"csv": "doi\n" + "10.0000/dupe\n"*9},
                    {"csv": "doi\n" + "字"*1400}, {"csv": 'doi\n"10.0000/open'}):
            with self.subTest(case=str(obj)[:30]), self.assertRaises(ValueError):
                screen.web(obj)
        self.lookup.assert_not_called()
        self.profile.assert_not_called()

    def test_web_live_contract_with_fake_data(self):
        self.lookup.return_value = dict(links(event()), title="Example DOI")
        self.profile.return_value = dict(works=[dict(doi="10.0000/a", title="Example DBLP")])
        data = screen.web({"csv": "\ufefftag,pid,doi\r\n=tag,,10.0000/a\r\nx,xx/sim,\r\n",
                           "per_pid": 2})
        self.lookup.assert_called_once_with("10.0000/a")
        self.profile.assert_called_once_with("xx/sim")
        self.assertIn("'=tag", data["csv"]["works"])
        self.assertEqual([w["title"] for w in data["works"]], ["Example DOI", "Example DBLP"])
        self.assertEqual(data["summary"]["duplicates"], 1)

    def test_offline(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(screen.main(["--demo", "--out", str(self.path)]), 0)
        self.profile.assert_not_called()
        self.lookup.assert_not_called()
        run = json.loads((self.path/"report.json").read_text("utf8"))
        self.assertEqual(run["review_queue"], ["10.0000/mock-work"])
        self.assertEqual([r["state"] for r in run["works"]], ["incoming", "notice", "none"])
        self.assertEqual(run["summary"]["updated_fraction"], 1/3)
        self.assertTrue(run["demo"])
        with self.assertRaises(FileExistsError):
            screen.write_report(run, self.path)

    def test_mixed_work_and_notice_deduplication(self):
        self.lookup.side_effect = [
            links(event(), event(), event(source="retraction-watch")),
            links(event("other", "update-to", "retraction")),
            links(event("b"), event("c", kind="reinstatement"), event("target", "update-to")),
        ]
        run = screen.screen(rows("doi,tag\n10.0000/First,甲\n10.0000/first,乙\n"
                                 "10.0000/n,甲\n10.0000/z,甲\n"))
        self.assertEqual(self.lookup.call_count, 3)
        self.assertEqual(self.sleep.call_count, 2)
        self.assertTrue(0 < self.sleep.call_args.args[0] <= 1.1)
        self.assertEqual(run["summary"]["checked"], 3)
        self.assertEqual(run["summary"]["duplicates"], 1)
        self.assertEqual(run["summary"]["notices"], 2)
        self.assertEqual(run["summary"]["links_per_checked"], 1)
        self.assertEqual(run["groups"]["乙"]["updated_works"], 1)
        self.assertEqual(run["review_queue"], ["10.0000/z", "10.0000/first"])
        self.assertIsNone(run["works"][2]["priority"])
        self.assertEqual(run["works"][3]["events"][1]["type_zh"], "恢复")
        self.assertEqual(len(run["works"][0]["events"]), 2)

    def test_no_implicit_pid_expansion_or_tag_leak(self):
        run = screen.screen(rows("tag,pid,doi\nprivate-01,xx/mock,10.0000/Foo\nprivate-02,xx/mock,\n"))
        self.assertEqual(self.lookup.call_args_list, [call("10.0000/foo")])
        self.profile.assert_not_called()
        self.assertEqual(run["works"][1]["reason"], "pid-disabled")
        self.assertIsNone(run["groups"]["private-02"]["updated_fraction"])

    def test_profile_snapshot_with_gaps(self):
        self.profile.return_value = dict(works=[dict(doi="10.0000/a"), dict(title="无 DOI"),
                                               dict(doi="10.0000/b")], partial=True)
        run = screen.screen(rows("pid\nxx/mock\nxx/mock\n"), per_pid=2)
        self.profile.assert_called_once_with("xx/mock")
        self.lookup.assert_called_once_with("10.0000/a")
        self.assertTrue(run["profiles"]["xx/mock"]["partial"])
        self.assertEqual(run["profiles"]["xx/mock"]["eligible"], 3)
        self.assertEqual(run["summary"]["slots"], 4)
        self.assertEqual(run["summary"]["missing"], 2)
        self.assertTrue(run["works"][0]["checked_at"].endswith("+00:00"))

    def test_network_halt(self):
        self.lookup.side_effect = [dict(state="error", reason=r, items=[]) for r in ["not-indexed", "network"]]
        run = screen.screen(rows("doi,pid\n10.0000/a,\n10.0000/b,\n10.0000/c,\n,xx/mock\n"), 1)
        self.assertTrue(run["stopped"])
        self.assertEqual(self.lookup.call_count, 2)
        self.profile.assert_not_called()
        self.assertEqual(run["summary"]["failed"], 2)
        self.assertEqual(run["summary"]["skipped"], 2)
        self.assertEqual(run["works"][0]["reason"], "not-indexed")

    def test_profile_problem(self):
        self.profile.side_effect = [dict(works=[]), RuntimeError("unavailable")]
        run = screen.screen(rows("pid\nxx/mock1\nxx/mock2\nxx/mock3\n"), 1)
        self.assertEqual([r["reason"] for r in run["works"]],
                         ["profile-empty", "profile-error", "batch-stopped"])

    def test_csv_and_json(self):
        path = self.path.with_name("fiction.csv")
        path.write_text("tag,pid\n=1+1,xx/mock\n", encoding="utf-8-sig")
        self.profile.return_value = dict(works=[dict(doi="10.0000/a?b", title="\n ＋cmd")])
        self.lookup.return_value = links(event("", kind="expression-of-concern", source="@test"))
        with contextlib.redirect_stdout(io.StringIO()):
            screen.main([str(path), "--per-pid", "1", "--out", str(self.path)])
        for file, fields in [("works", ["tag", "title"]), ("events", ["event_source"])]:
            with (self.path/(file+".csv")).open(encoding="utf-8-sig", newline="") as f:
                row = next(csv.DictReader(f))
            for field in fields:
                self.assertTrue(row[field].startswith("'"))
            self.assertEqual(row["source"], "https://api.crossref.org/works/10.0000/a%3Fb")
        self.assertEqual(row["event_type_zh"], "关注声明")
        self.assertEqual(row["event_linked_doi_missing"], "True")
        self.assertEqual(json.loads((self.path/"report.json").read_text("utf8"))["works"][0]["tag"], "=1+1")

    def test_invalid_data_before_any_calls(self):
        for text in ["tag\nX", "pid\n../mock", "pid\nhttps://example.org", "doi\n10.0000/../x",
                     "doi\n10.0000/a\nhttps://example.org", "doi,doi\na,b", "doi\n", "doi\na,b",
                     "doi\n" + "10.0000/fiction\n"*201]:
            with self.subTest(text=text[:20]), self.assertRaises(ValueError):
                rows(text)
        self.profile.assert_not_called()
        self.lookup.assert_not_called()


if __name__ == "__main__":
    unittest.main()
