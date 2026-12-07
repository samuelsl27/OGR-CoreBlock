# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001: the core imports neither Qt nor VTK nor the interface (RF-2, RF-4).

Two halves. Reading the code: every import of every module of
``ogr_coreblock`` outside ``ui`` (inside functions too, and the calls to
``importlib.import_module`` and ``__import__`` with a literal name), which
names the module and the line. Measuring at run time: a clean process
imports the whole core and looks at ``sys.modules``, which also sees an
import made through another library.
"""

from __future__ import annotations

import ast
import subprocess
import sys
import tempfile
import textwrap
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


def test_the_core_does_not_load_the_interface_when_run():
    modules = sorted(_module_name(path, ROOT) for path in PACKAGE.rglob("*.py")
                     if path.relative_to(ROOT).parts[:2] != ("ogr_coreblock", "ui"))
    script = "\n".join([
        "import importlib, sys",
        f"for name in {modules!r}:",
        "    importlib.import_module(name)",
        f"roots = {FORBIDDEN!r}",
        "print(sorted(m for m in sys.modules if any(m == r or m.startswith(r + '.') for r in roots)))",
    ])
    done = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "[]", done.stdout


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
