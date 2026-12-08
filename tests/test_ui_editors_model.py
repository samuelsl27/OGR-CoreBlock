# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T1: the data of the common editors, without Qt.

RF-1 (units), RF-4 (values, not the program's objects), RF-7 (pasting), RF-10 and RF-13 (properties
that keep the parameters of every model and type), RF-15 (the CSV of a user-defined bolt), RF-17 (the
shear strength of shotcrete from its compressive strength, CSA A23.3).
"""

from __future__ import annotations

import math

import numpy as np


def test_units_show_and_take_values_in_the_system_of_the_user():
    from ogr_coreblock.units import Quantity, UnitSystem
    from ogr_coreblock.ui.editors.model import Units

    mpa = Units(UnitSystem.METRIC_MPA)
    assert math.isclose(mpa.shown(30000.0, Quantity.STRESS), 30.0, rel_tol=1e-12)
    assert math.isclose(mpa.internal(30.0, Quantity.STRESS), 30000.0, rel_tol=1e-12)
    assert mpa.symbol(Quantity.STRESS) == "MPa"
    tonnes = Units(UnitSystem.METRIC_TONNES)
    # 240 kN / 9.80665 kN per tonne-force (NIST SP 811)
    assert math.isclose(tonnes.shown(240.0, Quantity.FORCE), 240.0 / 9.80665, rel_tol=1e-12)
    assert Units().system == UnitSystem.METRIC_KPA
    assert Units().symbol(Quantity.ANGLE) == "°"
    # the a of the power curve converts as a stress to the power 1 − b (spec 012, RF-7)
    assert math.isclose(mpa.shown(1000.0, Quantity.STRESS, power=0.5), 1000.0 / 1000.0 ** 0.5, rel_tol=1e-12)


def test_the_quantity_of_each_parameter_comes_from_its_unit():
    from ogr_coreblock.units import Quantity
    from ogr_coreblock.ui.editors.model import quantity_of

    assert quantity_of("kPa") == (Quantity.STRESS, False)
    assert quantity_of("°") == (Quantity.ANGLE, False)
    assert quantity_of("") == (Quantity.DIMENSIONLESS, False)
    assert quantity_of("kN/m") == (Quantity.FORCE_PER_LENGTH, False)
    assert quantity_of("kPa^(1−b)") == (Quantity.STRESS, True)  # its power is 1 − b


def test_a_joint_property_keeps_the_parameters_of_every_model():
    from ogr_coreblock.strength import MODELS, StrengthModel
    from ogr_coreblock.ui.editors.model import JointProperty

    prop = JointProperty.default("p1", "Joint property 1", "#e69f00")
    assert prop.model == StrengthModel.MOHR_COULOMB
    for model, info in MODELS.items():  # B1: the defaults of spec 005
        assert prop.parameters[model] == tuple(p.default for p in info.parameters)
    assert np.array_equal(prop.values(), [0.0, 35.0, 0.0, 0.0])
    changed = prop.with_parameter("friction_angle", 30.0)
    barton = changed.replace(model=StrengthModel.BARTON_BANDIS)
    assert np.array_equal(barton.values(), [10.0, 30000.0, 30.0, 0.0])
    back = barton.replace(model=StrengthModel.MOHR_COULOMB)
    assert back.values()[1] == 30.0  # the first model's parameters are kept
    assert prop.values()[1] == 35.0  # and the original is not touched (RF-4)


def test_a_bolt_property_keeps_the_parameters_of_every_type_with_their_defaults():
    from ogr_coreblock.support import BOLT_TYPES, BoltType, EfficiencyMethod
    from ogr_coreblock.ui.editors.model import BoltProperty

    bolt = BoltProperty.default("b1", "Bolt property 1", "#0072b2")
    assert bolt.kind == BoltType.MECHANICAL
    for kind, info in BOLT_TYPES.items():
        assert bolt.parameters[kind] == info.defaults
    assert bolt.active and bolt.use_efficiency and not bolt.use_shear
    assert bolt.efficiency_method == EfficiencyMethod.COSINE
    assert bolt.replace(use_efficiency=False).efficiency_method == EfficiencyMethod.NONE
    grouted = bolt.replace(kind=BoltType.GROUTED).with_parameter("tensile_capacity", 200.0)
    assert grouted.values()[0] == 200.0 and math.isinf(grouted.values()[4])
    assert grouted.replace(kind=BoltType.MECHANICAL).values()[0] == 100.0


def test_a_user_bolt_table_pads_to_the_shape_the_core_takes():
    from ogr_coreblock.support import BoltType
    from ogr_coreblock.ui.editors.model import BoltProperty

    bolt = BoltProperty.default("b", "B", "#000000").replace(kind=BoltType.USER_DEFINED,
                                                            table=((0.0, 0.0), (1.0, 50.0)))
    table = bolt.table_array(4)
    assert table.shape == (4, 2)
    assert np.array_equal(table[:2], [[0.0, 0.0], [1.0, 50.0]]) and np.isnan(table[2:]).all()


def test_shotcrete_and_distribution_values_have_the_defaults_of_the_core():
    from ogr_coreblock.statistics import Distribution
    from ogr_coreblock.support import SHOTCRETE_STRENGTH, SHOTCRETE_THICKNESS, SHOTCRETE_UNIT_WEIGHT
    from ogr_coreblock.ui.editors.model import DistributionValue, Shotcrete

    assert Shotcrete() == Shotcrete(SHOTCRETE_THICKNESS, SHOTCRETE_STRENGTH, SHOTCRETE_UNIT_WEIGHT)
    value = DistributionValue(Distribution.NORMAL, 35.0, 2.0, 6.0, 6.0)
    assert np.array_equal(value.params, [35.0, 2.0, 6.0, 6.0])
    assert value.with_mean(40.0).mean == 40.0 and value.mean == 35.0
    assert DistributionValue().kind == Distribution.NONE


def test_two_rows_without_a_fisher_dispersion_are_equal():
    # RF-4: a row without a dispersion (NaN) is the same row as another without one, whatever NaN
    # each holds; the equality of a dataclass compares NaN with ==, and NaN == NaN is false (since
    # Python 3.13 even for the NaN of the default)
    from ogr_coreblock.ui.editors.model import JointRow

    assert JointRow() == JointRow()
    assert JointRow(dispersion=float("nan")) == JointRow(dispersion=float("nan"))
    assert JointRow(dispersion=float("nan")) != JointRow(dispersion=9.0)
    assert JointRow(dispersion=9.0) == JointRow(dispersion=9.0) != JointRow(dispersion=8.0)
    assert JointRow(dip=float("nan")) != JointRow()  # only the dispersion may be NaN
    assert JointRow() != (40.0, 180.0)


def test_shotcrete_shear_strength_from_its_compressive_strength_csa():
    """CSA A23.3, simplified: τ = 0.2·√f'c (MPa); the help of the tunnel program: 35 MPa → ≈ 1.2 MPa."""

    from ogr_coreblock.ui.editors.model import shotcrete_strength_from_compressive

    assert math.isclose(shotcrete_strength_from_compressive(35000.0), 0.2 * math.sqrt(35.0) * 1000.0,
                        rel_tol=1e-12)
    assert abs(shotcrete_strength_from_compressive(35000.0) / 1000.0 - 1.183) < 1e-3
    assert math.isnan(shotcrete_strength_from_compressive(-1.0))


