# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001: the core imports neither Qt nor VTK nor the interface (RF-2, RF-4).

Two halves. Reading the code: every import of every module of
``ogr_coreblock`` outside ``ui`` (inside functions too, and the calls to
``importlib.import_module`` and ``__import__`` with a literal name), which
names the module and the line. Measuring at run time: a clean process
imports the whole core and looks at ``sys.modules``, which also sees an
import made through another library.

Spec 017 (RF-2) adds the three parts of the automation: the part without extras
imports neither the SDK of MCP nor pydantic, the MCP part neither Qt, VTK nor
``ogr_ui``, and no module of calculation imports any of them.
"""

from __future__ import annotations

import ast
import importlib.util
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "ogr_coreblock"

#: what only the [gui] extra brings (RF-2; matplotlib and qtawesome by the decision S-5 of
#: 2026-12-06), and the interface subpackage itself (AGENTS.md: the core never imports ui)
FORBIDDEN = ("PySide6", "shiboken6", "vtk", "vtkmodules", "pyvista", "pyvistaqt", "ogr_ui",
             "matplotlib", "qtawesome", "ogr_coreblock.ui")


def _forbidden(name: str) -> bool:
    return any(name == root or name.startswith(root + ".") for root in FORBIDDEN)


def _module_name(path: Path, root: Path) -> str:
    parts = list(path.relative_to(root).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imports_of(source: str, module: str, is_package: bool) -> list[tuple[int, str]]:
    """(line, absolute module name) of every import in ``source``, wherever it is."""

    package = module if is_package else module.rpartition(".")[0]
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [(node.lineno, alias.name) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                anchor = package.split(".")[: len(package.split(".")) - node.level + 1]
                base = ".".join([*anchor, base] if base else anchor)
            found.append((node.lineno, base))
            found += [(node.lineno, f"{base}.{alias.name}") for alias in node.names]
        elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) \
                and isinstance(node.args[0].value, str):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
            if name in ("import_module", "__import__"):
                found.append((node.lineno, node.args[0].value))
    return found


def layer_violations(root: Path, package: str = "ogr_coreblock") -> list[str]:
    """``file:line imports name`` for every forbidden import outside ``<package>/ui``."""

    problems = []
    for path in sorted((root / package).rglob("*.py")):
        relative = path.relative_to(root)
        if relative.parts[:2] == (package, "ui"):
            continue
        source = path.read_text(encoding="utf-8")
        module = _module_name(path, root)
        for line, name in imports_of(source, module, path.name == "__init__.py"):
            if _forbidden(name):
                problems.append(f"{relative.as_posix()}:{line} imports {name}")
    return problems


def test_reading_finds_a_forbidden_import_and_names_module_line_and_import():
    with tempfile.TemporaryDirectory() as folder:
        package = Path(folder, "ogr_coreblock")
        (package / "geometry").mkdir(parents=True)
        (package / "ui").mkdir()
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "ui" / "__init__.py").write_text("import PySide6\n", encoding="utf-8")  # allowed
        (package / "geometry" / "__init__.py").write_text(textwrap.dedent("""
            import numpy

            def draw():
                import PySide6.QtCore
                from .. import ui
                return importlib.import_module("pyvista")
            """), encoding="utf-8")
        found = layer_violations(Path(folder))
    assert found == ["ogr_coreblock/geometry/__init__.py:5 imports PySide6.QtCore",
                     "ogr_coreblock/geometry/__init__.py:6 imports ogr_coreblock.ui",
                     "ogr_coreblock/geometry/__init__.py:7 imports pyvista"], found


def test_the_core_does_not_import_the_interface_when_read():
    found = layer_violations(ROOT)
    assert not found, "\n".join(found)


#: the modules of the MCP server that import the SDK (spec 017, plan): only with the [mcp] extra
NEEDS_SDK = ("ogr_coreblock.automation.mcp.server", "ogr_coreblock.automation.mcp.contract")


def _core_modules() -> list[str]:
    """Every module outside ``ui`` that imports without an extra (not those of ``NEEDS_SDK``)."""

    return sorted(name for path in PACKAGE.rglob("*.py")
                  if path.relative_to(ROOT).parts[:2] != ("ogr_coreblock", "ui")
                  and (name := _module_name(path, ROOT)) not in NEEDS_SDK)


def _loaded(modules: list[str], roots: tuple[str, ...]) -> list[str]:
    """What of ``roots`` a clean process has in ``sys.modules`` after importing ``modules``."""

    script = "\n".join([
        "import importlib, sys",
        f"for name in {modules!r}:",
        "    importlib.import_module(name)",
        f"roots = {roots!r}",
        "print(sorted(m for m in sys.modules if any(m == r or m.startswith(r + '.') for r in roots)))",
    ])
    done = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return ast.literal_eval(done.stdout.strip())


def test_the_core_does_not_load_the_interface_when_run():
    found = _loaded(_core_modules(), FORBIDDEN)
    assert found == [], found


# ------------------------------------------------------------ spec 012, RF-11: no calculation converts

#: where the units of the user may be imported: the subpackage of units itself and the interface
UNITS = "ogr_coreblock.units"


def units_violations(root: Path, package: str = "ogr_coreblock") -> list[str]:
    """``file:line imports name`` for every import of the units outside ``units`` and ``ui``: the
    core computes in internal units and never converts (spec 012, RF-11)."""

    problems = []
    for path in sorted((root / package).rglob("*.py")):
        relative = path.relative_to(root)
        if relative.parts[:2] in ((package, "ui"), (package, "units")):
            continue
        module = _module_name(path, root)
        for line, name in imports_of(path.read_text(encoding="utf-8"), module, path.name == "__init__.py"):
            if name == UNITS or name.startswith(UNITS + "."):
                problems.append(f"{relative.as_posix()}:{line} imports {name}")
    return problems


def test_reading_finds_a_calculation_that_imports_the_units():
    with tempfile.TemporaryDirectory() as folder:
        package = Path(folder, "ogr_coreblock")
        for sub in ("units", "ui", "water"):
            (package / sub).mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "units" / "__init__.py").write_text("from .systems import Quantity\n", encoding="utf-8")
        (package / "ui" / "__init__.py").write_text("from ogr_coreblock.units import Quantity\n",
                                                    encoding="utf-8")
        (package / "water" / "__init__.py").write_text("import numpy\nfrom ..units import to_internal\n",
                                                       encoding="utf-8")
        found = units_violations(Path(folder))
    assert found == ["ogr_coreblock/water/__init__.py:2 imports ogr_coreblock.units",
                     "ogr_coreblock/water/__init__.py:2 imports ogr_coreblock.units.to_internal"], found


def test_no_calculation_of_the_core_imports_the_units():
    found = units_violations(ROOT)
    assert not found, "\n".join(found)


# ------------------------------------------------------------ spec 017, RF-2: the three parts of the automation

AUTOMATION = "ogr_coreblock.automation"
#: what the SDK of MCP brings (pydantic with it): only in the [mcp] extra
SDK = ("mcp", "pydantic")


def automation_violations(root: Path, package: str = "ogr_coreblock") -> list[str]:
    """``file:line imports name`` for every import that crosses the parts of the automation (spec 017,
    RF-2). Qt, VTK and ``ogr_ui`` outside ``ui`` are already refused by :func:`layer_violations`:

    - ``automation`` but ``automation/mcp`` imports neither the SDK nor ``automation.mcp``;
    - outside ``automation``, ``ui`` and ``testing`` (the modules of calculation), nothing imports
      ``automation`` nor the SDK."""

    def forbidden(name: str, roots: tuple[str, ...]) -> bool:
        return any(name == root or name.startswith(root + ".") for root in roots)

    problems = []
    for path in sorted((root / package).rglob("*.py")):
        relative = path.relative_to(root)
        parts = relative.parts
        if parts[:2] in ((package, "ui"), (package, "testing")):
            continue
        if parts[:2] == (package, "automation"):
            if parts[:3] == (package, "automation", "mcp"):
                continue
            roots = (*SDK, f"{package}.automation.mcp")
        else:
            roots = (*SDK, f"{package}.automation")
        module = _module_name(path, root)
        for line, name in imports_of(path.read_text(encoding="utf-8"), module, path.name == "__init__.py"):
            if forbidden(name, roots):
                problems.append(f"{relative.as_posix()}:{line} imports {name}")
    return problems


def test_reading_finds_each_import_that_crosses_the_parts_of_the_automation():
    with tempfile.TemporaryDirectory() as folder:
        package = Path(folder, "ogr_coreblock")
        for sub in ("automation/mcp", "ui", "testing", "geometry"):
            (package / sub).mkdir(parents=True)
        files = {
            "__init__.py": "",
            "automation/__init__.py": "from .calls import call\n",
            "automation/calls.py": "import json\nimport mcp.types\n",
            "automation/jobs.py": "from pydantic import Field\nfrom .mcp import server\n",
            "automation/bridge.py": "import PySide6.QtCore\n",
            "automation/mcp/__init__.py": "",
            "automation/mcp/server.py": "from mcp.server.mcpserver import MCPServer\nimport pydantic\n"
                                        "import ogr_ui\n",
            "ui/__init__.py": "from ogr_coreblock.automation import call\nimport mcp\n",
            "testing/__init__.py": "from ..automation import messages\n",
            "geometry/__init__.py": "import numpy\nfrom ..automation import call\nimport pydantic\n",
        }
        for name, text in files.items():
            (package / name).write_text(text, encoding="utf-8")
        found = automation_violations(Path(folder))
        layers = layer_violations(Path(folder))
    assert found == ["ogr_coreblock/automation/calls.py:2 imports mcp.types",
                     "ogr_coreblock/automation/jobs.py:1 imports pydantic",
                     "ogr_coreblock/automation/jobs.py:1 imports pydantic.Field",
                     "ogr_coreblock/automation/jobs.py:2 imports ogr_coreblock.automation.mcp",
                     "ogr_coreblock/automation/jobs.py:2 imports ogr_coreblock.automation.mcp.server",
                     "ogr_coreblock/geometry/__init__.py:2 imports ogr_coreblock.automation",
                     "ogr_coreblock/geometry/__init__.py:2 imports ogr_coreblock.automation.call",
                     "ogr_coreblock/geometry/__init__.py:3 imports pydantic"], found
    # the MCP part may import the SDK, not Qt, VTK or ogr_ui: the rule of the core says it
    assert layers == ["ogr_coreblock/automation/bridge.py:1 imports PySide6.QtCore",
                      "ogr_coreblock/automation/mcp/server.py:3 imports ogr_ui"], layers


def test_the_parts_of_the_automation_do_not_cross_when_read():
    found = automation_violations(ROOT)
    assert not found, "\n".join(found)


def test_the_automation_has_its_two_packages():
    # RF-1: the part without extras and the part of the SDK, which imports without it
    assert (PACKAGE / "automation" / "__init__.py").is_file()
    assert (PACKAGE / "automation" / "mcp" / "__init__.py").is_file()
    assert AUTOMATION in _core_modules() and f"{AUTOMATION}.mcp" in _core_modules()


def test_without_its_sdk_modules_the_core_does_not_load_the_sdk_when_run():
    # RF-1, RF-2: the automation without the extra, and every module of calculation, load no SDK
    found = _loaded(_core_modules(), SDK)
    assert found == [], found


def test_the_mcp_part_does_not_load_the_interface_when_run():
    present = [name for name in NEEDS_SDK if (ROOT / (name.replace(".", "/") + ".py")).is_file()]
    if not present:
        return  # spec 017: its modules come in later tasks; nothing to load yet
    if importlib.util.find_spec("mcp") is None:
        raise unittest.SkipTest("the [mcp] extra is not installed (missing: mcp)")
    found = _loaded(present, FORBIDDEN)
    assert found == [], found


# ------------------------------------------------------------ spec 018, RF-11: the watch, standard library only

#: the modules of the core that import nothing but the standard library of Python (spec 018, RF-11)
STDLIB_ONLY = ("ogr_coreblock/processes.py",)


def stdlib_violations(root: Path, files: tuple[str, ...] = STDLIB_ONLY) -> list[str]:
    """``file:line imports name`` for every import of ``files`` that is not of the standard library
    (``sys.stdlib_module_names``), the core itself included."""

    problems = []
    for name in files:
        path = root / name
        module = _module_name(path, root)
        for line, imported in imports_of(path.read_text(encoding="utf-8"), module, path.name == "__init__.py"):
            if imported.split(".")[0] not in sys.stdlib_module_names:
                problems.append(f"{name}:{line} imports {imported}")
    return problems


def test_reading_finds_an_import_outside_the_standard_library():
    with tempfile.TemporaryDirectory() as folder:
        package = Path(folder, "ogr_coreblock")
        package.mkdir()
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "processes.py").write_text(textwrap.dedent("""
            from __future__ import annotations
            import os
            from threading import Thread

            def watch():
                import numpy
                from . import geometry
            """), encoding="utf-8")
        found = stdlib_violations(Path(folder))
    assert found == ["ogr_coreblock/processes.py:7 imports numpy",
                     "ogr_coreblock/processes.py:8 imports ogr_coreblock",
                     "ogr_coreblock/processes.py:8 imports ogr_coreblock.geometry"], found


def test_the_watch_imports_only_the_standard_library():
    found = stdlib_violations(ROOT)
    assert not found, "\n".join(found)
