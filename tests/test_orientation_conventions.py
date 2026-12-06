# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002: the convention and the conversions (RF-1 to RF-10, RF-22, RF-23).

The external reference cases are in ``test_orientation_validation.py``; here are the closed-form
cases, the edges and the identities.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import (
    Code,
    apply_declination,
    azimuth_difference,
    dip_direction_from_strike,
    line_from_vector,
    line_vector,
    normalize_azimuth,
    opposite_azimuth,
    plane_from_normal,
    plane_from_pole,
    plane_normal,
    pole_from_plane,
    strike_from_dip_direction,
    to_lower_hemisphere,
)
from ogr_coreblock.orientation._degrees import atan2d, cosd, sind

# ------------------------------------------------------------ T2: exact degrees, azimuths (RF-6, RF-22)


def test_sine_and_cosine_are_exact_at_the_multiples_of_90_degrees():
    angles = np.array([0.0, 90.0, 180.0, 270.0, 360.0, -90.0, 450.0])
    assert sind(angles).tolist() == [0.0, 1.0, 0.0, -1.0, 0.0, -1.0, 1.0]
    assert cosd(angles).tolist() == [1.0, 0.0, -1.0, 0.0, 1.0, 0.0, 0.0]
    assert np.allclose(sind(30.0), 0.5, atol=1e-15) and np.allclose(cosd(60.0), 0.5, atol=1e-15)


def test_atan2_in_degrees():
    assert atan2d(1.0, 1.0) == 45.0 and atan2d(1.0, 0.0) == 90.0 and atan2d(0.0, -1.0) == 180.0


def test_an_azimuth_is_taken_modulo_360():
    result = normalize_azimuth([-30.0, 720.5, 360.0, 0.0, 359.9999, 123.456])
    assert np.allclose(result.azimuth, [330.0, 0.5, 0.0, 0.0, 359.9999, 123.456], rtol=0, atol=1e-12)
    assert result.valid.all() and (result.code == Code.OK).all()


def test_a_valid_azimuth_does_not_change():
    azimuths = np.random.default_rng(2).uniform(0.0, 360.0, 1000)
    assert np.array_equal(normalize_azimuth(azimuths).azimuth, azimuths)


def test_a_tiny_negative_azimuth_is_zero_not_360():
    result = normalize_azimuth([-1e-14, -0.0])
    assert result.azimuth.tolist() == [0.0, 0.0]


def test_an_azimuth_that_is_not_finite_is_rejected_without_stopping_the_batch():
    result = normalize_azimuth([10.0, np.nan, np.inf, 370.0])
    assert result.valid.tolist() == [True, False, False, True]
    assert result.code.tolist() == [0, Code.AZIMUTH_NOT_FINITE, Code.AZIMUTH_NOT_FINITE, 0]
    assert np.isnan(result.azimuth[1:3]).all() and result.azimuth[[0, 3]].tolist() == [10.0, 10.0]


def test_the_difference_of_two_azimuths_is_signed_in_minus_180_to_180():
    result = azimuth_difference([359.9999, 0.0, 10.0, 190.0, 350.0, 30.0], [0.0, 359.9999, 190.0, 10.0, 10.0, 30.0])
    assert np.allclose(result.angle, [0.0001, -0.0001, 180.0, 180.0, 20.0, 0.0], rtol=0, atol=1e-9)
    assert result.valid.all()


def test_the_difference_rejects_an_azimuth_that_is_not_finite():
    result = azimuth_difference([np.nan, 10.0], [10.0, np.nan])
    assert result.code.tolist() == [Code.AZIMUTH_NOT_FINITE] * 2 and np.isnan(result.angle).all()


def test_the_opposite_azimuth():
    result = opposite_azimuth([0.0, 90.0, 200.0, 359.0, -10.0])
    assert np.allclose(result.azimuth, [180.0, 270.0, 20.0, 179.0, 170.0], rtol=0, atol=1e-12)


# ------------------------------------------------------------ T3: plane and normal (RF-1, RF-2, RF-4, RF-5, RF-7, RF-8)


def test_the_normal_of_a_plane_in_the_global_axes():
    # x East, y North, z up (RF-1): a vertical plane dipping East has its normal East
    result = plane_normal([90.0, 90.0, 0.0, 45.0], [90.0, 0.0, 0.0, 180.0])
    s = np.sqrt(0.5)
    assert np.allclose(result.vector, [[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, -s, s]], rtol=0, atol=1e-15)
    assert result.vector[0].tolist() == [1.0, 0.0, 0.0]  # exact: no 6e-17 left in z
    assert result.valid.all()


