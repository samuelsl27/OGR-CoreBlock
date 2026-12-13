# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017: the messages of the automation, a code and its fields that the program writes (RF-4 to
RF-10)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from ogr_coreblock.automation.messages import (
    CODES,
    FieldError,
    Messages,
    ProjectError,
    Said,
    Term,
    check_messages,
    said_of,
)

CATALOGUE = Messages({
    "joint.refused": "{path}: «{found}» is refused because {reason}",
    "joint.why": "the joint {name} is {state}",
    "simple": "Nothing to say",
})
SPANISH = {
    "{path}: «{found}» is refused because {reason}": "{path}: «{found}» se rechaza porque {reason}",
    "the joint {name} is {state}": "la junta {name} está {state}",
    "open": "abierta",
}


def spanish(text: str) -> str:
    return SPANISH.get(text, text)


def _nested() -> Said:
    why = CATALOGUE.say("joint.why", name="J1", state=Term("open"))
    return CATALOGUE.say("joint.refused", path="joints.0.dip", found=95, reason=why)


# ------------------------------------------------------------ RF-5, RF-6: writing a message


def test_a_message_is_written_in_english_with_its_fields_terms_and_nested_messages():
    said = _nested()
    assert said.english == "joints.0.dip: «95» is refused because the joint J1 is open"
    assert CATALOGUE.say("simple").english == "Nothing to say"


def test_with_a_translator_the_template_the_terms_and_the_nested_messages_are_translated():
    assert _nested().render(spanish) == "joints.0.dip: «95» se rechaza porque la junta J1 está abierta"


# ------------------------------------------------------------ RF-7: the form of the API and back


def test_the_form_of_the_api_carries_the_code_the_english_the_fields_the_terms_and_the_nested():
    written = _nested().as_dict()
    assert written["code"] == "joint.refused"
    assert written["message"] == "joints.0.dip: «95» is refused because the joint J1 is open"
    assert written["fields"] == {"path": "joints.0.dip", "found": "95", "reason": "the joint J1 is open"}
    assert written["said"]["reason"] == {"code": "joint.why", "message": "the joint J1 is open",
                                         "fields": {"name": "J1", "state": "open"}, "terms": ["state"]}
    assert "terms" not in written


def test_a_message_comes_back_from_the_form_of_the_api_without_losing_terms_or_nested():
    again = said_of(_nested().as_dict(), CATALOGUE)
    assert again == Said(again.code, dict(again.fields))  # the catalogue does not count
    assert isinstance(again.fields["reason"], Said)
    assert isinstance(again.fields["reason"].fields["state"], Term)
    assert again.render(spanish) == "joints.0.dip: «95» se rechaza porque la junta J1 está abierta"
    assert again.as_dict() == _nested().as_dict()


# ------------------------------------------------------------ RF-8: a code outside the catalogue


def test_a_code_outside_the_catalogue_is_refused_by_its_name():
    try:
        CATALOGUE.say("joint.unheard", path="x")
    except KeyError as error:
        assert "joint.unheard" in str(error), error
    else:
        raise AssertionError("no KeyError")
    assert "simple" in CATALOGUE and "joint.unheard" not in CATALOGUE


# ------------------------------------------------------------ RF-9: the errors


def test_an_error_of_the_project_carries_its_message_and_one_of_a_field_its_path():
    said = CATALOGUE.say("simple")
    error = ProjectError(said)
    assert error.said is said and str(error) == "Nothing to say"
    refused = FieldError(_nested(), "joints.0.dip")
    assert isinstance(refused, ProjectError)
    assert refused.path == "joints.0.dip" and refused.said.code == "joint.refused"


def test_two_catalogues_in_one_process_do_not_step_on_each_other():
    other = Messages({"simple": "Something else", "only.here": "Here"})
    assert CATALOGUE.say("simple").english == "Nothing to say"
    assert other.say("simple").english == "Something else"
    assert "only.here" not in CATALOGUE
    assert said_of(other.say("simple").as_dict(), CATALOGUE).english == "Nothing to say"


# ------------------------------------------------------------ RF-4, RF-10: the codes of the core

#: the templates of the eight codes as OGR InfraBlock writes them today (R7: recommended to both)
EIGHT = {
    "api.internal": "{operation} failed unexpectedly ({kind}): {detail}",
    "api.unknown_operation": "There is no operation «{name}»",
    "api.argument_unknown": "{operation} has no argument «{argument}»: it takes {arguments}",
    "api.argument_missing": "{operation} needs the argument «{argument}»",
    "api.project_needed": "Give the project (project_id): {count} projects are open",
    "job.unknown": "There is no job «{job_id}»",
    "mcp.outside_workdir": "{path} is outside the working folder {workdir}",
    "compute.cancelled": "The calculation was cancelled",
}


def test_the_core_publishes_its_eight_codes_with_their_fields():
    assert CODES == {
        "api.internal": ("operation", "kind", "detail"),
        "api.unknown_operation": ("name",),
        "api.argument_unknown": ("operation", "argument", "arguments"),
        "api.argument_missing": ("operation", "argument"),
        "api.project_needed": ("count",),
        "job.unknown": ("job_id",),
        "mcp.outside_workdir": ("path", "workdir"),
        "compute.cancelled": (),
    }


def test_a_catalogue_with_the_eight_codes_has_no_problem_and_one_without_a_code_says_it():
    assert check_messages(Messages({**EIGHT, "other.code": "{anything}"})) == []
    missing = {k: v for k, v in EIGHT.items() if k != "job.unknown"}
    assert check_messages(Messages(missing)) == ["job.unknown: missing from the catalogue"]


def test_a_template_with_a_field_the_core_does_not_give_is_a_problem():
    wrong = {**EIGHT, "api.project_needed": "{name}: {count} projects are open",
             "compute.cancelled": "Cancelled {when}"}
    assert check_messages(Messages(wrong)) == [
        "api.project_needed: the template uses {name}, which the core does not give (it gives: count)",
        "compute.cancelled: the template uses {when}, which the core does not give (it gives: nothing)"]
    # fewer fields than given is fine: a program may leave one out of its text
    assert check_messages(Messages({**EIGHT, "api.internal": "{operation} failed"})) == []


def test_the_automation_has_no_english_template_in_its_code():
    # RF-4 (rule 2, E2): the core gives codes and fields; the texts are the program's. A template
    # would be a literal dict from a code («x.y») to a text.
    code = re.compile(r"^[a-z_]+(\.[a-z_]+)+$")
    root = Path(__file__).resolve().parent.parent / "ogr_coreblock" / "automation"
    found = []
    for path in sorted(root.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values):
                    if isinstance(key, ast.Constant) and isinstance(key.value, str) and code.match(key.value) \
                            and isinstance(value, ast.Constant) and isinstance(value.value, str):
                        found.append(f"{path.name}:{node.lineno} {key.value}")
    assert not found, found
