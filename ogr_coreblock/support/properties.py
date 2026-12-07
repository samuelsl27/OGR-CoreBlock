# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The bolt types, their parameters and defaults, and the codes of how a bolt deforms and fails
(spec 008, RF-3–RF-7, RF-9, RF-10, RF-15).

A bolt property is a few arrays (plan 008, «Decisiones»), as the joint property of spec 005: the
type of each bolt (a :class:`BoltType`), its parameters ``(…, 6)`` in the fixed order of
:data:`BOLT_PARAMETERS`, a table distance–capacity for the user-defined type, and its options (the
efficiency method, whether the shear capacity is used and whether it is active). The slot a type
does not use is ignored. Forces in kN, bond strength in kN/m, lengths in m.

The core has no interface texts (AGENTS.md, rule 2): a type and a parameter are named by a key in
English that the interface translates. The values of the enumerations are public interface: they
are only ever appended, never renumbered.
"""

from __future__ import annotations

import math
from enum import IntEnum
from typing import NamedTuple

import numpy as np


class BoltType(IntEnum):
    """The type of a bolt. There is no type 0: an array left at zero is not a bolt by accident."""

    #: a fixed force along the bolt, without efficiency or shear (RF-3)
    SIMPLE = 1
    #: the least of the tensile, plate and anchor capacities, wherever the joint cuts it (RF-4)
    MECHANICAL = 2
    #: pullout, tensile and stripping along a bonded length measured from its end (RF-5)
    GROUTED = 3
    #: a grouted dowel bonded along its whole length (RF-6)
    CABLE = 4
    #: a frictional bolt bonded along its whole length (RF-6)
    SPLIT_SET = 5
    #: a frictional bolt bonded along its whole length, with a higher bond by default (RF-6)
    SWELLEX = 6
    #: a table distance–capacity given by the user (RF-7)
    USER_DEFINED = 7


class EfficiencyMethod(IntEnum):
    """How the efficiency of a bolt follows from its orientation (RF-12)."""

    #: the efficiency is not used: e = 1
    NONE = 0
    #: e = −b̂ · ŝ («Cosine Tension/Shear»)
    COSINE = 1
    #: e = f / (f + g), f = −b̂ · ŝ, g = |(b̂ × ẑ) · ŝ| («Linear Tension/Shear»)
    LINEAR = 2
    #: e = 1 in the modes A–D and 0 in E and F (the first version of the program for tunnels)
    BINARY = 3


class DeformationMode(IntEnum):
    """How a bolt deforms where it crosses the joint it leaves the block by (Windsor 1996; RF-10)."""

    #: no mode: an invalid case, a bolt without anchorage or a block that does not move
    NONE = 0
    #: a joint that opens; tension and shear, the bolt lying closer to the joint than the movement
    A = 1
    #: a joint that opens; pure tension, the bolt along the movement
    B = 2
    #: a joint that opens; tension and shear, the bolt lying farther from the joint than the movement
    C = 3
    #: a joint the block slides on; shear and tension, the bolt gets longer
    D = 4
    #: a joint the block slides on; pure shear, the bolt across the movement
    E = 5
    #: a joint the block slides on; shear and compression, the bolt gets shorter
    F = 6


class BoltFailure(IntEnum):
    """The potential failure mode of a bolt (RF-15): what limits the force it applies."""

    NONE = 0
    #: the anchored length pulls out of the rock (or the anchor of a mechanically anchored bolt fails)
    PULLOUT = 1
    #: the bar breaks in tension
    TENSILE = 2
    #: the plate fails and the bonded length inside the block slips: the block leaves with the bolt
    STRIPPING = 3
    #: the shear capacity is applied
    SHEAR = 4
    #: mode F with the efficiency and without the shear capacity: no force
    COMPRESSION = 5
    #: the capacity of the table of a user-defined bolt
    USER_DEFINED = 6
    #: the force of a simple bolt
    SIMPLE_FORCE = 7


class BoltParameter(NamedTuple):
    """One slot of the parameters of a bolt: its key (translated by the interface), its symbol and
    its unit."""

    key: str
    symbol: str
    unit: str


class BoltTypeInfo(NamedTuple):
    """A bolt type: its key, the slots it uses (besides the shear capacity, which every type but the
    simple one uses when asked) and its default parameters in the order of the slots."""

    key: str
    slots: tuple[int, ...]
    defaults: tuple[float, ...]


#: The number of slots of the parameters of a bolt, ``(…, BOLT_PARAMETER_SLOTS)``.
BOLT_PARAMETER_SLOTS = 6

TENSILE, PLATE, ANCHOR, BOND, BONDED_LENGTH, SHEAR = range(BOLT_PARAMETER_SLOTS)

#: The slots: the tensile capacity T (the force F of a simple bolt), the plate capacity P, the
#: anchor capacity A, the bond strength B per metre of bolt, the bonded length Lb measured from the
#: end of the bolt (infinite, or longer than the bolt: the whole bolt) and the shear capacity S.
BOLT_PARAMETERS: tuple[BoltParameter, ...] = (
    BoltParameter("tensile_capacity", "T", "kN"),
    BoltParameter("plate_capacity", "P", "kN"),
    BoltParameter("anchor_capacity", "A", "kN"),
    BoltParameter("bond_strength", "B", "kN/m"),
    BoltParameter("bonded_length", "Lb", "m"),
    BoltParameter("shear_capacity", "S", "kN"),
)

_INF = math.inf

#: The seven types (RF-3–RF-7) with their defaults (RF-9): the «default capacity values» of table
#: 2.1.5 of the verification manual of the slope wedge program, which agree with the dialogues of
#: the program for slopes (spec 008, «Decisiones»).
BOLT_TYPES: dict[BoltType, BoltTypeInfo] = {
    BoltType.SIMPLE: BoltTypeInfo("simple_bolt_force", (TENSILE,), (100.0, 0.0, 0.0, 0.0, _INF, 0.0)),
    BoltType.MECHANICAL: BoltTypeInfo("mechanically_anchored", (TENSILE, PLATE, ANCHOR),
                                      (100.0, 100.0, 100.0, 0.0, _INF, 10.0)),
    BoltType.GROUTED: BoltTypeInfo("grouted_dowel", (TENSILE, PLATE, BOND, BONDED_LENGTH),
                                   (240.0, 100.0, 0.0, 340.0, _INF, 20.0)),
    BoltType.CABLE: BoltTypeInfo("cable_bolt", (TENSILE, PLATE, BOND), (200.0, 100.0, 0.0, 340.0, _INF, 20.0)),
    BoltType.SPLIT_SET: BoltTypeInfo("split_set", (TENSILE, PLATE, BOND), (100.0, 50.0, 0.0, 30.0, _INF, 10.0)),
    BoltType.SWELLEX: BoltTypeInfo("swellex", (TENSILE, PLATE, BOND), (100.0, 50.0, 0.0, 120.0, _INF, 10.0)),
    BoltType.USER_DEFINED: BoltTypeInfo("user_defined", (), (0.0, 0.0, 0.0, 0.0, _INF, 0.0)),
}

#: The defaults of shotcrete (RF-17), those of the dialogue of the program for slopes: thickness (m),
#: shear strength (kPa) and unit weight (kN/m³).
SHOTCRETE_THICKNESS = 0.1
SHOTCRETE_STRENGTH = 1000.0
SHOTCRETE_UNIT_WEIGHT = 26.0

# ------------------------------------------------------------ checks (private)

#: per type, the slots that must be finite and ≥ 0 (the bonded length may be infinite)
_USED = np.zeros((len(BoltType) + 1, BOLT_PARAMETER_SLOTS), dtype=bool)
for _kind, _info in BOLT_TYPES.items():
    _USED[int(_kind), list(_info.slots)] = True


def known_kind(kind: np.ndarray) -> np.ndarray:
    """Whether each value of ``kind`` is a :class:`BoltType`."""

    return np.isin(kind, [int(k) for k in BoltType])


def bad_parameters(kind: np.ndarray, params: np.ndarray, shear: np.ndarray) -> np.ndarray:
    """Whether the parameters ``params`` (…, 6) of bolts of known types ``kind`` (…) are bad (RF-21):
    a slot the type uses, or the shear capacity where ``shear`` asks for it (not for a simple bolt),
    that is NaN, negative or infinite (the bonded length may be infinite)."""

    used = _USED[np.where(known_kind(kind), kind, 0).astype(int)]
    used[..., SHEAR] |= np.asarray(shear, dtype=bool) & (kind != BoltType.SIMPLE)
    with np.errstate(invalid="ignore"):
        good = (params >= 0.0) & (np.isfinite(params) | (np.arange(BOLT_PARAMETER_SLOTS) == BONDED_LENGTH))
    return (used & ~good).any(axis=-1)


def bad_table(kind: np.ndarray, table: np.ndarray) -> np.ndarray:
    """Whether the tables ``table`` (…, K, 2) of user-defined bolts are bad (RF-21): fewer than two
    points (rows all NaN are padding, at the end), a distance that does not grow, or a distance or a
    capacity that is NaN, infinite or negative. The tables of other types are not looked at."""

    user = kind == BoltType.USER_DEFINED
    bad = np.zeros(np.shape(kind), dtype=bool)
    if not user.any():
        return bad
    table = table[user]
    padding = np.isnan(table).all(axis=-1)
    real = ~padding
    count = real.sum(axis=-1)
    with np.errstate(invalid="ignore"):
        values_ok = (np.isfinite(table) & (table >= 0.0)).all(axis=-1) | padding
        # padding only after the last point
        order_ok = ~(padding[..., :-1] & real[..., 1:]).any(axis=-1)
        d = table[..., 0]
        grows = (np.diff(d, axis=-1) > 0.0) | ~(real[..., 1:] & real[..., :-1])
    bad[user] = (count < 2) | ~values_ok.all(axis=-1) | ~order_ok | ~grows.all(axis=-1)
    return bad


def known_method(method: np.ndarray) -> np.ndarray:
    """Whether each value of ``method`` is an :class:`EfficiencyMethod`."""

    return np.isin(method, [int(k) for k in EfficiencyMethod])