def test_the_normal_points_up_and_to_the_dip_direction():
    # RF-4: n = (sin δ sin α, sin δ cos α, cos δ), unit, z >= 0
    rng = np.random.default_rng(3)
    dip, dip_direction = rng.uniform(0, 90, 500), rng.uniform(0, 360, 500)
    n = plane_normal(dip, dip_direction).vector
    assert np.allclose(np.linalg.norm(n, axis=1), 1.0, rtol=0, atol=1e-15) and (n[:, 2] >= 0).all()
    assert np.allclose(np.degrees(np.arctan2(n[:, 0], n[:, 1])) % 360, dip_direction, rtol=0, atol=1e-9)


def test_a_vertical_plane_keeps_its_dip_direction():
    # RF-4: 90/α and 90/(α + 180°) are the same plane with U and L swapped
    a = plane_normal([90.0, 90.0], [30.0, 210.0])
    assert np.allclose(a.vector[0], -a.vector[1], rtol=0, atol=1e-15)
    back = plane_from_normal(a.vector)
    assert np.allclose(back.dip, [90.0, 90.0], rtol=0, atol=1e-12)
    assert np.allclose(back.dip_direction, [30.0, 210.0], rtol=0, atol=1e-12)
    assert not back.horizontal.any()


def test_a_normal_pointing_down_gives_the_same_plane_as_its_opposite():
    up = plane_normal(35.0, 120.0).vector
    for normal in (up, -up, 7.5 * up, -0.2 * up):  # any length, any sense
        back = plane_from_normal(normal)
        assert np.allclose([back.dip[0], back.dip_direction[0]], [35.0, 120.0], rtol=0, atol=1e-12)


def test_a_horizontal_normal_keeps_its_sense_even_with_rounding_noise():
    back = plane_from_normal([[0.0, -1.0, -1e-17], [0.0, -1.0, 0.0], [1.0, 0.0, 6e-17]])
    assert np.allclose(back.dip, 90.0, rtol=0, atol=1e-12)
    assert np.allclose(back.dip_direction, [180.0, 180.0, 90.0], rtol=0, atol=1e-12)


def test_a_vertical_normal_is_a_horizontal_plane_with_dip_direction_zero():
    # RF-8
    back = plane_from_normal([[0.0, 0.0, 1.0], [0.0, 0.0, -3.0], [1e-14, 0.0, 1.0]])
    assert back.dip.tolist() == [0.0, 0.0, 0.0] and back.dip_direction.tolist() == [0.0, 0.0, 0.0]
    assert back.horizontal.all() and back.valid.all()


def test_plane_to_normal_and_back():
    rng = np.random.default_rng(4)
    dip = np.concatenate([rng.uniform(0, 90, 2000), [90.0, 89.999999, 1e-6, 45.0]])
    dip_direction = np.concatenate([rng.uniform(0, 360, 2000), [0.0, 359.999999, 271.0, 0.0]])
    back = plane_from_normal(plane_normal(dip, dip_direction).vector)
    assert np.allclose(back.dip, dip, rtol=0, atol=1e-12)
    difference = (back.dip_direction - dip_direction + 180.0) % 360.0 - 180.0
    assert np.allclose(difference, 0.0, rtol=0, atol=1e-12) and not back.horizontal.any()


def test_a_plane_out_of_range_or_not_finite_is_rejected_with_the_datum():
    # RF-7: a negative dip is not read as the opposite plane
    result = plane_normal([95.0, -5.0, np.nan, 30.0, np.nan, 30.0], [10.0, 10.0, 10.0, np.inf, np.nan, 370.0])
    assert result.code.tolist() == [Code.DIP_OUT_OF_RANGE, Code.DIP_OUT_OF_RANGE, Code.DIP_NOT_FINITE,
                                    Code.DIP_DIRECTION_NOT_FINITE, Code.DIP_NOT_FINITE, Code.OK]
    assert np.isnan(result.vector[:5]).all() and result.valid.tolist() == [False] * 5 + [True]


