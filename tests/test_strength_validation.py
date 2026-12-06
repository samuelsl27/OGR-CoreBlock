# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005: the strength of joints against external references («Validación numérica»).

Each test says its source. The reference programs are not named (AGENTS.md, rule 9). The formulas
are homogeneous in the unit of stress except the power curve, whose a and b are given here in the
unit of the source (t/m²); every case is computed in that unit and compared without converting.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.strength import StrengthModel, shear_strength

MC, BB, PC = StrengthModel.MOHR_COULOMB, StrengthModel.BARTON_BANDIS, StrengthModel.POWER_CURVE


def _tan(degrees):
    return np.tan(np.radians(degrees))


# ------------------------------------------------------------ the tunnel theory manual, §7


def test_the_worked_example_of_the_tunnel_theory_manual():
    """Theory manual of the reference program for tunnels, §7 (step 5): N = 6.4434 t on a face of
    5.5114 m², φ = 35°, c = 0 → σn = 1.1691 t/m², τ = 0.8186 t/m². (The manual writes «1.26 ·
    tan 35°»: a misprint; its result comes from 1.1691.)"""

    sigma = 6.4434 / 5.5114
    result = shear_strength(MC, [0.0, 35.0, 0.0, 0.0], 0.0, sigma)
    assert abs(sigma - 1.1691) < 5e-5
    assert result.valid.all() and abs(result.tau[0] - 0.8186) < 1e-4


# ------------------------------------------------------------ Miller (1988), planar sliding


def _planar_block(height, plane, face=64.0, top=14.0):
    """Area (m² per metre) and length of the sliding plane (m) of the planar block of the case: a
    slope face of ``face`` degrees and ``height`` metres from the toe, an upper slope of ``top``
    degrees from the crest and a plane of ``plane`` degrees from the toe, with no tension crack."""

    crest = np.array([height / _tan(face), height])
    x = (height - crest[0] * _tan(top)) / (_tan(plane) - _tan(top))
    end = np.array([x, x * _tan(plane)])
    return 0.5 * abs(crest[0] * end[1] - crest[1] * end[0]), float(np.hypot(*end))


#: γ = 2.7 t/m³; heights (m); planes of 35° and 50°.
UNIT_WEIGHT = 2.7
HEIGHTS = (30.0, 15.0, 6.0, 3.0)

#: The FS at 35° and 50° of the table of the case for each set (JRC, waviness) and height, for the
#: power curve τ = 0.017 + 1.340 σn^0.836, the linear 0.938 + 0.783 σn and 2.978 + 0.624 σn (all
#: three with the waviness of their set) and Barton-Bandis with JCS = 10 000 t/m², φr = 32° and the
#: JRC of the set (no waviness).
MILLER = {
    (3.0, 3.0): {
        "power": ((1.269, 0.863), (1.414, 0.963), (1.634, 1.118), (1.828, 1.256)),
        "linear 2": ((1.268, 0.813), (1.343, 0.926), (1.567, 1.263), (1.942, 1.824)),
        "linear 3": ((1.204, 0.924), (1.441, 1.281), (2.154, 2.351), (3.343, 4.134)),
        "jrc": ((1.209, 0.741), (1.248, 0.765), (1.301, 0.798), (1.343, 0.824)),
    },
    (7.0, 11.0): {
        "power": ((1.471, 0.982), (1.616, 1.083), (1.837, 1.237), (2.031, 1.375)),
        "linear 2": ((1.471, 0.932), (1.546, 1.045), (1.770, 1.382), (2.144, 1.943)),
        "linear 3": ((1.406, 1.043), (1.644, 1.400), (2.357, 2.470), (3.545, 4.253)),
        "jrc": ((1.778, 1.158), (1.919, 1.253), (2.127, 1.395), (2.306, 1.519)),
    },
    (11.0, 20.0): {
        "power": ((1.714, 1.125), (1.858, 1.225), (2.079, 1.379), (2.273, 1.518)),
        "linear 2": ((1.713, 1.075), (1.788, 1.187), (2.012, 1.524), (2.387, 2.086)),
        "linear 3": ((1.649, 1.186), (1.886, 1.542), (2.599, 2.612), (3.788, 4.395)),
        "jrc": ((2.711, 1.948), (3.138, 2.307), (3.904, 3.003), (4.736, 3.848)),
    },
}


