# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: calling an operation by its name, and its errors as field, value and reason (RF-11 to
RF-15)."""

from __future__ import annotations

from _automation import MESSAGES, ApiError, Cancelled, Workspace, make_program, spanish

from ogr_coreblock.automation.calls import call, error_info, is_message, same, translate
from ogr_coreblock.automation.messages import FieldError, ProjectError, Term


def _error(function, *args, **kwargs) -> BaseException:
    try:
        function(*args, **kwargs)
    except BaseException as error:  # noqa: BLE001
        return error
    raise AssertionError("no error")


def _program_with(**operations):
    program = make_program()
    kinds = {**program.catalog.kinds, **{name: "read" for name in operations}}
    return make_program(operations={**program.operations, **operations}, catalog_changes={"kinds": kinds})


# ------------------------------------------------------------ RF-11, RF-12: the name and the arguments


def test_an_operation_is_called_by_its_name_with_the_workspace_first():
    workspace = Workspace()
    program = make_program()
    project_id = call(program, workspace, "project_new", name="Cut")["project_id"]
    assert call(program, workspace, "slope_set", project_id=project_id, dip=60)["dip"] == 60.0
    assert workspace.projects[project_id]["name"] == "Cut"


def test_an_unknown_operation_is_said_by_its_name():
    error = _error(call, make_program(), Workspace(), "slope_bend")
    assert isinstance(error, ApiError)
    assert error.said.code == "api.unknown_operation" and error.said.fields == {"name": "slope_bend"}


def test_a_wrong_argument_is_said_before_the_operation_runs():
    ran = []

    def guarded(workspace, project_id: str, dip: float) -> dict:
        ran.append(dip)
        return {}

    program = _program_with(guarded=guarded)
    extra = _error(call, program, Workspace(), "guarded", project_id="p1", dip=1, strike=3)
    assert extra.said.code == "api.argument_unknown"
    assert extra.said.fields == {"operation": "guarded", "argument": "strike", "arguments": "project_id, dip"}
    missing = _error(call, program, Workspace(), "guarded", project_id="p1")
    assert missing.said.code == "api.argument_missing"
    assert missing.said.fields == {"operation": "guarded", "argument": "dip"}
    assert ran == []


def test_an_operation_with_open_ended_fields_takes_any_name():
    workspace = Workspace()
    program = make_program()
    project_id = call(program, workspace, "project_new")["project_id"]
    assert call(program, workspace, "display_set", project_id=project_id, colour="red", labels=True) == {
        "display": {"colour": "red", "labels": True}}


def test_an_operation_without_parameters_lists_none():
    error = _error(call, make_program(), Workspace(), "project_list", project_id="p1")
    assert error.said.fields["arguments"] == "—"


# ------------------------------------------------------------ RF-13: what an operation raises


def test_errors_of_the_project_and_the_cancellation_go_up_as_they_are():
    workspace = Workspace()
    program = make_program()
    project_id = call(program, workspace, "project_new")["project_id"]
    refused = _error(call, program, workspace, "slope_set", project_id=project_id, dip=95)
    assert type(refused) is FieldError and refused.path == "slope.dip"

    def stopped(workspace):
        raise Cancelled()

    assert type(_error(call, _program_with(stopped=stopped), workspace, "stopped")) is Cancelled


def test_anything_else_becomes_the_internal_error_with_the_operation_its_type_and_detail():
    def broken(workspace):
        return 1 / 0

    error = _error(call, _program_with(broken=broken), Workspace(), "broken")
    assert type(error) is ApiError and isinstance(error.__cause__, ZeroDivisionError)
    assert error.said.code == "api.internal"
    assert error.said.fields == {"operation": "broken", "kind": "ZeroDivisionError", "detail": "division by zero"}


def test_without_an_error_of_its_own_the_program_gets_the_error_of_the_project():
    error = _error(call, make_program(error=ProjectError), Workspace(), "slope_bend")
    assert type(error) is ProjectError


# ------------------------------------------------------------ RF-14: the error as field, value and reason


def test_an_error_of_a_field_gives_its_path_value_and_reason():
    error = FieldError(MESSAGES.say("slope.dip", path="slope.dip", found=95), "slope.dip")
    info = error_info(error)
    assert info == {"code": "slope.dip", "message": "slope.dip: the dip must be from 0 to 90°, not 95",
                    "field": "slope.dip", "value": "95", "reason": "the dip must be from 0 to 90°, not 95",
                    "said": error.said.as_dict()}
    translated = error_info(error, spanish)
    assert translated["message"] == "slope.dip: el buzamiento va de 0 a 90°, no 95"
    assert translated["reason"] == "el buzamiento va de 0 a 90°, no 95"


def test_the_field_is_the_path_or_the_argument_of_the_message_and_none_without_them():
    by_path = error_info(ApiError(MESSAGES.say("mcp.outside_workdir", path="../x.json", workdir="/w")))
    assert by_path["field"] == "../x.json" and by_path["value"] is None
    by_argument = error_info(ApiError(MESSAGES.say("api.argument_missing", operation="slope_set", argument="dip")))
    assert by_argument["field"] == "dip"
    assert by_argument["reason"] == "slope_set needs the argument «dip»"
    plain = error_info(ApiError(MESSAGES.say("compute.cancelled")))
    assert plain["field"] is None and plain["value"] is None and plain["reason"] == plain["message"]


# ------------------------------------------------------------ RF-15: the messages of a result


def test_every_message_of_a_result_is_written_with_the_translator_at_any_depth():
    note = MESSAGES.say("compute.done", steps=3).as_dict()
    result = {"fs": 1.5, "note": note, "wedges": [{"notes": [note, "plain text"]}, (note,)],
              "fake": {"code": "not.a.code", "message": "Computed in {steps} steps", "fields": {}}}
    written = translate(result, MESSAGES, spanish)
    assert written["note"]["message"] == "Calculado en 3 pasos"
    assert written["wedges"][0]["notes"][0]["message"] == "Calculado en 3 pasos"
    assert written["wedges"][0]["notes"][1] == "plain text"
    assert written["wedges"][1][0]["message"] == "Calculado en 3 pasos"
    assert written["fake"] == result["fake"] and written["fs"] == 1.5
    assert written["note"]["code"] == "compute.done" and written["note"]["fields"] == {"steps": "3"}
    assert note["message"] == "Computed in 3 steps"  # the result itself does not change
    assert translate(result, MESSAGES) is result and translate(result, MESSAGES, same) is result


def test_nested_messages_and_terms_are_translated_too():
    catalogue = make_program().messages
    said = catalogue.say("export.written", path=Term("The calculation was cancelled")).as_dict()
    assert is_message(said, MESSAGES) and not is_message({"code": 1}, MESSAGES)
    assert translate({"x": said}, MESSAGES, spanish)["x"]["message"] == "Escrito en Se canceló el cálculo"