def test_a_null_or_not_finite_normal_is_rejected():
    result = plane_from_normal([[0.0, 0.0, 0.0], [np.nan, 0.0, 1.0], [0.0, 0.0, 2.0]])
    assert result.code.tolist() == [Code.VECTOR_ZERO, Code.VECTOR_NOT_FINITE, Code.OK]
    assert np.isnan(result.dip[:2]).all() and not result.horizontal[:2].any()


# ------------------------------------------------------------ T4: line and vector, lower hemisphere (RF-3, RF-5, RF-8, RF-23)


def test_the_vector_of_a_line_in_the_global_axes():
    # RF-1, RF-3: trend from North clockwise, plunge positive downwards
    result = line_vector([0.0, 90.0, 0.0, 180.0, 45.0], [0.0, 0.0, 90.0, -30.0, 0.0])
    s = np.sqrt(0.5)
    expected = [[0, 1, 0], [1, 0, 0], [0, 0, -1], [0, -np.sqrt(3) / 2, 0.5], [s, s, 0]]
    assert np.allclose(result.vector, expected, rtol=0, atol=1e-15)
    assert result.vector[2].tolist() == [0.0, 0.0, -1.0]  # exact: no 6e-17 left
    assert result.valid.all()


def test_a_line_keeps_a_negative_plunge():
    # RF-3: a line with sense pointing up keeps its negative plunge
    result = line_from_vector([[0.0, 1.0, 1.0], [-1.0, 0.0, 0.0]])
    assert np.allclose(result.trend, [0.0, 270.0], rtol=0, atol=1e-12)
    assert np.allclose(result.plunge, [-45.0, 0.0], rtol=0, atol=1e-12)


def test_a_vertical_vector_has_trend_zero_and_is_marked():
    # RF-8
    result = line_from_vector([[0.0, 0.0, -2.0], [0.0, 0.0, 1.0], [1e-14, 0.0, -1.0], [0.0, 1.0, -1.0]])
    assert result.trend.tolist()[:3] == [0.0, 0.0, 0.0] and result.plunge.tolist()[:3] == [90.0, -90.0, 90.0]
    assert result.vertical.tolist() == [True, True, True, False]


def test_a_vertical_line_given_by_its_trend_keeps_it():
    # RF-6: normalising does not change a valid datum; the trend of a shaft axis is kept
    result = to_lower_hemisphere([123.0, 123.0, 483.0], [90.0, -90.0, 90.0])
    assert np.allclose(result.trend, [123.0, 303.0, 123.0], rtol=0, atol=1e-12)
    assert result.plunge.tolist() == [90.0, 90.0, 90.0] and result.vertical.all()


def test_to_the_lower_hemisphere():
    # RF-23: a negative plunge goes to the opposite line; plunge 0° keeps its trend
    result = to_lower_hemisphere([10.0, 250.0, 250.0, 300.0], [-30.0, 0.0, -0.0, 45.0])
    assert np.allclose(result.trend, [190.0, 250.0, 250.0, 300.0], rtol=0, atol=1e-12)
    assert np.allclose(result.plunge, [30.0, 0.0, 0.0, 45.0], rtol=0, atol=1e-12)
    assert not result.vertical.any()


def test_line_to_vector_and_back():
    rng = np.random.default_rng(5)
    trend = np.concatenate([rng.uniform(0, 360, 2000), [0.0, 359.999999, 17.0, 17.0, 200.0]])
    plunge = np.concatenate([rng.uniform(-90, 90, 2000), [0.0, 89.999999, -89.999999, 1e-9, -45.0]])
    back = line_from_vector(line_vector(trend, plunge).vector)
    assert np.allclose(back.plunge, plunge, rtol=0, atol=1e-12)
    difference = (back.trend - trend + 180.0) % 360.0 - 180.0
    assert np.allclose(difference, 0.0, rtol=0, atol=1e-12) and not back.vertical.any()


def test_a_line_out_of_range_or_not_finite_is_rejected_with_the_datum():
    # RF-7
    for function in (line_vector, to_lower_hemisphere):
        result = function([10.0, 10.0, np.nan, 10.0, 10.0], [91.0, -91.0, 10.0, np.nan, 90.0])
        assert result.code.tolist() == [Code.PLUNGE_OUT_OF_RANGE, Code.PLUNGE_OUT_OF_RANGE,
                                        Code.TREND_NOT_FINITE, Code.PLUNGE_NOT_FINITE, Code.OK], function
    result = line_from_vector([[0.0, 0.0, 0.0], [np.inf, 0.0, 0.0]])
    assert result.code.tolist() == [Code.VECTOR_ZERO, Code.VECTOR_NOT_FINITE]
    assert np.isnan(result.trend).all() and not result.vertical.any()


