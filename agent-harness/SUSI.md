# SUSI - Architecture & Design

`cli-anything-susi` wraps the ElevenLabs Agents REST API for the Susi agent. No GUI/software backend:
the "backend" is `utils/susi_backend.py` (stdlib `urllib`, header `xi-api-key`).

```
cli-anything-susi [--json]
├── status                         env values set (key masked)
├── agent info                     GET /v1/convai/agents/{agent_id}
├── conversation list              GET /v1/convai/conversations?agent_id=
├── conversation get <id>          GET /v1/convai/conversations/{id}
├── signed-url                     GET /v1/convai/conversation/get-signed-url?agent_id=
└── repl                           default when no subcommand
```

Layout follows CLI-Anything: PEP 420 namespace `cli_anything/` (no `__init__.py`), `cli_anything/susi/`
with `susi_cli.py`, `core/`, `utils/` (incl. `repl_skin.py`), `skills/SKILL.md`, `tests/`.
