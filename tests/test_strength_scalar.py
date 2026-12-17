# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005, change of 2026-12-17: one joint property evaluated value by value (RF-20, RF-21,
«Rendimiento del evaluador»).

The value by value form must give what the batch form gives (RF-20), point by point: the same bits
where NumPy and Python call the same libm (Windows), and elsewhere four ulp of the angle, magnified
by how much tan magnifies it (the spec, «Mismo valor»). This is the check that the formulas have one
source; the formulas themselves are validated against external cases in
``test_strength_validation.py`` (rule 1), through the batch form.
"""

from __future__ import annotations

import math
import time

import numpy as np

from ogr_coreblock.orientation import Code
from ogr_coreblock.strength import JointStrength, StrengthModel, shear_force, shear_strength

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_a_hundred_thousand_strengths_of_barton_bandis_in_less_than_a_fifth_of_a_second",
    "test_a_hundred_thousand_strengths_of_the_power_curve_in_less_than_a_fifth_of_a_second",
)

MC, BB, PC = StrengthModel.MOHR_COULOMB, StrengthModel.BARTON_BANDIS, StrengthModel.POWER_CURVE

#: how far apart the two forms may be, in units in the last place, before the magnification of tan
#: (spec, «Mismo valor»)
ULP = 4

#: the area of the faces of the force checks: not 1, so that σn = N / A rounds
AREA = 2.7


def _magnification(model, params, max_angle, stresses) -> np.ndarray:
    """How much τ magnifies a rounding of its angle: 1 + θ · (1 + tan²θ) / tan θ, the relative
    condition number of tan at the angle θ (radians) of Barton-Bandis; 1 with the other models.
    Near 90° it is a few hundred: an ulp of log₁₀ or of tan becomes a few hundred ulp of τ. Only a
    tolerance: the angle is the formula of spec 005, RF-2 and RF-9, written again here for it."""

    if model != BB:
        return np.ones(len(stresses))
    jrc, jcs, phi_r = params[:3]
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        decades = np.maximum(np.where(stresses > 0.0, np.log10(jcs / stresses), np.inf), 0.0)
        raw = phi_r + (jrc * decades if jrc > 0.0 else 0.0)
        limit = (np.where(raw >= 90.0, 70.0, np.inf) if max_angle is None else max_angle)
        theta = np.radians(np.minimum(raw, limit))
        t = np.tan(theta)
        return 1.0 + np.where(t > 0.0, theta * (1.0 + t * t) / t, 0.0)


def _apart(a, b, magnification) -> np.ndarray:
    """Where ``a`` and ``b`` differ by more than ULP units in the last place times ``magnification``
    (NaN and ∞ must match)."""

    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    same = (a == b) | (np.isnan(a) & np.isnan(b))
    with np.errstate(invalid="ignore"):
        near = np.abs(a - b) <= ULP * magnification * np.spacing(np.maximum(np.abs(a), np.abs(b)))
    return ~(same | near)


def _check(model, params, waviness, stresses, max_angle=None) -> list[str]:
    """What differs between ``JointStrength`` and the batch functions for one property at ``stresses``:
    τ, the two marks and the force of a face in contact of area AREA (and of area 0)."""

    params = [float(p) for p in (list(params) + [0.0] * 4)[:4]]
    joint = JointStrength(model, params, waviness, max_angle=max_angle)
    stresses = np.asarray(stresses, dtype=float)
    n = len(stresses)
    joints = (np.full(n, float(model)), np.tile(params, (n, 1)), np.full(n, float(waviness)))
    limit = None if max_angle is None else np.full(n, float(max_angle))
    with np.errstate(all="ignore"):  # the extreme stresses overflow in NumPy, quietly in Python
        batch = shear_strength(*joints, stresses, max_angle=limit)
        forces = stresses * AREA
        by_batch = shear_force(*joints, forces, np.full(n, AREA), np.ones(n, dtype=bool), max_angle=limit)
        no_area = shear_force(*joints, forces, np.zeros(n), np.ones(n, dtype=bool), max_angle=limit).shear
    assert batch.valid.all(), batch.code
    problems = []
    label = f"model {int(model)} {params} i={waviness} max={max_angle}"

    values = stresses.tolist()  # Python floats, as a program passes them
    tau = [joint.tau(s) for s in values]
    magnified = _magnification(model, params, max_angle, stresses)
    for k in np.flatnonzero(_apart(tau, batch.tau, magnified)):
        problems.append(f"{label}: τ({stresses[k]!r}) = {tau[k]!r}, by batches {batch.tau[k]!r}")
    for name in ("beyond_angle_limit", "beyond_jcs"):
        marks = [getattr(joint, name)(s) for s in values]
        for k in np.flatnonzero(np.array(marks, dtype=bool) != getattr(batch, name)):
            problems.append(f"{label}: {name}({stresses[k]!r}) = {marks[k]}, by batches the other")

    shear = [joint.shear(f, AREA) for f in forces.tolist()]
    for k in np.flatnonzero(_apart(shear, by_batch.shear, _magnification(model, params, max_angle, forces / AREA))):
        problems.append(f"{label}: S({forces[k]!r}, {AREA}) = {shear[k]!r}, by batches {by_batch.shear[k]!r}")
    shear = [joint.shear(f, 0.0) for f in forces.tolist()]
    for k in np.flatnonzero(_apart(shear, no_area, 1.0)):
        problems.append(f"{label}: S({forces[k]!r}, 0) = {shear[k]!r}, by batches {no_area[k]!r}")
    return problems


def _around(value: float, steps: int = 3) -> list[float]:
    """``value`` and the ``steps`` floats on each side of it."""

    out, low, high = [value], value, value
    for _ in range(steps):
        low, high = math.nextafter(low, -math.inf), math.nextafter(high, math.inf)
        out += [low, high]
    return out


#: the stresses of every check: tension, zero (both signs), tiny, ordinary and huge
COMMON = [-1e6, -10.0, -5e-324, -0.0, 0.0, 5e-324, 1e-300, 1e-6, 0.1, 1.0, 17.895, 100.0, 1234.5, 1e5, 1e9, 1e300]


# ------------------------------------------------------------ RF-20: the same values as the batches


def test_mohr_coulomb_value_by_value_is_the_batch():
    problems = []
    for params in ([10.0, 35.0, 5.0], [0.0, 0.0, 0.0], [0.938, 89.9, 0.0], [250.0, 12.5, 40.0]):
        for waviness in (0.0, 7.0, 45.0):
            problems += _check(MC, params, waviness, COMMON)
    assert not problems, "\n".join(problems[:20])


def _hoek(jrc, jcs, phi_r, angle):
    """The σn at which the angle of Barton-Bandis is ``angle`` (Hoek 2007, ch. 4, fig. 9)."""

    return jcs * 10.0 ** (-(angle - phi_r) / jrc)


def test_barton_bandis_value_by_value_is_the_batch_across_its_limits():
    """σn = 0, tension, around 70° and 90° (with and without a maximum angle), around JCS and beyond,
    JRC = 0, with waviness and without (spec 005, RF-2, RF-9, RF-10)."""

    problems = []
    for jrc, jcs, phi_r in ((16.9, 96000.0, 29.0), (3.0, 98066.5, 32.0), (20.0, 30000.0, 30.0), (0.0, 50.0, 25.0),
                            (0.5, 1e5, 89.0)):
        stresses = list(COMMON)
        for at in (jcs, 2.0 * jcs):
            stresses += _around(at)
        if jrc > 0.0:
            for angle in (70.0, 77.7, 81.0, 90.0, 120.0):
                stresses += _around(_hoek(jrc, jcs, phi_r, angle))
        for max_angle in (None, 70.0, 45.5, 89.999, 1e-9):
            for waviness in (0.0, 5.0):
                problems += _check(BB, [jrc, jcs, phi_r], waviness, stresses, max_angle)
    assert not problems, "\n".join(problems[:20])


def test_the_power_curve_value_by_value_is_the_batch_across_its_limits():
    """σn + d = 0 with b < 1, b = 1 and b > 1, a = 0, a power that overflows, with waviness and
    without (spec 005, RF-3, RF-4)."""

    problems = []
    for a, b, c, d in ((1.34, 0.836, 0.017, 0.0), (0.7, 1.0, 3.0, 0.0), (0.5, 1.0, 10.0, 5.0), (0.0, 0.3, 2.0, 1.0),
                       (2.0, 2.5, 0.0, 0.0), (1e-3, 0.1, 0.0, 1e-9), (1.0, 40.0, 0.0, 0.0)):
        stresses = COMMON + _around(1.0) + [1e8, 1e10]
        for waviness in (0.0, 11.0):
            problems += _check(PC, [a, b, c, d], waviness, stresses)
    assert not problems, "\n".join(problems[:20])


def test_random_properties_value_by_value_are_the_batch():
    """2000 properties of the three models with parameters at random within range, a maximum angle
    half of the time, and 40 stresses each from tension to beyond JCS."""

    rng = np.random.default_rng(2026_12_17)
    problems = []
    for _ in range(2000):
        model = int(rng.integers(1, 4))
        params = {
            MC: [rng.uniform(0.0, 300.0), rng.uniform(0.0, 89.0), rng.uniform(0.0, 50.0)],
            BB: [rng.uniform(0.0, 25.0), 10.0 ** rng.uniform(2.0, 6.0), rng.uniform(0.0, 50.0)],
            PC: [rng.uniform(0.0, 5.0), rng.uniform(0.05, 3.0), rng.uniform(0.0, 50.0), rng.choice([0.0, 10.0])],
        }[model]
        max_angle = float(rng.uniform(30.0, 89.0)) if rng.random() < 0.5 else None
        stresses = np.concatenate([[0.0, -1.0], 10.0 ** rng.uniform(-3.0, 6.5, 38)])
        problems += _check(model, params, float(rng.uniform(0.0, 30.0)), stresses, max_angle)
    assert not problems, f"{len(problems)} differences:\n" + "\n".join(problems[:20])


def test_on_the_development_machine_the_two_forms_give_the_same_bits():
    """Where NumPy calls the same libm as Python (Windows), not even one ulp apart (spec, «Mismo
    valor»); on another platform the test above, at four ulp, is the one that counts."""

    import sys

    if sys.platform != "win32":
        return
    rng = np.random.default_rng(5)
    for model, params in ((BB, [16.9, 96000.0, 29.0]), (PC, [1.34, 0.836, 0.017, 0.0]), (MC, [10.0, 35.0, 0.0])):
        params = (params + [0.0])[:4]
        joint = JointStrength(model, params, 3.0)
        stresses = 10.0 ** rng.uniform(-3.0, 6.0, 5000)
        batch = shear_strength(np.full(5000, model), np.tile(params, (5000, 1)), np.full(5000, 3.0), stresses).tau
        assert [joint.tau(s) for s in stresses.tolist()] == batch.tolist(), model


def test_the_maximum_angle_and_the_waviness_move_the_number():
    """Rule 7, for the two options of the evaluator."""

    sigma = _hoek(20.0, 30000.0, 30.0, 80.0)
    free = JointStrength(BB, [20.0, 30000.0, 30.0, 0.0], 0.0)
    assert math.isclose(free.tau(sigma), sigma * math.tan(math.radians(80.0)), rel_tol=1e-12)
    capped = JointStrength(BB, [20.0, 30000.0, 30.0, 0.0], 0.0, max_angle=70.0)
    assert math.isclose(capped.tau(sigma), sigma * math.tan(math.radians(70.0)), rel_tol=1e-12)
    wavy = JointStrength(BB, [20.0, 30000.0, 30.0, 0.0], 5.0, max_angle=70.0)
    assert math.isclose(wavy.tau(sigma) - capped.tau(sigma), sigma * math.tan(math.radians(5.0)), rel_tol=1e-9)
    assert free.beyond_angle_limit(sigma) and capped.beyond_angle_limit(sigma)
    assert not free.beyond_angle_limit(1000.0)


def test_the_property_is_kept_as_given():
    joint = JointStrength(PC, np.array([[0.5, 1.0, 10.0, 5.0]]), 3.0, max_angle=None)
    assert (joint.model, joint.params, joint.waviness, joint.max_angle) == (PC, (0.5, 1.0, 10.0, 5.0), 3.0, None)
    assert type(joint.model) is StrengthModel and all(type(p) is float for p in joint.params)
    assert JointStrength(BB, [10.0, 3e4, 30.0, 0.0], max_angle=np.float64(70.0)).max_angle == 70.0
    assert JointStrength(MC, [1.0, 30.0, 0.0, 0.0]).waviness == 0.0


# ------------------------------------------------------------ RF-21: what is not valid


def _code_of(function, *args) -> Code | None:
    try:
        function(*args)
    except ValueError as error:
        return getattr(error, "code", None)
    raise AssertionError(f"{function.__name__}{args} did not refuse")


def test_a_bad_property_is_refused_with_the_code_of_the_batches():
    cases = [
        (0, [1.0, 30.0, 0.0, 0.0], 0.0, None),
        (4, [1.0, 30.0, 0.0, 0.0], 0.0, None),
        (MC, [-1.0, 30.0, 0.0, 0.0], 0.0, None),
        (MC, [1.0, 90.0, 0.0, 0.0], 0.0, None),
        (MC, [1.0, math.nan, 0.0, 0.0], 0.0, None),
        (BB, [10.0, 0.0, 30.0, 0.0], 0.0, None),
        (BB, [-1.0, 3e4, 30.0, 0.0], 0.0, None),
        (PC, [0.5, 0.0, 1.0, 0.0], 0.0, None),
        (PC, [0.5, 1.0, 1.0, -2.0], 0.0, None),
        (MC, [1.0, 30.0, 0.0, 0.0], 90.0, None),
        (MC, [1.0, 30.0, 0.0, 0.0], math.inf, None),
        (BB, [10.0, 3e4, 30.0, 0.0], 0.0, 90.0),
        (BB, [10.0, 3e4, 30.0, 0.0], 0.0, 0.0),
        (BB, [10.0, 3e4, 30.0, 0.0], 0.0, -5.0),
    ]
    for model, params, waviness, max_angle in cases:
        expected = shear_strength(model, params, waviness, 1.0, max_angle=max_angle).code[0]
        assert expected != Code.OK
        try:
            JointStrength(model, params, waviness, max_angle=max_angle)
        except ValueError as error:
            assert error.code == expected, (model, params, waviness, max_angle, error.code, expected)
            assert Code(expected).name in str(error)
        else:
            raise AssertionError(f"{model} {params} {waviness} {max_angle} was accepted")


def test_more_than_one_property_is_refused():
    for params in ([[1.0, 30.0, 0.0, 0.0]] * 2, [1.0, 30.0, 0.0]):
        try:
            JointStrength(MC, params, 0.0)
        except ValueError:
            continue
        raise AssertionError(f"{params} was accepted")
    try:
        JointStrength([MC, MC], [1.0, 30.0, 0.0, 0.0], 0.0)
    except ValueError:
        return
    raise AssertionError("two models were accepted")


def test_a_stress_force_or_area_that_is_not_a_number_is_refused_with_the_code_of_the_batches():
    for model, params in ((MC, [1.0, 30.0, 0.0, 0.0]), (BB, [10.0, 3e4, 30.0, 0.0]), (PC, [0.5, 1.0, 1.0, 1.0])):
        joint = JointStrength(model, params, 2.0)
        for bad in (math.nan, math.inf, -math.inf):
            for method in (joint.tau, joint.beyond_angle_limit, joint.beyond_jcs):
                assert _code_of(method, bad) == Code.NORMAL_STRESS_NOT_FINITE, (method, bad)
            # the force comes before the area in shear_force, so its code wins
            for area in (1.0, 0.0, -1.0, math.nan):
                expected = shear_force(model, params, 2.0, bad, area, True).code[0]
                assert expected == Code.NORMAL_FORCE_NOT_FINITE
                assert _code_of(joint.shear, bad, area) == expected, (bad, area)
            assert _code_of(joint.shear, 10.0, bad) == Code.AREA_INVALID, bad
        assert _code_of(joint.shear, 10.0, -1.0) == Code.AREA_INVALID
        assert joint.shear(10.0, -0.0) == 0.0 and joint.shear(-10.0, 0.0) == 0.0  # −0 is a zero area


# ------------------------------------------------------------ «Rendimiento del evaluador»


def _best_of_three(evaluate, stresses) -> float:
    best = math.inf
    for _ in range(3):
        start = time.perf_counter()
        for s in stresses:
            evaluate(s)
        best = min(best, time.perf_counter() - start)
    return best


def test_a_hundred_thousand_strengths_of_barton_bandis_in_less_than_a_fifth_of_a_second():
    joint = JointStrength(BB, [16.9, 96000.0, 29.0, 0.0], 3.0, max_angle=70.0)
    stresses = (10.0 ** np.random.default_rng(1).uniform(0.0, 5.0, 100_000)).tolist()
    assert (seconds := _best_of_three(joint.tau, stresses)) < 0.2, seconds


def test_a_hundred_thousand_strengths_of_the_power_curve_in_less_than_a_fifth_of_a_second():
    joint = JointStrength(PC, [0.5, 0.836, 10.0, 5.0], 3.0)
    stresses = (10.0 ** np.random.default_rng(2).uniform(0.0, 5.0, 100_000)).tolist()
    assert (seconds := _best_of_three(joint.tau, stresses)) < 0.2, seconds
