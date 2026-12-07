# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Rule 4 of AGENTS.md: every Python file, and every YAML file of the continuous
integration, starts with the licence and the copyright of the suite (spec 001,
RF-23, RF-43, RF-44).

One check for the three Block repositories: each calls it on its own files,

    problems = header_problems(root, versioned_files(root)[0])

and fails when ``problems`` is not empty. Standard library only.
"""

from __future__ import annotations

from pathlib import Path

SPDX = "# SPDX-License-Identifier: AGPL-3.0-or-later"
COPYRIGHT = "# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena"

_BOM = b"\xef\xbb\xbf"


def needs_header(relative: str) -> bool:
    """A Python file anywhere, or a YAML file under ``.github/`` (``relative`` in POSIX form)."""

    return relative.endswith(".py") or (
        relative.startswith(".github/") and relative.endswith((".yml", ".yaml")))


def header_problems(root: Path, files: list[Path]) -> list[str]:
    """``file: what is wrong`` for every file of ``files`` (each under ``root``) that needs the
    header and does not start with its two lines.

    A file that is not UTF-8, or that starts with a byte order mark, is named with that reason
    instead of raising (RF-44): its first line could never be the header as written."""

    problems = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        if not needs_header(relative):
            continue
        data = path.read_bytes()
        if data.startswith(_BOM):
            problems.append(f"{relative}: starts with a byte order mark")
            continue
        try:
            lines = data.decode("utf-8").splitlines()[:2]
        except UnicodeDecodeError:
            problems.append(f"{relative}: not UTF-8")
            continue
        if not lines or lines[0] != SPDX:
            problems.append(f"{relative}: line 1 is not «{SPDX}»")
        elif len(lines) < 2 or lines[1] != COPYRIGHT:
            problems.append(f"{relative}: line 2 is not «{COPYRIGHT}»")
    return problems
