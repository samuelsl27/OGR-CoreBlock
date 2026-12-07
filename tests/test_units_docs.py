# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, criterion of completion: the tables of ``docs/unidades.md`` say what ``SYSTEMS`` says."""

from __future__ import annotations

import re
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / "docs" / "unidades.md"


def _rows(heading: str) -> dict[str, list[str]]:
    """The cells of the rows of the table under ``heading``, by the key of the system."""

    text = DOC.read_text(encoding="utf-8").split(f"## {heading}", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in text.splitlines():
        match = re.match(r"\| `(\w+)` \|(.*)\|$", line)
        if match:
            rows[match.group(1)] = [cell.strip() for cell in match.group(2).split("|")]
    return rows


def test_the_table_of_the_systems_is_that_of_the_code():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem, from_internal

    rows = _rows("Los seis sistemas")
    assert list(rows) == [system.key for system in UnitSystem], list(rows)
    for system in UnitSystem:
        name, *symbols, water = rows[system.key]
        assert name == system.label, (system, name)
        assert symbols == [system.symbol(q) for q in (Q.LENGTH, Q.FORCE, Q.FORCE_PER_LENGTH, Q.STRESS,
                                                      Q.UNIT_WEIGHT)], (system, symbols)
        value, symbol = water.split(" ")
        shown = float(from_internal(system.water_unit_weight, Q.UNIT_WEIGHT, system))
        assert symbol == system.symbol(Q.UNIT_WEIGHT) and f"{shown:.6g}" == value.replace(",", "."), \
            (system, water, shown)


def test_the_table_of_the_factors_is_that_of_the_code():
    from ogr_coreblock.units import QUANTITIES, SYSTEMS
    from ogr_coreblock.units import Quantity as Q

    rows = _rows("Factores")
    order = (Q.LENGTH, Q.AREA, Q.VOLUME, Q.FORCE, Q.FORCE_PER_LENGTH, Q.STRESS, Q.UNIT_WEIGHT)
    assert list(rows) == [info.key for info in SYSTEMS.values()], list(rows)
    for system, info in SYSTEMS.items():
        for cell, quantity in zip(rows[info.key], order, strict=True):
            symbol, value, internal = re.fullmatch(r"(\S+) = ([0-9.]+) (\S+)", cell).groups()
            assert symbol == info.symbols[quantity] and internal == QUANTITIES[quantity].symbol, (system, cell)
            assert abs(float(value) - info.factors[quantity]) <= 1e-12 * info.factors[quantity], (system, cell)
