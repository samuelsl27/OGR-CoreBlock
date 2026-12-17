# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The partial factors and the design standards (spec 009, RF-1–RF-7, RF-14, RF-15).

A design standard is fifteen partial factors in the fixed order of :class:`Factor` (the rows of the
dialogue «Partial Factors» of the reference programs, analysis of their interface): the factors on
the actions multiply them, the factors on the materials, the resistance, the anchorages and the
shotcrete divide them. In the calculations a standard is an array ``factors`` (15,) or (N, 15), as
the parameters of a joint (spec 005); :class:`DesignStandard` names one for the programs and the
editor (spec 016c).

The core has no interface texts (AGENTS.md, rule 2): a factor, its group, a predefined standard and
a class of load are named by a key in English that the interface translates. The values of the
enumerations are public interface: they are only ever appended, never renumbered.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import IntEnum
from types import MappingProxyType
from typing import NamedTuple

import numpy as np


class Factor(IntEnum):
    """The position of each partial factor in a standard (RF-1), as the rows of the dialogue."""

    #: γG on the permanent actions that destabilise (×); the whole weight of the block (RF-12)
    PERMANENT_UNFAVOURABLE = 0
    #: γG on the permanent actions that stabilise (×)
    PERMANENT_FAVOURABLE = 1
    #: γQ on the variable actions that destabilise (×)
    VARIABLE_UNFAVOURABLE = 2
    #: γQ on the variable actions that stabilise (×); 0 in Eurocode 7
    VARIABLE_FAVOURABLE = 3
    #: γc′ on the cohesion (and the tensile strength) of Mohr-Coulomb (÷)
    EFFECTIVE_COHESION = 4
    #: γφ′ on tan φ′ (and tan i) of Mohr-Coulomb (÷)
    SHEARING_RESISTANCE = 5
    #: γγ on the weight (÷)
    WEIGHT_DENSITY = 6
    #: on the strength of Barton-Bandis and of the power curve (÷)
    SHEAR_STRENGTH_OTHER_MODELS = 7
    #: γRe on the whole strength of a joint face (÷)
    EARTH_RESISTANCE = 8
    #: γa on the tensile and plate capacities of a bolt, its simple force and its table (÷)
    ANCHORAGE_TENSILE_AND_PLATE = 9
    #: γa on the bond strength and the anchor capacity of a bolt: its pullout (÷)
    ANCHORAGE_BOND = 10
    #: γa on the shear capacity of a bolt (÷)
    ANCHORAGE_SHEAR = 11
    #: on the seismic coefficient (×)
    SEISMIC_COEFFICIENT = 12
    #: on the force of the water (×)
    WATER_PRESSURE = 13
    #: on the shear strength of shotcrete (÷)
    SHOTCRETE_SHEAR_STRENGTH = 14


class FactorInfo(NamedTuple):
    """One partial factor: its key (translated by the interface), its symbol (empty when the
    dialogue of the reference programs gives it none), its group (a key), whether it divides the
    value it acts on (else it multiplies it) and whether it may be 0."""

    key: str
    symbol: str
    group: str
    divides: bool
    zero_allowed: bool


def _info(factor: Factor, symbol: str, group: str, divides: bool, zero: bool = False) -> FactorInfo:
    return FactorInfo(factor.name.lower(), symbol, group, divides, zero)


#: The fifteen partial factors in the order of :class:`Factor` (RF-1), grouped as the dialogue of the
#: reference programs: actions (A), material parameters (M), resistance (R), anchorage (R), seismic,
#: water and shotcrete.
FACTORS: tuple[FactorInfo, ...] = (
    _info(Factor.PERMANENT_UNFAVOURABLE, "γG", "permanent_actions", False),
    _info(Factor.PERMANENT_FAVOURABLE, "γG", "permanent_actions", False),
    _info(Factor.VARIABLE_UNFAVOURABLE, "γQ", "variable_actions", False),
    _info(Factor.VARIABLE_FAVOURABLE, "γQ", "variable_actions", False, zero=True),
    _info(Factor.EFFECTIVE_COHESION, "γc′", "material_parameters", True),
    _info(Factor.SHEARING_RESISTANCE, "γφ′", "material_parameters", True),
    _info(Factor.WEIGHT_DENSITY, "γγ", "material_parameters", True),
    _info(Factor.SHEAR_STRENGTH_OTHER_MODELS, "", "material_parameters", True),
    _info(Factor.EARTH_RESISTANCE, "γRe", "resistance", True),
    _info(Factor.ANCHORAGE_TENSILE_AND_PLATE, "γa", "anchorage", True),
    _info(Factor.ANCHORAGE_BOND, "γa", "anchorage", True),
    _info(Factor.ANCHORAGE_SHEAR, "γa", "anchorage", True),
    _info(Factor.SEISMIC_COEFFICIENT, "", "seismic", False),
    _info(Factor.WATER_PRESSURE, "", "water", False),
    _info(Factor.SHOTCRETE_SHEAR_STRENGTH, "", "shotcrete", True),
)

