"""Unit tests for cli-anything-aircall. All HTTP is mocked; fake credentials only."""

from __future__ import annotations

import base64
import io
import json
import os
import shutil
import subprocess
import sys
import urllib.error
from email.message import Message
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from cli_anything.aircall.aircall_cli import cli
from cli_anything.aircall.core import api as core
from cli_anything.aircall.utils import aircall_backend as be

API_ID = "id_abcdef123456"
TOKEN = "tok_SECRET_9876543210"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv(be.ID_VAR, raising=False)
    monkeypatch.delenv(be.TOKEN_VAR, raising=False)


@pytest.fixture()
def creds(monkeypatch):
    monkeypatch.setenv(be.ID_VAR, API_ID)
    monkeypatch.setenv(be.TOKEN_VAR, TOKEN)


@pytest.fixture()
def runner():
    return CliRunner()


@pytest.fixture()
def http():
    with patch("urllib.request.urlopen") as m:
        yield m


def _resp(payload):
    r = MagicMock()
    r.read.return_value = json.dumps(payload).encode()
    r.__enter__.return_value = r
    return r


def _req(m, n=-1):
    return m.call_args_list[n][0][0]


def _no_secrets(text):
    assert TOKEN not in text and API_ID not in text
    assert base64.b64encode(f"{API_ID}:{TOKEN}".encode()).decode() not in text


class TestBackend:
    def test_basic_auth_header(self, creds, http):
        http.return_value = _resp({"ok": 1})
        be.request("GET", "/v1/ping")
        expected = "Basic " + base64.b64encode(f"{API_ID}:{TOKEN}".encode()).decode()
        assert _req(http).get_header("Authorization") == expected
        assert _req(http).full_url == "https://api.aircall.io/v1/ping"

    def test_missing_credentials(self):
        with pytest.raises(RuntimeError, match="AIRCALL_API_ID"):
            be.get_credentials()

    def test_only_id_set(self, monkeypatch):
        monkeypatch.setenv(be.ID_VAR, "x")
        with pytest.raises(RuntimeError):
            be.get_credentials()

    def test_mask(self):
        assert be.mask_secret("") == "" and be.mask_secret("abc") == "***"
        assert TOKEN not in be.mask_secret(TOKEN)

    def test_post_json_body(self, creds, http):
        http.return_value = _resp({})
        be.request("POST", "/v1/x", body={"a": 1})
        assert _req(http).get_method() == "POST" and json.loads(_req(http).data) == {"a": 1}
        assert _req(http).get_header("Content-type") == "application/json"

    def test_delete_empty_body_ok(self, creds, http):
        r = MagicMock()
        r.read.return_value = b""
        r.__enter__.return_value = r
        http.return_value = r
        assert be.request("DELETE", "/v1/webhooks/1") == {}

    def test_unsupported_method(self, creds):
        with pytest.raises(RuntimeError, match="Unsupported"):
            be.request("TRACE", "/v1/x")

    def test_list_params_repeated(self):
        assert be.full_url("/v1/x", {"a": [1, 2], "b": None, "c": "z"}) == "https://api.aircall.io/v1/x?a=1&a=2&c=z"

    def test_429_includes_headers(self, creds, http):
        hdrs = Message()
        hdrs["Retry-After"] = "12"
        hdrs["X-AircallApi-Reset"] = "1700000000"
        http.side_effect = urllib.error.HTTPError("u", 429, "Too Many", hdrs, io.BytesIO(b"slow"))
        with pytest.raises(RuntimeError) as e:
            be.request("GET", "/v1/calls")
        assert "429" in str(e.value) and "Retry-After=12" in str(e.value)
        assert "X-AircallApi-Reset=1700000000" in str(e.value)

    def test_429_without_headers(self, creds, http):
        http.side_effect = urllib.error.HTTPError("u", 429, "Too Many", Message(), io.BytesIO(b""))
        with pytest.raises(RuntimeError, match="Rate limit"):
            be.request("GET", "/v1/calls")

    def test_http_and_network_errors(self, creds, http):
        http.side_effect = urllib.error.HTTPError("u", 401, "Unauthorized", Message(), io.BytesIO(b"no"))
        with pytest.raises(RuntimeError, match="HTTP 401"):
            be.request("GET", "/v1/ping")
        http.side_effect = urllib.error.URLError("down")
        with pytest.raises(RuntimeError, match="Network error"):
            be.request("GET", "/v1/ping")


