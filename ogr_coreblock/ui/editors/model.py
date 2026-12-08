# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The data of the common editors, without Qt (spec 016, RF-1, RF-4, RF-7, RF-10, RF-13, RF-15, RF-17).

The editors receive and give these values, in the internal units (kN, kPa, m, kN/m³, degrees): they
never touch the program's own objects (RF-4). Each is read-only; a change is a new value
(``replace``). A joint property keeps the parameters of the three strength models and a bolt property
those of the seven types, so that changing the model or the type and going back keeps what was there.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple

import numpy as np
from ogr_ui.numbers import format_number, read_number

from ogr_coreblock.statistics import DEFAULT_CORRELATION, Distribution
from ogr_coreblock.strength import MODELS, StrengthModel
from ogr_coreblock.support import (
    BOLT_PARAMETERS,
    BOLT_TYPES,
    SHOTCRETE_STRENGTH,
    SHOTCRETE_THICKNESS,
    SHOTCRETE_UNIT_WEIGHT,
    BoltType,
    EfficiencyMethod,
)
from ogr_coreblock.units import DEFAULT_DECIMALS, DEFAULT_SYSTEM, Decimals, Quantity, UnitSystem, from_internal, \
    to_internal

# ------------------------------------------------------------ units (RF-1)


@dataclass(frozen=True)
class Units:
    """The units a number is shown in (spec 012): the ``system`` of the user and its ``decimals``. The
    editors take and give internal values; only what is shown is converted."""

    system: UnitSystem = DEFAULT_SYSTEM
    decimals: Decimals = DEFAULT_DECIMALS

    def symbol(self, quantity: Quantity) -> str:
        """The symbol of the unit of ``quantity`` (empty without unit)."""

        return self.system.symbol(quantity)

    def places(self, quantity: Quantity) -> int:
        """The decimals ``quantity`` is shown with."""

        return self.decimals.of(quantity)

    def shown(self, value: float, quantity: Quantity, power: float = 1.0) -> float:
        """An internal ``value`` in the unit of the user (``power``: a compound unit, spec 012 RF-7)."""

        return float(from_internal(value, quantity, self.system, power))

    def internal(self, value: float, quantity: Quantity, power: float = 1.0) -> float:
        """A ``value`` in the unit of the user, in the internal one."""

        return float(to_internal(value, quantity, self.system, power))

    def text(self, value: float, quantity: Quantity) -> str:
        """An internal ``value`` written in the system with its unit (spec 012, RF-14)."""

        return self.system.format(value, quantity, self.decimals)


def quantity_of(unit: str) -> tuple[Quantity, bool]:
    """The quantity of a parameter from the internal unit its core table writes, and whether it is the
    compound unit kPa^(1−b) of the a of the power curve (spec 005), which converts as a stress to the
    power 1 − b."""

    if "^" in unit:
        return Quantity.STRESS, True
    return Quantity.of_unit(unit), False


# ------------------------------------------------------------ the rows of the table (RF-5, RF-9)


@dataclass(frozen=True)
class DistributionValue:
    """A distribution of a datum (spec 010): its kind and its four parameters, in the internal unit of
    the datum. The mean is the value of the datum."""

    kind: Distribution = Distribution.NONE
    mean: float = 0.0
    std: float = 0.0
    relative_minimum: float = 0.0
    relative_maximum: float = 0.0

    @property
    def params(self) -> np.ndarray:
        """The four parameters in the order of ``DISTRIBUTION_SLOTS``."""

        return np.array([self.mean, self.std, self.relative_minimum, self.relative_maximum], dtype=float)

    def with_mean(self, mean: float) -> DistributionValue:
        return dataclasses.replace(self, mean=float(mean))

    def replace(self, **changes) -> DistributionValue:
        return dataclasses.replace(self, **changes)


