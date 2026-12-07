# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012: converting between the internal units and those of a system (RF-3, RF-6–RF-9, RF-17).
The external checks of the factors are in ``tests/test_units_validation.py``."""

from __future__ import annotations

from fractions import Fraction

import numpy as np

#: exact definitions (NIST SP 811, 2008, appendix B), as fractions: m, kg, m/s²
FOOT = Fraction(3048, 10000)
POUND = Fraction(45359237, 100000000)
GRAVITY = Fraction(980665, 100000)
LBF = POUND * GRAVITY / 1000  # kN


def _exact(system_key: str, quantity: str) -> Fraction:
    """The exact factor (internal = user · factor) of a quantity in a system, from the definitions."""

    length = FOOT if system_key.startswith("imperial") else Fraction(1)
    force = {"metric_mpa": Fraction(1000), "metric_kpa": Fraction(1), "metric_tonnes": GRAVITY,
             "imperial_tons": 2000 * LBF, "imperial_ksf": 1000 * LBF, "imperial_psf": LBF}[system_key]
    return {"length": length, "coordinate": length, "area": length ** 2, "volume": length ** 3, "force": force,
            "weight": force, "force_per_length": force / length, "stress": force / length ** 2,
            "unit_weight": force / length ** 3}.get(quantity, Fraction(1))


def test_every_factor_is_its_exact_value():
    """RF-3: each of the 78 factors is the value of the exact definitions to 1e-15."""

    from ogr_coreblock.units import QUANTITIES, SYSTEMS

    for system, info in SYSTEMS.items():
        for quantity, about in QUANTITIES.items():
            exact = _exact(info.key, about.key)
            assert abs(Fraction(info.factors[quantity]) - exact) <= Fraction(1, 10 ** 15) * exact, \
                (system, quantity, info.factors[quantity], float(exact))


def test_the_ten_factors_written_in_the_spec():
    """RF-3, «Validación numérica»: the values the spec writes, to the figures it writes them."""

    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S
    from ogr_coreblock.units import to_internal

    written = [
        (S.IMPERIAL_PSF, Q.FORCE, 4.4482216152605e-3), (S.IMPERIAL_KSF, Q.FORCE, 4.4482216152605),
        (S.IMPERIAL_TONS, Q.FORCE, 8.896443230521), (S.METRIC_TONNES, Q.FORCE, 9.80665),
        (S.IMPERIAL_PSF, Q.STRESS, 0.04788025898034), (S.IMPERIAL_KSF, Q.STRESS, 47.88025898034),
        (S.IMPERIAL_TONS, Q.STRESS, 95.76051796067), (S.METRIC_TONNES, Q.STRESS, 9.80665),
        (S.IMPERIAL_PSF, Q.UNIT_WEIGHT, 0.1570874638462), (S.IMPERIAL_PSF, Q.FORCE_PER_LENGTH, 0.01459390293721),
    ]
    for system, quantity, value in written:
        got = float(to_internal(1.0, quantity, system))
        assert abs(got - value) <= 1e-12 * value, (system, quantity, got, value)


def test_a_scalar_an_array_and_one_quantity_and_system_per_value():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S
    from ogr_coreblock.units import from_internal, to_internal

    assert to_internal(2.0, Q.STRESS, S.METRIC_MPA).shape == ()
    assert float(to_internal(2.0, Q.STRESS, S.METRIC_MPA)) == 2000.0
    assert float(from_internal(2000.0, Q.STRESS, S.METRIC_MPA)) == 2.0
    values = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    out = to_internal(values, Q.LENGTH, S.IMPERIAL_PSF)
    assert out.shape == (2, 3) and np.array_equal(out, values * 0.3048)
    # one quantity per column, one system per row
    out = to_internal(values, [Q.LENGTH, Q.FORCE, Q.ANGLE], [[S.METRIC_KPA], [S.METRIC_MPA]])
    assert np.array_equal(out, [[1.0, 2.0, 3.0], [4.0, 5000.0, 6.0]]), out
    assert to_internal([], Q.FORCE, S.IMPERIAL_KSF).shape == (0,)


def test_the_quantity_and_the_system_may_be_given_as_plain_integers():
    from ogr_coreblock.units import to_internal

    assert float(to_internal(1.0, 8, 1)) == 1000.0  # STRESS in METRIC_MPA


def test_the_power_moves_the_number_and_converts_the_a_of_the_power_curve():
    """RF-7 (rule 7): the power changes the result; the a of the power curve of spec 005, in
    kPa^(1−b), is a_MPa = a_kPa · 1000^(b−1) (τ = a σⁿ^b written in kPa and in MPa)."""

    from ogr_coreblock.strength import StrengthModel, shear_strength
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S
    from ogr_coreblock.units import from_internal, to_internal

    assert float(to_internal(1.0, Q.STRESS, S.METRIC_MPA, power=2.0)) == 1e6
    assert float(to_internal(1.0, Q.STRESS, S.METRIC_MPA, power=1.0)) == 1000.0
    a_kpa, b = np.array([0.7, 2.0, 3.0]), np.array([1.0, 0.6, 0.8])
    a_mpa = from_internal(a_kpa, Q.STRESS, S.METRIC_MPA, power=1.0 - b)
    assert np.allclose(a_mpa, a_kpa * 1000.0 ** (b - 1.0), rtol=1e-14, atol=0.0), a_mpa
    assert np.allclose(to_internal(a_mpa, Q.STRESS, S.METRIC_MPA, power=1.0 - b), a_kpa, rtol=1e-14, atol=0.0)
    # the same τ written in MPa with a_MPa and in kPa with a_kPa
    sigma_mpa = np.array([0.5, 1.2, 3.0])
    params = np.stack([a_kpa, b, np.zeros(3), np.zeros(3)], axis=1)
    tau_kpa = shear_strength(np.full(3, StrengthModel.POWER_CURVE), params, np.zeros(3),
                             to_internal(sigma_mpa, Q.STRESS, S.METRIC_MPA)).tau
    assert np.allclose(from_internal(tau_kpa, Q.STRESS, S.METRIC_MPA), a_mpa * sigma_mpa ** b, rtol=1e-12)


def test_nan_and_infinities_go_through_and_the_arguments_do_not_change():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S
    from ogr_coreblock.units import from_internal, to_internal

    values = np.array([np.nan, np.inf, -np.inf, 1.0])
    kept = values.copy()
    for convert in (to_internal, from_internal):
        out = convert(values, Q.WEIGHT, S.IMPERIAL_TONS)
        assert np.isnan(out[0]) and out[1] == np.inf and out[2] == -np.inf, out
        assert out is not values
    np.testing.assert_array_equal(values, kept)
    fs = from_internal(np.inf, Q.SAFETY_FACTOR, S.IMPERIAL_PSF)
    assert fs == np.inf


def test_a_million_values_there_and_back_in_every_system_and_quantity():
    """«Validación numérica»: the round trip changes a value by 2 ulp at most."""

    from ogr_coreblock.units import QUANTITIES, SYSTEMS, from_internal, to_internal

    rng = np.random.default_rng(12)
    values = rng.uniform(-1.0, 1.0, 10 ** 6) * 10.0 ** rng.uniform(-6.0, 6.0, 10 ** 6)
    ulp = np.spacing(np.abs(values))
    for system in SYSTEMS:
        for quantity in QUANTITIES:
            for there, back in ((to_internal, from_internal), (from_internal, to_internal)):
                again = back(there(values, quantity, system), quantity, system)
                worst = np.max(np.abs(again - values) / ulp)
                assert worst <= 2.0, (system, quantity, there.__name__, worst)


def test_an_unknown_quantity_system_or_power_is_an_error_that_names_it():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitError
    from ogr_coreblock.units import UnitSystem as S
    from ogr_coreblock.units import from_internal, to_internal

    bad = [
        (dict(quantity=0, system=S.METRIC_KPA), "quantity", "0"),
        (dict(quantity=[1, 14], system=S.METRIC_KPA), "quantity", "14"),
        (dict(quantity=2.5, system=S.METRIC_KPA), "quantity", "2.5"),
        (dict(quantity="stress", system=S.METRIC_KPA), "quantity", "stress"),
        (dict(quantity=Q.STRESS, system=7), "system", "7"),
        (dict(quantity=Q.STRESS, system=np.nan), "system", "nan"),
        (dict(quantity=Q.STRESS, system=S.METRIC_MPA, power=np.inf), "power", "inf"),
        (dict(quantity=Q.STRESS, system=S.METRIC_MPA, power=[1.0, np.nan]), "power", "nan"),
    ]
    for convert in (to_internal, from_internal):
        for kwargs, what, value in bad:
            try:
                convert(np.ones(2), **kwargs)
            except UnitError as exc:
                assert what in str(exc) and value in str(exc), (kwargs, str(exc))
                assert isinstance(exc, ValueError)
            else:
                raise AssertionError(f"{convert.__name__}{kwargs} gave no error")


def test_shapes_that_do_not_fit_together_raise():
    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S
    from ogr_coreblock.units import to_internal

    try:
        to_internal(np.ones(3), [Q.LENGTH, Q.FORCE], S.METRIC_KPA)
    except ValueError:
        return
    raise AssertionError("a quantity per value of another length was accepted")
