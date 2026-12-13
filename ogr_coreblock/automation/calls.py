# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Calling an operation of a program by its name, and its errors as field, value and reason (spec
017, RF-11 to RF-15).

The window, the MCP server and the channel all go through :func:`call` (RF-11): a wrong name or
argument is said by its code before anything runs (RF-12), and nothing but an error of the project
or the program's cancellation escapes it (RF-13). A result or an error is written again in a
language with a translator the caller gives (``words``: English text → text in the language), as
the exports of the programs take one; this module holds no dictionary.
"""

from __future__ import annotations

import inspect
from typing import Any, Callable

from .messages import Messages, ProjectError, said_of
from .program import Program

Words = Callable[[str], str]


def same(text: str) -> str:
    """The translator that leaves English as it is."""

    return text


def _check_arguments(program: Program, name: str, operation: Callable, arguments: dict) -> None:
    every = list(inspect.signature(operation).parameters.values())[1:]
    variable = (inspect.Parameter.VAR_KEYWORD, inspect.Parameter.VAR_POSITIONAL)
    parameters = [p for p in every if p.kind not in variable]
    names = [p.name for p in parameters]
    open_ended = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in every)
    say = program.messages.say
    for argument in arguments:
        if argument not in names and not open_ended:
            raise program.error(say("api.argument_unknown", operation=name, argument=argument,
                                    arguments=", ".join(names) or "—"))
    for p in parameters:
        if p.default is inspect.Parameter.empty and p.name not in arguments:
            raise program.error(say("api.argument_missing", operation=name, argument=p.name))


def call(program: Program, workspace: Any, name: str, /, **arguments: Any) -> Any:
    """Run the operation ``name`` of ``program`` on ``workspace`` with ``arguments`` (RF-11).

    Never an unhandled exception (RF-12, RF-13): an unknown name, an argument the operation does not
    take or one it needs and was not given is said by its code before it runs (an operation with
    ``**fields`` takes any name); an error of the project goes up as it is, and so do the program's
    cancellations (the caller asked for them); anything else becomes ``api.internal`` with the
    operation, the type and the detail. The errors are the program's ``error``. The first three are
    positional only, so an operation may take an argument called ``name``."""

    try:
        operation = program.operations[name]
    except KeyError:
        raise program.error(program.messages.say("api.unknown_operation", name=name)) from None
    _check_arguments(program, name, operation, arguments)
    try:
        return operation(workspace, **arguments)
    except (ProjectError, *program.cancelled):
        raise
    except Exception as error:  # noqa: BLE001  (RF-13: said with its type, never unhandled)
        raise program.error(program.messages.say("api.internal", operation=name, kind=type(error).__name__,
                                                 detail=str(error))) from error


def is_message(value: Any, messages: Messages) -> bool:
    """Whether ``value`` is a message of ``messages`` as the API gives it (``Said.as_dict``)."""

    return (isinstance(value, dict) and isinstance(value.get("code"), str) and value["code"] in messages
            and isinstance(value.get("message"), str) and isinstance(value.get("fields"), dict))


def translate(value: Any, messages: Messages, words: Words = same) -> Any:
    """``value`` (a result of an operation) with every message of ``messages`` in it, at any depth,
    written with ``words``; the rest as it is (RF-15). Without a translator, ``value`` itself."""

    if words is same:
        return value
    if is_message(value, messages):
        written = dict(value)
        written["message"] = said_of(value, messages).render(words)
        if "said" in value:
            written["said"] = {k: translate(v, messages, words) for k, v in value["said"].items()}
        return written
    if isinstance(value, dict):
        return {k: translate(v, messages, words) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [translate(v, messages, words) for v in value]
    return value


def error_info(error: ProjectError, words: Words = same) -> dict:
    """An error as ``{code, message, field, value, reason, said}`` (RF-14): ``field``, the path of the
    datum refused or else the field ``path`` or ``argument`` of its message; ``value``, its field
    ``found``; ``reason``, the message without the field in front; ``said``, the message as the API
    gives it. Written with ``words`` (English by default)."""

    said = error.said
    fields = said.fields
    field = getattr(error, "path", None) or fields.get("path") or fields.get("argument")
    value = fields.get("found")
    message = said.render(words)
    reason = message
    if field and reason.startswith(f"{field}: "):
        reason = reason[len(field) + 2:]
    return {"code": said.code, "message": message, "field": None if field is None else str(field),
            "value": None if value is None else str(value), "reason": reason, "said": said.as_dict()}
