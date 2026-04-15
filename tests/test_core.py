"""Tests for Hydra's core components."""

import tempfile
from pathlib import Path

import pytest

from hydra.tool_store import ToolStore
from hydra.tool_generator import _clean_code, _validate_code


# -- ToolStore tests ----------------------------------------------------------


class TestToolStore:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.store = ToolStore(self.tmpdir, seed=False)

    def test_save_and_load(self):
        code = '''
def run(x: int, y: int) -> int:
    """Add two numbers."""
    return x + y
'''
        tool = self.store.save_tool("adder", code, "Adds two numbers")
        assert tool.metadata.name == "adder"
        assert tool.fn(3, 4) == 7

    def test_list_tools(self):
        code = 'def run(name: str) -> str:\n    """Greet."""\n    return f"Hello {name}"'
        self.store.save_tool("greeter", code, "Greets a person")
        tools = self.store.list_tools()
        assert len(tools) == 1
        assert tools[0].name == "greeter"

    def test_remove_tool(self):
        code = 'def run() -> str:\n    """Noop."""\n    return "ok"'
        self.store.save_tool("temp_tool", code, "Temporary")
        assert self.store.remove_tool("temp_tool") is True
        assert self.store.get_tool("temp_tool") is None

    def test_load_all_persists(self):
        code = 'def run(n: int) -> int:\n    """Double."""\n    return n * 2'
        self.store.save_tool("doubler", code, "Doubles a number")

        # Create a fresh store pointing to the same directory
        store2 = ToolStore(self.tmpdir, seed=False)
        store2.load_all()
        tool = store2.get_tool("doubler")
        assert tool is not None
        assert tool.fn(5) == 10

    def test_seeding_on_empty_dir(self):
        """A fresh toolbox gets populated with shipped seed tools."""
        empty = tempfile.mkdtemp()
        ToolStore(empty, seed=True)
        seeded = list(Path(empty).glob("*.py"))
        assert len(seeded) > 0, "Expected seed tools to be copied into empty toolbox"

    def test_seeding_skipped_when_dir_non_empty(self):
        """Seeding must not overwrite or add to a toolbox that already has tools."""
        code = 'def run() -> str:\n    """Noop."""\n    return "ok"'
        self.store.save_tool("already_here", code, "Pre-existing tool")
        before = {p.name for p in Path(self.tmpdir).glob("*.py")}
        ToolStore(self.tmpdir, seed=True)
        after = {p.name for p in Path(self.tmpdir).glob("*.py")}
        assert before == after

    def test_parameter_extraction(self):
        code = '''
def run(text: str, count: int = 3, verbose: bool = False) -> str:
    """Process text."""
    return text * count
'''
        tool = self.store.save_tool("repeater", code, "Repeats text")
        params = tool.metadata.parameters
        assert "text" in params
        assert params["text"]["type"] == "string"
        assert params["count"]["type"] == "integer"
        assert params["verbose"]["type"] == "boolean"


# -- Code cleaning & validation tests ----------------------------------------


class TestCodeCleaning:
    def test_strip_markdown_fences(self):
        raw = "```python\ndef run(): pass\n```"
        assert _clean_code(raw) == "def run(): pass"

    def test_strip_generic_fences(self):
        raw = "```\ndef run(): pass\n```"
        assert _clean_code(raw) == "def run(): pass"

    def test_no_fences(self):
        raw = "def run(): pass"
        assert _clean_code(raw) == "def run(): pass"


class TestCodeValidation:
    def test_valid_code(self):
        _validate_code('def run(x: int) -> int:\n    return x + 1')

    def test_missing_run(self):
        with pytest.raises(ValueError, match="run"):
            _validate_code('def helper(x): return x')

    def test_syntax_error(self):
        with pytest.raises(SyntaxError):
            _validate_code('def run(: broken')

    def test_blocked_patterns(self):
        with pytest.raises(ValueError, match="blocked"):
            _validate_code('def run():\n    eval("bad")')