# ------------------------------------------------------------ T5: pole, strike, declination (RF-4, RF-5, RF-9, RF-10)


def test_the_pole_of_a_plane():
    # RF-4: trend α + 180°, plunge 90° − δ; the downward normal
    pole = pole_from_plane([30.0, 0.0, 90.0, 60.0], [200.0, 45.0, 10.0, 300.0])
    assert np.allclose(pole.trend, [20.0, 225.0, 190.0, 120.0], rtol=0, atol=1e-12)
    assert np.allclose(pole.plunge, [60.0, 90.0, 0.0, 30.0], rtol=0, atol=1e-12)
    assert pole.vertical.tolist() == [False, True, False, False]
    down = line_vector(pole.trend, pole.plunge).vector
    assert np.allclose(down, -plane_normal([30.0, 0.0, 90.0, 60.0], [200.0, 45.0, 10.0, 300.0]).vector,
                       rtol=0, atol=1e-15)


def test_the_pole_of_the_pole_is_the_plane():
    rng = np.random.default_rng(6)
    dip = np.concatenate([rng.uniform(0, 90, 1000), [0.0, 90.0]])
    dip_direction = np.concatenate([rng.uniform(0, 360, 1000), [123.0, 359.0]])
    pole = pole_from_plane(dip, dip_direction)
    back = plane_from_pole(pole.trend, pole.plunge)
    assert np.allclose(back.dip, dip, rtol=0, atol=1e-12)
    difference = (back.dip_direction - dip_direction + 180.0) % 360.0 - 180.0
    assert np.allclose(difference, 0.0, rtol=0, atol=1e-12)
    assert back.horizontal.tolist() == [False] * 1000 + [True, False]


def test_a_pole_with_negative_plunge_is_the_same_axis():
    back = plane_from_pole([200.0, 20.0], [-60.0, 60.0])
    assert np.allclose(back.dip, [30.0, 30.0]) and np.allclose(back.dip_direction, [200.0, 200.0])


def test_strike_by_the_right_and_left_hand_rules():
    # RF-9: right hand, strike = α − 90°; left hand, strike = α + 90°
    right = strike_from_dip_direction([90.0, 0.0, 300.0], "right")
    left = strike_from_dip_direction([90.0, 0.0, 300.0], "left")
    assert np.allclose(right.azimuth, [0.0, 270.0, 210.0]) and np.allclose(left.azimuth, [180.0, 90.0, 30.0])
    # rule 7: the rule moves the number, by 180°
    assert np.allclose((left.azimuth - right.azimuth) % 360.0, 180.0)
    assert np.allclose(dip_direction_from_strike(right.azimuth, "right").azimuth, [90.0, 0.0, 300.0])
    assert np.allclose(dip_direction_from_strike(left.azimuth, "left").azimuth, [90.0, 0.0, 300.0])


def test_an_unknown_strike_rule_is_a_programming_error():
    for function in (strike_from_dip_direction, dip_direction_from_strike):
        try:
            function(10.0, "british")
        except ValueError:
            continue
        raise AssertionError(f"{function.__name__} should raise ValueError")


def test_strike_conversions_reject_what_is_not_finite():
    assert strike_from_dip_direction([np.nan]).code.tolist() == [Code.DIP_DIRECTION_NOT_FINITE]
    assert dip_direction_from_strike([np.inf]).code.tolist() == [Code.STRIKE_NOT_FINITE]


def test_the_declination_is_added_east_positive():
    # RF-10: magnetic + declination (east positive, west negative), normalised
    result = apply_declination([350.0, 10.0, 100.0], [15.0, -7.0, 0.0])
    assert np.allclose(result.azimuth, [5.0, 3.0, 100.0], rtol=0, atol=1e-12)
    one = apply_declination([0.0, 90.0, 180.0, 270.0], 2.5)  # one declination for the batch
    assert np.allclose(one.azimuth, [2.5, 92.5, 182.5, 272.5], rtol=0, atol=1e-12)
    bad = apply_declination([np.nan, 10.0], [1.0, np.nan])
    assert bad.code.tolist() == [Code.AZIMUTH_NOT_FINITE, Code.DECLINATION_NOT_FINITE]