@dataclass(frozen=True)
class ExtraColumn:
    """A column a program adds to the table of orientations (RF-5): its ``key``, its ``title`` (an English
    text the program translates with ``tr()``), and either a number (``quantity``, ``minimum``,
    ``maximum``) or a list (``choices``: (value, English text) pairs); ``default`` for a new row."""

    key: str
    title: str
    quantity: Quantity | None = Quantity.DIMENSIONLESS
    default: object = 0.0
    minimum: float = -math.inf
    maximum: float = math.inf
    choices: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class JointRow:
    """One orientation of the table (RF-5, RF-9): dip and dip direction (degrees), the key of its joint
    property, the values of the program's columns by key, and in a probabilistic analysis the
    distributions of the dip and of the dip direction, or the Fisher dispersion (a deviation in degrees
    or a K, as the table says; NaN: none)."""

    dip: float = 40.0
    dip_direction: float = 180.0
    property: str = ""
    extra: Mapping[str, object] = field(default_factory=dict)
    dip_stats: DistributionValue = DistributionValue()
    dip_direction_stats: DistributionValue = DistributionValue()
    dispersion: float = math.nan

    def __eq__(self, other) -> bool:
        # a row without a dispersion is the same as another without one (RF-4): the equality a
        # dataclass writes compares the NaN with ==, false since Python 3.13 even for the default
        if other.__class__ is not self.__class__:
            return NotImplemented
        same_dispersion = self.dispersion == other.dispersion or (
            math.isnan(self.dispersion) and math.isnan(other.dispersion))
        return same_dispersion and (self.dip, self.dip_direction, self.property, self.extra, self.dip_stats,
                                    self.dip_direction_stats) == (other.dip, other.dip_direction, other.property,
                                                                  other.extra, other.dip_stats,
                                                                  other.dip_direction_stats)

    def replace(self, **changes) -> JointRow:
        return dataclasses.replace(self, **changes)


# ------------------------------------------------------------ joint properties (RF-10, RF-12)


def _strength_defaults() -> dict[StrengthModel, tuple[float, ...]]:
    return {model: tuple(p.default for p in info.parameters) for model, info in MODELS.items()}


@dataclass(frozen=True)
class JointProperty:
    """A joint property (spec 005): ``key`` (the program's), ``name``, ``colour`` (``#rrggbb``), its
    ``model``, the ``parameters`` of each model in the order of ``MODELS[model].parameters`` (kept for
    the three, RF-10), its ``waviness`` (degrees), and in a probabilistic analysis the
    ``distributions`` of its parameters by key (``"cohesion"``, ``"waviness_angle"``…) and the
    correlation of cohesion and friction of Mohr-Coulomb. ``extra`` holds what the program's pages
    keep (RF-12)."""

    key: str
    name: str
    colour: str
    model: StrengthModel = StrengthModel.MOHR_COULOMB
    parameters: Mapping[StrengthModel, tuple[float, ...]] = field(default_factory=_strength_defaults)
    waviness: float = 0.0
    distributions: Mapping[str, DistributionValue] = field(default_factory=dict)
    correlate: bool = False
    correlation: float = DEFAULT_CORRELATION
    extra: Mapping[str, object] = field(default_factory=dict)

    @classmethod
    def default(cls, key: str, name: str, colour: str) -> JointProperty:
        """A new property with the defaults of spec 005 (B1)."""

        return cls(key, name, colour)

    def values(self) -> np.ndarray:
        """The parameters of its model as the core takes them, ``(4,)`` (an unused slot is 0)."""

        out = np.zeros(4)
        given = self.parameters[self.model]
        out[:len(given)] = given
        return out

    def parameter(self, key: str) -> float:
        """The value of the parameter ``key`` of its model."""

        keys = [p.key for p in MODELS[self.model].parameters]
        return self.parameters[self.model][keys.index(key)]

    def with_parameter(self, key: str, value: float) -> JointProperty:
        """A copy with the parameter ``key`` of its model set to ``value``."""

        keys = [p.key for p in MODELS[self.model].parameters]
        values = list(self.parameters[self.model])
        values[keys.index(key)] = float(value)
        parameters = dict(self.parameters)
        parameters[self.model] = tuple(values)
        return dataclasses.replace(self, parameters=parameters)

    def replace(self, **changes) -> JointProperty:
        return dataclasses.replace(self, **changes)


# ------------------------------------------------------------ bolts and shotcrete (RF-13, RF-15, RF-17)

_BOLT_KEYS = [p.key for p in BOLT_PARAMETERS]


def _bolt_defaults() -> dict[BoltType, tuple[float, ...]]:
    return {kind: tuple(info.defaults) for kind, info in BOLT_TYPES.items()}


