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
