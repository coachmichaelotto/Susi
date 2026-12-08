"""Unit tests for cli-anything-susi. All HTTP is mocked; no network or real key needed.

Run with: pytest cli_anything/susi/tests -v
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import urllib.error
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from cli_anything.susi.core import agent as core
from cli_anything.susi.susi_cli import cli
from cli_anything.susi.utils import susi_backend as be

FAKE_KEY = "sk_test_1234567890abcdef"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in (*be.API_KEY_VARS, *be.AGENT_ID_VARS):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture()
def key(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", FAKE_KEY)


@pytest.fixture()
def runner():
    return CliRunner()


def _resp(payload):
    r = MagicMock()
    r.read.return_value = json.dumps(payload).encode()
    r.__enter__.return_value = r
    return r


def _captured(mock_urlopen):
    return mock_urlopen.call_args[0][0]


class TestBackend:
    def test_mask_secret(self):
        assert be.mask_secret("") == ""
        assert be.mask_secret("abc") == "***"
        masked = be.mask_secret(FAKE_KEY)
        assert FAKE_KEY not in masked and masked.startswith("sk_") and masked.endswith("ef")

    def test_agent_id_default_env_override(self, monkeypatch):
        assert be.get_agent_id() == be.DEFAULT_AGENT_ID
        monkeypatch.setenv("AGENT_ID", "agent_b")
        assert be.get_agent_id() == "agent_b"
        monkeypatch.setenv("VITE_AGENT_ID", "agent_a")
        assert be.get_agent_id() == "agent_a"
        assert be.get_agent_id("agent_x") == "agent_x"

    def test_missing_key_raises(self):
        with pytest.raises(RuntimeError, match="API key"):
            be.get_api_key()

    def test_vite_key_fallback(self, monkeypatch):
        monkeypatch.setenv("VITE_ELEVENLABS_API_KEY", "vk")
        assert be.get_api_key() == "vk"

    def test_request_sends_header_and_params(self, key):
        with patch("urllib.request.urlopen", return_value=_resp({"ok": 1})) as m:
            assert be.request("/v1/x", {"a": "b", "skip": None}) == {"ok": 1}
        req = _captured(m)
        assert req.full_url == "https://api.elevenlabs.io/v1/x?a=b"
        assert req.get_header("Xi-api-key") == FAKE_KEY

    def test_http_error(self, key):
        err = urllib.error.HTTPError("u", 401, "Unauthorized", {}, io.BytesIO(b"bad key"))
        with patch("urllib.request.urlopen", side_effect=err):
            with pytest.raises(RuntimeError, match="HTTP 401"):
                be.request("/v1/x")

    def test_network_error(self, key):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with pytest.raises(RuntimeError, match="Network error"):
                be.request("/v1/x")


class TestCore:
    def test_agent_info_url(self, key):
        with patch("urllib.request.urlopen", return_value=_resp({"name": "Susi"})) as m:
            assert core.agent_info()["name"] == "Susi"
        assert _captured(m).full_url.endswith(f"/v1/convai/agents/{be.DEFAULT_AGENT_ID}")

    def test_list_conversations_params(self, key):
        with patch("urllib.request.urlopen", return_value=_resp({"conversations": []})) as m:
            core.list_conversations(page_size=5)
        url = _captured(m).full_url
        assert "/v1/convai/conversations?" in url
        assert f"agent_id={be.DEFAULT_AGENT_ID}" in url and "page_size=5" in url

    def test_get_conversation_quotes_id(self, key):
        with patch("urllib.request.urlopen", return_value=_resp({})) as m:
            core.get_conversation("a/b")
        assert _captured(m).full_url.endswith("/v1/convai/conversations/a%2Fb")

    def test_signed_url(self, key):
        with patch("urllib.request.urlopen", return_value=_resp({"signed_url": "wss://x"})) as m:
            assert core.signed_url("agent_z")["signed_url"] == "wss://x"
        assert "get-signed-url?agent_id=agent_z" in _captured(m).full_url

    def test_status_without_key(self):
        s = core.status()
        assert s["api_key_set"] is False and s["api_key_masked"] == ""
        assert s["agent_id"] == be.DEFAULT_AGENT_ID and s["agent_id_source"] == "default"

    def test_status_never_leaks_key(self, key):
        s = core.status()
        assert s["api_key_set"] is True and s["api_key_source"] == "ELEVENLABS_API_KEY"
        assert FAKE_KEY not in json.dumps(s)


class TestCLI:
    def test_help(self, runner):
        r = runner.invoke(cli, ["--help"])
        assert r.exit_code == 0
        for word in ("status", "agent", "conversation", "signed-url", "--json"):
            assert word in r.output

    def test_status_json(self, runner, key):
        r = runner.invoke(cli, ["--json", "status"])
        assert r.exit_code == 0
        data = json.loads(r.output)
        assert data["api_key_set"] is True and FAKE_KEY not in r.output

    def test_status_human(self, runner):
        r = runner.invoke(cli, ["status"])
        assert r.exit_code == 0 and "api_key_set: False" in r.output

    def test_agent_info_json(self, runner, key):
        with patch("urllib.request.urlopen", return_value=_resp({"agent_id": "a", "name": "Susi"})):
            r = runner.invoke(cli, ["--json", "agent", "info"])
        assert r.exit_code == 0 and json.loads(r.output)["name"] == "Susi"

    def test_conversation_list_and_get(self, runner, key):
        with patch("urllib.request.urlopen", return_value=_resp({"conversations": [{"conversation_id": "c1"}]})):
            r = runner.invoke(cli, ["--json", "conversation", "list", "--page-size", "2"])
            assert json.loads(r.output)["conversations"][0]["conversation_id"] == "c1"
        with patch("urllib.request.urlopen", return_value=_resp({"conversation_id": "c1", "transcript": []})):
            r = runner.invoke(cli, ["--json", "conversation", "get", "c1"])
            assert json.loads(r.output)["conversation_id"] == "c1"

    def test_signed_url_human(self, runner, key):
        with patch("urllib.request.urlopen", return_value=_resp({"signed_url": "wss://x"})):
            r = runner.invoke(cli, ["signed-url"])
        assert r.exit_code == 0 and "wss://x" in r.output

    def test_missing_key_json_error(self, runner):
        r = runner.invoke(cli, ["--json", "agent", "info"])
        assert r.exit_code == 1 and "API key" in json.loads(r.output)["error"]

    def test_http_error_exit_code(self, runner, key):
        err = urllib.error.HTTPError("u", 404, "Not Found", {}, io.BytesIO(b"nope"))
        with patch("urllib.request.urlopen", side_effect=err):
            r = runner.invoke(cli, ["--json", "conversation", "get", "zzz"])
        assert r.exit_code == 1 and "404" in json.loads(r.output)["error"]


class TestWriteBackend:
    def test_post_body_and_method(self, key):
        with patch("urllib.request.urlopen", return_value=_resp({"ok": 1})) as m:
            be.request("POST", "/v1/x", body={"a": 1})
        req = _captured(m)
        assert req.get_method() == "POST" and json.loads(req.data) == {"a": 1}
        assert req.get_header("Content-type") == "application/json"

    def test_patch_delete_and_bad_method(self, key):
        for meth in ("PATCH", "DELETE"):
            with patch("urllib.request.urlopen", return_value=_resp({})) as m:
                be.request(meth, "/v1/x")
            assert _captured(m).get_method() == meth
        with pytest.raises(RuntimeError, match="Unsupported"):
            be.request("PUT", "/v1/x")

    def test_legacy_get_still_works(self, key):
        with patch("urllib.request.urlopen", return_value=_resp({})) as m:
            be.request("/v1/x", {"a": "b"})
        assert _captured(m).get_method() == "GET" and _captured(m).full_url.endswith("?a=b")


@pytest.fixture()
def http():
    with patch("urllib.request.urlopen") as m:
        yield m


class TestAgentUpdate:
    def test_body_construction_all_fields(self):
        body = core.build_update_body("N", "P", "Hallo", "de", "v1", "gpt-4o")
        assert body == {"name": "N", "conversation_config": {
            "agent": {"prompt": {"prompt": "P", "llm": "gpt-4o"}, "first_message": "Hallo", "language": "de"},
            "tts": {"voice_id": "v1"}}}

    def test_body_only_given(self):
        assert core.build_update_body(language="de") == {"conversation_config": {"agent": {"language": "de"}}}
        assert core.build_update_body(llm="x") == {"conversation_config": {"agent": {"prompt": {"llm": "x"}}}}

    def test_no_options_error(self, runner, key, http):
        r = runner.invoke(cli, ["--json", "agent", "update", "--yes"])
        assert r.exit_code == 1 and "Nothing to update" in json.loads(r.output)["error"]
        http.assert_not_called()

    def test_dry_run_no_http_no_key(self, runner, http):
        r = runner.invoke(cli, ["--json", "agent", "update", "--first-message", "Hi", "--dry-run"])
        assert r.exit_code == 0
        d = json.loads(r.output)
        assert d["dry_run"] is True and d["method"] == "PATCH"
        assert d["url"].endswith(f"/v1/convai/agents/{be.DEFAULT_AGENT_ID}")
        assert d["body"]["conversation_config"]["agent"]["first_message"] == "Hi"
        http.assert_not_called()

    def test_dry_run_hides_key(self, runner, key, http):
        r = runner.invoke(cli, ["agent", "update", "--name", "X", "--dry-run"])
        assert FAKE_KEY not in r.output and "PATCH" in r.output
        http.assert_not_called()

    def test_json_without_yes_refused(self, runner, key, http):
        r = runner.invoke(cli, ["--json", "agent", "update", "--name", "X"])
        assert r.exit_code == 1
        assert json.loads(r.output) == {"error": "confirmation required, pass --yes"}
        http.assert_not_called()

    def test_interactive_decline(self, runner, key, http):
        r = runner.invoke(cli, ["agent", "update", "--name", "X"], input="n\n")
        assert r.exit_code == 1
        http.assert_not_called()

    def test_yes_backs_up_then_patches(self, runner, key, http, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        http.side_effect = [_resp({"agent_id": "a", "name": "old"}), _resp({"agent_id": "a", "name": "new"})]
        r = runner.invoke(cli, ["--json", "agent", "update", "--name", "new", "-y"])
        assert r.exit_code == 0, r.output
        out = json.loads(r.output)
        assert json.load(open(out["backup_file"]))["name"] == "old"
        assert out["result"]["name"] == "new"
        first, second = http.call_args_list[0][0][0], http.call_args_list[1][0][0]
        assert first.get_method() == "GET" and second.get_method() == "PATCH"
        assert json.loads(second.data) == {"name": "new"}

    def test_no_backup(self, runner, key, http, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        http.return_value = _resp({"ok": True})
        r = runner.invoke(cli, ["--json", "agent", "update", "--name", "n", "-y", "--no-backup"])
        assert r.exit_code == 0 and http.call_count == 1 and not list(tmp_path.iterdir())

    def test_prompt_file(self, runner, key, http, tmp_path):
        f = tmp_path / "p.txt"
        f.write_text("Du bist Susi.", encoding="utf-8")
        r = runner.invoke(cli, ["--json", "agent", "update", "--prompt-file", str(f), "--dry-run"])
        assert json.loads(r.output)["body"]["conversation_config"]["agent"]["prompt"]["prompt"] == "Du bist Susi."

    def test_prompt_and_file_conflict(self, runner, tmp_path):
        f = tmp_path / "p.txt"
        f.write_text("x")
        r = runner.invoke(cli, ["--json", "agent", "update", "--prompt", "a", "--prompt-file", str(f), "--dry-run"])
        assert r.exit_code == 1


class TestBackupRestore:
    def test_backup_writes_file(self, runner, key, http, tmp_path):
        http.return_value = _resp({"agent_id": "a", "name": "Susi"})
        out = tmp_path / "b.json"
        r = runner.invoke(cli, ["--json", "agent", "backup", "-o", str(out)])
        assert r.exit_code == 0 and json.load(open(out))["name"] == "Susi"
        assert json.loads(r.output)["file"] == str(out)

    def test_backup_default_name(self, runner, key, http, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        http.return_value = _resp({"agent_id": "a"})
        runner.invoke(cli, ["--json", "agent", "backup"])
        files = list(tmp_path.glob("susi-agent-backup-*.json"))
        assert len(files) == 1

    def _file(self, tmp_path):
        f = tmp_path / "b.json"
        f.write_text(json.dumps({"agent_id": "a", "name": "Old", "conversation_config": {"x": 1},
                                 "platform_settings": {"y": 2}, "metadata": {"z": 3}}))
        return f

    def test_restore_dry_run_body(self, runner, http, tmp_path):
        r = runner.invoke(cli, ["--json", "agent", "restore", str(self._file(tmp_path)), "--dry-run"])
        d = json.loads(r.output)
        assert d["body"] == {"conversation_config": {"x": 1}, "platform_settings": {"y": 2}, "name": "Old"}
        http.assert_not_called()

    def test_restore_requires_yes_in_json(self, runner, key, http, tmp_path):
        r = runner.invoke(cli, ["--json", "agent", "restore", str(self._file(tmp_path))])
        assert r.exit_code == 1 and "--yes" in json.loads(r.output)["error"]
        http.assert_not_called()

    def test_restore_yes_patches(self, runner, key, http, tmp_path):
        http.return_value = _resp({"ok": 1})
        r = runner.invoke(cli, ["--json", "agent", "restore", str(self._file(tmp_path)), "-y"])
        assert r.exit_code == 0 and _captured(http).get_method() == "PATCH"

    def test_restore_bad_file(self, runner, tmp_path):
        f = tmp_path / "e.json"
        f.write_text("{}")
        r = runner.invoke(cli, ["--json", "agent", "restore", str(f), "--dry-run"])
        assert r.exit_code == 1


class TestOutboundCall:
    ARGS = ["--json", "call", "outbound", "--phone-number-id", "ph_1"]

    @pytest.mark.parametrize("bad", ["0170123", "+0491701234567", "491701234567", "+49 170 123", "+49abc", "+1"])
    def test_invalid_e164(self, runner, http, bad):
        r = runner.invoke(cli, self.ARGS + ["--to", bad, "--dry-run"])
        assert r.exit_code == 1 and "E.164" in json.loads(r.output)["error"]
        http.assert_not_called()

    def test_dry_run_body(self, runner, http):
        r = runner.invoke(cli, self.ARGS + ["--to", "+491701234567", "--dry-run"])
        d = json.loads(r.output)
        assert d["url"] == "https://api.elevenlabs.io/v1/convai/twilio/outbound-call"
        assert d["body"] == {"agent_id": be.DEFAULT_AGENT_ID, "agent_phone_number_id": "ph_1",
                             "to_number": "+491701234567"}
        http.assert_not_called()

    def test_json_without_yes(self, runner, key, http):
        r = runner.invoke(cli, self.ARGS + ["--to", "+491701234567"])
        assert r.exit_code == 1 and "confirmation required" in r.output
        http.assert_not_called()

    def test_confirmation_shows_number(self, runner, key, http):
        r = runner.invoke(cli, ["call", "outbound", "--phone-number-id", "ph_1", "--to", "+491701234567"], input="n\n")
        assert "+491701234567" in r.output and r.exit_code == 1
        http.assert_not_called()

    def test_yes_posts(self, runner, key, http):
        http.return_value = _resp({"success": True, "conversation_id": "c9"})
        r = runner.invoke(cli, self.ARGS + ["--to", "+491701234567", "-y", "--agent-id", "agent_q"])
        assert r.exit_code == 0 and json.loads(r.output)["conversation_id"] == "c9"
        req = _captured(http)
        assert req.get_method() == "POST" and json.loads(req.data)["agent_id"] == "agent_q"


class TestPhoneAndTests:
    def test_phone_list(self, runner, key, http):
        http.return_value = _resp([{"phone_number_id": "ph_1"}])
        r = runner.invoke(cli, ["--json", "phone", "list"])
        assert json.loads(r.output)[0]["phone_number_id"] == "ph_1"
        assert _captured(http).full_url.endswith("/v1/convai/phone-numbers")

    def test_test_list(self, runner, key, http):
        http.return_value = _resp({"tests": []})
        r = runner.invoke(cli, ["--json", "test", "list"])
        assert r.exit_code == 0 and _captured(http).full_url.endswith("/v1/convai/agent-testing")

    def test_run_explicit_ids_dry_run(self, runner, http):
        r = runner.invoke(cli, ["--json", "test", "run", "--test-id", "t1", "--test-id", "t2", "--dry-run"])
        d = json.loads(r.output)
        assert d["body"] == {"tests": [{"test_id": "t1"}, {"test_id": "t2"}]}
        assert d["url"].endswith(f"/v1/convai/agents/{be.DEFAULT_AGENT_ID}/run-tests")
        http.assert_not_called()

    def test_run_attached_default(self, runner, key, http):
        http.side_effect = [
            _resp({"platform_settings": {"testing": {"attached_tests": [{"test_id": "a"}, {"test_id": "b"}]}}}),
            _resp({"id": "run1"}),
        ]
        r = runner.invoke(cli, ["--json", "test", "run", "-y"])
        assert r.exit_code == 0
        assert json.loads(http.call_args_list[1][0][0].data) == {"tests": [{"test_id": "a"}, {"test_id": "b"}]}

    def test_run_none_attached(self, runner, key, http):
        http.return_value = _resp({"platform_settings": {}})
        r = runner.invoke(cli, ["--json", "test", "run", "-y"])
        assert r.exit_code == 1 and "No tests" in json.loads(r.output)["error"]

    def test_run_json_without_yes(self, runner, key, http):
        r = runner.invoke(cli, ["--json", "test", "run", "--test-id", "t1"])
        assert r.exit_code == 1 and "--yes" in r.output
        http.assert_not_called()


def _resolve_cli(name):
    """Resolve installed CLI command; falls back to python -m for dev.

    Set CLI_ANYTHING_FORCE_INSTALLED=1 to require the installed command.
    """
    force = os.environ.get("CLI_ANYTHING_FORCE_INSTALLED", "").strip() == "1"
    path = shutil.which(name)
    if path:
        print(f"[_resolve_cli] Using installed command: {path}")
        return [path]
    if force:
        raise RuntimeError(f"{name} not found in PATH. Install with: pip install -e .")
    print(f"[_resolve_cli] Falling back to: {sys.executable} -m cli_anything.susi")
    return [sys.executable, "-m", "cli_anything.susi"]


class TestCLISubprocess:
    CLI_BASE = _resolve_cli("cli-anything-susi")

    def _run(self, args):
        env = {k: v for k, v in os.environ.items() if k not in (*be.API_KEY_VARS, *be.AGENT_ID_VARS)}
        return subprocess.run(self.CLI_BASE + args, capture_output=True, text=True, env=env)

    def test_help(self):
        assert self._run(["--help"]).returncode == 0

    def test_status_json(self):
        r = self._run(["--json", "status"])
        assert r.returncode == 0
        data = json.loads(r.stdout)
        assert data["api_key_set"] is False and data["agent_id"] == be.DEFAULT_AGENT_ID
