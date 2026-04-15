# Hydra - Build Spec

## What it does

A self-extending AI agent that starts with zero domain tools. When asked to do something it can't, it writes a new Python tool via LLM, validates it, hot-loads it, executes it, and persists it to disk. Over time the toolbox grows organically. All generated tools are also exposed via MCP server so other agents can use them.

## Stack

PydanticAI + MCP (FastMCP) + Anthropic API

## Architecture

```
hydra/
├── agent.py            # PydanticAI agent with 5 meta-tools
│                         (list_tools, create_tool, run_tool,
│                          view_tool_source, remove_tool)
├── tool_generator.py   # LLM call to write tool code + validation
├── tool_store.py       # Filesystem persistence + dynamic import
├── mcp_server.py       # FastMCP server exposing generated tools
├── cli.py              # Rich interactive REPL
└── generated_tools/    # .py files, one per tool, auto-populated
```

## Core loop

```
User request
  -> list_tools (check existing)
  -> create_tool if gap (LLM writes Python, validate, save, hot-load)
  -> run_tool (execute, return result)
```

## Key design decisions

- Each generated tool is a standalone .py file with a `run()` function
- Metadata extracted from module docstring + type hints
- Safety: compile() check, must have run(), blocked patterns (eval, exec, os.system)
- MCP server runs separately, loads tools from same directory
- PydanticAI deps injection for clean testability

## Current status

- Scaffolded and installable (`pip install -e .`)
- 12/12 tests passing
- REPL, MCP server, and library usage all functional
- No generated tools yet (that's the point - they emerge from usage)

## What to build next

1. **Async tool support** - generated tools that can use `async def run()`
2. **Tool versioning** - keep history, rollback broken tools
3. **Dependency installer** - if a tool needs `httpx` or `bs4`, auto-install via subprocess
4. **Retry with feedback** - if a generated tool fails at runtime, feed the error back to the LLM and regenerate
5. **Tool composition** - let one generated tool call another
6. **Better sandboxing** - run generated code in subprocess with timeout
7. **Web UI** - FastAPI dashboard showing tool inventory, execution logs, usage stats
8. **Tool tests** - auto-generate a test alongside each tool, run it before accepting
9. **Multi-model support** - let users pick which LLM generates tools (OpenAI, local models, etc.)