def _property(name, jrc, waviness):
    """(model, parameters, waviness) of one strength of the case."""

    if name == "power":
        return PC, [1.340, 0.836, 0.017, 0.0], waviness
    if name == "linear 2":
        return MC, [0.938, np.degrees(np.arctan(0.783)), 0.0, 0.0], waviness
    if name == "linear 3":
        return MC, [2.978, np.degrees(np.arctan(0.624)), 0.0, 0.0], waviness
    return BB, [jrc, 10000.0, 32.0, 0.0], 0.0


def test_the_96_planar_cases_of_miller():
    """Miller (1988), as reproduced in the verification manuals of the reference programs for
    planar sliding and for slopes: slope 64°, upper slope 14°, no tension crack, γ = 2.7 t/m³,
    heights 30/15/6/3 m, planes of 35° and 50°. The block gives σn = W cos ψ / L, and
    FS = τ(σn) · L / (W sin ψ); ±0.001 (three decimals printed). The waviness is added to the
    strength (spec 005, RF-4) and Barton-Bandis is not limited at 70° (RF-9): angles up to 77.7°."""

    model, params, waviness, sigma, expected, drive = [], [], [], [], [], []
    for (jrc, wave), table in MILLER.items():
        for name, rows in table.items():
            for height, pair in zip(HEIGHTS, rows):
                for plane, fs in zip((35.0, 50.0), pair):
                    area, length = _planar_block(height, plane)
                    weight = UNIT_WEIGHT * area
                    m, p, i = _property(name, jrc, wave)
                    model.append(m)
                    params.append(p)
                    waviness.append(i)
                    sigma.append(weight * np.cos(np.radians(plane)) / length)
                    drive.append(weight * np.sin(np.radians(plane)) / length)
                    expected.append(fs)
    assert len(expected) == 96
    result = shear_strength(model, params, waviness, sigma)
    assert result.valid.all()
    fs = result.tau / np.array(drive)
    assert np.abs(fs - np.array(expected)).max() < 1e-3
    barton = np.array(model) == BB
    angle = np.array(params)[:, 0] * np.log10(10000.0 / np.array(sigma)) + 32.0
    assert np.array_equal(result.beyond_angle_limit, barton & (angle > 70.0))
    assert result.beyond_angle_limit.sum() >= 3 and angle[barton].max() > 77.5
    assert not result.beyond_jcs.any()


def test_the_intermediate_values_of_the_first_planar_case_of_miller():
    """The same manuals, output of H = 30 m, ψ = 35°, JRC 3: W = 1558.66 t/m, L = 71.3487 m,
    σn = 17.895 t/m², τ = 15.1448 t/m²."""

    area, length = _planar_block(30.0, 35.0)
    weight = UNIT_WEIGHT * area
    assert abs(weight - 1558.66) < 5e-3 and abs(length - 71.3487) < 5e-5
    sigma = weight * np.cos(np.radians(35.0)) / length
    result = shear_strength(BB, [3.0, 10000.0, 32.0, 0.0], 0.0, sigma)
    assert abs(sigma - 17.895) < 5e-4 and abs(result.tau[0] - 15.1448) < 1e-4


# ------------------------------------------------------------ the forces of the faces


