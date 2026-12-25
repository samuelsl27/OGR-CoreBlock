# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 001, RF-23: every Python file and every YAML file of the continuous
integration starts with the licence and the copyright of the suite, and the
packaging says the same licence (AGENTS.md, rule 4).

Licence metadata drifts silently: a new file without its header, a stale
identifier in the packaging. These tests make that a failure. The check is
``ogr_coreblock.testing.header`` (RF-43), shared with OGR SupraBlock and OGR
InfraBlock.
"""

from __future__ import annotations

import tempfile
import tomllib
from pathlib import Path

from ogr_coreblock.testing.header import COPYRIGHT, SPDX, header_problems
from ogr_coreblock.testing.rule9 import versioned_files

ROOT = Path(__file__).resolve().parent.parent


def test_a_file_without_the_header_is_named():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / ".github" / "workflows").mkdir(parents=True)
        files = {
            "good.py": f"{SPDX}\n{COPYRIGHT}\nx = 1\n",
            "bare.py": "x = 1\n",
            "half.py": f"{SPDX}\nx = 1\n",
            ".github/workflows/ci.yml": "name: tests\n",
            "notes.md": "no header needed\n",
        }
        for name, text in files.items():
            (folder / name).write_text(text, encoding="utf-8")
        problems = header_problems(folder, sorted(folder / n for n in files))
    assert problems == [
        f".github/workflows/ci.yml: line 1 is not «{SPDX}»",
        f"bare.py: line 1 is not «{SPDX}»",
        f"half.py: line 2 is not «{COPYRIGHT}»",
    ], problems


def test_a_file_that_cannot_be_read_is_named_not_raised():
    # RF-44: a Python file in cp1252 and one with a byte order mark, both with the header written
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "cp1252.py").write_bytes(f"{SPDX}\n{COPYRIGHT}\nx = 'caf\xe9'\n".encode("cp1252"))
        (folder / "bom.py").write_bytes(f"{SPDX}\n{COPYRIGHT}\nx = 1\n".encode("utf-8-sig"))
        (folder / "good.py").write_bytes(f"{SPDX}\r\n{COPYRIGHT}\r\nx = 1\r\n".encode("utf-8"))
        problems = header_problems(folder, sorted(folder.iterdir()))
    assert problems == ["bom.py: starts with a byte order mark", "cp1252.py: not UTF-8"], problems


def test_the_copyright_names_the_author_and_no_institution():
    # spec 001, change of 2026-12-25: the university is only where the doctorate is done
    assert COPYRIGHT == "# Copyright (C) 2026 Samuel Sáez López"
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp) / "old.py"
        old.write_text(f"{SPDX}\n{COPYRIGHT} — Any University\n", encoding="utf-8")
        assert header_problems(Path(tmp), [old]) == [f"old.py: line 2 is not «{COPYRIGHT}»"]


def test_every_code_file_starts_with_the_licence_and_the_copyright():
    files, _ = versioned_files(ROOT)
    problems = header_problems(ROOT, files)
    assert not problems, "\n".join(problems)


def test_the_packaging_and_the_licence_file_say_the_same_licence():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    # an SPDX expression, not the table form setuptools stops reading on 2027-02-18
    assert project["license"] == "AGPL-3.0-or-later", project["license"]
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in text[:300] and "Version 3" in text[:300], text[:300]
