"""Hydra CLI: interactive REPL for the self-extending agent."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.theme import Theme

from hydra.agent import create_hydra_agent

console = Console(
    theme=Theme(
        {
            "info": "cyan",
            "warning": "yellow",
            "error": "red bold",
            "hydra": "green bold",
        }
    )
)

BANNER = r"""
  _    _           _
 | |  | |         | |
 | |__| |_   _  __| |_ __ __ _
 |  __  | | | |/ _` | '__/ _` |
 | |  | | |_| | (_| | | | (_| |
 |_|  |_|\__, |\__,_|_|  \__,_|
          __/ |
         |___/

 The Self-Extending Agent
"""


@click.group(invoke_without_command=True)
@click.option("--tools-dir", default=None, help="Directory for generated tools")
@click.option(
    "--model",
    default="anthropic:claude-sonnet-4-20250514",
    help="LLM model to use",
)
@click.pass_context
def main(ctx, tools_dir, model):
    """Hydra - A self-extending AI agent that writes its own tools."""
    if ctx.invoked_subcommand is None:
        asyncio.run(repl(tools_dir=tools_dir, model=model))


@main.command()
@click.option("--tools-dir", default=None)
def list_tools(tools_dir):
    """List all generated tools."""
    from hydra.tool_store import ToolStore

    store = ToolStore(tools_dir)
    store.load_all()
    tools = store.list_tools()

    if not tools:
        console.print("[warning]No tools generated yet.[/warning]")
        return

    for t in tools:
        params = ", ".join(f"{k}: {v['type']}" for k, v in t.parameters.items())
        console.print(f"  [hydra]{t.name}[/hydra]({params})")
        console.print(f"    {t.description}")
        console.print()


@main.command()
@click.option("--tools-dir", default=None)
@click.option("--transport", type=click.Choice(["stdio", "sse"]), default="stdio")
@click.option("--port", default=8000)
def serve(tools_dir, transport, port):
    """Start the MCP server to expose generated tools."""
    from hydra.mcp_server import main as mcp_main

    sys.argv = ["hydra-mcp"]
    if tools_dir:
        sys.argv.extend(["--tools-dir", tools_dir])
    sys.argv.extend(["--transport", transport])
    if transport == "sse":
        sys.argv.extend(["--port", str(port)])
    mcp_main()


async def repl(tools_dir: str | None = None, model: str = "anthropic:claude-sonnet-4-20250514"):
    """Interactive REPL for chatting with Hydra."""
    console.print(Panel(BANNER, style="hydra", expand=False))
    console.print("[info]Type your requests. Hydra will create tools as needed.[/info]")
    console.print("[info]Commands: /tools, /clear, /quit[/info]\n")

    agent, deps = create_hydra_agent(tools_dir=tools_dir, model=model)
    tool_count = len(deps.tool_store.loaded_tools)
    if tool_count:
        console.print(f"[info]Loaded {tool_count} existing tool(s).[/info]\n")

    message_history = []

    while True:
        try:
            user_input = console.input("[bold cyan]you>[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[info]Goodbye![/info]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("/quit", "/exit", "/q"):
            console.print("[info]Goodbye![/info]")
            break

        if user_input.lower() == "/tools":
            tools = deps.tool_store.list_tools()
            if not tools:
                console.print("[warning]No tools yet.[/warning]")
            for t in tools:
                console.print(f"  [hydra]{t.name}[/hydra]: {t.description}")
            console.print()
            continue

        if user_input.lower() == "/clear":
            message_history.clear()
            console.print("[info]Conversation cleared.[/info]\n")
            continue

        try:
            with console.status("[hydra]Hydra is thinking...[/hydra]"):
                result = await agent.run(
                    user_input,
                    deps=deps,
                    message_history=message_history,
                )

            # Update history for multi-turn
            message_history = result.all_messages()

            console.print()
            console.print(Panel(Markdown(result.output), title="hydra", style="green"))
            console.print()

        except KeyboardInterrupt:
            console.print("\n[warning]Interrupted.[/warning]\n")
        except Exception as e:
            console.print(f"\n[error]Error: {e}[/error]\n")


if __name__ == "__main__":
    main()