# ------------------------------------------------------------ pasting (RF-6, RF-7)


def _columns():
    from ogr_coreblock.ui.editors.model import PasteColumn

    return (PasteColumn("dip", "dip"), PasteColumn("dip_direction", "azimuth"),
            PasteColumn("property", "choice", choices={"strong": "p1", "weak": "p2"}),
            PasteColumn("spacing", "number", minimum=0.0))


def test_pasting_from_a_spreadsheet_in_spanish_takes_the_decimal_comma():
    from ogr_coreblock.ui.editors.model import parse_rows

    result = parse_rows("45,5\t125\tstrong\n\n70;225,25;weak\n", _columns())
    # the separator is the first of «;», tab and «,» in the first line: here the tab, and the comma
    # is a decimal mark (spec 011)
    assert [line for line, _ in result.rows] == [1]
    assert result.rows[0][1] == {"dip": 45.5, "dip_direction": 125.0, "property": "p1"}
    assert [(i.line, i.reason) for i in result.issues] == [(3, "not_numeric")]
    both = parse_rows("45,5;125;strong\n70;225,25;Weak;2", _columns())
    assert [row for _, row in both.rows] == [{"dip": 45.5, "dip_direction": 125.0, "property": "p1"},
                                            {"dip": 70.0, "dip_direction": 225.25, "property": "p2",
                                             "spacing": 2.0}]
    assert not both.issues