@dataclass(frozen=True)
class BoltProperty:
    """A bolt property (spec 008): ``key``, ``name``, ``colour``, its ``kind``, the ``parameters`` of each
    type in the order of ``BOLT_PARAMETERS`` (kept for the seven, RF-13), the ``table`` distance (m)
    – capacity (kN) of a user-defined bolt, whether it is ``active`` (Method A; else passive, Method B),
    whether it uses its orientation efficiency and by which method, and whether it uses its shear
    capacity. The defaults are those of the dialogues of the reference programs: active, with the cosine
    efficiency, without shear (analysis of their interface, captures 094 and 101–103)."""

    key: str
    name: str
    colour: str
    kind: BoltType = BoltType.MECHANICAL
    parameters: Mapping[BoltType, tuple[float, ...]] = field(default_factory=_bolt_defaults)
    table: tuple[tuple[float, float], ...] = ()
    active: bool = True
    use_efficiency: bool = True
    efficiency: EfficiencyMethod = EfficiencyMethod.COSINE
    use_shear: bool = False
    extra: Mapping[str, object] = field(default_factory=dict)

    @classmethod
    def default(cls, key: str, name: str, colour: str) -> BoltProperty:
        """A new property with the defaults of spec 008 (B1)."""

        return cls(key, name, colour)

    def values(self) -> np.ndarray:
        """The six parameters of its type as the core takes them."""

        return np.array(self.parameters[self.kind], dtype=float)

    def parameter(self, key: str) -> float:
        return self.parameters[self.kind][_BOLT_KEYS.index(key)]

    def with_parameter(self, key: str, value: float) -> BoltProperty:
        values = list(self.parameters[self.kind])
        values[_BOLT_KEYS.index(key)] = float(value)
        parameters = dict(self.parameters)
        parameters[self.kind] = tuple(values)
        return dataclasses.replace(self, parameters=parameters)

    @property
    def efficiency_method(self) -> EfficiencyMethod:
        """The efficiency method the core takes: ``NONE`` when it is not used."""

        return self.efficiency if self.use_efficiency else EfficiencyMethod.NONE

    def table_array(self, rows: int | None = None) -> np.ndarray:
        """Its table as the core takes it, ``(rows, 2)``, padded with rows of NaN at the end."""

        rows = max(len(self.table), 2) if rows is None else rows
        out = np.full((rows, 2), np.nan)
        if self.table:
            out[:len(self.table)] = self.table
        return out

    def replace(self, **changes) -> BoltProperty:
        return dataclasses.replace(self, **changes)


@dataclass(frozen=True)
class Shotcrete:
    """Shotcrete (spec 008, RF-17): thickness (m), shear strength (kPa) and unit weight (kN/m³)."""

    thickness: float = SHOTCRETE_THICKNESS
    strength: float = SHOTCRETE_STRENGTH
    unit_weight: float = SHOTCRETE_UNIT_WEIGHT

    def replace(self, **changes) -> Shotcrete:
        return dataclasses.replace(self, **changes)


def shotcrete_strength_from_compressive(compressive: float) -> float:
    """An estimate of the shear strength of shotcrete from its 28-day compressive strength f'c, both in
    kPa: τ = 0.2·√f'c with both in MPa, the simplified form of the Canadian standard CSA A23.3, cited by
    the help of the reference programs as a way to choose the datum (spec 008: a help of the dialogue,
    not part of the calculation). NaN for a strength that is negative or not finite."""

    compressive = float(compressive)
    if not math.isfinite(compressive) or compressive < 0.0:
        return math.nan
    return 0.2 * math.sqrt(compressive / 1000.0) * 1000.0


def table_problem(points: Sequence[tuple[float, float]]) -> str | None:
    """Why a table distance–capacity of a user-defined bolt is bad (spec 008, RF-21), or None: fewer than
    two points, distances that do not grow, or a value that is negative or not finite."""

    points = [tuple(map(float, p)) for p in points]
    if len(points) < 2:
        return "too_few_points"
    if not all(math.isfinite(v) for p in points for v in p):
        return "not_finite"
    if any(v < 0.0 for p in points for v in p):
        return "negative_value"
    if any(b[0] <= a[0] for a, b in zip(points, points[1:])):
        return "distances_not_growing"
    return None


# ------------------------------------------------------------ pasting (RF-6, RF-7)

_SEPARATORS = (";", "\t", ",")


@dataclass(frozen=True)
class PasteColumn:
    """A column text can be pasted into: its ``key`` and how a cell is read: ``"dip"`` (a number in
    [0°, 90°]), ``"azimuth"`` (a number taken to [0°, 360°)), ``"number"`` (in [``minimum``,
    ``maximum``]) or ``"choice"`` (one of ``choices``, a mapping text → value, read without case)."""

    key: str
    kind: str
    minimum: float = -math.inf
    maximum: float = math.inf
    choices: Mapping[str, object] = field(default_factory=dict)


class PasteIssue(NamedTuple):
    """A pasted line that was not taken: its ``line`` (from 1), the ``reason`` (``not_numeric``,
    ``dip_out_of_range``, ``out_of_range``, ``unknown_choice``) and its ``text``."""

    line: int
    reason: str
    text: str


class PasteResult(NamedTuple):
    """What a pasted text gives: the ``rows`` taken, (line, {column key: value}) with only the cells
    that were given, the ``issues`` of the lines left out, and whether there were ``extra_columns``
    beyond the last column of the table (they are ignored)."""

    rows: tuple[tuple[int, dict], ...]
    issues: tuple[PasteIssue, ...]
    extra_columns: bool


