# TEST.md - Susi CLI Harness Test Plan & Results

## Test Inventory

| File | Tests | API calls |
|------|-------|-----------|
| `test_core.py` | 59 | None (urllib is mocked; no key needed) |
| `test_full_e2e.py` | not provided | would require a real `ELEVENLABS_API_KEY` |

## Unit Test Plan (`test_core.py`)

- **TestBackend**: secret masking, agent-id resolution (default / `AGENT_ID` / `VITE_AGENT_ID` / override),
  API key lookup (`ELEVENLABS_API_KEY`, `VITE_ELEVENLABS_API_KEY`), `xi-api-key` header and query building,
  HTTP and network error mapping.
- **TestCore**: URLs for agent info, conversation list/get, signed-url; `status` never leaks the key.
- **TestCLI** (Click `CliRunner`): `--help`, `--json` and human output for every command, error JSON and exit code 1.
- **TestCLISubprocess**: installed `cli-anything-susi` via `_resolve_cli` (`--help`, `--json status`).

- **TestWriteBackend**: POST/PATCH/DELETE with JSON body, unsupported method, legacy GET signature.
- **TestAgentUpdate**: nested body construction, no-option error, dry-run (no HTTP, no key), key never printed,
  `--json` without `--yes` refused, interactive decline, backup then PATCH, `--no-backup`, `--prompt-file`.
- **TestBackupRestore**: backup file written (explicit and default name), restore body, confirmation rules.
- **TestOutboundCall**: E.164 validation, dry-run body, confirmation shows number, POST on `--yes`.
- **TestPhoneAndTests**: phone list, test list, test run (explicit ids, attached default, none attached, confirmation).

## E2E Plan (not automated)

Against the live API with a real key: `agent info`, `conversation list`, `conversation get <id>`, `signed-url`.

## Results

`pytest cli_anything/susi/tests -v` -> 59 passed.
