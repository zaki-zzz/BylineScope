"""Synthetic, local fixtures only."""
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import context_notes as c


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.data = c.demo()
        self.work = self.data["works"][0]
        self.history = self.data["history"]

    def row(self):
        return c.analyze(self.data)["works"][0]

    def first(self):
        return self.row()["pairs"][0]

    def test_demo_explains_all_three_states_without_network(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError), \
                patch("socket.socket", side_effect=AssertionError):
            report = c.analyze(self.data)
        first, second = report["works"]
        self.assertEqual(first["domain"]["state"], "outside_list")
        self.assertEqual(second["domain"]["state"], "matches_list")
        self.assertEqual(second["pairs_note"], "no_pairs_supplied")
        self.assertEqual(first["history_through"], "2024-12-31")
        self.assertEqual([r["state"] for r in first["pairs"]],
                         ["seen", "not_seen_in_window", "unknown"])
        self.assertEqual(first["pairs"][-1]["reason"], "coverage_unconfirmed")
        self.assertEqual(first["pairs"][0]["evidence"]["field"], "F1")

    def test_domain_boundaries(self):
        self.work["institution_domains"] = ["CAMPUS.EXAMPLE.", "other.example"]
        for domain in ("campus.example", "Lab.Campus.Example.", "a.b.other.example"):
            self.work["email_domain"] = domain
            self.assertEqual(self.row()["domain"]["state"], "matches_list")
        for domain in ("fakecampus.example", "campus.example.test"):
            self.work["email_domain"] = domain
            self.assertEqual(self.row()["domain"]["state"], "outside_list")
        self.work["institution_domains"] = []
        self.assertEqual(self.row()["domain"]["state"], "unknown")
        del self.work["email_domain"]
        self.assertEqual(self.row()["domain"]["reason"], "missing_email_domain")

    def test_incomplete_history_only_supports_observed_pairs(self):
        self.history["complete"] = False
        self.assertEqual(self.first()["state"], "seen")
        self.assertEqual(self.row()["pairs"][1]["reason"], "incomplete_history")
        self.history["events"] = []
        self.assertEqual(self.first()["state"], "unknown")
        self.history["complete"] = True
        self.assertEqual(self.first()["state"], "not_seen_in_window")
        for key in ("events", "covered_authors", "complete", "start", "end"):
            value = self.history.pop(key)
            self.assertEqual(self.first()["state"], "unknown")
            self.history[key] = value
        del self.data["history"]
        self.assertEqual(self.first()["reason"], "missing_window")
        self.assertIsNone(self.row()["history_through"])

    def test_boundaries_current_work_and_later_dates(self):
        self.work["pairs"] += [["A2", "A1"]]
        self.assertEqual(len(self.row()["pairs"]), 3)
        event = self.history["events"][0]
        for day in ("2020-01-01", "2024-12-31"):
            event["date"] = day
            self.assertEqual(self.first()["state"], "seen")
        for day in ("2019-12-31", "2025-01-01"):
            event["date"] = day
            self.assertEqual(self.first()["state"], "not_seen_in_window")
        self.history["end"] = "2025-12-31"
        self.assertEqual(self.row()["history_through"], "2025-03-09")
        for day in ("2025-03-10", "2025-04-01"):
            event["date"] = day
            self.assertEqual(self.first()["state"], "not_seen_in_window")
        event.update(date="2025-03-09", work_id="W3")
        self.assertEqual(self.first()["state"], "not_seen_in_window")
        self.work["date"] = "2020-01-01"
        self.assertEqual(self.first()["reason"], "no_earlier_interval")
        self.work.pop("date")
        self.assertEqual(self.first()["reason"], "missing_work_date")

    def test_no_people_or_contact_strings(self):
        for field, value in (("email_domain", "fiction@example.invalid"),
                             ("email_domain", "https://campus.example"),
                             ("email_domain", "127.0.0.1"),
                             ("institution_domains", ["*.campus.example"]),
                             ("field", "Some Label"), ("pairs", [["A1", "F2"]]),
                             ("pairs", [["A1", "A1"]]), ("name", "Private"),
                             ("date", "2025-02-29"), ("work_id", "doi:example")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                c.analyze(dict(works=[{**self.work, field: value}]))

    def test_duplicate_and_invalid_windows(self):
        for change in (dict(complete=1), dict(start="2026-01-01"),
                       dict(events=[dict(work_id="W1", pair=["A1", "A2"])])):
            with self.assertRaises(ValueError):
                c.analyze(dict(self.data, history={**self.history, **change}))
        for works in ([], [self.work] * 2, [self.work] * 101):
            with self.assertRaises(ValueError):
                c.analyze(dict(works=works))
        with self.assertRaises(ValueError):
            c._unique([("works", []), ("works", [])])

    def test_json_limits_and_no_remote_input(self):
        with patch("sys.stdin", io.TextIOWrapper(io.BytesIO(b"x" * (c._MAX_BYTES+1)))):
            with self.assertRaises(ValueError):
                c._read("-")
        for path in ("https://example.invalid", "//example.invalid/file", r"\\example.invalid\file"):
            with self.assertRaises(ValueError):
                c._read(path)

    def test_local_template_with_utf8_bom(self):
        raw = json.dumps(self.data).encode("utf-8-sig")
        with patch.object(Path, "is_file", return_value=True), \
                patch("builtins.open", return_value=io.BytesIO(raw)) as local:
            self.assertEqual(c._read("example.json"), self.data)
        local.assert_called_once_with("example.json", "rb")

    def test_earliest_in_window_is_invariant_to_input_order(self):
        event = self.history["events"][0]
        earlier = dict(event, date="2022-01-01", work_id="W2")
        self.history["events"].extend([event, earlier, dict(earlier, date="2018-09-30")])
        self.assertEqual(self.first()["evidence"]["date"], "2022-01-01")
        self.history["events"].reverse()
        self.assertEqual(self.first()["evidence"]["date"], "2022-01-01")

    def test_cli_template_and_private_errors(self):
        def run(flag, raw=b""):
            return subprocess.run([sys.executable, "-B", str(Path(c.__file__)), flag], input=raw,
                                  capture_output=True, timeout=8)
        template = run("--demo-input")
        self.assertEqual(json.loads(template.stdout), self.data)
        self.assertEqual(json.loads(run("-", template.stdout).stdout), json.loads(run("--demo").stdout))
        self.work["email_domain"] = "private@example.invalid"
        error = run("-", json.dumps(self.data).encode())
        self.assertEqual(error.returncode, 2)
        self.assertNotIn(b"private@", error.stdout + error.stderr)


if __name__ == "__main__":
    unittest.main()
