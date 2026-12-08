"""Agent, conversation, signed-url and status operations."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from cli_anything.susi.utils import susi_backend as be


def agent_info(agent_id: str | None = None) -> dict[str, Any]:
    aid = be.get_agent_id(agent_id)
    return be.request(f"/v1/convai/agents/{quote(aid, safe='')}")


def list_conversations(agent_id: str | None = None, page_size: int = 30,
                       cursor: str | None = None) -> dict[str, Any]:
    return be.request(
        "/v1/convai/conversations",
        {"agent_id": be.get_agent_id(agent_id), "page_size": page_size, "cursor": cursor},
    )


def get_conversation(conversation_id: str) -> dict[str, Any]:
    return be.request(f"/v1/convai/conversations/{quote(conversation_id, safe='')}")


def signed_url(agent_id: str | None = None) -> dict[str, Any]:
    return be.request("/v1/convai/conversation/get-signed-url",
                      {"agent_id": be.get_agent_id(agent_id)})


def status() -> dict[str, Any]:
    """Report which configuration values are set. Never exposes the API key."""
    key_var, key = be._first_env(be.API_KEY_VARS)
    id_var, agent_id = be._first_env(be.AGENT_ID_VARS)
    return {
        "base_url": be.BASE_URL,
        "api_key_set": bool(key),
        "api_key_source": key_var,
        "api_key_masked": be.mask_secret(key),
        "agent_id": agent_id or be.DEFAULT_AGENT_ID,
        "agent_id_source": id_var or "default",
    }


# ---------------------------------------------------------------------------
# Write operations. Each build_* returns a plan {method, path, params, body}
# that can be shown (dry-run) or executed with execute().
# ---------------------------------------------------------------------------

import json
import os
import re
from datetime import datetime

E164_RE = re.compile(r"^\+[1-9]\d{6,14}$")


def plan(method: str, path: str, body: Any = None, params: dict | None = None) -> dict[str, Any]:
    return {"method": method, "path": path, "params": params or {}, "body": body}


def plan_url(p: dict[str, Any]) -> str:
    return be.full_url(p["path"], p["params"])


def execute(p: dict[str, Any]) -> Any:
    return be.request(p["method"], p["path"], p["params"] or None, p["body"])


def build_update_body(name=None, prompt=None, first_message=None, language=None,
                      voice_id=None, llm=None) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    agent: dict[str, Any] = {}
    if prompt is not None or llm is not None:
        agent["prompt"] = {}
        if prompt is not None:
            agent["prompt"]["prompt"] = prompt
        if llm is not None:
            agent["prompt"]["llm"] = llm
    if first_message is not None:
        agent["first_message"] = first_message
    if language is not None:
        agent["language"] = language
    cfg: dict[str, Any] = {}
    if agent:
        cfg["agent"] = agent
    if voice_id is not None:
        cfg["tts"] = {"voice_id": voice_id}
    if cfg:
        body["conversation_config"] = cfg
    if not body:
        raise RuntimeError(
            "Nothing to update: pass at least one of --name, --prompt, --prompt-file, "
            "--first-message, --language, --voice-id, --llm."
        )
    return body


def plan_update(agent_id: str | None, **fields) -> dict[str, Any]:
    aid = be.get_agent_id(agent_id)
    return plan("PATCH", f"/v1/convai/agents/{quote(aid, safe='')}", build_update_body(**fields))


def save_backup(config: dict[str, Any], output: str | None = None) -> str:
    path = output or f"susi-agent-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2, ensure_ascii=False)
    return os.path.abspath(path)


def backup(agent_id: str | None = None, output: str | None = None) -> dict[str, Any]:
    cfg = agent_info(agent_id)
    return {"file": save_backup(cfg, output), "agent_id": cfg.get("agent_id", be.get_agent_id(agent_id))}


def plan_restore(file: str, agent_id: str | None = None) -> dict[str, Any]:
    try:
        with open(file, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot read backup file {file}: {exc}") from exc
    body = {k: data[k] for k in ("conversation_config", "platform_settings", "name") if k in data}
    if not body:
        raise RuntimeError("Backup file has none of conversation_config, platform_settings, name.")
    aid = be.get_agent_id(agent_id)
    return plan("PATCH", f"/v1/convai/agents/{quote(aid, safe='')}", body)


def validate_e164(number: str) -> str:
    if not E164_RE.match(number or ""):
        raise RuntimeError(f"Invalid phone number '{number}': expected E.164 format, e.g. +491701234567")
    return number


def plan_outbound(to: str, phone_number_id: str, agent_id: str | None = None) -> dict[str, Any]:
    validate_e164(to)
    return plan("POST", "/v1/convai/twilio/outbound-call", {
        "agent_id": be.get_agent_id(agent_id),
        "agent_phone_number_id": phone_number_id,
        "to_number": to,
    })


def list_phone_numbers() -> Any:
    return be.request("GET", "/v1/convai/phone-numbers")


def list_tests() -> Any:
    return be.request("GET", "/v1/convai/agent-testing")


def attached_test_ids(agent_id: str | None = None) -> list[str]:
    cfg = agent_info(agent_id)
    attached = ((cfg.get("platform_settings") or {}).get("testing") or {}).get("attached_tests") or []
    return [t["test_id"] for t in attached if isinstance(t, dict) and t.get("test_id")]


def plan_run_tests(agent_id: str | None = None, test_ids: tuple | list = ()) -> dict[str, Any]:
    aid = be.get_agent_id(agent_id)
    ids = list(test_ids) or attached_test_ids(aid)
    if not ids:
        raise RuntimeError("No tests given and none are attached to the agent.")
    return plan("POST", f"/v1/convai/agents/{quote(aid, safe='')}/run-tests",
                {"tests": [{"test_id": i} for i in ids]})
