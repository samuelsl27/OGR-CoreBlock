# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, RF-11: every public calculation of the core says in its docstring, in a paragraph that
starts «Units:», the internal unit of its arguments and results; and it names no unit of the user
(the core never converts)."""

from __future__ import annotations

import importlib
import inspect
import re

from ogr_coreblock.public import PUBLIC

#: an internal unit, an angle or the words for a value without unit
INTERNAL = re.compile(r"kN/m³|kN/m|kN|kPa|m²|m³|\bm\b|degrees|°|no unit|without unit|dimensionless")
#: a unit of the user, which a calculation of the core never takes nor gives
USER = re.compile(r"\b(MPa|MN|ft|lbs?|lbf|psf|ksf|kips?|tons?|tonnes?|tf|kgf|cm|mm|radians?)\b")


def units_paragraph(doc: str) -> str | None:
    """The paragraph of ``doc`` that starts with «Units:», joined on one line, or None."""

    for paragraph in re.split(r"\n\s*\n", doc or ""):
        text = " ".join(paragraph.split())
        if text.startswith("Units:"):
            return text
    return None


def undocumented(entries, resolve) -> list[str]:
    """What is wrong with the «Units:» paragraph of each calculation of ``entries``; empty when
    nothing is."""

    problems = []
    for entry in entries:
        if entry.kind != "calculation":
            continue
        paragraph = units_paragraph(inspect.getdoc(resolve(entry.name)))
        if paragraph is None:
            problems.append(f"{entry.name}: no «Units:» paragraph")
        elif not INTERNAL.search(paragraph):
            problems.append(f"{entry.name}: its «Units:» paragraph names no internal unit: {paragraph}")
        elif USER.search(paragraph):
            problems.append(f"{entry.name}: its «Units:» paragraph names a unit of the user "
                            f"({USER.search(paragraph).group(0)}): {paragraph}")
    return problems


def _resolve(name: str):
    module, _, attribute = name.rpartition(".")
    return getattr(importlib.import_module(module), attribute)


def _with(doc: str):
    def function():
        pass

    function.__doc__ = doc
    return function


def test_the_check_finds_a_missing_an_empty_and_a_wrong_paragraph():
    from ogr_coreblock.public import Entry

    fakes = {
        "fake.good": _with("Something.\n\nUnits: lengths in m, stresses in kPa."),
        "fake.angles": _with("Something.\n\n    Units: angles in\n    degrees."),
        "fake.none": _with("Something in kPa, but no paragraph."),
        "fake.vague": _with("Something.\n\nUnits: as the others."),
        "fake.user": _with("Something.\n\nUnits: stresses in kPa or MPa."),
        "fake.type": _with("A type has no paragraph."),
    }
    entries = [Entry(name, "calculation", lambda rng: ()) for name in fakes if name != "fake.type"]
    entries.append(Entry("fake.type", "type"))
    problems = undocumented(entries, fakes.__getitem__)
    assert [p.split(":")[0] for p in problems] == ["fake.none", "fake.vague", "fake.user"], problems
    assert "(MPa)" in problems[2], problems


def test_every_public_calculation_documents_its_units():
    problems = undocumented(PUBLIC, _resolve)
    assert not problems, "\n".join(problems)
