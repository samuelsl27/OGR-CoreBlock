# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""One joint property evaluated value by value, with Python numbers (spec 005, change of
2026-12-17, RF-20, RF-21).

For a calculation that cannot go in batches: the toppling of OGR SupraBlock walks the blocks of a
group one after another and finds a root of a function of the strength of two joints. The batch
functions (``joints.py``) check the data and build arrays on every call (~0.1 ms); this checks the
property once and then costs about a microsecond per value. It gives the same values as
:func:`~ogr_coreblock.strength.shear_strength` and :func:`~ogr_coreblock.strength.shear_force`: the
formulas are those of ``_criteria.py``, written one value at a time beside the batch ones.
"""

from __future__ import annotations

import math

from ogr_coreblock.orientation.codes import Code

from . import _criteria
from .joints import _prepare
from .models import StrengthModel

_INF = math.inf


def _refusal(code: Code, what: str) -> ValueError:
    """A ``ValueError`` that names the code of the batches and carries it in ``code``."""

    error = ValueError(f"{what}: {code.name}")
    error.code = code
    return error


class JointStrength:
    """The shear strength of ONE joint property, evaluated value by value with floats (spec 005,
    RF-20, RF-21).

    ``JointStrength(model, params, waviness=0.0, *, max_angle=None)``: ``model`` a
    :class:`StrengthModel`; ``params`` its four parameters in the order of
    :data:`~ogr_coreblock.strength.MODELS` (4 values, or one row (1, 4)); ``waviness`` the angle i in
    degrees; ``max_angle`` the largest angle of Barton-Bandis in degrees, in (0°, 90°), or ``None``
    for none (RF-9). The property is checked once, as the batches check it (RF-18): a bad one is a
    ``ValueError`` whose ``code`` is the :class:`~ogr_coreblock.orientation.Code` of its first bad
    datum. With the design parameters of a standard (spec 009), the caller divides by its strength
    factor, as with :func:`~ogr_coreblock.strength.shear_force`.

    The models, as :func:`~ogr_coreblock.strength.shear_strength`: Mohr-Coulomb τ = c + σn · tan φ;
    Barton-Bandis τ = σn · tan(JRC · log₁₀(JCS/σn) + φr) (Barton and Choubey 1977; Barton and Bandis
    1990; Hoek 2007, ch. 4, eq. 6), with its limits at 70°, 90° and JCS; the power curve
    τ = c + a · (σn + d)^b (Miller 1988); plus the waviness σn · tan i (Miller 1988) in all three,
    τ = 0 with σn < 0 (Brady and Brown 2004, §9.1) and never negative.

    A stress or a normal force that is NaN or infinite, and an area that is negative, NaN or
    infinite, is a ``ValueError`` with the code the batches give it (``NORMAL_STRESS_NOT_FINITE``,
    ``NORMAL_FORCE_NOT_FINITE``, ``AREA_INVALID``), not a number.

    Units: stresses (σn, τ and the parameters c, JCS, d) in kPa; forces in kN; areas in m²; angles in
    degrees."""

    __slots__ = ("model", "params", "waviness", "max_angle", "_formula", "_marks", "_wave")

    def __init__(self, model, params, waviness=0.0, *, max_angle=None) -> None:
        arrays, codes = _prepare(model, params, waviness, [], max_angle)
        if len(codes.code) != 1:
            raise ValueError(f"a JointStrength is one joint property; got {len(codes.code)}")
        if codes.code[0] != Code.OK:
            raise _refusal(Code(int(codes.code[0])), "invalid joint property")
        limit = float(arrays[-1][0])
        #: the property as it was given, as Python numbers
        self.model = StrengthModel(int(arrays[0][0]))
        self.params = tuple(float(p) for p in arrays[1][0])
        self.waviness = float(arrays[2][0])
        self.max_angle = None if math.isnan(limit) else limit
        self._formula, self._marks = _criteria.scalar(self.model, self.params, limit)
        self._wave = _criteria.tangent(self.waviness)

    def __repr__(self) -> str:
        return (f"JointStrength({self.model.name}, {self.params}, {self.waviness}"
                f"{'' if self.max_angle is None else f', max_angle={self.max_angle}'})")

    def tau(self, normal_stress: float) -> float:
        """τ (kPa) at the normal stress σn (kPa, positive in compression): what
        ``shear_strength(...).tau`` gives for this property."""

        if 0.0 <= normal_stress < _INF:
            t = self._formula(normal_stress) + normal_stress * self._wave
            return 0.0 if t < 0.0 else t
        if -_INF < normal_stress < 0.0:
            return 0.0
        raise _refusal(Code.NORMAL_STRESS_NOT_FINITE, f"normal stress {normal_stress!r}")

    def shear(self, normal_force: float, area: float) -> float:
        """The shear force S = τ(N / A) · A (kN) of a face in contact with normal force N (kN) and
        area A (m²): what ``shear_force(..., in_contact=True).shear`` gives; 0 with A = 0."""

        if 0.0 < area < _INF and -_INF < normal_force < _INF:
            sigma = normal_force / area
            if sigma >= 0.0:  # σn may still overflow to ∞: the batches take it as it is
                t = self._formula(sigma) + sigma * self._wave
                return (0.0 if t < 0.0 else t) * area
            return 0.0
        if not -_INF < normal_force < _INF:
            raise _refusal(Code.NORMAL_FORCE_NOT_FINITE, f"normal force {normal_force!r}")
        if area == 0.0:
            return 0.0
        raise _refusal(Code.AREA_INVALID, f"area {area!r}")

    def _check(self, normal_stress: float) -> bool:
        """Whether σn is loaded (≥ 0); a σn that is not finite is refused."""

        if -_INF < normal_stress < _INF:
            return normal_stress >= 0.0
        raise _refusal(Code.NORMAL_STRESS_NOT_FINITE, f"normal stress {normal_stress!r}")

    def beyond_angle_limit(self, normal_stress: float) -> bool:
        """Whether the angle JRC · log₁₀(JCS/σn) + φr of Barton-Bandis is above 70° at σn, before
        any limit (RF-9; Hoek 2007): ``shear_strength(...).beyond_angle_limit``. False with the other
        models and with σn < 0."""

        loaded = self._check(normal_stress)
        return loaded and self._marks is not None and self._marks(normal_stress)[0]

    def beyond_jcs(self, normal_stress: float) -> bool:
        """Whether σn ≥ JCS with Barton-Bandis, where the roughness term is zero (RF-10):
        ``shear_strength(...).beyond_jcs``. False with the other models."""

        loaded = self._check(normal_stress)
        return loaded and self._marks is not None and self._marks(normal_stress)[1]
