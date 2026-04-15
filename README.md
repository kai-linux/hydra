# Hydra

**A self-extending AI agent that writes its own tools at runtime.**

[![CI](https://github.com/kai-linux/hydra/actions/workflows/ci.yml/badge.svg)](https://github.com/kai-linux/hydra/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE)
[![Built with PydanticAI](https://img.shields.io/badge/built%20with-PydanticAI-2b6cb0.svg)](https://ai.pydantic.dev/)
[![MCP](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-6b46c1.svg)](https://modelcontextprotocol.io/)

Hydra ships with a handful of seed tools and grows from there. Ask it to do something its toolbox doesn't cover, and it writes the tool, validates it, hot-loads it, runs it, and keeps it for next time. Over months of use, the toolbox becomes a reflection of how you work.

<!-- TODO: asciinema / GIF of the ask → generate → run → reuse loop -->

## The loop

```
User request
    │
    ▼
┌──────────────────────────────────┐
│  Is there already a tool for it? │──── yes ──►  run_tool  ──►  response
└──────────────┬───────────────────┘
               │ no
               ▼
┌──────────────────────────────────┐
│  create_tool                     │
│    - LLM writes Python           │
│    - validate + save to disk     │
│    - hot-load into registry      │
└──────────────┬───────────────────┘
               │
               ▼
           run_tool  ──►  response
```

## Example session

```
you> Get me the top 3 Hacker News stories.
hydra> (scrape_hacker_news already exists — running it)
       1. [159] Fixing a 20-year-old bug in Enlightenment E16
          https://iczelia.net/posts/e16-20-year-old-bug/
       ...

you> Now translate the first headline to German.
hydra> I don't have a translate tool yet. Creating translate_text ...
       > Tool created and loaded.
       "Einen 20 Jahre alten Bug in Enlightenment E16 beheben"

you> Translate the next headline too.
hydra> (translate_text already exists — running it)
       ...
```

## Quick start

```bash
git clone https://github.com/kai-linux/hydra.git
cd hydra
pip install -e .

export ANTHROPIC_API_KEY="sk-ant-..."
hydra
```

On first run Hydra copies a small set of seed tools (`fetch_webpage`, `wiki_summary`, `currency_convert`, `scrape_hacker_news`, `hash_text`, `url_unshorten`) into `~/.hydra/tools/` so the REPL is useful immediately. From there, every new tool the agent writes lands in the same directory.

## Usage

### Interactive REPL

```bash
hydra
```

REPL commands:
- `/tools` — list all loaded tools
- `/clear` — clear conversation history
- `/quit` — exit

### As a library

```python
import asyncio
from hydra.agent import create_hydra_agent

async def main():
    agent, deps = create_hydra_agent()

    result = await agent.run(
        "Convert 100 USD to EUR using current rates",
        deps=deps,
    )
    print(result.output)

    # Follow-up in the same session reuses the tool
    result2 = await agent.run(
        "Now convert 50 GBP to JPY",
        deps=deps,
        message_history=result.all_messages(),
    )
    print(result2.output)

asyncio.run(main())
```

### MCP server mode

Expose every tool Hydra has written to other agents (Claude Desktop, Claude Code, PydanticAI, …):

```bash
hydra serve                                  # stdio (Claude Desktop)
hydra serve --transport sse --port 8000      # SSE (remote clients)
```

#### Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "hydra": {
      "command": "hydra",
      "args": ["serve"]
    }
  }
}
```

Claude Desktop now has access to every tool Hydra owns.

#### From another PydanticAI agent

```python
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPServerHTTP

hydra = MCPServerHTTP(url="http://localhost:8000/sse")
agent = Agent("anthropic:claude-sonnet-4-20250514", mcp_servers=[hydra])

async with agent.run_mcp_servers():
    result = await agent.run("List and run available Hydra tools")
```

## Architecture

```
hydra/
├── agent.py            # PydanticAI agent with the meta-tools
├── tool_generator.py   # LLM-powered code generation + validation
├── tool_store.py       # Persistence, dynamic import, seeding
├── mcp_server.py       # FastMCP server exposing the toolbox
├── cli.py              # Rich interactive REPL
└── seed_tools/         # Ships with the repo, copied on first run
    ├── fetch_webpage.py
    ├── wiki_summary.py
    ├── currency_convert.py
    ├── scrape_hacker_news.py
    ├── hash_text.py
    └── url_unshorten.py

~/.hydra/tools/         # Your personal, growing toolbox
```

### Meta-tools

| Tool | Description |
|------|-------------|
| `list_tools` | Show all currently loaded tools |
| `create_tool` | Generate a new tool via LLM |
| `run_tool` | Execute a tool by name |
| `view_tool_source` | Inspect a tool's source code |
| `remove_tool` | Delete a tool permanently |

### Safety

Generated tools are validated before being loaded:
- Syntax check via `compile()`
- A callable `run()` function is required
- A small blocklist catches obvious exfil patterns (`eval`, `exec`, `os.system`, `subprocess.Popen`, `__import__`)

This is a first cut. Substring-based blocking is trivially bypassed; real sandboxing (subprocess + timeouts + restricted env) is on the roadmap — see [PLAN.md](PLAN.md). Until then: **do not expose Hydra to untrusted input**.

## Configuration

```bash
hydra --tools-dir /path/to/my/tools   # point at a different toolbox
hydra --model anthropic:claude-sonnet-4-20250514
hydra list-tools                       # list without entering the REPL

HYDRA_NO_SEED=1 hydra                  # skip first-run seed copy
```

## Development

```bash
pip install -e ".[dev]"
pytest tests/
ruff check hydra/ tests/
```

## Why not just function calling?

Standard function calling needs you to define tools upfront. Hydra's tools are emergent: they don't exist until the agent needs them, and they persist once they do. The agent is both the user and the author of its own API surface. Usage patterns shape capabilities.

See [NORTH_STAR.md](NORTH_STAR.md) for the vision, [STRATEGY.md](STRATEGY.md) for positioning, and [PLAN.md](PLAN.md) for the roadmap.

## License

MIT
