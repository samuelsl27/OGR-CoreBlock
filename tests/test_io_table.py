# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011: reading joints from a CSV table with ``ogr_coreblock.io.read_joint_csv`` (RF-5, RF-6)."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

from ogr_coreblock.orientation import Code


def read_csv(content, **kwargs):
    from ogr_coreblock.io import JointImport

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "joints.csv"
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        return JointImport.from_csv(path, **kwargs)


def test_english_headers_with_commas():
    from ogr_coreblock.io import JointSet, JointSource, OrientationFormat

    result = read_csv("Dip,Dip Direction,Set,Quantity\n40,250,J1,1\n42.5,252,J1,2\n70,10,J2,1\n10,100,,1\n")
    assert result.source == JointSource.CSV and result.version == ""
    assert result.orientation_format == OrientationFormat.DIP_DIRECTION
    assert np.allclose(result.dip, [40.0, 42.5, 70.0, 10.0]) and np.allclose(result.dip_direction, [250, 252, 10, 100])
    assert list(result.quantity) == [1.0, 2.0, 1.0, 1.0] and list(result.set_id) == [1, 1, 2, 0]
    assert result.sets == (JointSet(1, "J1"), JointSet(2, "J2"))
    assert list(result.line) == [2, 3, 4, 5] and np.allclose(result.terzaghi, 1.0)
    assert result.traverse == ("",) * 4 and result.user_planes == () and result.skipped == ()


def test_spanish_headers_semicolons_decimal_comma_bom_and_empty_rows():
    text = "\ufeffBuzamiento;Dirección de buzamiento (°);Familia;Peso\r\n45,5;120;Estrato;1\r\n\r\n;;;\r\n62;300;Junta 1;2,5\r\n"
    result = read_csv(text)
    assert np.allclose(result.dip, [45.5, 62.0]) and np.allclose(result.dip_direction, [120.0, 300.0])
    assert list(result.quantity) == [1.0, 2.5] and [s.name for s in result.sets] == ["Estrato", "Junta 1"]
    assert list(result.line) == [2, 5] and result.skipped == ()


def test_tabs_and_the_three_orientation_columns():
    """The same plane 40/250 by dip and dip direction, strike by either rule, and its pole 70/50."""

    for header, row, kwargs in (("dip\tdip direction", "40\t250", {}), ("strike\tdip", "160\t40", {}),
                                ("rumbo\tbuzamiento", "340\t40", {"strike_rule": "left"}),
                                ("trend\tplunge", "70\t50", {})):
        result = read_csv(f"{header}\n{row}\n", **kwargs)
        assert abs(result.dip[0] - 40.0) < 1e-12 and abs(result.dip_direction[0] - 250.0) < 1e-12, header


def test_the_strike_rule_moves_the_plane():
    """Rule 7."""

    right = read_csv("strike,dip\n160,40\n")
    left = read_csv("strike,dip\n160,40\n", strike_rule="left")
    assert abs(right.dip_direction[0] - 250.0) < 1e-12 and abs(left.dip_direction[0] - 70.0) < 1e-12


def test_without_header_the_orientation_is_given():
    from ogr_coreblock.io import OrientationFormat

    assert np.allclose(read_csv("40;250\n30;100\n").dip_direction, [250.0, 100.0])
    by_strike = read_csv("160;40\n", orientation=OrientationFormat.STRIKE_RIGHT)
    assert abs(by_strike.dip_direction[0] - 250.0) < 1e-12 and by_strike.orientation_format == OrientationFormat.STRIKE_RIGHT
    by_pole = read_csv("70,50,x\n", orientation=OrientationFormat.POLE_TREND_PLUNGE)
    assert abs(by_pole.dip[0] - 40.0) < 1e-12 and "extra_columns" in by_pole.not_imported


def test_the_declination_is_added():
    result = read_csv("dip,dipdir\n40,250\n", declination=-10.0)
    assert abs(result.dip_direction[0] - 240.0) < 1e-12 and result.declination == -10.0


def test_bad_rows_are_skipped_with_their_line_and_code_and_out_of_range_ones_noted():
    result = read_csv("dip,dd,quantity\n40,250,1\nx,250,1\n40,,1\n40,250,-2\n-35,400,1\n")
    assert np.allclose(result.dip, [40.0, 35.0]) and np.allclose(result.dip_direction, [250.0, 220.0])
    assert [(i.line, i.code) for i in result.skipped] == [
        (3, Code.ORIENTATION_NOT_NUMERIC), (4, Code.ORIENTATION_NOT_NUMERIC), (5, Code.QUANTITY_INVALID)]
    assert [(i.line, i.code, i.text) for i in result.notices] == [(6, Code.ORIENTATION_NORMALIZED, "-35, 400, 1")]


def test_unknown_columns_are_said_and_without_orientation_nothing_is_read():
    from ogr_coreblock.io import JointImportError

    result = read_csv("Dip,Dip direction,Spacing (m),Roughness\n40,250,1.2,R\n")
    assert result.not_imported == ("extra_columns",) and len(result.dip) == 1
    for text in ("Spacing,Roughness\n1,2\n", "dip,familia\n1,2\n", ""):
        try:
            read_csv(text)
        except JointImportError as error:
            assert error.reason == "csv_columns_unknown", text
        else:
            raise AssertionError(text)