def test_the_hand_check_of_the_starting_case_for_tunnels():
    """The starting case of the reference program for tunnels (its first tutorial, checked by hand
    in the analysis of its interface, «Primera comprobación a mano»): J1 φ = 35°, c = 10 kPa; J2
    and J3 φ = 20°, c = 0. S per face, ±1 kN (the table rounds to 1 kN):
    wedge 9, J1 (N = 594 kN, A = 35.71 m²) 773; wedge 6, J2 (N = 1052 kN, A = 52.28 m²) 383 and
    J1 (A = 14.06 m², no contact) 0; wedge 3, J1 (N = 570 kN, A = 8.52 m²) 485 and J3 (N = 570 kN,
    A = 23.29 m²) 208; wedge 10, J2 and J3 (N = 679 kN, A = 9.57 and 26.14 m²) 247."""

    from ogr_coreblock.strength import shear_force

    rough, smooth = [10.0, 35.0, 0.0, 0.0], [0.0, 20.0, 0.0, 0.0]
    faces = [  # (joint, N, A, in contact, S)
        (rough, 594.0, 35.71, True, 773.0),
        (smooth, 1052.0, 52.28, True, 383.0),
        (rough, 0.0, 14.06, False, 0.0),
        (rough, 570.0, 8.52, True, 485.0),
        (smooth, 570.0, 23.29, True, 208.0),
        (smooth, 679.0, 9.57, True, 247.0),
        (smooth, 679.0, 26.14, True, 247.0),
    ]
    result = shear_force(MC, [f[0] for f in faces], 0.0, [f[1] for f in faces], [f[2] for f in faces],
                         [f[3] for f in faces])
    assert result.valid.all()
    assert np.abs(result.shear - [f[4] for f in faces]).max() <= 1.0


def test_the_force_of_the_worked_example_of_the_tunnel_theory_manual():
    """Theory manual of the reference program for tunnels, §7 (step 5): N = 6.4434 t, A = 5.5114
    m², φ = 35° → S = 4.5118 t. (The manual writes «0.8823 · 5.5114»: a misprint; 4.5118 is
    0.8186 · 5.5114.)"""

    from ogr_coreblock.strength import shear_force

    result = shear_force(MC, [0.0, 35.0, 0.0, 0.0], 0.0, 6.4434, 5.5114, True)
    assert abs(result.shear[0] - 4.5118) < 1e-4


# ------------------------------------------------------------ Hoek (2007), figure 9


#: Hoek (2007), Practical Rock Engineering, ch. 4, figure 9 («Barton shear failure criterion»):
#: φr = 29°, JRC = 16.9, JCS = 96 MPa; each σn the double of the one before from
#: σn min = 10^(log₁₀ JCS − (70 − φr)/JRC). Columns: σn, τ, dτ/dσn, φᵢ, cᵢ (MPa and degrees).
HOEK_FIGURE_9 = (
    (0.360, 0.989, 1.652, 58.82, 0.394),
    (0.720, 1.538, 1.423, 54.91, 0.513),
    (1.440, 2.476, 1.213, 50.49, 0.730),
    (2.880, 4.073, 1.030, 45.85, 1.107),
    (5.759, 6.779, 0.872, 41.07, 1.760),
    (11.518, 11.344, 0.733, 36.22, 2.907),
    (23.036, 18.973, 0.609, 31.33, 4.953),
    (46.073, 31.533, 0.496, 26.40, 8.666),
)


def test_the_instantaneous_cohesion_and_friction_of_hoek_figure_9():
    """Hoek (2007), ch. 4, eq. 10–12 and figure 9, to the printed digits: ±0.0005 MPa for σn, τ
    and cᵢ, ±0.0005 for dτ/dσn and ±0.005° for φᵢ."""

    from ogr_coreblock.strength import instantaneous

    table = np.array(HOEK_FIGURE_9)
    sigma = 10.0 ** (np.log10(96.0) - (70.0 - 29.0) / 16.9) * 2.0 ** np.arange(8)
    assert np.abs(sigma - table[:, 0]).max() < 5e-4
    result = instantaneous(BB, [16.9, 96.0, 29.0, 0.0], 0.0, sigma)
    assert result.valid.all()
    assert np.abs(result.tau - table[:, 1]).max() < 5e-4
    assert np.abs(result.slope - table[:, 2]).max() < 5e-4
    assert np.abs(result.friction_angle - table[:, 3]).max() < 5e-3
    assert np.abs(result.cohesion - table[:, 4]).max() < 5e-4
