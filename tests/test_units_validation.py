# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012: the factors of the systems of units against external sources (RF-3, «Validación
numérica»).

- NIST SP 811 (2008), *Guide for the Use of the International System of Units*, appendix B.8
  (factors in alphabetical order, seven significant figures where they are not exact).
- Wyllie, D. C. and Mah, C. W. (2004), *Rock Slope Engineering*, 4th ed., appendix IV «Conversion
  factors» (four figures; a note says it takes g = 9.807 m/s²).
"""

from __future__ import annotations


def _factor(system, quantity) -> float:
    from ogr_coreblock.units import to_internal

    return float(to_internal(1.0, quantity, system))


def test_nist_sp_811_appendix_b8():
    """Each factor of NIST SP 811, B.8, to half a unit of its last printed figure. The internal force
    is kN, so N → kN divides by 1000; lb/ft³ is a density, and its weight is · g_n."""

    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    g_n = 9.80665  # m/s², exact (B.8: kilogram-force 9.806 65 E+00 N, exact)
    printed = [
        ("foot → m, 3.048 E-01 (exact)", _factor(S.IMPERIAL_PSF, Q.LENGTH), 0.3048, 0.0),
        ("pound-force → N, 4.448 222 E+00", _factor(S.IMPERIAL_PSF, Q.FORCE) * 1e3, 4.448222, 5e-7),
        ("kip (1000 lbf) → N, 4.448 222 E+03", _factor(S.IMPERIAL_KSF, Q.FORCE) * 1e3, 4448.222, 5e-4),
        ("ton-force (2000 lbf) → N, 8.896 443 E+03", _factor(S.IMPERIAL_TONS, Q.FORCE) * 1e3, 8896.443, 5e-4),
        ("kilogram-force → N, 9.806 65 E+00 (exact); a tonne-force is 1000 kgf",
         _factor(S.METRIC_TONNES, Q.FORCE), g_n, 1e-15),
        ("pound-force per foot → N/m, 1.459 390 E+01", _factor(S.IMPERIAL_PSF, Q.FORCE_PER_LENGTH) * 1e3,
         14.59390, 5e-6),
        ("pound-force per square foot → Pa, 4.788 026 E+01", _factor(S.IMPERIAL_PSF, Q.STRESS) * 1e3,
         47.88026, 5e-6),
        ("pound per cubic foot → kg/m³, 1.601 846 E+01, times g_n",
         _factor(S.IMPERIAL_PSF, Q.UNIT_WEIGHT) * 1e3 / g_n, 16.01846, 5e-6),
    ]
    for what, got, value, tolerance in printed:
        assert abs(got - value) <= tolerance, (what, got)


def test_wyllie_and_mah_2004_appendix_iv():
    """Imperial to SI and back, to 1e-3 relative: the table gives four figures, sometimes from inputs
    already rounded (its tonf/ft, 29.186 kN/m, is 8.896/0.3048, the exact one 29.188)."""

    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem as S

    tons, kips, lbs = S.IMPERIAL_TONS, S.IMPERIAL_KSF, S.IMPERIAL_PSF
    table = [
        ("1 ft = 0.3048 m", _factor(lbs, Q.LENGTH), 0.3048),
        ("1 m = 3.2808 ft", 1.0 / _factor(lbs, Q.LENGTH), 3.2808),
        ("1 ft² = 0.092 90 m²", _factor(lbs, Q.AREA), 0.09290),
        ("1 ft³ = 0.028 32 m³", _factor(lbs, Q.VOLUME), 0.02832),
        ("1 tonf = 8.896 kN (2000 lb, US)", _factor(tons, Q.FORCE), 8.896),
        ("1 kN = 0.1124 tonf (US)", 1.0 / _factor(tons, Q.FORCE), 0.1124),
        ("1 kipf = 4.448 kN", _factor(kips, Q.FORCE), 4.448),
        ("1 kN = 0.2248 kipf", 1.0 / _factor(kips, Q.FORCE), 0.2248),
        ("1 lbf = 4.448 N", _factor(lbs, Q.FORCE) * 1e3, 4.448),
        ("1 tonf/ft = 29.186 kN/m (US)", _factor(tons, Q.FORCE_PER_LENGTH), 29.186),
        ("1 kN/m = 0.034 26 tonf/ft (US)", 1.0 / _factor(tons, Q.FORCE_PER_LENGTH), 0.03426),
        ("1 lbf/ft = 14.59 N/m", _factor(lbs, Q.FORCE_PER_LENGTH) * 1e3, 14.59),
        ("1 tonf/ft² = 95.76 kPa (US)", _factor(tons, Q.STRESS), 95.76),
        ("1 kPa = 0.010 44 tonf/ft² (US)", 1.0 / _factor(tons, Q.STRESS), 0.01044),
        ("1 lbf/ft² = 0.047 88 kPa", _factor(lbs, Q.STRESS), 0.04788),
        ("1 kPa = 20.89 lbf/ft²", 1.0 / _factor(lbs, Q.STRESS), 20.89),
        ("1 lbf/ft³ = 0.157 kN/m³", _factor(lbs, Q.UNIT_WEIGHT), 0.157),
        ("1 kN/m³ = 6.37 lbf/ft³", 1.0 / _factor(lbs, Q.UNIT_WEIGHT), 6.37),
    ]
    for what, got, value in table:
        assert abs(got - value) <= 1e-3 * value, (what, got)


def test_the_unit_weight_of_water_in_the_units_of_each_system():
    """The help of the ponded water pressure of the slope reference program: 9.81 kN/m³ in metric
    units and 62.4 lbs/ft³ in imperial ones; the tunnel reference program shows 0.00981 MN/m³."""

    from ogr_coreblock.units import Quantity as Q
    from ogr_coreblock.units import UnitSystem, from_internal

    expected = {"metric_mpa": 0.00981, "metric_kpa": 9.81, "imperial_tons": 62.4 / 2000.0,
                "imperial_ksf": 0.0624, "imperial_psf": 62.4}
    for system in UnitSystem:
        shown = float(from_internal(system.water_unit_weight, Q.UNIT_WEIGHT, system))
        if system.key in expected:
            assert abs(shown - expected[system.key]) <= 1e-12 * expected[system.key], (system, shown)
        else:  # 9.81 kN/m³ in tonnes-force: 1.0003 tonnes/m³
            assert abs(shown - 9.81 / 9.80665) <= 1e-12, (system, shown)
