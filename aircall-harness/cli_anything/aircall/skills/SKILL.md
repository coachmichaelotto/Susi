---
name: "cli-anything-aircall"
description: >-
  Agent-native CLI for the Aircall telephony API: list/search calls, numbers, users, contacts, webhooks; dial, comment, tag, create contacts and webhooks.
---

# Aircall CLI Skill

## Identity
- **Name**: cli-anything-aircall
- **Version**: 1.0.0
- **Entry Point**: `cli-anything-aircall`

## Prerequisites
- Python >= 3.10, `pip install -e aircall-harness`
- `AIRCALL_API_ID` and `AIRCALL_API_TOKEN` (Aircall Dashboard > Integrations & API)

## Read Commands
```bash
cli-anything-aircall --json status
cli-anything-aircall --json ping
cli-anything-aircall --json call list [--from UNIX] [--to UNIX] [--direction inbound|outbound] [--page N] [--per-page N]
cli-anything-aircall --json call get <id>
cli-anything-aircall --json call search [--phone-number +49...]
cli-anything-aircall --json number list
cli-anything-aircall --json user list
cli-anything-aircall --json contact list
cli-anything-aircall --json contact search --phone-number +49...
cli-anything-aircall --json webhook list
cli-anything-aircall                       # REPL
```

## Write Commands
```bash
cli-anything-aircall --json call dial --user-id ID --number-id ID --to +491701234567 --dry-run
cli-anything-aircall --json call comment <id> --text "..." -y
cli-anything-aircall --json call tag <id> --tag-id 1 --tag-id 2 -y
cli-anything-aircall --json contact create --first-name A --phone +49... --email a@b.de -y
cli-anything-aircall --json webhook create --url https://... --event call.ended -y
cli-anything-aircall --json webhook delete <id> -y
```

## Agent Guidance
- Put `--json` before the subcommand; parse stdout. Errors: exit 1 and `{"error": "..."}`.
- Write commands REQUIRE `--yes` in `--json` mode. Run `--dry-run` first to inspect the exact request.
- `call dial` places a real call: verify the E.164 target number with `--dry-run` before `--yes`.
- Credentials are never printed; `status` shows masked values only.
- HTTP 429 errors include `Retry-After` / `X-AircallApi-Reset` when provided; wait before retrying.
