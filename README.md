# 🐍 Hydra

**A self-extending AI agent that writes its own tools at runtime.**

Hydra starts with zero domain tools. When you ask it to do something it can't do yet, it writes a new tool, loads it, uses it, and persists it for next time. Over time, Hydra accumulates a custom toolbox shaped entirely by how you use it.

Built with [PydanticAI](https://ai.pydantic.dev/) + [MCP (Model Context Protocol)](https://modelcontextprotocol.io/).

## How it works

```
User: "Scrape the top 5 stories from Hacker News"

Hydra: I don't have a tool for that yet. Let me create one.
       > Creating tool: scrape_hacker_news ...
       > Tool created and loaded.
       > Running scrape_hacker_news(num_stories=5) ...

       Here are the top 5 stories: ...
```

Next time you ask anything about Hacker News, the tool already exists. Hydra checks its toolbox first, creates only when needed.

### The loop

```
┌─────────────────────────────────┐
│         User Request            │
└──────────────┬──────────────────┘
               │
               ▼
┌──────────────────────────────┐
│   Does a suitable tool       │──── Yes ──► run_tool() ──► Response
│   already exist?             │
└──────────────┬───────────────┘
               │ No
               ▼
┌──────────────────────────────┐
│   create_tool()              │
│   - LLM generates Python     │
│   - Code is validated        │
│   - Saved to disk            │
│   - Hot-loaded into registry │
└──────────────┬───────────────┘
               │
               ▼
         run_tool() ──► Response
```

## Quick start

```bash
# Clone and install
git clone https://github.com/kai-linux/hydra.git
cd hydra
pip install -e .

# Set your API key
export ANTHROPIC_API_KEY="sk-ant-..."

# Launch the interactive REPL
hydra
```

## Usage

### Interactive REPL

```bash
hydra
```

Commands inside the REPL:
- `/tools` - list all generated tools
- `/clear` - clear conversation history
- `/quit` - exit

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
    # Hydra creates a currency converter tool, runs it, responds.

    # Next request can reuse the tool
    result2 = await agent.run(
        "Now convert 50 GBP to JPY",
        deps=deps,
        message_history=result.all_messages(),
    )
    print(result2.output)

asyncio.run(main())
```

### MCP server mode

Expose Hydra's generated tools to other AI agents (Claude Desktop, Claude Code, etc.):

```bash
# stdio mode (for Claude Desktop config)
hydra serve

# SSE mode (for remote clients)
hydra serve --transport sse --port 8000
```

#### Claude Desktop integration

Add to your `claude_desktop_config.json`:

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

Now Claude Desktop can use all tools that Hydra has generated.

#### Using from another PydanticAI agent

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
├── agent.py            # PydanticAI agent with meta-tools
├── tool_generator.py   # LLM-powered code generation
├── tool_store.py       # Persistence, loading, registry
├── mcp_server.py       # FastMCP server for external access
├── cli.py              # Rich interactive REPL
└── generated_tools/    # Auto-populated tool directory
    ├── scrape_hacker_news.py
    ├── currency_converter.py
    └── ... (grows over time)
```

### Meta-tools (built-in)

| Tool | Description |
|------|-------------|
| `list_tools` | Show all available generated tools |
| `create_tool` | Generate a new tool via LLM |
| `run_tool` | Execute a generated tool |
| `view_tool_source` | Inspect a tool's source code |
| `remove_tool` | Delete a tool permanently |

### Safety

Generated tools go through validation before loading:
- **Syntax check** via `compile()`
- **Must contain** a `run()` function
- **Blocked patterns**: `eval()`, `exec()`, `os.system()`, `subprocess.Popen()`, `__import__`
- **Sandboxing note**: for production use, consider running generated tools in a subprocess or container

## Configuration

```bash
# Custom tools directory
hydra --tools-dir /path/to/my/tools

# Different model
hydra --model anthropic:claude-sonnet-4-20250514

# List tools without entering REPL
hydra list-tools
```

## Development

```bash
pip install -e ".[dev]"
pytest tests/
ruff check hydra/
```

## How is this different from function calling?

Standard function calling requires you to define tools upfront. Hydra's tools are emergent: they don't exist until the agent needs them. The agent is both the user and the author of its own tool library. This creates a feedback loop where usage patterns shape capabilities.

## License

MIT
