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

Every command accepts the root-level `--json` flag. Errors are emitted as `{"error": "..."}` with exit code 1.

## Tests

```bash
pip install -e ".[dev]"
pytest cli_anything/susi/tests -v
```
