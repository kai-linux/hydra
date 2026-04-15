"""Tests for the tool executor: async, structured returns, sandbox, timeout."""

import asyncio
import tempfile

import pytest

from hydra.executor import _serialize, execute
from hydra.tool_store import MissingDependencyError, ToolStore


def _make_store():
    return ToolStore(tempfile.mkdtemp(), seed=False)


class TestSerialize:
    def test_str_passthrough(self):
        assert _serialize("hello") == "hello"

    def test_dict_becomes_json(self):
        assert '"a"' in _serialize({"a": 1})

    def test_list_becomes_json(self):
        assert "[" in _serialize([1, 2, 3])

    def test_pydantic_model(self):
        from pydantic import BaseModel

        class M(BaseModel):
            x: int

        out = _serialize(M(x=7))
        assert '"x"' in out and "7" in out


class TestExecuteInProcess:
    def test_sync_tool(self):
        store = _make_store()
        code = 'def run(a: int, b: int) -> int:\n    """Add."""\n    return a + b'
        tool = store.save_tool("adder", code, "Add two numbers")
        result = asyncio.run(execute(tool, {"a": 2, "b": 3}, sandbox=False))
        assert result == "5"

    def test_async_tool(self):
        store = _make_store()
        code = (
            "import asyncio\n"
            "async def run(n: int) -> int:\n"
            '    """Sleep then double."""\n'
            "    await asyncio.sleep(0)\n"
            "    return n * 2\n"
        )
        tool = store.save_tool("async_double", code, "Doubles via async")
        result = asyncio.run(execute(tool, {"n": 4}, sandbox=False))
        assert result == "8"

    def test_structured_return(self):
        store = _make_store()
        code = (
            'def run(name: str) -> dict:\n'
            '    """Greet as dict."""\n'
            '    return {"greeting": f"hi {name}", "length": len(name)}\n'
        )
        tool = store.save_tool("greet_dict", code, "Structured greet")
        result = asyncio.run(execute(tool, {"name": "ada"}, sandbox=False))
        assert '"greeting"' in result and '"hi ada"' in result


class TestSandbox:
    def test_sandboxed_sync(self):
        store = _make_store()
        code = 'def run(x: int) -> int:\n    """Square."""\n    return x * x'
        tool = store.save_tool("square", code, "Squares a number")
        result = asyncio.run(execute(tool, {"x": 5}, sandbox=True))
        assert result == "25"

    def test_sandboxed_async(self):
        store = _make_store()
        code = (
            "import asyncio\n"
            "async def run(n: int) -> int:\n"
            '    """Async inc."""\n'
            "    await asyncio.sleep(0)\n"
            "    return n + 1\n"
        )
        tool = store.save_tool("async_inc", code, "Async increment")
        result = asyncio.run(execute(tool, {"n": 41}, sandbox=True))
        assert result == "42"

    def test_sandbox_timeout(self):
        store = _make_store()
        code = (
            "import time\n"
            'def run() -> str:\n    """Hang."""\n    time.sleep(5)\n    return "done"\n'
        )
        tool = store.save_tool("hang", code, "Hangs forever")
        with pytest.raises(TimeoutError):
            asyncio.run(execute(tool, {}, sandbox=True, timeout=1))

    def test_sandbox_exception_surfaces(self):
        store = _make_store()
        code = 'def run() -> str:\n    """Boom."""\n    raise ValueError("kaboom")'
        tool = store.save_tool("boom", code, "Raises")
        with pytest.raises(RuntimeError, match="kaboom"):
            asyncio.run(execute(tool, {}, sandbox=True))


class TestMissingDependency:
    def test_helpful_message(self):
        store = _make_store()
        # Write a tool that imports a nonexistent package directly, bypassing
        # the generator's allowlist so we exercise the load-time detection.
        code = (
            '"""\nname: needs_pkg\ndescription: n/a\n"""\n'
            "import definitely_not_a_real_pkg_xyz  # noqa: F401\n"
            'def run() -> str:\n    """n/a."""\n    return "ok"\n'
        )
        path = store.tools_dir / "needs_pkg.py"
        path.write_text(code)
        with pytest.raises(MissingDependencyError) as info:
            store._load_from_file(path)
        assert "definitely_not_a_real_pkg_xyz" in str(info.value)
        assert "pip install" in str(info.value)
