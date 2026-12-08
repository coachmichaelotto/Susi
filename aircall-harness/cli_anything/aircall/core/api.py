"""Aircall read operations and write plans."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from cli_anything.aircall.utils import aircall_backend as be

E164_RE = re.compile(r"^\+[1-9]\d{6,14}$")


def validate_e164(number: str) -> str:
    if not E164_RE.match(number or ""):
        raise RuntimeError(f"Invalid phone number '{number}': expected E.164 format, e.g. +491701234567")
    return number


def _get(path: str, params: dict | None = None) -> Any:
    return be.request("GET", path, params)


def status() -> dict[str, Any]:
    api_id, token = (be.os.environ.get(be.ID_VAR, "").strip(), be.os.environ.get(be.TOKEN_VAR, "").strip())
    return {
        "base_url": be.BASE_URL,
        "api_id_set": bool(api_id),
        "api_id_masked": be.mask_secret(api_id),
        "api_token_set": bool(token),
        "api_token_masked": be.mask_secret(token),
    }


def ping() -> Any:
    return _get("/v1/ping")


def list_calls(from_=None, to=None, direction=None, page=None, per_page=None, order=None):
    return _get("/v1/calls", {"from": from_, "to": to, "direction": direction,
                              "page": page, "per_page": per_page, "order": order})


def get_call(call_id: str):
    return _get(f"/v1/calls/{quote(str(call_id), safe='')}")


def search_calls(phone_number=None, from_=None, to=None, direction=None, page=None, per_page=None):
    if phone_number:
        validate_e164(phone_number)
    return _get("/v1/calls/search", {"phone_number": phone_number, "from": from_, "to": to,
                                     "direction": direction, "page": page, "per_page": per_page})


def list_numbers(page=None, per_page=None):
    return _get("/v1/numbers", {"page": page, "per_page": per_page})


def list_users(page=None, per_page=None):
    return _get("/v1/users", {"page": page, "per_page": per_page})


def list_contacts(page=None, per_page=None):
    return _get("/v1/contacts", {"page": page, "per_page": per_page})


def search_contacts(phone_number=None, email=None, page=None, per_page=None):
    if phone_number:
        validate_e164(phone_number)
    return _get("/v1/contacts/search", {"phone_number": phone_number, "email": email,
                                        "page": page, "per_page": per_page})


def list_webhooks():
    return _get("/v1/webhooks")


# ---- write plans ----------------------------------------------------------

def plan(method: str, path: str, body: Any = None, params: dict | None = None) -> dict[str, Any]:
    return {"method": method, "path": path, "params": params or {}, "body": body}


def plan_url(p: dict[str, Any]) -> str:
    return be.full_url(p["path"], p["params"])


def execute(p: dict[str, Any]) -> Any:
    return be.request(p["method"], p["path"], p["params"] or None, p["body"])


def plan_dial(user_id: str, number_id: str, to: str) -> dict[str, Any]:
    validate_e164(to)
    return plan("POST", f"/v1/users/{quote(str(user_id), safe='')}/calls",
                {"number_id": int(number_id) if str(number_id).isdigit() else number_id, "to": to})


def plan_comment(call_id: str, text: str) -> dict[str, Any]:
    if not text.strip():
        raise RuntimeError("Comment text must not be empty.")
    return plan("POST", f"/v1/calls/{quote(str(call_id), safe='')}/comments", {"content": text})


def plan_tag(call_id: str, tag_ids) -> dict[str, Any]:
    if not tag_ids:
        raise RuntimeError("Pass at least one --tag-id.")
    return plan("POST", f"/v1/calls/{quote(str(call_id), safe='')}/tags", {"tags": list(tag_ids)})


def plan_contact_create(first_name=None, last_name=None, company=None, phones=(), emails=()) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if first_name:
        body["first_name"] = first_name
    if last_name:
        body["last_name"] = last_name
    if company:
        body["company_name"] = company
    if phones:
        body["phone_numbers"] = [{"label": "Work", "value": validate_e164(p)} for p in phones]
    if emails:
        body["emails"] = [{"label": "Work", "value": e} for e in emails]
    if not body:
        raise RuntimeError("Nothing to create: pass at least one of --first-name, --last-name, "
                           "--company, --phone, --email.")
    return plan("POST", "/v1/contacts", body)


def plan_webhook_create(url: str, events) -> dict[str, Any]:
    if not url.startswith(("http://", "https://")):
        raise RuntimeError("Webhook URL must start with http:// or https://")
    if not events:
        raise RuntimeError("Pass at least one --event (e.g. call.ended).")
    return plan("POST", "/v1/webhooks", {"url": url, "events": list(events)})


def plan_webhook_delete(webhook_id: str) -> dict[str, Any]:
    return plan("DELETE", f"/v1/webhooks/{quote(str(webhook_id), safe='')}")
