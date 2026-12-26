"""One explicitly selected assistant per coordinate-only request.

The caller constructs both prompt and schema from trusted templates and
checks the business rules on the returned object. Never pass raw web input.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import review

_PROGRAMS = {"codex": "codex", "claude": "claude", "antigravity": "agy"}
_MAX_RESPONSE = 1024 * 1024


def _find(provider):
    if not isinstance(provider, str) or provider not in _PROGRAMS:
        return None
    name = _PROGRAMS[provider] + (".exe" if os.name == "nt" else "")
    try:
        found = review.executable() if provider == "codex" else shutil.which(name)
        if not found:
            return None
        # Do not run a program placed alongside an extracted distribution.
        path = Path(found)
        if not path.is_absolute() or os.path.normcase(path.name) != name:
            return None
        if path.resolve().parent in {Path.cwd().resolve(), Path(__file__).resolve().parent}:
            return None
        return str(path)
    except (OSError, RuntimeError):
        return None


def available():
    """Report executable discovery only. No sessions, logins or network probes."""
    return {key: bool(_find(key)) for key in _PROGRAMS}


def _environment():
    # Keep user profile / OS authentication paths but don't forward API keys,
    # endpoint overrides or environment variables enabling additional tools.
    keys = {
        "PATH", "HOME", "USERPROFILE", "USER", "USERNAME", "LOGNAME", "APPDATA",
        "LOCALAPPDATA", "PROGRAMDATA", "SYSTEMROOT", "WINDIR", "COMSPEC",
        "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE", "XDG_CONFIG_HOME",
        "XDG_DATA_HOME", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS",
    }
    return {key: value for key, value in os.environ.items() if key.upper() in keys}


def _object(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate key")
    return result


def _request(binary, provider, prompt, schema):
    args = [binary, "--output-format", "json", "--json-schema",
            json.dumps(schema, separators=(",", ":"), allow_nan=False)]
    if provider == "claude":
        args.extend(["--restricted", "--tools", "", "--strict-mcp-config",
                     "--disallowedTools", "mcp__*", "--disable-slash-commands",
                     "--no-chrome", "--no-session-persistence", "--effort", "high",
                     "--max-turns", "3", "-p"])
        data = prompt.encode("utf-8")
    else:
        # Strict asks even for reads. Headless runs cannot grant that approval.
        args.extend(["--mode", "default", "--settings", '{"toolPermission":"strict"}',
                     "--sandbox", "--disable-slash-commands", "--no-server",
                     "--model", "gemini-4-carbon-high", "-p", prompt])
        data = b""
    with tempfile.TemporaryDirectory(prefix="table-shape-") as work:
        result = subprocess.run(args, cwd=work, input=data, env=_environment(),
                                shell=False, timeout=155, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError("failed")
    if len(result.stdout) > _MAX_RESPONSE:
        raise ValueError("size")
    envelope = json.loads(result.stdout.decode("utf-8"), object_pairs_hook=_object)
    if not isinstance(envelope, dict):
        raise ValueError("envelope")
    if provider == "claude":
        if (envelope.get("type") != "result" or envelope.get("subtype") != "success"
                or envelope.get("is_error") is not False):
            raise RuntimeError("failed")
    elif envelope.get("status") != "SUCCESS" or envelope.get("error"):
        raise RuntimeError("failed")
    return envelope.get("structured_output")


def ask(provider, prompt, schema):
    """Return only structured output. Discard diagnostics, history and usage."""
    binary = _find(provider)
    if not binary:
        raise RuntimeError("unavailable")
    if not isinstance(prompt, str) or not prompt.strip() or not isinstance(schema, dict):
        raise RuntimeError("failed")
    try:
        if provider == "codex":
            answer = review.generate(binary, schema, prompt)
        else:
            answer = _request(binary, provider, prompt, schema)
        if not isinstance(answer, dict):
            raise ValueError("response")
        # Python's JSON reader can accept non-finite numbers. Reject those too.
        if len(json.dumps(answer, allow_nan=False)) > _MAX_RESPONSE:
            raise ValueError("size")
        return answer
    except subprocess.TimeoutExpired:
        message = "timeout"
    except (ValueError, RecursionError, TypeError):
        message = "invalid_output"
    except (OSError, RuntimeError, subprocess.SubprocessError):
        message = "failed"
    # Avoid exposing the exception context, command line or raw CLI diagnostics.
    raise RuntimeError(message)