class TestStatus:
    def test_unset(self, runner):
        d = json.loads(runner.invoke(cli, ["--json", "status"]).output)
        assert d["api_id_set"] is False and d["api_token_set"] is False

    def test_no_leak(self, runner, creds):
        for args in (["--json", "status"], ["status"]):
            r = runner.invoke(cli, args)
            assert r.exit_code == 0
            _no_secrets(r.output)
        assert json.loads(runner.invoke(cli, ["--json", "status"]).output)["api_token_set"] is True

    def test_help(self, runner):
        r = runner.invoke(cli, ["--help"])
        assert r.exit_code == 0
        for w in ("call", "number", "user", "contact", "webhook", "ping", "--json"):
            assert w in r.output


class TestRead:
    def test_ping(self, runner, creds, http):
        http.return_value = _resp({"ping": "pong"})
        r = runner.invoke(cli, ["--json", "ping"])
        assert json.loads(r.output)["ping"] == "pong" and _req(http).full_url.endswith("/v1/ping")

    def test_call_list_params(self, runner, creds, http):
        http.return_value = _resp({"calls": []})
        r = runner.invoke(cli, ["--json", "call", "list", "--from", "100", "--to", "200",
                                "--direction", "inbound", "--page", "2", "--per-page", "10"])
        assert r.exit_code == 0
        url = _req(http).full_url
        assert url.startswith("https://api.aircall.io/v1/calls?")
        for part in ("from=100", "to=200", "direction=inbound", "page=2", "per_page=10"):
            assert part in url

    def test_call_list_bad_direction(self, runner, creds, http):
        assert runner.invoke(cli, ["call", "list", "--direction", "sideways"]).exit_code != 0
        http.assert_not_called()

    def test_call_get(self, runner, creds, http):
        http.return_value = _resp({"call": {"id": 5}})
        r = runner.invoke(cli, ["--json", "call", "get", "5"])
        assert json.loads(r.output)["call"]["id"] == 5 and _req(http).full_url.endswith("/v1/calls/5")

    def test_call_search(self, runner, creds, http):
        http.return_value = _resp({"calls": []})
        runner.invoke(cli, ["--json", "call", "search", "--phone-number", "+491701234567"])
        assert "/v1/calls/search?phone_number=%2B491701234567" in _req(http).full_url

    def test_call_search_bad_number(self, runner, creds, http):
        r = runner.invoke(cli, ["--json", "call", "search", "--phone-number", "0170"])
        assert r.exit_code == 1 and "E.164" in json.loads(r.output)["error"]
        http.assert_not_called()

    @pytest.mark.parametrize("args,path", [
        (["number", "list"], "/v1/numbers"), (["user", "list"], "/v1/users"),
        (["contact", "list"], "/v1/contacts"), (["webhook", "list"], "/v1/webhooks"),
    ])
    def test_lists(self, runner, creds, http, args, path):
        http.return_value = _resp({"x": []})
        r = runner.invoke(cli, ["--json"] + args)
        assert r.exit_code == 0 and _req(http).full_url == f"https://api.aircall.io{path}"

    def test_contact_search(self, runner, creds, http):
        http.return_value = _resp({"contacts": []})
        runner.invoke(cli, ["--json", "contact", "search", "--phone-number", "+491701234567"])
        assert "/v1/contacts/search?phone_number=" in _req(http).full_url

    def test_missing_creds_json_error(self, runner, http):
        r = runner.invoke(cli, ["--json", "ping"])
        assert r.exit_code == 1 and "AIRCALL_API_ID" in json.loads(r.output)["error"]
        http.assert_not_called()

    def test_429_exit(self, runner, creds, http):
        hdrs = Message()
        hdrs["Retry-After"] = "3"
        http.side_effect = urllib.error.HTTPError("u", 429, "x", hdrs, io.BytesIO(b""))
        r = runner.invoke(cli, ["--json", "call", "list"])
        assert r.exit_code == 1 and "Retry-After=3" in json.loads(r.output)["error"]


