"""Tool generator: uses an LLM to write new tool implementations."""

from __future__ import annotations

from pydantic import BaseModel, Field
from pydantic_ai import Agent

GENERATOR_SYSTEM_PROMPT = """\
You are a Python tool generator for the Hydra agent framework. Your job is to write
small, self-contained Python tool functions.

RULES:
1. Write a single `run()` function that implements the tool.
2. Use type hints for all parameters and the return type.
3. Include a clear docstring on `run()` describing what it does.
4. Only import from the Python stdlib or these allowed packages:
   httpx, beautifulsoup4 (bs4), lxml, json, re, pathlib, datetime, math,
   csv, hashlib, base64, urllib, textwrap
5. Keep it focused - one tool, one purpose.
6. Handle errors gracefully - return error messages, don't raise.
7. Do NOT include any module-level docstring (the framework adds metadata).
8. Do NOT include `if __name__` blocks.
9. The function MUST be named exactly `run`.
10. `run` may be `async def` when the work benefits from it (HTTP calls,
    concurrency). The framework awaits it automatically.
11. `run` may return a str, dict, list, or pydantic BaseModel — structured
    values are serialized to JSON for the caller.

EXAMPLE OUTPUT:
```python
import httpx

def run(url: str, timeout: int = 10) -> str:
    \"\"\"Fetch the text content of a web page.

    Args:
        url: The URL to fetch.
        timeout: Request timeout in seconds.

    Returns:
        The page text content or an error message.
    \"\"\"
    try:
        resp = httpx.get(url, timeout=timeout, follow_redirects=True)
        resp.raise_for_status()
        return resp.text[:5000]
    except httpx.HTTPError as e:
        return f"Error fetching {url}: {e}"
```

Return ONLY the Python code. No markdown fences, no explanation.
"""


class ToolSpec(BaseModel):
    """Specification for a tool to generate."""

    name: str = Field(description="Snake_case name for the tool")
    description: str = Field(description="What the tool should do")
    example_usage: str = Field(default="", description="Example of how the tool would be called")


class GeneratedTool(BaseModel):
    """Result of tool generation."""

    name: str
    description: str
    code: str
    success: bool = True
    error: str = ""


async def generate_tool(
    spec: ToolSpec,
    model: str = "anthropic:claude-sonnet-4-20250514",
) -> GeneratedTool:
    """Generate a new tool implementation from a specification.

    Uses an LLM to write the Python code for a tool based on
    the name, description, and optional usage example.
    """
    generator = Agent(
        model,
        system_prompt=GENERATOR_SYSTEM_PROMPT,
    )

    prompt = f"""Write a Python tool with these specifications:

Name: {spec.name}
Description: {spec.description}
"""
    if spec.example_usage:
        prompt += f"Example usage: {spec.example_usage}\n"

    try:
        result = await generator.run(prompt)
        code = _clean_code(result.output)
        _validate_code(code)
        return GeneratedTool(
            name=spec.name,
            description=spec.description,
            code=code,
        )
    except Exception as e:
        return GeneratedTool(
            name=spec.name,
            description=spec.description,
            code="",
            success=False,
            error=str(e),
        )


async def regenerate_tool(
    name: str,
    description: str,
    previous_code: str,
    error: str,
    model: str = "anthropic:claude-sonnet-4-20250514",
) -> GeneratedTool:
    """Ask the LLM to fix a tool whose previous version raised at runtime.

    Feeds the failing code and the error back in so the model can patch the
    specific issue rather than re-drafting blindly.
    """
    generator = Agent(model, system_prompt=GENERATOR_SYSTEM_PROMPT)

    prompt = f"""The tool below raised an error when called. Rewrite it so the
error is fixed. Keep the same name, description, and public signature.

Name: {name}
Description: {description}

Previous code:
```python
{previous_code}
```

Runtime error:
{error}

Return ONLY the corrected Python code.
"""
    try:
        result = await generator.run(prompt)
        code = _clean_code(result.output)
        _validate_code(code)
        return GeneratedTool(name=name, description=description, code=code)
    except Exception as e:
        return GeneratedTool(
            name=name,
            description=description,
            code="",
            success=False,
            error=str(e),
        )


def _clean_code(raw: str) -> str:
    """Strip markdown fences and whitespace from LLM output."""
    code = raw.strip()
    if code.startswith("```python"):
        code = code[len("```python") :]
    elif code.startswith("```"):
        code = code[3:]
    if code.endswith("```"):
        code = code[:-3]
    return code.strip()


def _validate_code(code: str) -> None:
    """Basic validation of generated code."""
    # Syntax check
    compile(code, "<generated>", "exec")

    # Must contain a run() function (sync or async)
    if "def run(" not in code and "async def run(" not in code:
        raise ValueError("Generated code must contain a `run()` function")

    # Block dangerous patterns
    dangerous = ["os.system(", "subprocess.Popen(", "eval(", "exec(", "__import__"]
    for pattern in dangerous:
        if pattern in code:
            raise ValueError(f"Generated code contains blocked pattern: {pattern}")
