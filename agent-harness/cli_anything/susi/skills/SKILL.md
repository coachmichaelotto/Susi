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

## Agent Guidance
- Always pass `--json` (before the subcommand) and parse stdout.
- On failure the exit code is 1 and stdout is `{"error": "..."}`.
- The API key is never printed; `status` shows only a masked value.
- All commands are read-only.
