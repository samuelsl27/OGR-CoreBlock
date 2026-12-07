# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Converting values between the internal units and those of a system of the user (spec 012, RF-6–RF-9,
RF-17).

Values of any shape; the quantity, the system and the power spread over them by the rules of NumPy
(one for all, or one per value). The conversion has no invalid cases, only wrong calls (RF-9): an
unknown quantity or system, or a power that is not finite, raise :class:`UnitError`. NaN and
infinities go through (an infinitely stable block keeps its FS of ∞).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.units.systems import SYSTEMS, Quantity, UnitError, UnitSystem

#: _FACTORS[system, quantity]: the factor of each pair by their codes (row and column 0 unused)
_FACTORS = np.zeros((max(UnitSystem) + 1, max(Quantity) + 1))
for _system, _info in SYSTEMS.items():
    for _quantity, _factor in _info.factors.items():
        _FACTORS[_system, _quantity] = _factor


def _codes(value, kind: type, what: str) -> np.ndarray:
    """``value`` as an array of the integer codes of ``kind``, or :class:`UnitError` naming the values
    that are not one."""

    array = np.asarray(value)
    if array.dtype.kind not in "iuf":
        raise UnitError(f"unknown {what}: {value!r}")
    known = np.isin(array, [int(member) for member in kind])  # 2.5 and NaN are not members
    if not known.all():
        bad = sorted({f"{float(item):g}" for item in np.atleast_1d(array[~known])})
        raise UnitError(f"unknown {what}: {', '.join(bad)}")
    return array.astype(np.int64)


def _factor(values, quantity, system, power) -> tuple[np.ndarray, np.ndarray]:
    """The values and the factor (internal = user · factor) of each one, spread to a common shape."""

    q = _codes(quantity, Quantity, "quantity")
    s = _codes(system, UnitSystem, "system")
    p = np.asarray(power, dtype=float)
    if not np.isfinite(p).all():
        bad = sorted({f"{item:g}" for item in np.atleast_1d(p[~np.isfinite(p)])})
        raise UnitError(f"power not finite: {', '.join(bad)}")
    values, q, s, p = np.broadcast_arrays(np.asarray(values, dtype=float), q, s, p)
    factor = _FACTORS[s, q]
    if not (p == 1.0).all():
        factor = factor ** p
    return values, factor


def to_internal(values, quantity, system, power=1.0) -> np.ndarray:
    """Values in the units of ``system`` taken to the internal units (spec 012, RF-6, RF-7):
    ``internal = user · factor^power``.

    ``values`` of any shape; ``quantity`` (:class:`Quantity`) and ``system`` (:class:`UnitSystem`),
    one for all the values or one per value, spread with them by the rules of NumPy; ``power``, the
    exponent of a compound unit (the a of the power curve of spec 005, in kPa^(1−b), takes
    ``quantity=STRESS, power=1 − b``), 1 by default. The factors are exact (NIST SP 811, 2008,
    appendix B: the foot 0.3048 m, the pound 0.45359237 kg, g_n = 9.80665 m/s²).

    Units: ``values`` in the unit of ``quantity`` in ``system``; the result in its internal unit (m,
    m², m³, kN, kN/m, kPa, kN/m³, degrees or none).

    An unknown quantity or system, or a power that is not finite, raise :class:`UnitError` (RF-9);
    shapes that do not spread together, ``ValueError``."""

    values, factor = _factor(values, quantity, system, power)
    return values * factor


def from_internal(values, quantity, system, power=1.0) -> np.ndarray:
    """Values in the internal units taken to those of ``system`` (spec 012, RF-6, RF-7): ``user =
    internal / factor^power``, a division and not a product by the inverse, which would round once
    more. The arguments as :func:`to_internal`.

    Units: ``values`` in the internal unit of ``quantity`` (m, m², m³, kN, kN/m, kPa, kN/m³, degrees
    or none); the result in its unit in ``system``."""

    values, factor = _factor(values, quantity, system, power)
    return values / factor
