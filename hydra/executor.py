"""Execute generated tools — sync or async, in-process or sandboxed."""

from __future__ import annotations

import asyncio
import inspect
import json
import os
import sys
from pathlib import Path
from typing import Any

from hydra.tool_store import LoadedTool

DEFAULT_TIMEOUT = 30
RUNNER_PATH = Path(__file__).parent / "_runner.py"


def _serialize(value: Any) -> str:
    """Turn a tool's return value into a string the LLM can read.

    Strings pass through; dicts/lists/pydantic models become JSON.
    """
    if isinstance(value, str):
        return value
    if hasattr(value, "model_dump"):
        value = value.model_dump()
    try:
        return json.dumps(value, ensure_ascii=False, default=str, indent=2)
    except TypeError:
        return str(value)


async def _run_in_process(tool: LoadedTool, kwargs: dict[str, Any]) -> str:
    """Execute a tool in the current process. Supports async run()."""
    if inspect.iscoroutinefunction(tool.fn):
        result = await tool.fn(**kwargs)
    else:
        result = tool.fn(**kwargs)
    return _serialize(result)


async def _run_sandboxed(
    tool: LoadedTool,
    kwargs: dict[str, Any],
    timeout: int,
) -> str:
    """Execute a tool in a subprocess with a timeout.

    Not a full security sandbox — generated code still has filesystem and
    network access. But timeouts contain runaway code and crashes in the
    child do not take the parent down.
    """
    payload = json.dumps(kwargs, default=str)
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        str(RUNNER_PATH),
        str(tool.metadata.source_file),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(payload.encode("utf-8")),
            timeout=timeout,
        )
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise TimeoutError(
            f"Tool '{tool.metadata.name}' exceeded {timeout}s timeout"
        ) from None

    if proc.returncode != 0:
        err = stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Tool '{tool.metadata.name}' failed in sandbox: {err}"
        )
    return stdout.decode("utf-8", errors="replace").rstrip("\n")


async def execute(
    tool: LoadedTool,
    kwargs: dict[str, Any],
    *,
    sandbox: bool | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> str:
    """Execute a tool and return its stringified result.

    Sandboxing defaults on unless HYDRA_UNSAFE_INPROCESS=1 is set.
    """
    if sandbox is None:
        sandbox = os.environ.get("HYDRA_UNSAFE_INPROCESS") != "1"
    if sandbox:
        return await _run_sandboxed(tool, kwargs, timeout)
    return await _run_in_process(tool, kwargs)
