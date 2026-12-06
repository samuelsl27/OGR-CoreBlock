# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001: versions, the release checklist and the table of consumers
(RF-24, RF-25, RF-26).

``CHANGELOG.md`` has a section «Sin publicar» and one per version,
``## vX.Y.Z — AAAA-MM-DD — compatible`` or ``— incompatible`` (RF-24); the
version of the package, once it is not 0.0.0, has its section.
``docs/publicar.md`` is the release checklist, with the suites of the
programs that pin the core (RF-26). ``docs/consumidores.md`` has the table
of who pins what and how a change is asked for and adopted (RF-25).
"""

from __future__ import annotations

import re
from pathlib import Path

import ogr_coreblock

ROOT = Path(__file__).resolve().parent.parent

_VERSION_HEADING = re.compile(r"v(\d+\.\d+\.\d+) — (\d{4}-\d{2}-\d{2}) — (compatible|incompatible)")


def changelog_problems(text: str, version: str) -> list[str]:
    """What is wrong with a changelog for the package at ``version``; empty when nothing is."""

    headings = [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]
    problems = []
    if not headings or headings[0] != "Sin publicar":
        problems.append("the first section must be «## Sin publicar»")
    released = []
    for heading in headings[1:] if headings[:1] == ["Sin publicar"] else headings:
        match = _VERSION_HEADING.fullmatch(heading)
        if match is None:
            problems.append(f"«## {heading}» is not «## vX.Y.Z — AAAA-MM-DD — compatible|incompatible»")
        else:
            released.append(match.group(1))
    if version != "0.0.0" and version not in released:
        problems.append(f"the version {version} of the package has no section")
    return problems


def test_the_changelog_check_finds_what_is_missing():
    good = "# Cambios\n\n## Sin publicar\n\n- algo\n\n## v0.1.0 — 2027-01-10 — compatible\n\n- primero\n"
    assert changelog_problems(good, "0.1.0") == []
    assert changelog_problems(good, "0.0.0") == []
    assert changelog_problems(good, "0.2.0") == ["the version 0.2.0 of the package has no section"]
    unmarked = "## Sin publicar\n\n## v0.1.0 — 2027-01-10\n"
    assert changelog_problems(unmarked, "0.0.0") == [
        "«## v0.1.0 — 2027-01-10» is not «## vX.Y.Z — AAAA-MM-DD — compatible|incompatible»"]
    assert changelog_problems("## v0.1.0 — 2027-01-10 — compatible\n", "0.1.0") == [
        "the first section must be «## Sin publicar»"]


def test_the_changelog_of_the_repository():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    problems = changelog_problems(text, ogr_coreblock.__version__)
    assert not problems, "\n".join(problems)


def test_the_release_checklist_asks_for_the_suites_of_the_programs():
    text = (ROOT / "docs" / "publicar.md").read_text(encoding="utf-8")
    for step in ("tests/_runner.py --serial", "CHANGELOG.md", "ogr_coreblock/__init__.py",
                 "suite entera de cada programa", "docs/consumidores.md", "git tag"):
        assert step in text, step


def test_the_table_of_consumers():
    text = (ROOT / "docs" / "consumidores.md").read_text(encoding="utf-8")
    assert "| Programa | Repositorio | Fija | Desde | Suite |" in text, text
    for program in ("OGR SupraBlock", "OGR InfraBlock"):
        assert f"| {program} |" in text, program
    assert "## Cómo pide un programa un cambio" in text
    assert "## Cómo sube un programa la versión que fija" in text
