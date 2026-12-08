# TEST.md - Aircall CLI Harness Test Plan & Results

## Test Inventory

| File | Tests | API calls |
|------|-------|-----------|
| `test_core.py` | 78 | None (urllib mocked, fake credentials) |
| `test_full_e2e.py` | not provided | would need real Aircall credentials |

## Unit Test Plan (`test_core.py`)

- **TestBackend**: Basic auth header = base64(id:token), masking, missing credentials, JSON body/method, repeated
  query params, HTTP 429 message with Retry-After / X-AircallApi-Reset, other HTTP and network errors.
- **TestRead**: URL/params for ping, call list/get/search, number/user/contact/webhook list, contact search, E.164 on search.
- **TestStatus**: masked output, credentials never leak (human and JSON).
- **TestWrite**: body construction, E.164 validation, dry-run (no HTTP, no credentials printed), `--json` without
  `--yes` refused, interactive decline, confirmation shows target number, `--yes` executes, for dial, comment, tag,
  contact create, webhook create/delete.
- **TestCLISubprocess**: installed `cli-anything-aircall` (`--help`, `--json status`).

## Results

`pytest cli_anything/aircall/tests -v` -> 78 passed.
