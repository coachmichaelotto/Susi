"""aircall_cli.py - CLI harness for the Aircall telephony REST API.

Usage:
    cli-anything-aircall --json status
    cli-anything-aircall ping
    cli-anything-aircall call list --direction inbound
    cli-anything-aircall call dial --user-id 1 --number-id 2 --to +491701234567 --dry-run
    cli-anything-aircall            # interactive REPL
"""

from __future__ import annotations

import functools
import json
import sys
from typing import Any

import click

from cli_anything.aircall.core import api as core

_json_output: bool = False


def _out(data: Any) -> None:
    if _json_output:
        click.echo(json.dumps(data, indent=2, default=str, ensure_ascii=False))
    else:
        _pretty(data)


def _pretty(data: Any, indent: int = 0) -> None:
    pad = "  " * indent
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                click.echo(f"{pad}{k}:")
                _pretty(v, indent + 1)
            else:
                click.echo(f"{pad}{k}: {v}")
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, (dict, list)):
                click.echo(f"{pad}-")
                _pretty(item, indent + 1)
            else:
                click.echo(f"{pad}- {item}")
    else:
        click.echo(f"{pad}{data}")


def _err(msg: str) -> None:
    if _json_output:
        click.echo(json.dumps({"error": msg}))
    else:
        click.echo(f"Error: {msg}", err=True)


