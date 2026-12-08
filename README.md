# Susi - ElevenLabs Conversational AI Agent

Susi Bestandskunden is a conversational AI agent powered by ElevenLabs.

**Agent ID:** `agent_6001kmswk8etf5rrfknb32hamt1k`

## Integration Methods

This repository contains implementations for multiple integration approaches:

1. **React SDK** - Web applications with WebRTC support
2. **React Native SDK** - Mobile applications
3. **Embeddable Widget** - Drop-in HTML component
4. **Python SDK** - Backend and CLI applications
5. **Direct WebSocket** - Custom implementations
6. **WebRTC** - Low-latency production deployments

## Quick Start

### React Web Integration

```bash
npm install
npm run dev
```

### Environment Setup

Create a `.env` file with your ElevenLabs API key:

```
VITE_ELEVENLABS_API_KEY=your_api_key_here
VITE_AGENT_ID=agent_6001kmswk8etf5rrfknb32hamt1k
```

## Agent-CLI (CLI-Anything)

Unter `agent-harness/` liegt `cli-anything-susi`, ein agent-natives CLI (nach den Konventionen von
[HKUDS/CLI-Anything](https://github.com/HKUDS/CLI-Anything)) fuer die ElevenLabs-Agents-REST-API.

```bash
cd agent-harness
pip install -e .
export ELEVENLABS_API_KEY=...   # oder VITE_ELEVENLABS_API_KEY; Agent-ID via VITE_AGENT_ID / AGENT_ID (Default: Susi)

cli-anything-susi --json status              # gesetzte Env-Werte (API-Key maskiert)
cli-anything-susi agent info                 # Agent-Konfiguration
cli-anything-susi conversation list          # Gespraeche auflisten
cli-anything-susi conversation get <id>      # einzelnes Gespraech
cli-anything-susi signed-url                 # Signed URL fuer eine Session
cli-anything-susi agent update --first-message "Hallo" --dry-run   # Schreibbefehl, erst Trockenlauf
cli-anything-susi agent backup -o backup.json
cli-anything-susi agent restore backup.json
cli-anything-susi phone list                 # phone-number-id finden
cli-anything-susi call outbound --to +491701234567 --phone-number-id ID
cli-anything-susi test list
cli-anything-susi test run [--test-id ID ...]
cli-anything-susi                            # interaktive REPL
```

Jeder Befehl unterstuetzt `--json`. Schreibende Befehle (`agent update`, `agent restore`, `call outbound`, `test run`) kennen `--dry-run` (zeigt Methode, URL und Body, sendet nichts) und fragen vor dem Senden nach; mit `--json` ist `--yes` Pflicht. `agent update` legt vorher automatisch ein Backup an (`--no-backup` zum Abschalten). Tests (ohne Netzwerk): `pip install -e ".[dev]" && pytest cli_anything/susi/tests`.

## Documentation

- [Full Documentation](https://elevenlabs.io/docs/eleven-agents)
- [API Reference](https://elevenlabs.io/docs/api-reference/introduction)
- [Agents API](https://elevenlabs.io/docs/api-reference/agents/get)
- [Conversations API](https://elevenlabs.io/docs/api-reference/conversations/get)

## Project Structure

```
.
├── src/
│   ├── components/
│   │   └── SusiAgent.jsx
│   ├── App.jsx
│   └── main.jsx
├── agent-harness/        # cli-anything-susi
├── public/
├── package.json
├── vite.config.js
└── README.md
```

## License

MIT
