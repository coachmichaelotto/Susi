"""aircall_backend.py - minimal Aircall REST client (stdlib urllib, HTTP Basic auth)."""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE_URL = "https://api.aircall.io"
ID_VAR = "AIRCALL_API_ID"
TOKEN_VAR = "AIRCALL_API_TOKEN"
TIMEOUT = 30
RATE_HEADERS = ("Retry-After", "X-AircallApi-Reset", "X-AircallApi-Remaining", "X-AircallApi-Limit")


def get_credentials() -> tuple[str, str]:
    api_id = os.environ.get(ID_VAR, "").strip()
    token = os.environ.get(TOKEN_VAR, "").strip()
    if not api_id or not token:
        raise RuntimeError(f"Credentials missing. Set {ID_VAR} and {TOKEN_VAR} "
                           "(Aircall Dashboard > Integrations & API).")
    return api_id, token


def auth_header(api_id: str, token: str) -> str:
    return "Basic " + base64.b64encode(f"{api_id}:{token}".encode()).decode()


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:3]}{'*' * 6}{value[-2:]}"


def full_url(path: str, params: dict[str, Any] | None = None) -> str:
    items = []
    for k, v in (params or {}).items():
        if v is None:
            continue
        if isinstance(v, (list, tuple)):
            items.extend((k, x) for x in v)
        else:
            items.append((k, v))
    query = urllib.parse.urlencode(items)
    return f"{BASE_URL}{path}" + (f"?{query}" if query else "")


def request(method: str, path: str, params: dict[str, Any] | None = None, body: Any = None) -> Any:
    method = method.upper()
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        raise RuntimeError(f"Unsupported HTTP method: {method}")
    api_id, token = get_credentials()
    headers = {"Authorization": auth_header(api_id, token), "Accept": "application/json",
               "User-Agent": "cli-anything-aircall"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(full_url(path, params), data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8")[:500]
        except Exception:  # noqa: BLE001
            pass
        msg = f"HTTP {exc.code} from {path}: {detail or exc.reason}"
        if exc.code == 429:
            hdrs = getattr(exc, "headers", None) or {}
            info = [f"{h}={hdrs.get(h)}" for h in RATE_HEADERS if hdrs.get(h) is not None]
            msg = f"Rate limit exceeded (HTTP 429) on {path}" + (f" [{', '.join(info)}]" if info else "")
        raise RuntimeError(msg) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error calling {path}: {exc.reason}") from exc
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON from {path}: {exc}") from exc
