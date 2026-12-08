"""susi_cli.py - CLI harness for the Susi ElevenLabs Conversational AI agent.

Usage:
    cli-anything-susi --json status
    cli-anything-susi agent info
    cli-anything-susi conversation list --page-size 10
    cli-anything-susi conversation get <conversation_id>
    cli-anything-susi signed-url
    cli-anything-susi            # interactive REPL
"""

from __future__ import annotations

import functools
import json
import sys
from typing import Any

import click

from cli_anything.susi.core import agent as core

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
    """CLI harness for the Susi ElevenLabs Conversational AI agent.

    Run without a subcommand to enter the interactive REPL.
    Set ELEVENLABS_API_KEY (or VITE_ELEVENLABS_API_KEY) in your environment.
    """
    global _json_output
    _json_output = use_json
    ctx.ensure_object(dict)
    if ctx.invoked_subcommand is None:
        ctx.invoke(repl)


@cli.command("status")
@_handle_errors
def status_cmd() -> None:
    """Show which configuration values are set (API key is masked)."""
    _out(core.status())


@cli.group("agent")
def agent_group() -> None:
    """Agent configuration commands."""


@agent_group.command("info")
@click.option("--agent-id", default=None, help="Override the agent ID.")
@_handle_errors
def agent_info_cmd(agent_id: str | None) -> None:
    """Show the agent configuration (GET /v1/convai/agents/{id})."""
    _out(core.agent_info(agent_id))


@cli.group("conversation")
def conversation_group() -> None:
    """Conversation history commands."""


@conversation_group.command("list")
@click.option("--agent-id", default=None, help="Override the agent ID.")
@click.option("--page-size", default=30, show_default=True, type=click.IntRange(1, 100))
@click.option("--cursor", default=None, help="Pagination cursor from a previous call.")
@_handle_errors
def conversation_list_cmd(agent_id: str | None, page_size: int, cursor: str | None) -> None:
    """List conversations of the agent."""
    _out(core.list_conversations(agent_id, page_size, cursor))


@conversation_group.command("get")
@click.argument("conversation_id")
@_handle_errors
def conversation_get_cmd(conversation_id: str) -> None:
    """Get one conversation including its transcript."""
    _out(core.get_conversation(conversation_id))


@cli.command("signed-url")
@click.option("--agent-id", default=None, help="Override the agent ID.")
@_handle_errors
def signed_url_cmd(agent_id: str | None) -> None:
    """Get a short-lived signed WebSocket URL to start a conversation."""
    _out(core.signed_url(agent_id))



# ---------------------------------------------------------------------------
# Write commands (all support --dry-run and require confirmation / --yes)
# ---------------------------------------------------------------------------

def _write_options(fn):
    fn = click.option("--yes", "-y", is_flag=True, help="Skip the confirmation prompt.")(fn)
    fn = click.option("--dry-run", is_flag=True,
                      help="Print method, URL and body; send nothing.")(fn)
    return fn


def _run_write(p: dict, summary: str, dry_run: bool, yes: bool, before=None) -> None:
    """Dry-run / confirm / execute a write plan."""
    view = {"method": p["method"], "url": core.plan_url(p), "body": p["body"]}
    if dry_run:
        if _json_output:
            _out({"dry_run": True, **view})
        else:
            click.echo(f"[dry-run] {summary}")
            click.echo(f"{view['method']} {view['url']}")
            click.echo(json.dumps(view["body"], indent=2, ensure_ascii=False))
        return
    if not yes:
        if _json_output:
            _err("confirmation required, pass --yes")
            sys.exit(1)
        click.echo(f"{view['method']} {view['url']}")
        click.echo(json.dumps(view["body"], indent=2, ensure_ascii=False))
        if not click.confirm(f"{summary} - proceed?", default=False):
            click.echo("Aborted.", err=True)
            sys.exit(1)
    extra = before() if before else {}
    result = core.execute(p)
    _out({**extra, "result": result} if extra else result)


@agent_group.command("update")
@click.option("--agent-id", default=None, help="Override the agent ID.")
@click.option("--name", default=None, help="New agent name.")
@click.option("--prompt", default=None, help="New system prompt text.")
@click.option("--prompt-file", type=click.Path(exists=True, dir_okay=False), default=None,
              help="Read the system prompt from this file.")
