# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, change of 2026-12-24: the results file that version 9 of the stereonet program exports
(RF-16–RF-19), on synthetic files that the tests write, with a BSON encoder of their own (bsonspec.org)."""

from __future__ import annotations

import io
import math
import struct
import tarfile

import numpy as np

from ogr_coreblock.orientation import Code
from test_io_stereonet import _error, data_text, views_text, written

# ------------------------------------------------------------ writing a results file


class Raw(bytes):
    """An element of any type, given as its type byte and its bytes."""


def bson(document: dict) -> bytes:
    """A BSON document of ``document``."""

    body = b""
    for key, value in document.items():
        name = str(key).encode() + b"\0"
        if isinstance(value, Raw):
            body += value[:1] + name + value[1:]
        elif value is None:
            body += b"\x0a" + name
        elif isinstance(value, bool):
            body += b"\x08" + name + bytes([value])
        elif isinstance(value, int):
            body += b"\x10" + name + struct.pack("<i", value)
        elif isinstance(value, float):
            body += b"\x01" + name + struct.pack("<d", value)
        elif isinstance(value, str):
            text = value.encode() + b"\0"
            body += b"\x02" + name + struct.pack("<i", len(text)) + text
        elif isinstance(value, dict):
            body += b"\x03" + name + bson(value)
        else:
            body += b"\x04" + name + bson(dict(enumerate(value)))
    return struct.pack("<i", len(body) + 5) + body + b"\0"


def pole(dip, dip_direction, joint_set=None, weight=1.0, quantity=1.0, traverse="T", **more):
    """A pole as the samples have it: the plane in radians and the fields that are not imported empty."""

    return {"Plane": {"Dip": math.radians(dip), "DipDirection": math.radians(dip_direction)}, "Quantity": quantity,
            "Weight": weight, "Traverse": traverse, "Distance": None, "Set": joint_set, "X": 0.0, "Y": 0.0, "Z": 0.0,
            "Persistence": 0.0, **more}


def data(poles, sets=(), kind="StereonetResults", **more):
    return {"_t": kind, "IsMetric": True, "Poles": list(poles), "UserPlanes": [],
            "Sets": [{"Name": s} if isinstance(s, str) else s for s in sets], "Traverses": [],
            "SpacingStatistics": [], "PersistenceStatistics": [], **more}


def index(major=9, minor=1):
    return {"version": {"major": major, "minor": minor, "build": 0, "revision": 0},
            "createdUtc": Raw(b"\x09" + struct.pack("<q", 1769704514585)), "extrainformation": {}}


def tar(members, form=tarfile.USTAR_FORMAT):
    """The bytes of an uncompressed TAR archive with ``members``: (name, bytes) or a TarInfo."""

    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=form) as archive:
        for member in members:
            if isinstance(member, tarfile.TarInfo):
                archive.addfile(member)
                continue
            info = tarfile.TarInfo(member[0])
            info.size = len(member[1])
            archive.addfile(info, io.BytesIO(member[1]))
    return buffer.getvalue()


def results(document, version=None, extra=()):
    return tar([("a.x", bson(document)), *extra, ("b.y", bson(version or index()))])


def read(document, version=None, extra=(), **kwargs):
    from ogr_coreblock.io import JointImport

    with written("anything.zzz", results(document, version, extra)) as path:
        return JointImport.from_file(path, **kwargs)


# ------------------------------------------------------------ T12: BSON


def test_every_ordinary_type_of_bson_is_read():
    from ogr_coreblock.io._bson import decode

    document = {"d": 1.5, "s": "año", "o": {"x": 1}, "a": [1, "b", None], "t": True, "n": None, "i": -7,
                "b": Raw(b"\x05" + struct.pack("<i", 3) + b"\0abc"), "id": Raw(b"\x07" + b"\1" * 12),
                "u": Raw(b"\x09" + struct.pack("<q", -5)), "l": Raw(b"\x12" + struct.pack("<q", 2 ** 40))}
    assert decode(bson(document)) == {"d": 1.5, "s": "año", "o": {"x": 1}, "a": [1, "b", None], "t": True, "n": None,
                                      "i": -7, "b": b"abc", "id": b"\1" * 12, "u": -5, "l": 2 ** 40}


def test_a_bson_document_that_is_cut_lies_or_is_too_deep_is_an_error():
    from ogr_coreblock.io._bson import MAX_DEPTH, BsonError, decode

    good = bson({"a": "text", "b": 2.0, "c": {"d": 1}})
    bad = [good[:k] for k in range(len(good))]                            # cut anywhere
    bad.append(good + b"\0")                                              # more than its size
    bad.append(bson({"s": Raw(b"\x02" + struct.pack("<i", 1000) + b"x\0")}))   # a text longer than the document
    bad.append(bson({"s": Raw(b"\x02" + struct.pack("<i", -1) + b"x\0")}))
    bad.append(bson({"s": Raw(b"\x02" + struct.pack("<i", 2) + b"\xff\0")}))   # not UTF-8
    bad.append(bson({"o": Raw(b"\x03" + struct.pack("<i", 500) + b"\0")}))     # a document longer than its parent
    bad.append(bson({"b": Raw(b"\x05" + struct.pack("<i", -3) + b"\0")}))
    bad.append(bson({"r": Raw(b"\x0bx\0i\0")}))                                # a type that is not read
    deep = {}
    for _ in range(MAX_DEPTH):
        deep = {"d": deep}
    bad.append(bson(deep))
    for raw in bad:
        try:
            decode(raw)
        except BsonError:
            continue
        raise AssertionError(raw[:40])
    assert decode(bson(deep["d"])) == deep["d"], "one level less is read"


# ------------------------------------------------------------ T13: the poles and the sets (RF-16, RF-17)


def test_a_results_file_is_read_by_its_content():
    """The members are found by their content; the angles are in radians; the sets are numbered in their
    order and named, and the line is the position of the pole."""

    from ogr_coreblock.io import JointSet, JointSource, OrientationFormat

    result = read(data([pole(40, 250, "B", 1.25, 2.0, "Spot"), pole(90, 0, None), pole(30, 100, "A", 3.5)],
                       sets=("A", "B", "Empty")), index(9, 2), extra=[("model", b"database")])
    assert result.source == JointSource.RESULTS and result.version == "9.2"
    assert result.orientation_format == OrientationFormat.DIP_DIRECTION
    assert np.allclose(result.dip, [40, 90, 30], rtol=0, atol=1e-12)
    assert np.allclose(result.dip_direction, [250, 0, 100], rtol=0, atol=1e-12)
    assert list(result.quantity) == [2.0, 1.0, 1.0] and list(result.terzaghi) == [1.25, 1.0, 3.5]
    assert result.sets == (JointSet(1, "A"), JointSet(2, "B"), JointSet(3, "Empty"))
    assert list(result.set_id) == [2, 0, 1] and list(result.line) == [1, 2, 3]
    assert result.traverse == ("Spot", "T", "T")
    assert result.skipped == () and result.notices == () and result.user_planes == ()
    assert result.declination == 0.0 and math.isnan(result.min_bias), "the file does not give them"


def test_a_file_without_poles_gives_empty_arrays():
    result = read(data([]))
    assert result.dip.shape == result.terzaghi.shape == result.set_id.shape == (0,) and result.sets == ()


def test_the_weights_of_the_file_move_the_statistics_of_its_sets():
    poles = [(40, 250, 1.0), (44, 256, 3.0), (38, 244, 1.5)]
    result = read(data([pole(a, b, "S", w) for a, b, w in poles], sets=("S",)))
    from ogr_coreblock.statistics import set_statistics

    alone = set_statistics(*(np.array([p[i] for p in poles], dtype=float) for i in (0, 1)), 1.0, [1.0, 3.0, 1.5])
    assert abs(result.set_statistics(weighted=True).k[0] - alone.k[0]) < 1e-9 * alone.k[0]
    assert abs(result.set_statistics().k[0] - alone.k[0]) > 1.0


def test_the_declination_given_by_the_program_is_added():
    """Rule 7. The weights are those of the file: the poles and their traverses turn together."""

    result = read(data([pole(40, 355, None, 2.0)]), declination=10.0)
    assert result.declination == 10.0 and abs(result.dip_direction[0] - 5.0) < 1e-12 and result.terzaghi[0] == 2.0


def test_a_set_that_is_not_in_the_list_is_added_and_a_repeated_name_is_not_guessed():
    from ogr_coreblock.io import JointSet

    result = read(data([pole(40, 250, "New"), pole(41, 251, "Twice"), pole(42, 252, "One"), pole(43, 253, ""),
                        pole(44, 254, 7)], sets=("Twice", "One", "Twice")))
    assert result.sets == (JointSet(1, "Twice"), JointSet(2, "One"), JointSet(3, "Twice"), JointSet(4, "New"))
    assert list(result.set_id) == [4, 0, 2, 0, 0]
    assert [(n.line, n.code) for n in result.notices] == [(2, Code.SET_NAME_AMBIGUOUS), (5, Code.SET_ID_INVALID)]


def test_a_pole_that_cannot_be_read_is_skipped_with_its_position_and_code():
    broken = pole(40, 250)
    del broken["Plane"]["Dip"]
    without = pole(40, 250)
    del without["Plane"]
    result = read(data([pole(10, 20), broken, without, pole(float("nan"), 250), pole(40, 250, quantity=-1.0),
                        pole(40, 250, quantity=None), pole(40, 250, quantity=True), 5, pole(41, 251)]))
    assert np.allclose(result.dip, [10, 41]) and list(result.line) == [1, 9]
    assert [(s.line, s.code) for s in result.skipped] == [
        (2, Code.ORIENTATION_NOT_NUMERIC), (3, Code.ORIENTATION_NOT_NUMERIC), (4, Code.ORIENTATION_NOT_NUMERIC),
        (5, Code.QUANTITY_INVALID), (6, Code.QUANTITY_INVALID), (7, Code.QUANTITY_INVALID),
        (8, Code.ORIENTATION_NOT_NUMERIC)]
    assert result.skipped[3].text == "40, 250, -1, T"


def test_a_weight_that_is_not_a_positive_number_is_not_defined_and_is_said():
    result = read(data([pole(10, 20, weight=0.0), pole(11, 21, weight=None), pole(12, 22, weight=2.0)]))
    assert list(np.isnan(result.terzaghi)) == [True, True, False]
    assert [(n.line, n.code) for n in result.notices] == [(1, Code.TERZAGHI_WEIGHT_INVALID),
                                                          (2, Code.TERZAGHI_WEIGHT_INVALID)]


def test_an_orientation_out_of_its_range_is_normalised_but_the_rounding_of_the_radians_is_not_said():
    over = pole(90, 10)
    over["Plane"]["Dip"] = math.nextafter(math.pi / 2, 4)
    result = read(data([pole(-35, 40), over, pole(20, 360)]))
    assert np.allclose(result.dip, [35, 90, 20]) and np.allclose(result.dip_direction, [220, 10, 0])
    assert [(n.line, n.code) for n in result.notices] == [(1, Code.ORIENTATION_NORMALIZED)]


# ------------------------------------------------------------ T13: what is not imported (RF-18)


def test_what_the_file_brings_and_is_not_imported_is_said():
    assert read(data([pole(1, 2)])).not_imported == ()
    assert read(data([pole(1, 2)]), extra=[("model", b"database")]).not_imported == ("other_files",)
    for field in ("X", "Y", "Z", "Persistence", "Distance", "Roughness"):
        assert read(data([pole(1, 2), pole(1, 2, **{field: 0.5})])).not_imported == ("extra_columns",), field
    for field, key in (("UserPlanes", "user_planes"), ("Traverses", "traverses"),
                       ("SpacingStatistics", "spacing_statistics"),
                       ("PersistenceStatistics", "persistence_statistics"), ("Else", "other_data")):
        assert read(data([pole(1, 2)], **{field: [{"a": 1}]})).not_imported == (key,), field
    result = read(data([pole(1, 2, "A")], sets=({"Name": "A", "FisherK": 3.0},)))
    assert result.not_imported == result.summary().not_imported == ("set_statistics",)


# ------------------------------------------------------------ T13: the errors (RF-19)


def test_a_results_file_that_is_not_read_says_why_and_what_it_found():
    good = data([pole(1, 2)])
    assert _error(results(good, index(10, 0))) == ("version_unknown", "10.0")
    assert _error(results(good, index(8, 0))) == ("version_unknown", "8.0")
    assert _error(tar([("a", bson(good))])) == ("version_unknown", None)
    assert _error(results(good, {"version": 9})) == ("version_unknown", None)
    assert _error(tar([("a.txt", b"hello"), ("b", bson(index()))])) == ("not_a_joint_file", "a.txt, b")
    assert _error(results(data([], kind="Slope"))) == ("not_a_joint_file", "a.x, b.y")
    without = data([])
    del without["Poles"]
    assert _error(results(without)) == ("no_data", None)
    assert _error(results(data([]) | {"Poles": None})) == ("no_data", None)


def test_a_damaged_results_file_says_so():
    good = results(data([pole(k, 2 * k, "A") for k in range(40)], sets=("A",)))
    assert _error(good[:2000])[0] == "archive_damaged", "cut inside its data"
    broken = bson(data([pole(1, 2)], Else=Raw(b"\x0bx\0i\0")))
    assert _error(tar([("d.x", broken), ("i", bson(index()))])) == ("archive_damaged", "d.x")


def test_an_unsafe_or_too_large_results_file_is_refused():
    good = ("ok", bson(data([pole(1, 2)])))
    for name in ("../up", "/root", "C:/x"):
        assert _error(tar([(name, good[1])])) == ("archive_unsafe", name)
    for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.CHRTYPE, tarfile.FIFOTYPE):
        link = tarfile.TarInfo("link")
        link.type, link.linkname = kind, "elsewhere"
        assert _error(tar([good, link])) == ("archive_unsafe", "link")
    huge = tarfile.TarInfo("huge")
    huge.size = 300 * 2 ** 20
    assert _error(huge.tobuf(tarfile.USTAR_FORMAT) + b"\0" * 1024) == ("archive_too_large", str(300 * 2 ** 20))


def test_the_options_that_a_results_file_cannot_use_are_refused():
    """Rule 7: its weights come computed and it has no views text; an argument is never ignored."""

    content = results(data([pole(1, 2)]))
    assert _error(content, min_bias=20.0) == ("option_not_applicable", "min_bias")
    with written("v.txt", views_text()) as views:
        assert _error(content, views=views) == ("option_not_applicable", "views")


def test_the_project_of_version_9_and_other_binary_files_are_still_refused():
    """A length and a tag before each part, as the projects of version 9 begin."""

    assert _error(b"\r\0\0\0\n\x05other\x12\x04\x08\t\x10\x01\x15\0\0\0" * 50)[0] == "not_a_joint_file"
    assert _error(b"\0" * 2048)[0] == "not_a_joint_file"
    assert _error(data_text([["1", "2"]], version="9.001")) == ("version_unknown", "9.001")
