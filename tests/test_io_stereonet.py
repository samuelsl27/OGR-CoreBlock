# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011: reading the project format of the stereonet program with ``ogr_coreblock.io`` (RF-1–RF-4,
RF-6, RF-7, RF-11–RF-14), on synthetic files that the tests write."""

from __future__ import annotations

import dataclasses

# ------------------------------------------------------------ T1: the types (RF-11, RF-13)


def test_the_enums_of_the_plan_have_no_value_zero():
    from ogr_coreblock.io import JointSource, OrientationFormat

    assert [(k.name, int(k)) for k in JointSource] == [("ARCHIVE", 1), ("DATA", 2), ("CSV", 3),
                                                          ("RESULTS", 4)]
    assert [(k.name, int(k)) for k in OrientationFormat] == [
        ("DIP_DIRECTION", 1), ("STRIKE_RIGHT", 2), ("POLE_TREND_PLUNGE", 3), ("STRIKE_LEFT", 4)]


def test_the_types_have_the_fields_of_the_plan():
    from ogr_coreblock import io

    def fields(cls):
        return tuple(f.name for f in dataclasses.fields(cls))

    assert fields(io.JointSet) == ("id", "name")
    assert fields(io.UserPlane) == ("id", "label", "dip", "dip_direction")
    assert fields(io.RowIssue) == ("line", "code", "text")
    assert io.ImportSummary._fields == (
        "sets", "poles", "measures", "user_planes", "skipped", "notices", "declination", "not_imported")
    assert fields(io.JointImport) == (
        "source", "version", "orientation_format", "declination", "min_bias", "dip", "dip_direction",
        "quantity", "terzaghi", "set_id", "line", "traverse", "sets", "user_planes", "skipped", "notices",
        "not_imported")


def test_the_import_error_carries_its_reason_and_what_was_found():
    from ogr_coreblock.io import JointImportError

    error = JointImportError("version_unknown", "9.001")
    assert isinstance(error, ValueError)
    assert (error.reason, error.found) == ("version_unknown", "9.001")


# ------------------------------------------------------------ synthetic files, written by the tests

import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from ogr_coreblock.orientation import Code


def data_text(rows, columns=("Dip", "Dip Direction"), orientation="DIP/DIPDIRECTION", declination=0.0,
              min_bias=15.0, traverses=(), version="8.027", filters=0, head="Stereonet Data File:"):
    """A data text with the sections the version 8 files have. ``rows``: lists of strings, one per
    column; ``traverses``: dicts with ID, Type, Orientation, Coord1, Coord2, Coord3, Comment."""

    lines = [head, f"  version: {version}", "", "project settings:", "  Quantity: 0", "  Distance: 0",
             "  Units: 0", f"  Declination: {declination}", f"  Min Bias Angle: {min_bias}",
             f'  Orientation: "{orientation}"', '  Convention: "TREND/PLUNGE"', '  project title: ""', "",
             "kinematic:", "  slope trend: 180", "  slope plunge: 20", "", "traverses:", f"  num: {len(traverses)}",
             "  items start:"]
    for i, traverse in enumerate(traverses, start=1):
        for key in ("ID", "Type", "Orientation", "Coord1", "Coord2", "Coord3", "Comment"):
            lines.append(f'    {i} {key}: "{traverse.get(key, "")}"')
    lines += ["  items end:", "  num collars oc: 0", "  oc collar entries start:", "  oc collar entries end:", "",
              "columns:", f"  num: {len(columns)}", "  column names start:"]
    lines += [f'    {i}: "{name}"' for i, name in enumerate(columns, start=1)]
    lines += ["  column names end:", "", "data start:", "", f"num: {len(rows)}"]
    for i, row in enumerate(rows, start=1):
        lines += [f"  {i}: {value}".rstrip() for value in row]
    lines += ["", "data end:", "", "filters:", f"  num filters: {filters}"]
    for i in range(filters):
        lines += [f"  Filter {i} start:", '    name: "F"', f"  Filter {i} end:"]
    lines += ["  auto delete filters: yes", "", "rockmass settings:", "  center x: 0", ""]
    return "\r\n".join(lines)


@contextmanager
def written(name, content):
    """A file ``name`` with ``content`` (text or bytes) in a temporary folder, removed after."""

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        yield path


def read(text, **kwargs):
    from ogr_coreblock.io import JointImport

    with written("data.txt", text) as path:
        return JointImport.from_file(path, **kwargs)


# ------------------------------------------------------------ T4: the data text (RF-1–RF-3, RF-6, RF-10)


def test_a_data_text_alone_is_read_with_its_settings():
    from ogr_coreblock.io import JointSource, OrientationFormat

    result = read(data_text([["45", "120"], ["30", "300"]], declination=0, min_bias=12))
    assert result.source == JointSource.DATA and result.version == "8.027"
    assert result.orientation_format == OrientationFormat.DIP_DIRECTION
    assert result.declination == 0.0 and result.min_bias == 12.0
    assert np.allclose(result.dip, [45.0, 30.0]) and np.allclose(result.dip_direction, [120.0, 300.0])
    assert np.allclose(result.quantity, 1.0) and np.allclose(result.terzaghi, 1.0)
    assert list(result.set_id) == [0, 0] and result.traverse == ("", "")
    assert result.sets == () and result.user_planes == () and result.skipped == () and result.notices == ()
    text = data_text([["45", "120"], ["30", "300"]]).split("\r\n")
    assert [text[line - 1].strip() for line in result.line] == ["1: 45", "2: 30"], "the line of each row"


def test_the_three_global_formats_give_the_same_plane():
    """Dip/dip direction 40/250; strike by the right-hand rule 160/40; the trend and plunge of its pole,
    70/50 (spec 002)."""

    for orientation, row in (("DIP/DIPDIRECTION", ["40", "250"]), ("STRIKE/DIPR", ["160", "40"]),
                             ("TREND/PLUNGE", ["70", "50"])):
        result = read(data_text([row], orientation=orientation))
        assert abs(result.dip[0] - 40.0) < 1e-12 and abs(result.dip_direction[0] - 250.0) < 1e-12, orientation


def test_the_declination_is_added_to_every_azimuth():
    for orientation, row in (("DIP/DIPDIRECTION", ["40", "250"]), ("STRIKE/DIPR", ["160", "40"]),
                             ("TREND/PLUNGE", ["70", "50"])):
        result = read(data_text([row], orientation=orientation, declination=-7.5))
        assert result.declination == -7.5
        assert abs(result.dip[0] - 40.0) < 1e-12 and abs(result.dip_direction[0] - 242.5) < 1e-12, orientation


def test_an_orientation_out_of_its_range_is_normalised_with_a_notice():
    """«-35 400» is «35 220» (the help of the orientation columns; spec 010, RF-9)."""

    result = read(data_text([["-35", "400"], ["20", "360"], ["30", "100"]]))
    assert np.allclose(result.dip, [35.0, 20.0, 30.0]) and np.allclose(result.dip_direction, [220.0, 0.0, 100.0])
    assert [(n.code, n.text) for n in result.notices] == [(Code.ORIENTATION_NORMALIZED, "-35, 400")]
    assert result.skipped == ()


def test_the_quantity_the_traverse_and_the_set_columns():
    result = read(data_text([["40", "250", "2", "", "1"], ["41", "251", "0", "", ""], ["42", "252", "0.5", "", "3"]],
                            columns=("Dip", "Dip Direction", "Quantity", "Traverse", "Set")))
    assert list(result.quantity) == [2.0, 0.0, 0.5]
    assert list(result.set_id) == [1, 0, 3]
    assert result.traverse == ("", "", "")


def test_a_traverse_data_format_overrides_the_global_one_and_weights_its_poles():
    """A planar traverse in dip/dip direction (code 0) in a file of strike right: its rows are dip/dip
    direction; a linear one keeps the global format. Weights: along the line, 1/|n·l|; over the plane,
    1/|n × m|; the declination is added to the traverses too."""

    traverses = ({"ID": "L1", "Type": "0", "Orientation": "1", "Coord1": "355", "Coord2": "0"},
                 {"ID": "P1", "Type": "1", "Orientation": "0", "Coord1": "45", "Coord2": "130"})
    rows = [["355", "90", "L1"], ["330", "45", "L1"], ["0", "0", "P1"], ["45", "140", "P1"], ["10", "30", ""]]
    result = read(data_text(rows, columns=("Orient1", "Orient2", "Traverse"), orientation="STRIKE/DIPR",
                            declination=5.0, traverses=traverses))
    assert np.allclose(result.dip, [90.0, 45.0, 0.0, 45.0, 30.0])
    assert np.allclose(result.dip_direction, [90.0, 65.0, 0.0, 145.0, 105.0])
    assert result.traverse == ("L1", "L1", "P1", "P1", "")
    # line to 0° horizontal; the first plane strikes N–S (sin a = 0: capped), the second dips 45/65
    line = np.array([0.0, 1.0, 0.0])
    n2 = np.array([np.sin(np.radians(45)) * np.sin(np.radians(65)), np.sin(np.radians(45)) * np.cos(np.radians(65)),
                   np.cos(np.radians(45))])
    cap = 1.0 / np.sin(np.radians(15.0))
    expected = [cap, 1.0 / abs(n2 @ line), 1.0 / np.sin(np.radians(45.0)), cap, 1.0]
    assert np.allclose(result.terzaghi, expected, rtol=1e-12), result.terzaghi


def test_unreadable_rows_are_skipped_with_their_line_and_code():
    traverses = ({"ID": "T", "Type": "0", "Orientation": "7", "Coord1": "0", "Coord2": "0"},)
    rows = [["40", "250", "1", ""], ["x", "250", "1", ""], ["40", "", "1", ""], ["40", "nan", "1", ""],
            ["40", "250", "-1", ""], ["40", "250", "a", ""], ["40", "250", "1", "Z"], ["40", "250", "1", "T"],
            ["41", "251", "1", ""]]
    text = data_text(rows, columns=("Dip", "Dip Direction", "Quantity", "Traverse"), traverses=traverses)
    result = read(text)
    assert np.allclose(result.dip, [40.0, 41.0])
    codes = [issue.code for issue in result.skipped]
    assert codes == [Code.ORIENTATION_NOT_NUMERIC] * 3 + [Code.QUANTITY_INVALID] * 2 + [
        Code.TRAVERSE_UNKNOWN, Code.DATA_FORMAT_UNKNOWN], codes
    lines = text.split("\r\n")
    assert [lines[issue.line - 1].strip() for issue in result.skipped] == [
        "2: x", "3: 40", "4: 40", "5: 40", "6: 40", "7: 40", "8: 40"]
    assert result.skipped[0].text == "x, 250, 1, "


def test_a_set_that_is_not_a_whole_number_leaves_the_pole_without_set_with_a_notice():
    result = read(data_text([["40", "250", "2"], ["41", "251", "B"], ["42", "252", "0"], ["43", "253", "1.5"]],
                            columns=("Dip", "Dip Direction", "Set")))
    assert list(result.set_id) == [2, 0, 0, 0]
    assert [n.code for n in result.notices] == [Code.SET_ID_INVALID] * 3


def test_the_rows_of_oriented_core_curved_boreholes_and_clinorule_are_not_imported():
    """RF-14: alpha/beta of oriented core (types 2 and 5), curved boreholes (6) and clinorule (3)."""

    traverses = tuple({"ID": str(kind), "Type": str(kind), "Orientation": "0", "Coord1": "10", "Coord2": "20",
                       "Coord3": "30"} for kind in (2, 3, 5, 6, 4))
    rows = [["40", "250", str(kind)] for kind in (2, 3, 5, 6, 4)]
    result = read(data_text(rows, columns=("Orient1", "Orient2", "Traverse"), traverses=traverses))
    assert len(result.dip) == 1 and result.traverse == ("4",), "a televiewer borehole is a line"
    assert [issue.code for issue in result.skipped] == [Code.TRAVERSE_NOT_IMPORTED] * 4
    assert {"oriented_core", "curved_borehole", "clinorule"} <= set(result.not_imported)


def test_a_televiewer_borehole_weights_as_a_line():
    traverses = ({"ID": "B", "Type": "4", "Orientation": "0", "Coord1": "0", "Coord2": "90"},)
    result = read(data_text([["30", "0", "B"]], columns=("Orient1", "Orient2", "Traverse"), traverses=traverses))
    assert abs(result.terzaghi[0] - 1.0 / np.cos(np.radians(30.0))) < 1e-12


# ------------------------------------------------------------ T5: the views text and the archive (RF-1, RF-3, RF-4, RF-7)


def views_text(sets=(), user_planes=(), states=1, version='"8.027"', head="Stereonet View States File:", tools=0,
               views=1):
    """A views text: ``sets`` (id, name, windows), ``user_planes`` (id, label, trend, plunge)."""

    lines = [head, f"  version: {version}", "", "Views States Start:", f"  num states: {states}",
             '  view state name 1: "Default"', '  view state ID 1: "{A}"']
    for state in range(states):
        lines += [f"  view state {{S{state}}} start:", "    data sets start:", "      custom interval: 50",
                  f"      num data sets: {len(sets) if state == 0 else 0}"]
        for i, (number, name, windows) in enumerate(sets if state == 0 else (), start=1):
            lines += [f"      set {i} start:", f"        ID: {number}", "        show outline: yes",
                      f"        num windows: {windows}", "        windows start:"]
            for w in range(1, windows + 1):
                lines += [f"          wind {w} start:", '            tool type: "curved window"', "            trend1: 43",
                          f"          wind {w} end:"]
            lines += ["        windows end:", "        mean plane unweighted start:", '          tool type: "mean plane"',
                      "          trend: 85", "          plunge: 43", f'          label: "{name}"',
                      "          show plane label: yes", "        mean plane unweighted end:", "        mean plane weighted start:",
                      '          label: "other"', "        mean plane weighted end:", f"      set {i} end:"]
        lines += ["    data sets end:", "    user planes start:",
                  f"      num planes: {len(user_planes) if state == 0 else 0}"]
        for i, (number, label, trend, plunge) in enumerate(user_planes if state == 0 else (), start=1):
            lines += [f"      user plane {i} start:", '        tool type: "user plane"', f"        trend: {trend}",
                      f"        plunge: {plunge}", f"        plane id: {number}", f'        plane string id: "{number}"',
                      "        daylight : no", f'        label: "{label}"', "        show plane label: yes",
                      f"      user plane {i} end:"]
        lines += ["    user planes end:", "    tools start:", f"      num tools: {tools}", "    tools end:",
                  "    views start:", f"      num views: {views}", "    views end:", f"  view state {{S{state}}} end:"]
    lines += ["Views States End:", ""]
    return "\r\n".join(lines)


def archive(members, compression=zipfile.ZIP_DEFLATED):
    """The bytes of a ZIP archive with ``members`` (name, text or bytes)."""

    import io

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression) as z:
        for name, content in members:
            z.writestr(name, content.encode("utf-8") if isinstance(content, str) else content)
    return buffer.getvalue()


SET_ROWS = [["40", "250", "1"], ["42", "252", "1"], ["70", "10", "2"], ["10", "100", ""], ["71", "12", "4"]]
SET_COLUMNS = ("Dip", "Dip Direction", "Set")


def test_an_archive_with_its_data_and_its_views():
    """The members are found by their content, whatever their names (RF-1)."""

    from ogr_coreblock.io import JointImport, JointSet, JointSource, UserPlane

    content = archive([("project.bin", data_text(SET_ROWS, columns=SET_COLUMNS, declination=7.5)),
                       ("x.y", views_text(sets=((1, "Bedding", 1), (2, "", 2), (3, "Empty", 1)),
                                          user_planes=((1, "pit slope", 315, 45),))),
                       ("report.htm", "<html></html>"), ("screenshot view 1.png", b"\x89PNG\r\n")])
    with written("anything.zzz", content) as path:
        result = JointImport.from_file(path)
    assert result.source == JointSource.ARCHIVE
    assert result.sets == (JointSet(1, "Bedding"), JointSet(2, ""), JointSet(3, "Empty"), JointSet(4, ""))
    assert list(result.set_id) == [1, 1, 2, 0, 4]
    (plane,) = result.user_planes
    assert isinstance(plane, UserPlane) and (plane.id, plane.label) == (1, "pit slope")
    assert abs(plane.dip - 45.0) < 1e-12 and abs(plane.dip_direction - 135.0) < 1e-12, "no declination on a user plane"
    assert {"report", "images", "set_windows", "views"} <= set(result.not_imported), result.not_imported


def test_a_data_text_with_its_views_given_apart():
    from ogr_coreblock.io import JointImport, JointSet, JointSource

    with written("d.txt", data_text(SET_ROWS, columns=SET_COLUMNS)) as data, \
            written("v.txt", views_text(sets=((2, "Joint 2", 1),))) as views:
        result = JointImport.from_file(data, views=views)
        alone = JointImport.from_file(data)
    assert result.source == JointSource.DATA
    assert result.sets == (JointSet(1, ""), JointSet(2, "Joint 2"), JointSet(4, ""))
    assert alone.sets == (JointSet(1, ""), JointSet(2, ""), JointSet(4, "")), "the sets of the column, unnamed"


def test_the_views_given_apart_replace_those_of_the_archive():
    from ogr_coreblock.io import JointImport, JointSet

    content = archive([("a", data_text(SET_ROWS, columns=SET_COLUMNS)), ("b", views_text(sets=((1, "Old", 1),)))])
    with written("p.zip", content) as path, written("v.txt", views_text(sets=((1, "New", 1),))) as views:
        assert JointImport.from_file(path, views=views).sets[0] == JointSet(1, "New")


def test_only_the_first_view_state_is_read_and_the_others_are_said():
    from ogr_coreblock.io import JointImport

    with written("d.txt", data_text(SET_ROWS, columns=SET_COLUMNS)) as data, \
            written("v.txt", views_text(sets=((1, "A", 1),), states=2)) as views:
        result = JointImport.from_file(data, views=views)
    assert result.sets[0].name == "A" and "other_view_states" in result.not_imported


def test_the_declination_and_the_minimum_bias_angle_given_by_the_program_move_the_result():
    """Rule 7, and the edge case of data already corrected: what the program gives replaces the file."""

    traverses = ({"ID": "L", "Type": "0", "Orientation": "0", "Coord1": "0", "Coord2": "0"},)
    text = data_text([["90", "95", "L"]], columns=("Dip", "Dip Direction", "Traverse"), declination=-5.0,
                     traverses=traverses)
    from_file = read(text)
    corrected = read(text, declination=0.0)
    other_bias = read(text, min_bias=30.0)
    assert abs(from_file.dip_direction[0] - 90.0) < 1e-12 and from_file.declination == -5.0
    assert abs(corrected.dip_direction[0] - 95.0) < 1e-12 and corrected.declination == 0.0
    assert abs(from_file.terzaghi[0] - 1.0 / np.sin(np.radians(15.0))) < 1e-12
    assert abs(other_bias.terzaghi[0] - 2.0) < 1e-12 and other_bias.min_bias == 30.0


def test_a_project_of_version_7_is_read_like_one_of_version_8():
    """RF-1, change of 2026-12-24: the same texts, in the archive, alone and with the views apart."""

    from ogr_coreblock.io import JointImport, JointSet

    read_as = {}
    for version in ("7.001", "8.027"):
        data = data_text(SET_ROWS, columns=SET_COLUMNS, declination=7.5, version=version)
        views = views_text(sets=((1, "Bedding", 1),), user_planes=((1, "slope", 315, 45),), version=f'"{version}"')
        with written("p.zip", archive([("d", data), ("v", views)])) as path, written("d.txt", data) as alone, \
                written("v.txt", views) as apart:
            results = JointImport.from_file(path), JointImport.from_file(alone, views=apart)
        for result in results:
            assert result.version == version and result.sets[0] == JointSet(1, "Bedding")
        read_as[version] = results
    for old, new in zip(read_as["7.001"], read_as["8.027"]):
        for field in dataclasses.fields(old):
            if field.name != "version":
                assert np.array_equal(getattr(old, field.name), getattr(new, field.name)), field.name


def _error(content, name="f.txt", **kwargs):
    from ogr_coreblock.io import JointImport, JointImportError

    with written(name, content) as path:
        try:
            JointImport.from_file(path, **kwargs)
        except JointImportError as error:
            return error.reason, error.found
    raise AssertionError("no error")


def test_a_file_that_is_not_read_says_why_and_what_it_found():
    """RF-7: nothing is imported."""

    assert _error("Something else:\r\n  version: 8.0\r\n") == ("not_a_joint_file", "Something else:")
    assert _error(data_text([["1", "2"]], version="9.001")) == ("version_unknown", "9.001")
    assert _error(data_text([["1", "2"]], version="6.004")) == ("version_unknown", "6.004")
    assert _error(data_text([["1", "2"]], orientation="STRIKE/DIPL")) == ("orientation_format_unknown", "STRIKE/DIPL")
    assert _error(data_text([["1", "2"]]).split("data start:")[0]) == ("no_data", None)
    assert _error(b"\x00\x01binary") [0] == "not_a_joint_file"
    assert _error(archive([("report.htm", "<html/>"), ("a.png", b"x")])) == ("not_a_joint_file", "report.htm, a.png")
    with written("v.txt", "not views\r\n") as views:
        assert _error(data_text([["1", "2"]]), views=views) == ("not_a_joint_file", "not views")


def test_an_unsafe_or_too_large_archive_is_refused_without_reading_it():
    """RF-7 and «Seguridad»: absolute names or «..», and more than 100 times its size unpacked."""

    good = data_text([["1", "2"]])
    assert _error(archive([("../up.txt", good)])) == ("archive_unsafe", "../up.txt")
    assert _error(archive([("/root.txt", good)])) == ("archive_unsafe", "/root.txt")
    assert _error(archive([("C:/x.txt", good)])) == ("archive_unsafe", "C:/x.txt")
    reason, found = _error(archive([("a.txt", good), ("zeros.bin", b"\0" * 20_000_000)]))
    assert reason == "archive_too_large" and int(found) > 20_000_000


def test_a_damaged_archive_says_so_and_what_fails():
    """RF-7: never the exception of the library. With the damage in a member, its name; if the archive
    cannot be opened, the detail."""

    text = data_text([["1", "2"]])
    good = archive([("a.txt", text), ("b.png", b"picture" * 9)], zipfile.ZIP_STORED)
    assert _error(good[:len(good) // 2])[0] == "archive_damaged", "cut: without its directory"
    assert _error(good.replace(b"version: 8.027", b"version: 8.028", 1)) == ("archive_damaged", "a.txt")
    assert _error(good.replace(b"picture", b"pictura", 1)) == ("archive_damaged", "b.png")

    # bytes of the entry of «a.txt» in the directory: 8, its flags (1, encrypted); 10, its method
    entry = good.index(b"PK\x01\x02")
    for offset, value in ((8, 1), (10, 99)):
        changed = bytearray(good)
        changed[entry + offset] = value
        assert _error(bytes(changed)) == ("archive_damaged", "a.txt")


def test_an_archive_damaged_at_random_is_read_or_gives_its_error():
    """RF-7, with every compression method: cut or with bytes changed, only :class:`JointImportError`."""

    import random

    from ogr_coreblock.io import JointImport, JointImportError

    chance = random.Random(7)
    members = [("a.txt", data_text([[str(i % 90), str(i)] for i in range(40)])), ("ñ.png", b"picture" * 9)]
    damaged = 0
    for method in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
        good = archive(members, method)
        for i in range(150):
            changed = bytearray(good)
            if i % 3 == 0:
                changed = changed[:chance.randrange(4, len(good))]
            else:                                          # anywhere, or in the directory at the end
                first = 4 if i % 3 == 1 else len(good) - 150
                changed[chance.randrange(first, len(good))] = chance.randrange(256)
            with written("p.zip", bytes(changed)) as path:
                try:
                    JointImport.from_file(path)
                except JointImportError as error:
                    damaged += error.reason == "archive_damaged"
    assert damaged > 300


# ------------------------------------------------------------ T6: statistics, duplicates and summary (RF-11–RF-14)


def _with_traverse():
    traverses = ({"ID": "L", "Type": "0", "Orientation": "0", "Coord1": "30", "Coord2": "10"},)
    rows = [["40", "250", "1", "L", "1"], ["44", "256", "2", "L", "1"], ["38", "244", "1", "L", "1"],
            ["70", "10", "1", "L", "2"], ["10", "100", "1", "L", ""], ["40", "250", "1", "L", ""]]
    return read(data_text(rows, columns=("Dip", "Dip Direction", "Quantity", "Traverse", "Set"), traverses=traverses,
                          filters=1))


def test_the_statistics_of_the_sets_with_and_without_weights():
    """Each set is set_statistics of its own poles, with their quantities and, if asked, their weights;
    a set with one pole has no K."""

    from ogr_coreblock.statistics import set_statistics

    result = _with_traverse()
    for weighted in (False, True):
        stats = result.set_statistics(weighted=weighted)
        assert stats.dip.shape == (2,)
        for i, joint_set in enumerate(result.sets):
            mine = result.set_id == joint_set.id
            weights = result.terzaghi[mine] if weighted else 1.0
            alone = set_statistics(result.dip[mine], result.dip_direction[mine], result.quantity[mine], weights)
            for field, a, b in zip(stats._fields, stats, alone):
                assert np.allclose(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (weighted, field)
    assert result.set_statistics().count[0] == 4.0 and np.isnan(result.set_statistics().k[1])
    assert not np.allclose(result.set_statistics(weighted=True).weight_sum, result.set_statistics().weight_sum)
    assert result.set_statistics(levels=(0.9,)).variability.shape == (2, 1)


def test_a_set_without_poles_has_no_statistics():
    from ogr_coreblock.io import JointImport

    with written("d.txt", data_text(SET_ROWS, columns=SET_COLUMNS)) as data, \
            written("v.txt", views_text(sets=((3, "Empty", 1),))) as views:
        result = JointImport.from_file(data, views=views)
    stats = result.set_statistics()
    index = [s.id for s in result.sets].index(3)
    assert not stats.valid[index] and stats.code[index] == Code.NOT_ENOUGH_VALUES
    assert stats.valid[[i for i in range(len(result.sets)) if i != index]].all()


def test_duplicates_are_left_out_and_counted_and_the_import_does_not_change():
    result = _with_traverse()
    unique, removed = result.without_duplicates()
    assert removed == 1 and len(unique.dip) == 5 and len(result.dip) == 6
    assert list(unique.line) == list(result.line[:5]) and unique.traverse == result.traverse[:5]
    assert unique.sets == result.sets and unique.not_imported == result.not_imported
    again, none = unique.without_duplicates()
    assert none == 0 and len(again.dip) == 5


def test_the_summary_says_what_came_and_what_did_not():
    result = _with_traverse()
    summary = result.summary()
    assert (summary.sets, summary.poles, summary.measures, summary.user_planes) == (2, 6, 7.0, 0)
    assert (summary.skipped, summary.notices, summary.declination) == (0, 0, 0.0)
    assert summary.not_imported == ("filters",)

    from ogr_coreblock.io import JointImport

    content = archive([("d", data_text(SET_ROWS + [["x", "1", ""]], columns=SET_COLUMNS + ("SPACING",),
                                       declination=3.0)),
                       ("v", views_text(sets=((1, "A", 1),), user_planes=((1, "slope", 35, 50),), tools=2)),
                       ("report.htm", "<html/>"), ("s.png", b"x"), ("notes.txt", "other")])
    with written("p.zip", content) as path:
        summary = JointImport.from_file(path).summary()
    assert (summary.sets, summary.poles, summary.user_planes, summary.skipped, summary.declination) == (3, 5, 1, 1, 3.0)
    assert summary.not_imported == ("extra_columns", "images", "other_files", "report", "set_windows", "tools",
                                    "views")
