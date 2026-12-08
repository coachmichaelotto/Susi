# cli-anything-aircall

Agent-native CLI harness for the [Aircall](https://aircall.io) telephony REST API
(`https://api.aircall.io`, HTTP Basic auth, Python stdlib `urllib` only).

## Install

```bash
cd aircall-harness
pip install -e .
```

## Configure

API ID and token come from the Aircall Dashboard > Integrations & API.

```bash
export AIRCALL_API_ID="..."
export AIRCALL_API_TOKEN="..."
```

## Read commands

```bash
cli-anything-aircall --json status            # which credentials are set (masked)
cli-anything-aircall ping
cli-anything-aircall call list [--from UNIX --to UNIX --direction inbound|outbound --order asc|desc --page N --per-page N]
cli-anything-aircall call get ID
cli-anything-aircall call search [--phone-number +49... --from --to --direction]
cli-anything-aircall number list | user list | webhook list
cli-anything-aircall contact list
cli-anything-aircall contact search [--phone-number +49... | --email ...]
cli-anything-aircall                          # interactive REPL
```

## Write commands

All support `--dry-run` (prints method, URL and JSON body, sends nothing, never shows credentials) and ask for
confirmation unless `-y/--yes`. With `--json` and no `--yes` they fail with
`{"error": "confirmation required, pass --yes"}` (exit 1).

```bash
cli-anything-aircall call dial --user-id ID --number-id ID --to +491701234567
cli-anything-aircall call comment ID --text "..."
cli-anything-aircall call tag ID --tag-id 1 --tag-id 2
cli-anything-aircall contact create --first-name A --last-name B --company C --phone +49... --email a@b.de
cli-anything-aircall webhook create --url https://example.com/hook --event call.ended
cli-anything-aircall webhook delete ID
```

On HTTP 429 the error includes `Retry-After` / `X-AircallApi-Reset` when the API sends them.

## Tests

```bash
pip install -e ".[dev]" && pytest cli_anything/aircall/tests -v
```
