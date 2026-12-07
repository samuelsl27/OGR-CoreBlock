# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009: the file of user standards, written and read (RF-8, RF-10, RF-17)."""

from __future__ import annotations

import json


def _mine():
    from ogr_coreblock.design import STANDARDS

    return (STANDARDS["eurocode_7_da2"].derive("Mine", earth_resistance=1.15, variable_favourable=0.0),
            STANDARDS["none"].derive("Ñandú — mía", shotcrete_shear_strength=1.5, water_pressure=1.1 / 3.0))


def _text(**changes):
    """The file of ``_mine`` as a dictionary, changed by ``changes`` (a function of the dictionary)."""

    from ogr_coreblock.design import StandardsFile

    data = json.loads(StandardsFile.write(_mine()))
    for change in changes.values():
        change(data)
    return json.dumps(data)


def test_the_file_is_readable_json_with_its_format_its_version_and_every_factor_by_key():
    from ogr_coreblock.design import FACTORS, StandardsFile

    text = StandardsFile.write(_mine())
    data = json.loads(text)
    assert data["format"] == StandardsFile.FORMAT == "ogr-coreblock-design-standards"
    assert data["version"] == StandardsFile.VERSION == 1
    assert [s["name"] for s in data["standards"]] == ["Mine", "Ñandú — mía"]
    assert list(data["standards"][0]["factors"]) == [f.key for f in FACTORS]
    assert "Ñandú" in text and "\n" in text  # UTF-8 as it is, one item per line


def test_what_is_written_is_read_back_exactly_as_user_standards():
    from ogr_coreblock.design import STANDARDS, StandardsFile

    written = _mine()
    result = StandardsFile.read(StandardsFile.write(written))
    assert result.standards == written and result.renamed == ()
    assert StandardsFile.read(StandardsFile.write([STANDARDS["eurocode_7_da1_c1"]])).standards[0].predefined is False


def test_a_name_that_exists_is_renamed_without_overwriting_it():
    from ogr_coreblock.design import StandardsFile

    result = StandardsFile.read(StandardsFile.write(_mine()), existing=["Mine", "Other"])
    assert [s.name for s in result.standards] == ["Mine (2)", "Ñandú — mía"]
    assert result.renamed == (("Mine", "Mine (2)"),)


def test_two_standards_of_the_same_name_in_one_file_get_two_names():
    from ogr_coreblock.design import StandardsFile

    mine = _mine()[0]
    result = StandardsFile.read(StandardsFile.write([mine, mine, mine]), existing=["Mine (2)"])
    assert [s.name for s in result.standards] == ["Mine", "Mine (3)", "Mine (4)"]
    assert result.renamed == (("Mine", "Mine (3)"), ("Mine", "Mine (4)"))


def _refused(text, reason, factor=None, index=None):
    from ogr_coreblock.design import StandardFileError, StandardsFile

    try:
        StandardsFile.read(text)
    except StandardFileError as error:
        assert (error.reason, error.factor, error.index) == (reason, factor, index), (
            error.reason, error.factor, error.index)
    else:
        raise AssertionError(f"the file must be refused: {reason}")


def test_a_bad_file_is_refused_whole_with_its_reason():
    _refused("not json at all {", "not_json")
    _refused(json.dumps([1, 2]), "unknown_format")
    _refused(_text(f=lambda d: d.update(format="another-format")), "unknown_format")
    _refused(_text(f=lambda d: d.update(version=2)), "newer_version")
    _refused(_text(f=lambda d: d.update(version="1")), "bad_structure")
    _refused(_text(f=lambda d: d.update(standards={"Mine": {}})), "bad_structure")
    _refused(_text(f=lambda d: d["standards"].append("Mine")), "bad_structure", index=2)
    _refused(_text(f=lambda d: d["standards"][1].update(factors=[1.0] * 15)), "bad_structure", index=1)
    _refused(_text(f=lambda d: d["standards"][1].update(name="  ")), "missing_name", index=1)
    _refused(_text(f=lambda d: d["standards"][0].pop("name")), "missing_name", index=0)
    _refused(_text(f=lambda d: d["standards"][0]["factors"].update(undrained_strength=1.4)), "unknown_factor",
             "undrained_strength", 0)
    _refused(_text(f=lambda d: d["standards"][1]["factors"].pop("anchorage_bond")), "missing_factor",
             "anchorage_bond", 1)
    _refused(_text(f=lambda d: d["standards"][0]["factors"].update(earth_resistance=0)), "invalid_factor",
             "earth_resistance", 0)
    _refused(_text(f=lambda d: d["standards"][0]["factors"].update(earth_resistance="1.1")), "invalid_factor",
             "earth_resistance", 0)
    _refused(_text(f=lambda d: d["standards"][0]["factors"].update(earth_resistance=True)), "invalid_factor",
             "earth_resistance", 0)


def test_an_empty_file_of_standards_is_no_standard():
    from ogr_coreblock.design import StandardsFile

    assert StandardsFile.read(StandardsFile.write([])).standards == ()