#: The number of partial factors of a standard, ``factors`` (…, FACTOR_SLOTS).
FACTOR_SLOTS = len(FACTORS)


class LoadAction(IntEnum):
    """Whether a load is permanent or variable (RF-12), as the program classifies it. There is no
    action 0: an array left at zero is not a load by accident."""

    PERMANENT = 1
    VARIABLE = 2


class LoadEffect(IntEnum):
    """Whether a load destabilises the block, stabilises it or takes no factor (RF-12), as the
    program classifies it."""

    UNFAVOURABLE = 1
    FAVOURABLE = 2
    #: no partial factor (×1)
    NEUTRAL = 3


_KEYS = {info.key: Factor(slot) for slot, info in enumerate(FACTORS)}


class FactorError(ValueError):
    """A partial factor that is refused (RF-7): ``key`` is the key of the factor (None when the
    standard does not have its fifteen factors) and ``value`` what was given."""

    def __init__(self, message: str, key: str | None = None, value=None):
        super().__init__(message)
        self.key = key
        self.value = value


def _bad(slot: int, value) -> bool:
    """Whether ``value`` cannot be the factor ``slot``: not a finite number, or not positive (the
    favourable variable one may be 0)."""

    try:
        value = float(value)
    except (TypeError, ValueError):
        return True
    if not math.isfinite(value):
        return True
    return value < 0.0 if FACTORS[slot].zero_allowed else value <= 0.0


def _slot(key: str | int) -> Factor:
    if isinstance(key, str):
        if key not in _KEYS:
            raise FactorError(f"unknown partial factor {key!r}", key)
        return _KEYS[key]
    return Factor(key)


@dataclass(frozen=True)
class DesignStandard:
    """A design standard (RF-1, RF-15): its ``name`` (the key of a predefined standard, which the
    interface translates, or the name the user gave it), its fifteen ``factors`` in the order of
    :class:`Factor` and whether it is ``predefined``. Read-only (RF-5): a change is a new standard
    (:meth:`derive`). Its factors are checked when it is made (RF-7, :class:`FactorError`)."""

    name: str
    factors: tuple[float, ...]
    predefined: bool = False

    def __post_init__(self):
        factors = tuple(self.factors)
        if len(factors) != FACTOR_SLOTS:
            raise FactorError(f"a standard has {FACTOR_SLOTS} partial factors, got {len(factors)}")
        for slot, value in enumerate(factors):
            if _bad(slot, value):
                key = FACTORS[slot].key
                raise FactorError(f"partial factor {key!r} must be a finite positive number, got {value!r}",
                                  key, value)
        object.__setattr__(self, "factors", tuple(float(v) for v in factors))
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("a design standard needs a name")

    @property
    def over_design(self) -> bool:
        """Whether its factor of safety is an over-design factor (RF-14): every standard but the
        predefined «none», a user standard with all its factors 1 included."""

        return not (self.predefined and self.name == "none")

    @property
    def values(self) -> np.ndarray:
        """Its factors as a new array (15,), what the calculations take as ``factors``."""

        return np.array(self.factors, dtype=float)

    def factor(self, key: str | int) -> float:
        """The factor of ``key`` (its key in :data:`FACTORS` or a :class:`Factor`)."""

        return self.factors[_slot(key)]

    def derive(self, name: str, existing: Iterable[str] = (), **changes: float) -> DesignStandard:
        """A user standard that starts from this one (RF-6): its factors with ``changes`` (by key),
        and ``name``, made unique among ``existing`` (:meth:`unique_name`)."""

        factors = list(self.factors)
        for key, value in changes.items():
            factors[_slot(key)] = value
        return DesignStandard(DesignStandard.unique_name(name, existing), tuple(factors), predefined=False)

    @staticmethod
    def unique_name(name: str, existing: Iterable[str]) -> str:
        """``name`` without its outer spaces, or, if it is already in ``existing``, «name (k)» with the
        first k ≥ 2 that is not (RF-6, RF-10). An empty name is the caller's mistake."""

        name = str(name).strip()
        if not name:
            raise ValueError("a design standard needs a name")
        taken = {str(other).strip() for other in existing}
        if name not in taken:
            return name
        k = 2
        while f"{name} ({k})" in taken:
            k += 1
        return f"{name} ({k})"

    @staticmethod
    def invalid_factor(factors) -> str | None:
        """The key of the first factor of ``factors`` that a standard would refuse (RF-7), or None:
        for an editor that checks a field without an exception. ``factors`` is the fifteen values in
        the order of :class:`Factor`, or a mapping key → value of some of them (an unknown key is
        bad)."""

        if isinstance(factors, Mapping):
            items = []
            for key, value in factors.items():
                if key not in _KEYS:
                    return str(key)
                items.append((int(_KEYS[key]), value))
            items.sort()
        else:
            items = list(enumerate(factors))
        for slot, value in items:
            if _bad(slot, value):
                return FACTORS[slot].key
        return None


