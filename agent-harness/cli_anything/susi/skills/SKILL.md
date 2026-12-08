---
name: "cli-anything-susi"
description: >-
  Agent-native CLI for inspecting the Susi ElevenLabs Conversational AI agent: config, conversations, signed URLs.
---

# Susi CLI Skill

## Identity
- **Name**: cli-anything-susi
- **Version**: 1.0.0
- **Entry Point**: `cli-anything-susi`

## Prerequisites
- Python >= 3.10, `pip install -e agent-harness`
- `ELEVENLABS_API_KEY` (or `VITE_ELEVENLABS_API_KEY`); optional `VITE_AGENT_ID` / `AGENT_ID`
  (default `agent_6001kmswk8etf5rrfknb32hamt1k`)

## Commands
```bash
cli-anything-susi --json status                     # env check, key masked
cli-anything-susi --json agent info [--agent-id ID]
cli-anything-susi --json conversation list [--agent-id ID] [--page-size N] [--cursor C]
cli-anything-susi --json conversation get <conversation_id>
cli-anything-susi --json signed-url [--agent-id ID]

cli-anything-susi                                   # REPL
```

## Write Commands (all support `--dry-run`, and need confirmation or `--yes`/`-y`; with `--json` and no `--yes`
they fail with `{"error": "confirmation required, pass --yes"}`, exit 1):

```bash
cli-anything-susi agent update [--name N] [--prompt T | --prompt-file F] [--first-message T] [--language de] [--voice-id ID] [--llm M] [--no-backup] [--dry-run] [-y]
cli-anything-susi agent backup [-o FILE]
cli-anything-susi agent restore FILE [--dry-run] [-y]
cli-anything-susi call outbound --to +491701234567 --phone-number-id ID [--dry-run] [-y]
cli-anything-susi phone list                      # read-only, finds the phone-number-id
cli-anything-susi test list
cli-anything-susi test run [--test-id ID ...] [--dry-run] [-y]   # default: all tests attached to the agent
```

`agent update` saves a backup of the current config to `susi-agent-backup-<timestamp>.json` (current directory)
before patching unless `--no-backup`. `--dry-run` prints method, URL and JSON body and sends nothing (the API key is never printed).


## Agent Guidance
- Always pass `--json` (before the subcommand) and parse stdout.
- On failure the exit code is 1 and stdout is `{"error": "..."}`.
- The API key is never printed; `status` shows only a masked value.
- `status`, `agent info/backup`, `conversation *`, `signed-url`, `phone list`, `test list` are read-only (backup writes a local file).
- Write commands (`agent update/restore`, `call outbound`, `test run`) REQUIRE `--yes` in `--json` mode; use `--dry-run` first to inspect the exact request.
- `call outbound` places a real phone call: verify the number (E.164) with `--dry-run` before using `--yes`.
