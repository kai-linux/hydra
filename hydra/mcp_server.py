"""MCP server that dynamically exposes Hydra's generated tools.

Run this to let other AI agents (Claude Desktop, Claude Code, etc.)
use all tools that Hydra has created.

Usage:
    python -m hydra.mcp_server                    # stdio mode (for Claude Desktop)
    python -m hydra.mcp_server --transport sse     # SSE mode (for remote clients)
"""

from __future__ import annotations

import argparse
import inspect
import json
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from hydra.tool_store import ToolStore

# Initialize the MCP server
mcp = FastMCP(
    "hydra-tools",
    description="Dynamically generated tools from the Hydra self-extending agent",
)

# Global store reference (set during startup)
_store: ToolStore | None = None


def _get_store() -> ToolStore:
    global _store
    if _store is None:
        _store = ToolStore()
        _store.load_all()
    return _store


@mcp.tool()
def list_hydra_tools() -> str:
    """List all tools that Hydra has generated."""
    store = _get_store()
    tools = store.list_tools()
    if not tools:
        return "No generated tools available."
    lines = []
    for t in tools:
        params = ", ".join(f"{k}: {v['type']}" for k, v in t.parameters.items())
        lines.append(f"- {t.name}({params}): {t.description}")
    return "\n".join(lines)


@mcp.tool()
def run_hydra_tool(tool_name: str, arguments: str = "{}") -> str:
    """Execute one of Hydra's generated tools.

    Args:
        tool_name: Name of the tool to run (see list_hydra_tools).
        arguments: JSON string of keyword arguments.
    """
    store = _get_store()
    tool = store.get_tool(tool_name)
    if tool is None:
        available = [t.name for t in store.list_tools()]
        return f"Tool '{tool_name}' not found. Available: {available}"

    try:
        kwargs = json.loads(arguments) if arguments else {}
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {e}"

    try:
        result = tool.fn(**kwargs)
        return str(result)
    except Exception as e:
        return f"Error: {type(e).__name__}: {e}"


@mcp.tool()
def get_tool_source(tool_name: str) -> str:
    """View the source code of a Hydra-generated tool.

    Args:
        tool_name: Name of the tool to inspect.
    """
    store = _get_store()
    tool = store.get_tool(tool_name)
    if tool is None:
        return f"Tool '{tool_name}' not found."
    return tool.source_code


@mcp.tool()
def reload_tools() -> str:
    """Reload all tools from disk (call after Hydra generates new tools)."""
    store = _get_store()
    loaded = store.load_all()
    return f"Reloaded {len(loaded)} tools: {list(loaded.keys())}"


def main():
    parser = argparse.ArgumentParser(description="Hydra MCP Server")
    parser.add_argument(
        "--tools-dir",
        type=str,
        default=None,
        help="Directory containing generated tools",
    )
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default="stdio",
        help="Transport mode (default: stdio)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for SSE transport (default: 8000)",
    )
    args = parser.parse_args()

    global _store
    _store = ToolStore(args.tools_dir)
    _store.load_all()

    tool_count = len(_store.loaded_tools)
    print(f"[hydra-mcp] Loaded {tool_count} tools from {_store.tools_dir}")

    if args.transport == "sse":
        mcp.run(transport="sse")
    else:
        mcp.run()


if __name__ == "__main__":
    main()
