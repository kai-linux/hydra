"""Subprocess entry point for sandboxed tool execution.

Invoked by executor._run_sandboxed as:

    python -m hydra._runner <tool_file>

Reads a JSON blob of kwargs from stdin, imports the tool, calls run(),
serializes the result, writes it to stdout. Any exception is raised
with a non-zero exit code — the parent reads stderr for the message.
"""

from __future__ import annotations

import asyncio
import importlib.util
import inspect
import json
import sys
from pathlib import Path


def _serialize(value):
    if isinstance(value, str):
        return value
    if hasattr(value, "model_dump"):
        value = value.model_dump()
    try:
        return json.dumps(value, ensure_ascii=False, default=str, indent=2)
    except TypeError:
        return str(value)


def _load(tool_path: Path):
    spec = importlib.util.spec_from_file_location("hydra_sandbox_tool", tool_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {tool_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fn = getattr(module, "run", None)
    if fn is None or not callable(fn):
        raise ValueError(f"{tool_path.name} has no callable run()")
    return fn


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python -m hydra._runner <tool_file>", file=sys.stderr)
        return 2

    tool_path = Path(sys.argv[1])
    try:
        kwargs = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError as e:
        print(f"invalid kwargs JSON: {e}", file=sys.stderr)
        return 2

    try:
        fn = _load(tool_path)
        result = asyncio.run(fn(**kwargs)) if inspect.iscoroutinefunction(fn) else fn(**kwargs)
    except Exception as e:
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1

    sys.stdout.write(_serialize(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
