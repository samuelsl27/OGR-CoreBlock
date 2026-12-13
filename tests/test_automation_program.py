# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: what a program gives the automation, and the check of its catalogue (RF-54, RF-57)."""

from __future__ import annotations

from _automation import CATALOG, OPERATIONS, make_program

from ogr_coreblock.automation.program import KINDS, check_program, program_problems


def _refused(program) -> str:
    try:
        check_program(program)
    except ValueError as error:
        return str(error)
    raise AssertionError("check_program did not refuse")


def test_the_toy_program_has_no_problem():
    assert program_problems(make_program()) == []
    check_program(make_program())


def test_the_kinds_are_the_six_of_the_spec():
    assert KINDS == ("read", "edit", "history", "compute", "file", "project")


def test_without_project_list_the_program_is_refused():
    operations = {k: v for k, v in OPERATIONS.items() if k != "project_list"}
    kinds = {k: v for k, v in CATALOG.kinds.items() if k != "project_list"}
    problems = program_problems(make_program(operations=operations, catalog_changes={"kinds": kinds}))
    assert problems == ["project_list: the table has no operation that gives the open projects"], problems
    assert "project_list" in _refused(make_program(operations=operations, catalog_changes={"kinds": kinds}))


def test_an_operation_without_a_kind_or_with_an_unknown_kind_is_a_problem():
    kinds = {k: v for k, v in CATALOG.kinds.items() if k != "slope_get"} | {"undo": "undoing"}
    assert program_problems(make_program(catalog_changes={"kinds": kinds})) == [
        "slope_get: the catalogue gives it no kind",
        "undo: the kind «undoing» is not one of read, edit, history, compute, file, project"]


def test_a_file_operation_must_declare_what_it_writes():
    write = {"project_save": ("path",)}
    assert program_problems(make_program(catalog_changes={"write_paths": write})) == [
        "results_export: of kind file, it declares no path it writes nor that it writes the project's file"]
    # declaring that it writes the file of the project is enough
    assert program_problems(make_program(catalog_changes={"write_paths": write, "writes_origin": (
        "project_save", "results_export")})) == []


def test_a_declared_path_must_be_a_parameter_of_its_operation():
    read = {"project_open": ("file",), "joints_import": ("paths",), "slope_get": ("path",)}
    assert program_problems(make_program(catalog_changes={"read_paths": read})) == [
        "project_open: the path «file» is not one of its parameters",
        "slope_get: the path «path» is not one of its parameters"]
    # an open-ended operation takes any key as an argument (RF-35): its keys can be paths
    assert program_problems(make_program(catalog_changes={"write_paths": {
        "project_save": ("path",), "results_export": ("path",), "display_set": ("picture",)}})) == []


def test_names_in_the_catalogue_that_are_not_operations_are_problems():
    assert program_problems(make_program(catalog_changes={
        "long": ("compute", "solve"), "destructive": ("project_close", "wipe"),
        "kinds": {**CATALOG.kinds, "ghost": "read"}, "read_paths": {"project_open": ("path",),
                                                                    "joints_import": ("paths",), "gone": ("path",)}
    })) == ["ghost: the catalogue gives a kind to an operation that is not in the table",
            "gone: the catalogue declares paths of an operation that is not in the table",
            "solve: declared long, it is not an operation of the table",
            "wipe: declared destructive, it is not an operation of the table"]


def test_an_open_ended_operation_the_catalogue_does_not_name_keeps_its_fields_for_the_window():
    # OGR InfraBlock's report_generate takes the window's figures by ``**options``: no tool gives them
    assert program_problems(make_program(catalog_changes={"open_ended": {}})) == []


def test_the_first_example_of_an_operation():
    assert CATALOG.first_example("slope_set") == {"dip": 60.0}
    assert CATALOG.first_example("undo") is None
