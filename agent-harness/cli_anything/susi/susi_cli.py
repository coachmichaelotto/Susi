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
