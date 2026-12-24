# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What an import of joints gives (spec 011, RF-11–RF-14).

A :class:`JointImport` holds every pole read, with its plane, set, quantity, Terzaghi weight,
traverse and line; the sets and the user planes of the file; the rows left out and the notices, each
with its line and a :class:`~ogr_coreblock.orientation.Code`; and the keys of what the file brings and
is never imported. The program chooses what to take. Angles in degrees with the convention of spec 002.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import IntEnum
from typing import NamedTuple

import numpy as np

from ..statistics.results import SetStatisticsResult
from ..statistics.sets import DEFAULT_CONE_LEVELS, set_statistics


class JointSource(IntEnum):
    """Where an import comes from (RF-1, RF-5)."""

    #: the project archive (ZIP) of the stereonet program, with its data and, if any, its views
    ARCHIVE = 1
    #: the data text of the stereonet program on its own
    DATA = 2
    #: a CSV table
    CSV = 3
    #: the results file that version 9 of the stereonet program exports (RF-16)
    RESULTS = 4


class OrientationFormat(IntEnum):
    """How the two orientation columns of a file are read (RF-2, RF-5)."""

    #: dip and dip direction of the plane
    DIP_DIRECTION = 1
    #: strike by the right-hand rule (the dip direction is the strike plus 90°) and dip
    STRIKE_RIGHT = 2
    #: trend and plunge of the pole of the plane
    POLE_TREND_PLUNGE = 3
    #: strike by the left-hand rule (the dip direction is the strike minus 90°) and dip; only in CSV
    #: (the stereonet files of the samples have none: spec 011, «Fuera de alcance»)
    STRIKE_LEFT = 4


class JointImportError(ValueError):
    """A file that is not imported at all (RF-7): ``reason``, a key the interface translates
    (``not_a_joint_file``, ``version_unknown``, ``orientation_format_unknown``, ``archive_unsafe``,
    ``archive_too_large``, ``archive_damaged``, ``no_data``, ``option_not_applicable``,
    ``csv_columns_unknown``), and ``found``, what was found instead
    (a first line, a version, a format, a member of the archive, an argument), or None."""

    def __init__(self, reason: str, found: str | None = None):
        super().__init__(f"{reason}: {found}" if found is not None else reason)
        self.reason = reason
        self.found = found


@dataclass(frozen=True)
class JointSet:
    """A set of joints of the file (RF-3, RF-11): its number ``id`` (≥ 1, the one in the set column of
    each pole, or its position in a file that names them) and its ``name`` ("" when the file gives none)."""

    id: int
    name: str


@dataclass(frozen=True)
class UserPlane:
    """A plane the user drew on the stereonet (RF-4): its number, its ``label`` and its plane."""

    id: int
    label: str
    dip: float
    dip_direction: float


@dataclass(frozen=True)
class RowIssue:
    """A row left out or a notice (RF-6): its ``line`` in the text, or its position among the poles of a
    results file (from 1), its ``code`` (a
    :class:`~ogr_coreblock.orientation.Code`) and the ``text`` of what was read."""

    line: int
    code: int
    text: str


class ImportSummary(NamedTuple):
    """What an import brought (RF-13): the number of ``sets``, of ``poles`` (rows read), of
    ``measures`` (the sum of their quantities) and of ``user_planes``; how many rows were ``skipped``
    and how many ``notices``; the ``declination`` applied, in degrees; and the keys of what the file
    brings and is ``not_imported`` (RF-14)."""

    sets: int
    poles: int
    measures: float
    user_planes: int
    skipped: int
    notices: int
    declination: float
    not_imported: tuple