def _split(text: str) -> tuple[list[tuple[int, list[str]]], bool]:
    """The non-empty lines of ``text`` with their number and cells, and whether a comma is a decimal
    mark: the separator is the first of «;», tab and «,» in the first line that is not empty, as in the
    CSV of spec 011; with the first two, a comma is a decimal mark."""

    lines = [(number, line) for number, line in enumerate(str(text).splitlines(), 1) if line.strip()]
    if not lines:
        return [], False
    separator = next((s for s in _SEPARATORS if s in lines[0][1]), None)
    comma = separator in (";", "\t")
    rows = [(number, [cell.strip() for cell in (line.split(separator) if separator else [line])])
            for number, line in lines]
    return rows, comma


def _number(cell: str, comma: bool) -> float:
    if comma and "," in cell and "." not in cell:
        cell = cell.replace(",", ".")
    return read_number(cell)


def parse_rows(text: str, columns: Sequence[PasteColumn], start: int = 0) -> PasteResult:
    """The rows of a text copied from a spreadsheet, read into ``columns`` from the column ``start``
    (RF-6, RF-7). An empty cell is not given (the cell it lands on keeps its value); a line with a
    cell that cannot be read is left out whole, with its reason."""

    lines, comma = _split(text)
    targets = list(columns)[start:]
    rows, issues, extra = [], [], False
    for number, cells in lines:
        if len(cells) > len(targets):
            extra = True
        row, reason = {}, None
        for column, cell in zip(targets, cells):
            if not cell:
                continue
            if column.kind == "choice":
                found = {str(k).strip().lower(): v for k, v in column.choices.items()}.get(cell.lower())
                if found is None:
                    reason = "unknown_choice"
                    break
                row[column.key] = found
                continue
            try:
                value = _number(cell, comma)
            except ValueError:
                reason = "not_numeric"
                break
            if column.kind == "dip" and not 0.0 <= value <= 90.0:
                reason = "dip_out_of_range"
                break
            if column.kind == "azimuth":
                value = value % 360.0
            elif column.kind == "number" and not column.minimum <= value <= column.maximum:
                reason = "out_of_range"
                break
            row[column.key] = value
        if reason is None:
            rows.append((number, row))
        else:
            issues.append(PasteIssue(number, reason, ", ".join(cells)))
    return PasteResult(tuple(rows), tuple(issues), extra)


def format_cell(value: float, decimals: int) -> str:
    """A number as a copied cell is written: a decimal point and no trailing zeros."""

    text = format_number(value, decimals)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


# ------------------------------------------------------------ the CSV of a user-defined bolt (RF-15)


class TableFileError(ValueError):
    """A CSV of a user-defined bolt that cannot be read: ``reason`` (``empty``, ``not_numeric``,
    ``too_few_columns``) and the ``line`` (from 1) where, if any."""

    def __init__(self, reason: str, line: int | None = None):
        # a message for a log; the interface says it with reasons.table_file_text
        super().__init__("the table cannot be read: %s%s" % (reason, " (line %d)" % line if line else ""))
        self.reason = reason
        self.line = line


def write_table_csv(points: Sequence[tuple[float, float]], units: Units) -> str:
    """The text of a CSV with a table distance–capacity (RF-15), in the units of ``units``: a header with
    the units, a comma between the columns and a decimal point."""

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    # a file format, the same in every language (spec 016, plan: «Modelo de datos»)
    writer.writerow(["Distance (%s)" % units.symbol(Quantity.LENGTH), "Capacity (%s)" % units.symbol(Quantity.FORCE)])
    for distance, capacity in points:
        writer.writerow([format_cell(units.shown(distance, Quantity.LENGTH), 8),
                         format_cell(units.shown(capacity, Quantity.FORCE), 8)])
    return out.getvalue()


def read_table_csv(text: str, units: Units) -> tuple[tuple[float, float], ...]:
    """The table distance–capacity of a CSV (RF-15), its values in the units of ``units``, taken to the
    internal ones. The separator and the decimal mark as :func:`parse_rows`; a first line that is not a
    number is a header; empty lines are left out. Any line that cannot be read refuses the whole file
    (:class:`TableFileError`)."""

    lines, comma = _split(text)
    if not lines:
        raise TableFileError("empty")
    points = []
    for index, (number, cells) in enumerate(lines):
        if len(cells) < 2:
            raise TableFileError("too_few_columns", number)
        try:
            distance, capacity = _number(cells[0], comma), _number(cells[1], comma)
        except ValueError:
            if index == 0:
                continue  # a header
            raise TableFileError("not_numeric", number) from None
        points.append((units.internal(distance, Quantity.LENGTH), units.internal(capacity, Quantity.FORCE)))
    if not points:
        raise TableFileError("empty")
    return tuple(points)