@click.option("--first-message", default=None, help="New first message.")
@click.option("--language", default=None, help="Language code, e.g. de.")
@click.option("--voice-id", default=None, help="TTS voice ID.")
@click.option("--llm", default=None, help="LLM model name.")
@click.option("--no-backup", is_flag=True, help="Do not save the current config before patching.")
@_write_options
@_handle_errors
def agent_update_cmd(agent_id, name, prompt, prompt_file, first_message, language,
                     voice_id, llm, no_backup, dry_run, yes):
    """Update the agent (PATCH /v1/convai/agents/{id}); backs up the current config first."""
    if prompt and prompt_file:
        raise RuntimeError("Use either --prompt or --prompt-file, not both.")
    if prompt_file:
        with open(prompt_file, encoding="utf-8") as fh:
            prompt = fh.read()
    p = core.plan_update(agent_id, name=name, prompt=prompt, first_message=first_message,
                         language=language, voice_id=voice_id, llm=llm)

    def _backup():
        if no_backup:
            return {}
        return {"backup_file": core.backup(agent_id)["file"]}

    _run_write(p, "Update agent", dry_run, yes, before=_backup)


@agent_group.command("backup")
@click.option("--agent-id", default=None, help="Override the agent ID.")
@click.option("--output", "-o", default=None, help="Output file (default susi-agent-backup-<timestamp>.json).")
@_handle_errors
def agent_backup_cmd(agent_id, output):
    """Save the full agent configuration to a JSON file."""
    _out(core.backup(agent_id, output))


@agent_group.command("restore")
@click.argument("file", type=click.Path(exists=True, dir_okay=False))
@click.option("--agent-id", default=None, help="Override the agent ID.")
@_write_options
@_handle_errors
def agent_restore_cmd(file, agent_id, dry_run, yes):
    """Restore conversation_config/platform_settings/name from a backup FILE."""
    _run_write(core.plan_restore(file, agent_id), f"Restore agent from {file}", dry_run, yes)


@cli.group("call")
def call_group() -> None:
    """Phone call commands."""


@call_group.command("outbound")
@click.option("--to", required=True, help="Target number in E.164 format, e.g. +491701234567.")
@click.option("--phone-number-id", required=True, help="Agent phone number ID (see `phone list`).")
@click.option("--agent-id", default=None, help="Override the agent ID.")
@_write_options
@_handle_errors
def call_outbound_cmd(to, phone_number_id, agent_id, dry_run, yes):
    """Start an outbound call (POST /v1/convai/twilio/outbound-call)."""
    p = core.plan_outbound(to, phone_number_id, agent_id)
    _run_write(p, f"Place outbound call to {to}", dry_run, yes)


@cli.group("phone")
def phone_group() -> None:
    """Phone number commands."""


@phone_group.command("list")
@_handle_errors
def phone_list_cmd() -> None:
    """List phone numbers (GET /v1/convai/phone-numbers)."""
    _out(core.list_phone_numbers())


@cli.group("test")
def test_group() -> None:
    """Agent test commands."""


@test_group.command("list")
@_handle_errors
def test_list_cmd() -> None:
    """List agent tests (GET /v1/convai/agent-testing)."""
    _out(core.list_tests())


@test_group.command("run")
@click.option("--agent-id", default=None, help="Override the agent ID.")
@click.option("--test-id", "test_ids", multiple=True, help="Test ID (repeatable). Default: all attached tests.")
@_write_options
@_handle_errors
def test_run_cmd(agent_id, test_ids, dry_run, yes):
    """Run tests against the agent (POST /v1/convai/agents/{id}/run-tests)."""
    p = core.plan_run_tests(agent_id, test_ids)
    _run_write(p, f"Run {len(p['body']['tests'])} test(s)", dry_run, yes)


@cli.command("repl")
def repl() -> None:
    """Start the interactive REPL (default when no subcommand is given)."""
    import shlex

    from cli_anything.susi.utils.repl_skin import ReplSkin

    skin = ReplSkin(software="susi", version="1.0.0")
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