@dataclass(frozen=True)
class JointImport:
    """The joints read from a file (RF-11).

    ``source`` (:class:`JointSource`), ``version`` (of the stereonet file, "" for CSV),
    ``orientation_format`` (the global one, :class:`OrientationFormat`), ``declination`` (added to
    every azimuth) and ``min_bias`` (the minimum bias angle of the Terzaghi weights; NaN for a results
    file, which brings them computed), in degrees. Per
    pole, (P,) each: its plane ``dip`` and ``dip_direction``; its ``quantity``; its ``terzaghi`` weight
    (1 without a traverse, NaN if its traverse has no orientation that can be read); its ``set_id`` (0 when it has no set); the ``line`` of its row; and its
    ``traverse`` (a tuple of P identifiers, "" without one). ``sets`` and ``user_planes``, tuples of
    :class:`JointSet` and :class:`UserPlane`; ``skipped`` and ``notices``, tuples of
    :class:`RowIssue`; ``not_imported``, a tuple of keys (RF-14)."""

    source: int
    version: str
    orientation_format: int
    declination: float
    min_bias: float
    dip: np.ndarray
    dip_direction: np.ndarray
    quantity: np.ndarray
    terzaghi: np.ndarray
    set_id: np.ndarray
    line: np.ndarray
    traverse: tuple
    sets: tuple
    user_planes: tuple
    skipped: tuple
    notices: tuple
    not_imported: tuple

    @classmethod
    def from_file(cls, path, views=None, declination=None, min_bias=None) -> "JointImport":
        """The joints of a project of the stereonet program, version 7 or 8, or of the results file of its
        version 9: see :func:`ogr_coreblock.io.stereonet.read_joint_file` (RF-1–RF-4, RF-6, RF-7, RF-10,
        RF-14, RF-16–RF-19)."""

        from .stereonet import read_joint_file

        return read_joint_file(path, views=views, declination=declination, min_bias=min_bias)

    @classmethod
    def from_csv(cls, path, orientation=None, strike_rule: str = "right", declination: float = 0.0) -> "JointImport":
        """The joints of a CSV table: see :func:`ogr_coreblock.io.table.read_joint_csv` (RF-5, RF-6)."""

        from .table import read_joint_csv

        return read_joint_csv(path, orientation=orientation, strike_rule=strike_rule, declination=declination)

    def set_statistics(self, weighted: bool = False, levels=DEFAULT_CONE_LEVELS) -> SetStatisticsResult:
        """The statistics of each set of ``sets``, in their order (RF-8, RF-9, RF-11): those of
        :func:`~ogr_coreblock.statistics.set_statistics` with the poles of the set and their quantities,
        and their Terzaghi weights if ``weighted``. A set without poles has ``NOT_ENOUGH_VALUES``."""

        members = [np.flatnonzero(self.set_id == joint_set.id) for joint_set in self.sets]
        size = max([len(m) for m in members] + [1])
        shape = (len(self.sets), size)
        dip, dip_direction = np.zeros(shape), np.zeros(shape)
        quantity, weight = np.zeros(shape), np.ones(shape)
        for i, m in enumerate(members):
            dip[i, :len(m)], dip_direction[i, :len(m)] = self.dip[m], self.dip_direction[m]
            quantity[i, :len(m)] = self.quantity[m]
            if weighted:
                weight[i, :len(m)] = self.terzaghi[m]
        return set_statistics(dip, dip_direction, quantity, weight, levels=levels)

    def without_duplicates(self) -> tuple["JointImport", int]:
        """This import without the poles whose plane is that of an earlier one, as read (to 1e-9°), and
        how many were left out (RF-12). The sets, user planes and lists stay; this one does not change."""

        seen: set[tuple[float, float]] = set()
        keep = []
        for i, key in enumerate(zip(np.round(self.dip, 9), np.round(self.dip_direction, 9))):
            if key not in seen:
                seen.add(key)
                keep.append(i)
        keep = np.array(keep, dtype=int)
        return replace(self, dip=self.dip[keep], dip_direction=self.dip_direction[keep], quantity=self.quantity[keep],
                       terzaghi=self.terzaghi[keep], set_id=self.set_id[keep], line=self.line[keep],
                       traverse=tuple(self.traverse[i] for i in keep)), len(self.dip) - len(keep)

    def summary(self) -> ImportSummary:
        """What was imported and what was not (RF-13)."""

        return ImportSummary(len(self.sets), len(self.dip), float(np.sum(self.quantity)), len(self.user_planes),
                             len(self.skipped), len(self.notices), self.declination, self.not_imported)
