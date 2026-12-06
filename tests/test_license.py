# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-23: every Python file and every YAML file of the continuous
integration starts with the licence and the copyright of the suite, and the
packaging says the same licence (AGENTS.md, rule 4).

Licence metadata drifts silently: a new file without its header, a stale
identifier in the packaging. These tests make that a failure.
"""

from __future__ import annotations

import tempfile
import tomllib
from pathlib import Path

from test_rule9 import versioned_files

ROOT = Path(__file__).resolve().parent.parent
SPDX = "# SPDX-License-Identifier: AGPL-3.0-or-later"
COPYRIGHT = "# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena"


def needs_header(relative: str) -> bool:
    return relative.endswith(".py") or (
        relative.startswith(".github/") and relative.endswith((".yml", ".yaml")))


def header_problems(root: Path, files: list[Path]) -> list[str]:
    """``file: what is wrong`` for every file that needs the header and lacks it."""

    problems = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        if not needs_header(relative):
            continue
        lines = path.read_text(encoding="utf-8").splitlines()[:2]
        if not lines or lines[0] != SPDX:
            problems.append(f"{relative}: line 1 is not «{SPDX}»")
        elif len(lines) < 2 or lines[1] != COPYRIGHT:
            problems.append(f"{relative}: line 2 is not «{COPYRIGHT}»")
    return problems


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
