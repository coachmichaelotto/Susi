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
