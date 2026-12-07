# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001: the package, its version, its interface subpackage, its independence of ogr-core
and its public interface (RF-1, RF-3, RF-5, RF-6, RF-7)."""

from __future__ import annotations

import importlib
import importlib.metadata
import importlib.util
import os
import re
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

import numpy as np

import ogr_coreblock

ROOT = Path(__file__).resolve().parent.parent
GUI_MODULES = ("PySide6", "ogr_ui", "pyvista", "pyvistaqt")


def _pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


# ------------------------------------------------------------ T9: package and version (RF-1, RF-3, RF-6)


def test_the_distribution_and_the_import_names():
    assert _pyproject()["project"]["name"] == "ogr-coreblock"
    assert ogr_coreblock.__name__ == "ogr_coreblock"  # installed editable here, as a wheel in the CI


def test_the_version_is_written_once_and_matches_the_metadata():
    project = _pyproject()["project"]
    assert "version" not in project and "version" in project.get("dynamic", []), project
    attr = _pyproject()["tool"]["setuptools"]["dynamic"]["version"]["attr"]
    assert attr == "ogr_coreblock.__version__", attr
    try:
        installed = importlib.metadata.version("ogr-coreblock")
    except importlib.metadata.PackageNotFoundError:
        raise AssertionError('ogr-coreblock is not installed: python -m pip install -e ".[gui]"') from None
    assert installed == ogr_coreblock.__version__, (installed, ogr_coreblock.__version__)


def test_the_interface_subpackage_imports_with_the_extra():
    missing = [name for name in GUI_MODULES if importlib.util.find_spec(name) is None]
    if missing:
        raise unittest.SkipTest(f"the [gui] extra is not installed (missing: {', '.join(missing)})")
    import ogr_coreblock.ui

    assert ogr_coreblock.ui.__name__ == "ogr_coreblock.ui"


def test_without_the_extra_the_interface_subpackage_says_how_to_install_it():
    # -S: no site-packages, so neither the extra nor numpy; the package from this tree
    done = subprocess.run([sys.executable, "-S", "-c", "import ogr_coreblock.ui"], capture_output=True,
                          text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    assert done.returncode != 0
    assert "ImportError" in done.stderr, done.stderr
    assert "ogr-coreblock[gui]" in done.stderr, done.stderr
    assert "PySide6" in done.stderr, done.stderr  # what is missing


# ------------------------------------------------------------ T11: independent of ogr-core (RF-5)

#: ogr-core or ogr_core as a whole word: ogr_coreblock goes on with a letter and does not count
_OGR_CORE = re.compile(r"ogr[-_]core(?![a-z0-9_])", re.IGNORECASE)


def mentions_of_ogr_core(texts: dict[str, str]) -> list[str]:
    """``where:line: text`` for every mention of ogr-core in ``texts`` (where -> text)."""

    found = []
    for where, text in texts.items():
        for number, line in enumerate(text.splitlines(), 1):
            if _OGR_CORE.search(line):
                found.append(f"{where}:{number}: {line.strip()}")
    return found


def _package_and_dependencies() -> dict[str, str]:
    texts = {path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8")
             for path in sorted((ROOT / "ogr_coreblock").rglob("*")) if path.is_file()
             and path.suffix != ".pyc"}
    project = _pyproject()["project"]
    texts["pyproject.toml [project.dependencies]"] = "\n".join(project.get("dependencies", []))
    for extra, requirements in project.get("optional-dependencies", {}).items():
        texts[f"pyproject.toml [optional-dependencies.{extra}]"] = "\n".join(requirements)
    return texts


def test_a_mention_of_ogr_core_is_found_and_ogr_coreblock_is_not():
    found = mentions_of_ogr_core({
        "a.py": "from ogr_core.units import convert\n",
        "b.py": "import ogr_coreblock\nname = 'ogr-coreblock'\n",
        "deps": "ogr-core @ git+https://github.com/samuelsl27/OGR-Core@v0.2.12",
    })
    assert found == ["a.py:1: from ogr_core.units import convert",
                     "deps:1: ogr-core @ git+https://github.com/samuelsl27/OGR-Core@v0.2.12"], found


def test_the_package_and_its_dependencies_do_not_name_ogr_core():
    found = mentions_of_ogr_core(_package_and_dependencies())
    assert not found, "\n".join(found)


# ------------------------------------------------------------ T12: the public interface, in batches (RF-7)


def resolve(name: str):
    """The object a public name points at: ``package.module.attribute``."""

    module, _, attribute = name.rpartition(".")
    return getattr(importlib.import_module(module), attribute)


def _as_arrays(result) -> tuple:
    return tuple(result) if isinstance(result, tuple) else (result,)


def check_public(entries, resolve=resolve, sizes=(1, 5)) -> list[str]:
    """What is wrong with a table of public entries (spec 001, RF-7); empty when nothing is.

    Every name must exist. Every calculation is called with N cases built from its example
    (N = 1 and N = 5, each case drawn with its own seed): each result must have N as its first
    dimension, and the batch must give, case by case, what the cases give one at a time."""

    from ogr_coreblock.public import KINDS

    problems = []
    for entry in entries:
        if entry.kind not in KINDS:
            problems.append(f"{entry.name}: kind {entry.kind!r} is not one of {KINDS}")
            continue
        try:
            target = resolve(entry.name)
        except (ImportError, AttributeError, KeyError, ValueError) as exc:
            problems.append(f"{entry.name}: does not exist ({type(exc).__name__}: {exc})")
            continue
        if entry.kind != "calculation":
            continue
        if entry.example is None:
            problems.append(f"{entry.name}: a calculation needs an example of one case")
            continue
        cases = [entry.example(np.random.default_rng(seed)) for seed in range(max(sizes))]

        def batch(chosen):
            return tuple(np.stack([np.asarray(case[i]) for case in chosen]) for i in range(len(chosen[0])))

        try:
            for n in sizes:
                results = _as_arrays(target(*batch(cases[:n])))
                for k, result in enumerate(results):
                    shape = np.shape(result)
                    if not shape or shape[0] != n:
                        raise AssertionError(f"result {k} has shape {shape} for {n} cases")
            together = _as_arrays(target(*batch(cases)))
            for i, case in enumerate(cases):
                alone = _as_arrays(target(*batch([case])))
                for k, (a, b) in enumerate(zip(together, alone)):
                    if not np.allclose(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True):
                        raise AssertionError(f"case {i}, result {k}: the batch differs from the case alone")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{entry.name}: does not work in batches ({type(exc).__name__}: {exc})")
    return problems


def _double(x):
    return np.asarray(x, dtype=float) * 2.0


def _total(x):
    return float(np.sum(x))  # one number for the whole batch: not a batch function


def test_the_batch_check_tells_a_batch_function_from_a_scalar_one():
    from ogr_coreblock.public import Entry

    fakes = {"fake.double": _double, "fake.total": _total, "fake.version": "1.0"}
    entries = (
        Entry("fake.double", "calculation", lambda rng: (rng.normal(size=3),)),
        Entry("fake.total", "calculation", lambda rng: (rng.normal(size=3),)),
        Entry("fake.missing", "calculation", lambda rng: (rng.normal(size=3),)),
        Entry("fake.version", "constant"),
        Entry("fake.double", "function"),
        Entry("fake.double", "calculation"),
    )
    problems = check_public(entries, resolve=fakes.__getitem__)
    assert len(problems) == 4, problems
    assert problems[0].startswith("fake.total: does not work in batches"), problems
    assert problems[1].startswith("fake.missing: does not exist"), problems
    assert problems[2].startswith("fake.double: kind 'function' is not one of"), problems
    assert problems[3] == "fake.double: a calculation needs an example of one case", problems


def test_the_public_interface_is_declared_in_one_place_and_works_in_batches():
    from ogr_coreblock.public import PUBLIC

    names = [entry.name for entry in PUBLIC]
    assert len(names) == len(set(names)), "a public name is declared twice"
    entries = PUBLIC
    if any(importlib.util.find_spec(name) is None for name in GUI_MODULES):
        # spec 014: the interface pieces exist only with the [gui] extra
        entries = tuple(e for e in PUBLIC if not e.name.startswith("ogr_coreblock.ui."))
    problems = check_public(entries)
    assert not problems, "\n".join(problems)