WRITES = {
    "dial": (["call", "dial", "--user-id", "7", "--number-id", "9", "--to", "+491701234567"],
             "POST", "/v1/users/7/calls", {"number_id": 9, "to": "+491701234567"}),
    "comment": (["call", "comment", "5", "--text", "Rueckruf"],
                "POST", "/v1/calls/5/comments", {"content": "Rueckruf"}),
    "tag": (["call", "tag", "5", "--tag-id", "1", "--tag-id", "2"],
            "POST", "/v1/calls/5/tags", {"tags": [1, 2]}),
    "contact": (["contact", "create", "--first-name", "Max", "--last-name", "Muster", "--company", "ACME",
                 "--phone", "+491701234567", "--phone", "+4930123456", "--email", "a@b.de", "--email", "c@d.de"],
                "POST", "/v1/contacts",
                {"first_name": "Max", "last_name": "Muster", "company_name": "ACME",
                 "phone_numbers": [{"label": "Work", "value": "+491701234567"},
                                   {"label": "Work", "value": "+4930123456"}],
                 "emails": [{"label": "Work", "value": "a@b.de"}, {"label": "Work", "value": "c@d.de"}]}),
    "webhook_create": (["webhook", "create", "--url", "https://x.de/h", "--event", "call.ended",
                        "--event", "call.created"],
                       "POST", "/v1/webhooks", {"url": "https://x.de/h", "events": ["call.ended", "call.created"]}),
    "webhook_delete": (["webhook", "delete", "42"], "DELETE", "/v1/webhooks/42", None),
}


@pytest.mark.parametrize("name", list(WRITES))
class TestWrite:
    def test_dry_run(self, runner, creds, http, name):
        args, method, path, body = WRITES[name]
        r = runner.invoke(cli, ["--json"] + args + ["--dry-run"])
        assert r.exit_code == 0, r.output
        d = json.loads(r.output)
        assert d == {"dry_run": True, "method": method, "url": f"https://api.aircall.io{path}", "body": body}
        _no_secrets(r.output)
        http.assert_not_called()

    def test_dry_run_human_no_creds_needed(self, runner, http, name):
        args, method, path, _ = WRITES[name]
        r = runner.invoke(cli, args + ["--dry-run"])
        assert r.exit_code == 0 and method in r.output and path in r.output
        http.assert_not_called()

    def test_json_without_yes(self, runner, creds, http, name):
        r = runner.invoke(cli, ["--json"] + WRITES[name][0])
        assert r.exit_code == 1
        assert json.loads(r.output) == {"error": "confirmation required, pass --yes"}
        http.assert_not_called()

    def test_decline(self, runner, creds, http, name):
        r = runner.invoke(cli, WRITES[name][0], input="n\n")
        assert r.exit_code == 1
        http.assert_not_called()

    def test_yes_executes(self, runner, creds, http, name):
        args, method, path, body = WRITES[name]
        http.return_value = _resp({"ok": True})
        r = runner.invoke(cli, ["--json"] + args + ["-y"])
        assert r.exit_code == 0, r.output
        req = _req(http)
        assert req.get_method() == method and req.full_url == f"https://api.aircall.io{path}"
        assert (json.loads(req.data) if req.data else None) == body
        assert req.get_header("Authorization").startswith("Basic ")
        _no_secrets(r.output)

    def test_confirm_yes_interactive(self, runner, creds, http, name):
        http.return_value = _resp({"ok": True})
        r = runner.invoke(cli, WRITES[name][0], input="y\n")
        assert r.exit_code == 0 and http.call_count == 1
        _no_secrets(r.output)


