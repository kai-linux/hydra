"""Hydra agent: a self-extending AI agent that grows its own toolbox."""

from __future__ import annotations

import json
from dataclasses import dataclass

from pydantic_ai import Agent, RunContext

from hydra.executor import execute
from hydra.tool_generator import GeneratedTool, ToolSpec, generate_tool, regenerate_tool
from hydra.tool_store import ToolStore

DEFAULT_MAX_RETRIES = 2

SYSTEM_PROMPT = """\
You are Hydra, a self-extending AI agent. You start with a small set of meta-tools
and can CREATE NEW TOOLS at runtime to handle any request.

Your workflow:
1. When a user asks you to do something, first check if you have a tool for it
   using `list_tools`.
2. If a suitable tool exists, use `run_tool` to execute it.
3. If NO suitable tool exists, use `create_tool` to generate one, then use
   `run_tool` to execute it.

You are resourceful and proactive. When you create a tool, make sure it's
general-purpose enough to be reusable. Tools persist across sessions, so your
capabilities grow over time.

Always explain what you're doing: whether you're using an existing tool or
creating a new one.
"""


@dataclass
class HydraDeps:
    """Dependencies injected into the agent context."""

    tool_store: ToolStore
    model_name: str = "anthropic:claude-sonnet-4-20250514"


def create_hydra_agent(
    tools_dir: str | None = None,
    model: str = "anthropic:claude-sonnet-4-20250514",
) -> tuple[Agent[HydraDeps, str], HydraDeps]:
    """Create a Hydra agent instance with all meta-tools registered.

    Args:
        tools_dir: Directory to persist generated tools. Defaults to ./generated_tools.
        model: The LLM model to use.

    Returns:
        Tuple of (agent, deps) ready for use.
    """
    store = ToolStore(tools_dir)
    store.load_all()
    deps = HydraDeps(tool_store=store, model_name=model)

    agent = Agent(
        model,
        system_prompt=SYSTEM_PROMPT,
        deps_type=HydraDeps,
    )

    # -- Meta-tools ----------------------------------------------------------

    @agent.tool
    async def list_tools(ctx: RunContext[HydraDeps]) -> str:
        """List all currently available tools with their descriptions.

        Call this first to check what capabilities you already have.
        """
        tools = ctx.deps.tool_store.list_tools()
        if not tools:
            return "No tools available yet. Use create_tool to build one."
        lines = []
        for t in tools:
            params = ", ".join(
                f"{k}: {v['type']}" for k, v in t.parameters.items()
            )
            lines.append(f"- {t.name}({params}): {t.description}")
        return "Available tools:\n" + "\n".join(lines)

    @agent.tool
    async def create_tool(
        ctx: RunContext[HydraDeps],
        name: str,
        description: str,
        example_usage: str = "",
    ) -> str:
        """Create a new tool by generating its implementation with AI.

        Use this when you need a capability that doesn't exist yet.

        Args:
            name: Snake_case name for the tool (e.g. 'fetch_webpage').
            description: Clear description of what the tool should do.
            example_usage: Optional example of how the tool would be called.

        Returns:
            Confirmation message with the tool details, or an error.
        """
        spec = ToolSpec(name=name, description=description, example_usage=example_usage)
        result: GeneratedTool = await generate_tool(spec, model=ctx.deps.model_name)

        if not result.success:
            return f"Failed to generate tool '{name}': {result.error}"

        try:
            loaded = ctx.deps.tool_store.save_tool(
                name=result.name,
                code=result.code,
                description=result.description,
            )
            params = ", ".join(
                f"{k}: {v['type']}" for k, v in loaded.metadata.parameters.items()
            )
            return (
                f"Successfully created tool '{loaded.metadata.name}({params})'.\n"
                f"Description: {loaded.metadata.description}\n"
                f"You can now use it with run_tool."
            )
        except Exception as e:
            return f"Tool generated but failed to load: {e}"

    @agent.tool
    async def run_tool(
        ctx: RunContext[HydraDeps],
        tool_name: str,
        arguments: str = "{}",
    ) -> str:
        """Execute a previously created tool.

        Args:
            tool_name: Name of the tool to run.
            arguments: JSON string of keyword arguments to pass.

        Returns:
            The tool's output as a string, or an error message.
        """
        tool = ctx.deps.tool_store.get_tool(tool_name)
        if tool is None:
            available = [t.name for t in ctx.deps.tool_store.list_tools()]
            return (
                f"Tool '{tool_name}' not found. "
                f"Available tools: {available}. "
                f"Use create_tool to build a new one."
            )

        try:
            kwargs = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError as e:
            return f"Invalid JSON arguments: {e}"

        last_error: str | None = None
        for attempt in range(DEFAULT_MAX_RETRIES + 1):
            try:
                return await execute(tool, kwargs)
            except Exception as e:
                last_error = f"{type(e).__name__}: {e}"
                if attempt >= DEFAULT_MAX_RETRIES:
                    break
                # Regenerate with the failure as context, reload, retry.
                regen = await regenerate_tool(
                    name=tool.metadata.name,
                    description=tool.metadata.description,
                    previous_code=tool.source_code,
                    error=last_error,
                    model=ctx.deps.model_name,
                )
                if not regen.success:
                    break
                try:
                    tool = ctx.deps.tool_store.save_tool(
                        name=regen.name,
                        code=regen.code,
                        description=regen.description,
                    )
                except Exception:
                    break

        return f"Tool '{tool_name}' failed after retries: {last_error}"

    @agent.tool
    async def view_tool_source(ctx: RunContext[HydraDeps], tool_name: str) -> str:
        """View the source code of a generated tool.

        Args:
            tool_name: Name of the tool to inspect.
        """
        tool = ctx.deps.tool_store.get_tool(tool_name)
        if tool is None:
            return f"Tool '{tool_name}' not found."
        return f"Source code for '{tool_name}':\n\n{tool.source_code}"

    @agent.tool
    async def remove_tool(ctx: RunContext[HydraDeps], tool_name: str) -> str:
        """Remove a generated tool permanently.

        Args:
            tool_name: Name of the tool to remove.
        """
        if ctx.deps.tool_store.remove_tool(tool_name):
            return f"Tool '{tool_name}' removed."
        return f"Tool '{tool_name}' not found."

    return agent, deps