def _handle_errors(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except RuntimeError as exc:
            _err(str(exc))
            sys.exit(1)
        except Exception as exc:  # noqa: BLE001
            _err(f"Unexpected error: {exc}")
            sys.exit(1)

    return wrapper


@click.group(invoke_without_command=True)
@click.option("--json", "use_json", is_flag=True, help="Emit machine-readable JSON output.")
@click.pass_context
def cli(ctx: click.Context, use_json: bool) -> None:
    """CLI harness for the Aircall telephony REST API.

    Run without a subcommand to enter the interactive REPL.
    Set AIRCALL_API_ID and AIRCALL_API_TOKEN (Aircall Dashboard > Integrations & API).
    """
    global _json_output
    _json_output = use_json
    ctx.ensure_object(dict)
    if ctx.invoked_subcommand is None:
        ctx.invoke(repl)


def _page_options(fn):
    fn = click.option("--per-page", type=click.IntRange(1, 50), default=None, help="Items per page (max 50).")(fn)
    fn = click.option("--page", type=click.IntRange(1), default=None, help="Page number.")(fn)
    return fn


def _write_options(fn):
    fn = click.option("--yes", "-y", is_flag=True, help="Skip the confirmation prompt.")(fn)
    fn = click.option("--dry-run", is_flag=True, help="Print method, URL and body; send nothing.")(fn)
    return fn


def _run_write(p: dict, summary: str, dry_run: bool, yes: bool) -> None:
    """Dry-run / confirm / execute a write plan. Credentials are never printed."""
    view = {"method": p["method"], "url": core.plan_url(p), "body": p["body"]}
    if dry_run:
        if _json_output:
            _out({"dry_run": True, **view})
        else:
            click.echo(f"[dry-run] {summary}")
            click.echo(f"{view['method']} {view['url']}")
            if view["body"] is not None:
                click.echo(json.dumps(view["body"], indent=2, ensure_ascii=False))
        return
    if not yes:
        if _json_output:
            _err("confirmation required, pass --yes")
            sys.exit(1)
        click.echo(f"{view['method']} {view['url']}")
        if view["body"] is not None:
            click.echo(json.dumps(view["body"], indent=2, ensure_ascii=False))
        if not click.confirm(f"{summary} - proceed?", default=False):
            click.echo("Aborted.", err=True)
            sys.exit(1)
    _out(core.execute(p))


@cli.command("status")
@_handle_errors
def status_cmd() -> None:
    """Show which credentials are set (values are masked)."""
    _out(core.status())


@cli.command("ping")
@_handle_errors
def ping_cmd() -> None:
    """Check API connectivity and credentials (GET /v1/ping)."""
    _out(core.ping())


# ---- call -----------------------------------------------------------------

@cli.group("call")
def call_group() -> None:
    """Call commands."""


@call_group.command("list")
@click.option("--from", "from_", type=int, default=None, help="Start, UNIX timestamp.")
@click.option("--to", "to", type=int, default=None, help="End, UNIX timestamp.")
@click.option("--direction", type=click.Choice(["inbound", "outbound"]), default=None)
@click.option("--order", type=click.Choice(["asc", "desc"]), default=None)
@_page_options
@_handle_errors
def call_list_cmd(from_, to, direction, order, page, per_page):
    """List calls (GET /v1/calls)."""
    _out(core.list_calls(from_, to, direction, page, per_page, order))


@call_group.command("get")
@click.argument("call_id")
@_handle_errors
def call_get_cmd(call_id):
    """Get one call (GET /v1/calls/{id})."""
    _out(core.get_call(call_id))


@call_group.command("search")
@click.option("--phone-number", default=None, help="Filter by phone number (E.164).")
@click.option("--from", "from_", type=int, default=None, help="Start, UNIX timestamp.")
@click.option("--to", "to", type=int, default=None, help="End, UNIX timestamp.")
@click.option("--direction", type=click.Choice(["inbound", "outbound"]), default=None)
@_page_options
@_handle_errors
def call_search_cmd(phone_number, from_, to, direction, page, per_page):
    """Search calls (GET /v1/calls/search)."""
    _out(core.search_calls(phone_number, from_, to, direction, page, per_page))


@call_group.command("dial")
@click.option("--user-id", required=True, help="Aircall user who places the call.")
@click.option("--number-id", required=True, help="Aircall number ID used as caller line.")
@click.option("--to", "to", required=True, help="Target number in E.164 format.")
@_write_options
@_handle_errors
def call_dial_cmd(user_id, number_id, to, dry_run, yes):
    """Start an outbound call for a user (POST /v1/users/{id}/calls)."""
    _run_write(core.plan_dial(user_id, number_id, to), f"Dial {to} as user {user_id}", dry_run, yes)


@call_group.command("comment")
@click.argument("call_id")
@click.option("--text", required=True, help="Comment text.")
@_write_options
@_handle_errors
def call_comment_cmd(call_id, text, dry_run, yes):
    """Add a comment to a call (POST /v1/calls/{id}/comments)."""
    _run_write(core.plan_comment(call_id, text), f"Comment on call {call_id}", dry_run, yes)


@call_group.command("tag")
@click.argument("call_id")
@click.option("--tag-id", "tag_ids", type=int, multiple=True, help="Tag ID (repeatable).")
@_write_options
@_handle_errors
def call_tag_cmd(call_id, tag_ids, dry_run, yes):
    """Tag a call (POST /v1/calls/{id}/tags)."""
    _run_write(core.plan_tag(call_id, tag_ids), f"Tag call {call_id}", dry_run, yes)


# ---- number / user / contact / webhook ---------------------------------------

@cli.group("number")
def number_group() -> None:
    """Aircall number commands."""


@number_group.command("list")
@_page_options
@_handle_errors
def number_list_cmd(page, per_page):
    """List numbers (GET /v1/numbers)."""
    _out(core.list_numbers(page, per_page))


@cli.group("user")
def user_group() -> None:
    """Aircall user commands."""


@user_group.command("list")
@_page_options
@_handle_errors
def user_list_cmd(page, per_page):
    """List users (GET /v1/users)."""
    _out(core.list_users(page, per_page))


@cli.group("contact")
def contact_group() -> None:
    """Contact commands."""


@contact_group.command("list")
@_page_options
@_handle_errors
def contact_list_cmd(page, per_page):
    """List contacts (GET /v1/contacts)."""
    _out(core.list_contacts(page, per_page))


@contact_group.command("search")
@click.option("--phone-number", default=None, help="Phone number (E.164).")
@click.option("--email", default=None, help="E-mail address.")
@_page_options
@_handle_errors
def contact_search_cmd(phone_number, email, page, per_page):
    """Search contacts (GET /v1/contacts/search)."""
    _out(core.search_contacts(phone_number, email, page, per_page))


@contact_group.command("create")
@click.option("--first-name", default=None)
@click.option("--last-name", default=None)
@click.option("--company", default=None, help="Company name.")
@click.option("--phone", "phones", multiple=True, help="Phone number in E.164 (repeatable).")
@click.option("--email", "emails", multiple=True, help="E-mail address (repeatable).")
@_write_options
@_handle_errors
def contact_create_cmd(first_name, last_name, company, phones, emails, dry_run, yes):
    """Create a contact (POST /v1/contacts)."""
    p = core.plan_contact_create(first_name, last_name, company, phones, emails)
    _run_write(p, "Create contact", dry_run, yes)


@cli.group("webhook")
def webhook_group() -> None:
    """Webhook commands."""


@webhook_group.command("list")
@_handle_errors
def webhook_list_cmd():
    """List webhooks (GET /v1/webhooks)."""
    _out(core.list_webhooks())


@webhook_group.command("create")
@click.option("--url", required=True, help="Target URL receiving events.")
@click.option("--event", "events", multiple=True, help="Event name, e.g. call.ended (repeatable).")
@_write_options
@_handle_errors
def webhook_create_cmd(url, events, dry_run, yes):
    """Create a webhook (POST /v1/webhooks)."""
    _run_write(core.plan_webhook_create(url, events), f"Create webhook for {url}", dry_run, yes)


@webhook_group.command("delete")
@click.argument("webhook_id")
@_write_options
@_handle_errors
def webhook_delete_cmd(webhook_id, dry_run, yes):
    """Delete a webhook (DELETE /v1/webhooks/{id})."""
    _run_write(core.plan_webhook_delete(webhook_id), f"Delete webhook {webhook_id}", dry_run, yes)


@cli.command("repl")
def repl() -> None:
    """Start the interactive REPL (default when no subcommand is given)."""
    import shlex

    from cli_anything.aircall.utils.repl_skin import ReplSkin

    skin = ReplSkin(software="aircall", version="1.0.0")
    skin.print_banner()
    pt_session = skin.create_prompt_session()

    while True:
        try:
            line = skin.get_input(pt_session).strip()
        except (KeyboardInterrupt, EOFError):
            skin.print_goodbye()
            break
        if not line:
            continue
        if line.lower() in ("exit", "quit", "q"):
            skin.print_goodbye()
            break
        try:
            cli.main(args=shlex.split(line), standalone_mode=False)
        except SystemExit:
            pass
        except Exception as exc:  # noqa: BLE001
            _err(str(exc))


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
