"""Synthetic subprocess contracts only. No CLI or account is required."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import review_cli as cli


PROMPT = 'Select by table shape only. {"line":1,"cells":3}'
SCHEMA = {"type": "object", "properties": {"checks": {"type": "array"}}}
REPLY = {"checks": []}


def completed(obj, code=0):
    data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
    return subprocess.CompletedProcess([], code, data)


class ReviewCli(unittest.TestCase):
    def setUp(self):
        self.binary = self.enterContext(patch.object(cli, "_find", return_value="/cli"))
        self.run = self.enterContext(patch.object(subprocess, "run", side_effect=AssertionError))
        self.generate = self.enterContext(patch.object(cli.review, "generate", side_effect=AssertionError))

    def respond(self, provider, obj, code=0):
        def simulate(command, **kw):
            self.assertTrue(Path(kw["cwd"]).is_dir())
            self.assertEqual(list(Path(kw["cwd"]).iterdir()), [])
            self.assertTrue(kw["timeout"] > 0)
            self.assertIs(kw["shell"], False)
            self.assertEqual(kw["stderr"], subprocess.DEVNULL)
            self.assertEqual(command[0], "/cli")
            self.assertEqual(json.loads(command[command.index("--json-schema")+1]), SCHEMA)
            self.assertNotIn("--dangerously-skip-permissions", command)
            return completed(obj, code)

        self.run.side_effect = simulate
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "secret", "GOOGLE_API_KEY": "key",
                                     "ANTHROPIC_BASE_URL": "https://example.invalid"}):
            value = cli.ask(provider, PROMPT, SCHEMA)
        self.assertFalse(Path(self.run.call_args.kwargs["cwd"]).exists())
        self.assertFalse({"ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_BASE_URL"}
                         & self.run.call_args.kwargs["env"].keys())
        return value

    def test_claude_structured_only(self):
        result = self.respond("claude", {"type": "result", "subtype": "success",
                              "is_error": False, "structured_output": REPLY,
                              "result": "ignore", "session_id": "ignore"})
        self.assertEqual(result, REPLY)
        args = self.run.call_args.args[0]
        self.assertEqual(self.run.call_args.kwargs["input"], PROMPT.encode())
        self.assertEqual(args[args.index("--tools")+1], "")
        self.assertEqual(args[args.index("--effort")+1], "high")
        self.assertEqual(args[args.index("--disallowedTools")+1], "mcp__*")
        for flag in ("--no-session-persistence", "--strict-mcp-config", "--restricted"):
            self.assertIn(flag, args)
        self.assertNotIn(PROMPT, args)

    def test_antigravity_pins_carbon(self):
        result = self.respond("antigravity", {"status": "SUCCESS", "response": "ignore",
                              "structured_output": REPLY, "conversation_id": "ignore"})
        self.assertEqual(result, REPLY)
        args = self.run.call_args.args[0]
        self.assertEqual(args[args.index("--model")+1], "gemini-4-carbon-high")
        self.assertEqual(args[args.index("-p")+1], PROMPT)
        self.assertIn("--sandbox", args)
        self.assertIn("--no-server", args)
        self.assertEqual(json.loads(args[args.index("--settings")+1]), {"toolPermission": "strict"})

    def test_codex_uses_existing_implementation(self):
        self.generate.side_effect = None
        self.generate.return_value = REPLY
        self.assertEqual(cli.ask("codex", PROMPT, SCHEMA), REPLY)
        self.generate.assert_called_once_with("/cli", SCHEMA, PROMPT)
        self.run.assert_not_called()

    def test_unavailable(self):
        self.binary.return_value = None
        with self.assertRaisesRegex(RuntimeError, "^unavailable$"):
            cli.ask("claude", PROMPT, SCHEMA)
        self.generate.assert_not_called()
        self.run.assert_not_called()

    def test_never_retry_or_expose_diagnostics(self):
        for provider, exc, code in [
            ("codex", RuntimeError("secret"), "failed"),
            ("claude", subprocess.TimeoutExpired(["secret"], 155), "timeout"),
            ("antigravity", OSError("secret path"), "failed"),
        ]:
            with self.subTest(provider=provider):
                self.run.reset_mock()
                self.generate.reset_mock()
                self.run.side_effect = self.generate.side_effect = exc
                with self.assertRaisesRegex(RuntimeError, "^"+code+"$") as cm:
                    cli.ask(provider, PROMPT, SCHEMA)
                self.assertIsNone(cm.exception.__context__)
                self.assertEqual(self.run.call_count + self.generate.call_count, 1)

    def test_error_exit_and_unusable_envelopes(self):
        for provider, raw, code, message in [
            ("claude", b"account unavailable", 2, "failed"),
            ("claude", dict(type="result", subtype="success", is_error=True,
                            structured_output=REPLY), 0, "failed"),
            ("antigravity", dict(status="ERROR", structured_output=REPLY), 0, "failed"),
            ("antigravity", b'{"status":"SUCCESS","status":"ERROR"}', 0, "invalid_output"),
            ("antigravity", b"\xff", 0, "invalid_output"),
            ("antigravity", b"0" * (cli._MAX_RESPONSE+1), 0, "invalid_output"),
            ("claude", [], 0, "invalid_output"),
            ("claude", dict(type="result", subtype="success", is_error=False,
                            result=json.dumps(REPLY)), 0, "invalid_output"),
            ("antigravity", dict(status="SUCCESS", structured_output=[REPLY]), 0, "invalid_output"),
        ]:
            with self.subTest(provider=provider, message=message):
                with self.assertRaisesRegex(RuntimeError, "^"+message+"$"):
                    self.respond(provider, raw, code)
        self.generate.assert_not_called()

    def test_codex_malformed(self):
        self.generate.side_effect = None
        for data in [None, [], {"x": float("nan")}]:
            self.generate.return_value = data
            with self.assertRaisesRegex(RuntimeError, "^invalid_output$"):
                cli.ask("codex", PROMPT, SCHEMA)


class Discovery(unittest.TestCase):
    @patch("subprocess.run", side_effect=AssertionError)
    @patch("review_cli.shutil.which")
    @patch("review_cli.review.executable")
    def test_fixed_names_only(self, codex, which, run):
        suffix = ".exe" if os.name == "nt" else ""
        base = Path(__file__).resolve().parent / "simulated-bin"
        codex.return_value = str(base / ("codex"+suffix))
        which.side_effect = lambda name: str(base/name) if name == "agy"+suffix else None
        self.assertEqual(cli.available(), {"codex": True, "claude": False, "antigravity": True})
        self.assertEqual({c.args[0] for c in which.call_args_list}, {"agy"+suffix, "claude"+suffix})
        codex.return_value = str(Path.cwd() / ("codex"+suffix))
        self.assertFalse(cli.available()["codex"])
        which.side_effect = None
        for fake in ["claude", str(base/"claude.cmd"), str(base/"claude.ps1")]:
            which.return_value = fake
            self.assertFalse(cli.available()["claude"])
        for bad in ["agy", "Claude", "tool.sh", "claude --arg", "arbitrary", None, []]:
            with self.assertRaisesRegex(RuntimeError, "^unavailable$"):
                cli.ask(bad, PROMPT, SCHEMA)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