def _standard(key: str, *values: float) -> DesignStandard:
    return DesignStandard(key, values, predefined=True)


#: The predefined standards (RF-2–RF-4), by their keys: «none», with every factor 1; Eurocode 7 for
#: slopes with the recommended values of annex A of EN 1997-1:2004 (tables A.3, A.4, A.12 and A.14;
#: the actions on the ground as geotechnical in DA3), as the dialogues of the reference programs show
#: them for DA1-C1, DA1-C2 and DA2: water, seismic and shotcrete 1; and BS 8006-1:2010, section 7
#: (reinforced slopes), the ultimate limit state of its table 21 (change of 2026-12-17), the last one
#: so that no row of the lists of the programs moves. Read-only (RF-5).
STANDARDS: Mapping[str, DesignStandard] = MappingProxyType({
    "none": _standard("none", *(1.0,) * FACTOR_SLOTS),
    # A1 + M1 + R1
    "eurocode_7_da1_c1": _standard("eurocode_7_da1_c1", 1.35, 1.0, 1.5, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.1, 1.1,
                                   1.1, 1.0, 1.0, 1.0),
    # A2 + M2 + R1
    "eurocode_7_da1_c2": _standard("eurocode_7_da1_c2", 1.0, 1.0, 1.3, 0.0, 1.25, 1.25, 1.0, 1.25, 1.0, 1.1, 1.1,
                                   1.1, 1.0, 1.0, 1.0),
    # A1 + M1 + R2
    "eurocode_7_da2": _standard("eurocode_7_da2", 1.35, 1.0, 1.5, 0.0, 1.0, 1.0, 1.0, 1.0, 1.1, 1.1, 1.1, 1.1, 1.0,
                                1.0, 1.0),
    # A2 + M2 + R3
    "eurocode_7_da3": _standard("eurocode_7_da3", 1.0, 1.0, 1.3, 0.0, 1.25, 1.25, 1.0, 1.25, 1.0, 1.0, 1.0, 1.0,
                                1.0, 1.0, 1.0),
    # BS 8006-1:2010, table 21 (7.2.1), ultimate limit state, one factor per load whether it destabilises or
    # not, as the method of slices puts ffs and fq in both moments (7.4.4.3): the external dead loads by
    # ff = 1.2 and the live ones by fq = 1.3; the weight of the soil by ffs = 1.5 through the single source
    # principle (RF-12): W · 1.2 / γγ with γγ = 0.8.
    "bs_8006_1_2010_section_7": _standard(
        "bs_8006_1_2010_section_7",
        1.2, 1.2, 1.3, 1.3,
        # fms: 1.6 on c′ and 1.0 on tan φ′p; the weight density 0.8 (above); section 7 only treats c′ and φ′p
        1.6, 1.0, 0.8, 1.0,
        # no factor on the whole strength of a face: fs = 1.2 is the sliding of the base of the reinforced
        # block (external stability)
        1.0,
        # the reinforcement by fm and fn (5.3.3, 7.2.5, table 9) depends on the product and the structure: 1,
        # a user standard sets them; the pull-out by fp = 1.3; fs = 1.3 is the soil sliding on the
        # reinforcement, not the shear of a bolt: 1
        1.0, 1.3, 1.0,
        # seismic and shotcrete not treated; the pore pressures without a factor (7.2.6)
        1.0, 1.0, 1.0),
})

#: The standard «none» (RF-2): every factor 1, the calculation as without a standard.
NONE = STANDARDS["none"]
