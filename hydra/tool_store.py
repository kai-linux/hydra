"""Tool store: persist, load, and manage dynamically generated tools."""

from __future__ import annotations

import importlib.util
import inspect
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

DEFAULT_TOOLS_DIR = Path.home() / ".hydra" / "tools"
SEED_DIR = Path(__file__).parent / "seed_tools"

# Map PyPI install names to top-level import names where they differ.
_IMPORT_TO_PIP = {"bs4": "beautifulsoup4", "PIL": "pillow", "cv2": "opencv-python"}


class MissingDependencyError(ImportError):
    """Raised when a generated tool needs a package that isn't installed."""

    def __init__(self, tool: str, missing: str):
        self.tool = tool
        self.missing = missing
        pip_name = _IMPORT_TO_PIP.get(missing, missing)
        super().__init__(
            f"Tool '{tool}' needs the '{missing}' package. "
            f"Install it with: pip install {pip_name}"
        )


@dataclass
class ToolMetadata:
    """Metadata for a generated tool."""

    name: str
    description: str
    source_file: Path
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class LoadedTool:
    """A tool that has been loaded and is ready to execute."""

    metadata: ToolMetadata
    fn: Callable
    source_code: str


class ToolStore:
    """Manages the lifecycle of dynamically generated tools.

    Tools are persisted as Python files in a directory. Each file contains
    a `run()` function that implements the tool logic, plus metadata in
    the module docstring.
    """

    def __init__(self, tools_dir: str | Path | None = None, seed: bool = True):
        self.tools_dir = Path(tools_dir) if tools_dir else DEFAULT_TOOLS_DIR
        self.tools_dir.mkdir(parents=True, exist_ok=True)
        self._loaded: dict[str, LoadedTool] = {}
        if seed and os.environ.get("HYDRA_NO_SEED") != "1":
            self._maybe_seed()

    def _maybe_seed(self) -> None:
        """Copy seed tools into the toolbox on first use (empty dir only)."""
        if not SEED_DIR.is_dir():
            return
        existing = [p for p in self.tools_dir.glob("*.py") if not p.name.startswith("_")]
        if existing:
            return
        for src in sorted(SEED_DIR.glob("*.py")):
            if src.name.startswith("_"):
                continue
            shutil.copy2(src, self.tools_dir / src.name)

    def load_all(self) -> dict[str, LoadedTool]:
        """Load all tools from the tools directory."""
        self._loaded.clear()
        for path in sorted(self.tools_dir.glob("*.py")):
            if path.name.startswith("_"):
                continue
            try:
                tool = self._load_from_file(path)
                self._loaded[tool.metadata.name] = tool
            except Exception as e:
                print(f"[hydra] Warning: failed to load tool {path.name}: {e}")
        return self._loaded

    def save_tool(self, name: str, code: str, description: str) -> LoadedTool:
        """Save generated tool code to disk and load it.

        Args:
            name: Tool name (used as filename, must be a valid identifier).
            code: Python source code containing a `run()` function.
            description: Human-readable description of what the tool does.

        Returns:
            The loaded tool ready for execution.
        """
        safe_name = re.sub(r"[^a-z0-9_]", "_", name.lower()).strip("_")
        file_path = self.tools_dir / f"{safe_name}.py"

        # Wrap code with metadata header if not already present
        if not code.lstrip().startswith('"""'):
            header = f'"""\nname: {safe_name}\ndescription: {description}\n"""\n\n'
            code = header + code

        file_path.write_text(code, encoding="utf-8")
        tool = self._load_from_file(file_path)
        self._loaded[tool.metadata.name] = tool
        return tool

    def remove_tool(self, name: str) -> bool:
        """Remove a tool by name."""
        if name in self._loaded:
            path = self._loaded[name].metadata.source_file
            path.unlink(missing_ok=True)
            del self._loaded[name]
            return True
        return False

    def get_tool(self, name: str) -> LoadedTool | None:
        """Get a loaded tool by name."""
        return self._loaded.get(name)

    def list_tools(self) -> list[ToolMetadata]:
        """List all loaded tools."""
        return [t.metadata for t in self._loaded.values()]

    @property
    def loaded_tools(self) -> dict[str, LoadedTool]:
        return dict(self._loaded)

    def _load_from_file(self, path: Path) -> LoadedTool:
        """Dynamically load a tool from a Python file."""
        source = path.read_text(encoding="utf-8")
        metadata = self._parse_metadata(path, source)

        # Dynamic import
        module_name = f"hydra_tools.{path.stem}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot create module spec for {path}")

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
        except ModuleNotFoundError as e:
            raise MissingDependencyError(path.stem, e.name or "?") from e

        # Extract the run() function
        run_fn = getattr(module, "run", None)
        if run_fn is None or not callable(run_fn):
            raise ValueError(f"Tool {path.name} has no callable `run()` function")

        # Extract parameter info from type hints
        sig = inspect.signature(run_fn)
        params = {}
        for pname, param in sig.parameters.items():
            ptype = "string"
            if param.annotation != inspect.Parameter.empty:
                type_map = {int: "integer", float: "number", bool: "boolean", str: "string"}
                ptype = type_map.get(param.annotation, "string")
            params[pname] = {
                "type": ptype,
                "default": param.default
                if param.default != inspect.Parameter.empty
                else None,
            }
        metadata.parameters = params

        return LoadedTool(metadata=metadata, fn=run_fn, source_code=source)

    def _parse_metadata(self, path: Path, source: str) -> ToolMetadata:
        """Parse tool metadata from the module docstring."""
        name = path.stem
        description = f"Tool: {name}"

        # Extract module docstring
        match = re.match(r'^"""(.*?)"""', source, re.DOTALL)
        if match:
            docstring = match.group(1).strip()
            for line in docstring.splitlines():
                line = line.strip()
                if line.startswith("name:"):
                    name = line.split(":", 1)[1].strip()
                elif line.startswith("description:"):
                    description = line.split(":", 1)[1].strip()

        return ToolMetadata(name=name, description=description, source_file=path)
