"""susi_backend.py - minimal ElevenLabs Agents REST client (stdlib urllib only)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE_URL = "https://api.elevenlabs.io"
DEFAULT_AGENT_ID = "agent_6001kmswk8etf5rrfknb32hamt1k"
API_KEY_VARS = ("ELEVENLABS_API_KEY", "VITE_ELEVENLABS_API_KEY")
AGENT_ID_VARS = ("VITE_AGENT_ID", "AGENT_ID")
TIMEOUT = 30


def _first_env(names: tuple[str, ...]) -> tuple[str | None, str]:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return name, value
    return None, ""


def get_api_key() -> str:
    """Return the API key or raise RuntimeError."""
    _, key = _first_env(API_KEY_VARS)
    if not key:
        raise RuntimeError(
            "No API key found. Set ELEVENLABS_API_KEY (or VITE_ELEVENLABS_API_KEY)."
        )
    return key


def get_agent_id(override: str | None = None) -> str:
    if override:
        return override
    _, value = _first_env(AGENT_ID_VARS)
    return value or DEFAULT_AGENT_ID


def mask_secret(value: str) -> str:
    """Mask a secret so it can be shown safely."""
    if not value:
        return ""
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:3]}{'*' * 6}{value[-2:]}"


def full_url(path: str, params: dict[str, Any] | None = None) -> str:
    query = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None})
    return f"{BASE_URL}{path}" + (f"?{query}" if query else "")


def request(method: str, path: str | dict | None = None, params: dict[str, Any] | None = None,
            body: Any = None) -> Any:
    """Send an HTTP request and return decoded JSON. Raises RuntimeError on failure.

    Backwards compatible: ``request("/v1/x", {"a": 1})`` is treated as a GET.
    """
    if method.startswith("/"):  # legacy signature request(path, params)
        method, path, params = "GET", method, path  # type: ignore[assignment]
    method = method.upper()
    if method not in ("GET", "POST", "PATCH", "DELETE"):
        raise RuntimeError(f"Unsupported HTTP method: {method}")
    key = get_api_key()
    url = full_url(path, params)  # type: ignore[arg-type]
    headers = {"xi-api-key": key, "Accept": "application/json", "User-Agent": "cli-anything-susi"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8")[:500]
        except Exception:  # noqa: BLE001
            pass
        raise RuntimeError(f"HTTP {exc.code} from {path}: {detail or exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error calling {path}: {exc.reason}") from exc
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON from {path}: {exc}") from exc