def test_pasting_reports_each_bad_row_and_keeps_the_good_ones():
    from ogr_coreblock.ui.editors.model import parse_rows

    text = "45\t125\n95\t10\n-5\t10\n30\t-90\n60\t360\nabc\t1\n40\t180\tnone\n40\t180\tstrong\t-1\n"
    result = parse_rows(text, _columns())
    assert [line for line, _ in result.rows] == [1, 4, 5]
    assert result.rows[1][1]["dip_direction"] == 270.0  # taken to [0°, 360°)
    assert result.rows[2][1]["dip_direction"] == 0.0
    assert [(i.line, i.reason) for i in result.issues] == [
        (2, "dip_out_of_range"), (3, "dip_out_of_range"), (6, "not_numeric"), (7, "unknown_choice"),
        (8, "out_of_range")]
    assert result.issues[0].text == "95, 10"


def test_pasting_into_a_later_column_and_with_columns_to_spare():
    from ogr_coreblock.ui.editors.model import parse_rows

    result = parse_rows("125\tweak\t1.5\textra\n", _columns(), start=1)
    assert result.rows == ((1, {"dip_direction": 125.0, "property": "p2", "spacing": 1.5}),)
    assert result.extra_columns
    short = parse_rows("40\n", _columns())
    assert short.rows == ((1, {"dip": 40.0}),) and not short.extra_columns
    assert parse_rows("\n \n", _columns()).rows == ()


def test_a_cell_left_empty_is_not_given():
    from ogr_coreblock.ui.editors.model import parse_rows

    result = parse_rows("45;;strong\n", _columns())
    assert result.rows == ((1, {"dip": 45.0, "property": "p1"}),)


# ------------------------------------------------------------ the CSV of a user-defined bolt (RF-15)


def test_the_table_of_a_user_bolt_goes_to_csv_and_back_in_the_units_of_the_user():
    from ogr_coreblock.units import UnitSystem
    from ogr_coreblock.ui.editors.model import Units, read_table_csv, write_table_csv

    points = ((0.0, 0.0), (0.5, 120.0), (3.0, 120.0))
    text = write_table_csv(points, Units())
    assert text.splitlines()[0] == "Distance (m),Capacity (kN)"
    assert text.splitlines()[2] == "0.5,120"
    assert read_table_csv(text, Units()) == points
    mpa = Units(UnitSystem.METRIC_MPA)
    shown = write_table_csv(points, mpa)
    assert shown.splitlines()[0] == "Distance (m),Capacity (MN)" and shown.splitlines()[2] == "0.5,0.12"
    assert np.allclose(read_table_csv(shown, mpa), points)
    assert read_table_csv("0;0\n1,5;20\n", Units()) == ((0.0, 0.0), (1.5, 20.0))


def test_a_csv_that_cannot_be_read_is_refused_with_its_line():
    from ogr_coreblock.ui.editors.model import TableFileError, Units, read_table_csv

    for text, line, reason in (("0,0\n1,x\n", 2, "not_numeric"), ("0,0\n1\n", 2, "too_few_columns"),
                               ("", None, "empty")):
        try:
            read_table_csv(text, Units())
        except TableFileError as error:
            assert (error.line, error.reason) == (line, reason), (error.line, error.reason)
        else:
            raise AssertionError(f"{text!r} was read")


def test_the_reason_a_user_table_is_bad_comes_from_the_core():
    from ogr_coreblock.ui.editors.model import table_problem

    assert table_problem(((0.0, 0.0), (1.0, 10.0))) is None
    assert table_problem(((0.0, 0.0),)) == "too_few_points"
    assert table_problem(((0.0, 0.0), (0.0, 10.0))) == "distances_not_growing"
    assert table_problem(((0.0, 0.0), (1.0, -10.0))) == "negative_value"
