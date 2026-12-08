# cli-anything-susi

Agent-native CLI harness for the **Susi** ElevenLabs Conversational AI agent
(default agent ID `agent_6001kmswk8etf5rrfknb32hamt1k`). Wraps the ElevenLabs Agents REST API
(`https://api.elevenlabs.io`) using only the Python standard library for HTTP.

## Install

```bash
cd agent-harness
pip install -e .
```

## Configure

```bash
export ELEVENLABS_API_KEY="..."        # or VITE_ELEVENLABS_API_KEY
export VITE_AGENT_ID="agent_..."       # optional, or AGENT_ID; defaults to Susi
```

## Commands

```bash
cli-anything-susi --json status                 # which env values are set (key masked)
cli-anything-susi agent info
cli-anything-susi conversation list --page-size 10
cli-anything-susi conversation get <conversation_id>
cli-anything-susi signed-url
cli-anything-susi                               # interactive REPL
```

Write commands (all support `--dry-run`, and need confirmation or `--yes`/`-y`; with `--json` and no `--yes`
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

Every command accepts the root-level `--json` flag. Errors are emitted as `{"error": "..."}` with exit code 1.

## Tests

```bash
pip install -e ".[dev]"
pytest cli_anything/susi/tests -v
```