class TestWriteValidation:
    def test_dial_shows_number_in_confirmation(self, runner, creds, http):
        r = runner.invoke(cli, WRITES["dial"][0], input="n\n")
        assert "+491701234567" in r.output
        http.assert_not_called()

    @pytest.mark.parametrize("bad", ["0170123", "+0491701234567", "491701234567", "+49 170 123", "+1"])
    def test_dial_bad_e164(self, runner, creds, http, bad):
        r = runner.invoke(cli, ["--json", "call", "dial", "--user-id", "1", "--number-id", "2",
                                "--to", bad, "--dry-run"])
        assert r.exit_code == 1 and "E.164" in json.loads(r.output)["error"]
        http.assert_not_called()

    def test_contact_bad_phone(self, runner, http):
        r = runner.invoke(cli, ["--json", "contact", "create", "--phone", "123", "--dry-run"])
        assert r.exit_code == 1 and "E.164" in json.loads(r.output)["error"]

    def test_contact_empty(self, runner, http):
        r = runner.invoke(cli, ["--json", "contact", "create", "--dry-run"])
        assert r.exit_code == 1 and "Nothing to create" in json.loads(r.output)["error"]

    def test_contact_minimal_body(self):
        assert core.plan_contact_create(first_name="A")["body"] == {"first_name": "A"}

    def test_tag_requires_id(self, runner, http):
        r = runner.invoke(cli, ["--json", "call", "tag", "5", "--dry-run"])
        assert r.exit_code == 1 and "tag-id" in json.loads(r.output)["error"]

    def test_comment_empty(self, runner, http):
        r = runner.invoke(cli, ["--json", "call", "comment", "5", "--text", "  ", "--dry-run"])
        assert r.exit_code == 1

    def test_webhook_needs_event_and_url(self, runner, http):
        r = runner.invoke(cli, ["--json", "webhook", "create", "--url", "https://x", "--dry-run"])
        assert r.exit_code == 1 and "--event" in json.loads(r.output)["error"]
        r = runner.invoke(cli, ["--json", "webhook", "create", "--url", "ftp://x", "--event", "e", "--dry-run"])
        assert r.exit_code == 1


def _resolve_cli(name):
    """Resolve installed CLI command; falls back to python -m for dev."""
    force = os.environ.get("CLI_ANYTHING_FORCE_INSTALLED", "").strip() == "1"
    path = shutil.which(name)
    if path:
        print(f"[_resolve_cli] Using installed command: {path}")
        return [path]
    if force:
        raise RuntimeError(f"{name} not found in PATH. Install with: pip install -e .")
    print(f"[_resolve_cli] Falling back to: {sys.executable} -m cli_anything.aircall")
    return [sys.executable, "-m", "cli_anything.aircall"]


class TestCLISubprocess:
    CLI_BASE = _resolve_cli("cli-anything-aircall")

    def _run(self, args):
        env = {k: v for k, v in os.environ.items() if k not in (be.ID_VAR, be.TOKEN_VAR)}
        return subprocess.run(self.CLI_BASE + args, capture_output=True, text=True, env=env)

    def test_help(self):
        assert self._run(["--help"]).returncode == 0

    def test_status_json(self):
        r = self._run(["--json", "status"])
        assert r.returncode == 0 and json.loads(r.stdout)["api_id_set"] is False

    def test_dry_run_no_credentials(self):
        r = self._run(["--json", "webhook", "delete", "1", "--dry-run"])
        assert r.returncode == 0 and json.loads(r.stdout)["method"] == "DELETE"
