# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Messages as a code and its fields, written with the catalogue of the program (spec 017, RF-4 to
RF-10).

The core knows no language and writes no text of a message (RF-4, rule 2): a message is its code
and its fields; the program gives the catalogue (code → English template) and the window translates
the template with ``tr()`` (the template is the key) and the fields that are :class:`Term`. A field
may itself be a message, written in the same language (RF-5, RF-6).

Each message keeps the catalogue it was said with, so two catalogues in one process (two programs,
or a test and a program) never step on each other (plan 017, «Decisiones»).
"""

from __future__ import annotations

import string
from dataclasses import dataclass, field
from typing import Callable, Mapping


class Term(str):
    """A field that is itself a text of the interface (an analysis name, a state): the window
    translates it too; the API writes it as it is."""


class Messages:
    """The catalogue of a program: code → English template, with fields written ``{name}``."""

    def __init__(self, templates: Mapping[str, str]) -> None:
        self.templates: dict[str, str] = dict(templates)

    def __contains__(self, code: object) -> bool:
        return code in self.templates

    def say(self, code: str, **fields) -> "Said":
        """The message ``code`` with its fields; a code outside the catalogue raises ``KeyError``
        naming it (RF-8)."""

        if code not in self.templates:
            raise KeyError(f"no message «{code}» in the catalogue")
        return Said(code, dict(fields), self)


@dataclass(frozen=True)
class Said:
    """A message: its code, its fields and the catalogue that writes it (which does not count when
    two messages are compared)."""

    code: str
    fields: Mapping[str, object] = field(default_factory=dict)
    catalogue: Messages | None = field(default=None, compare=False, repr=False)

    @property
    def template(self) -> str:
        if self.catalogue is None:
            raise KeyError(f"the message «{self.code}» has no catalogue")
        return self.catalogue.templates[self.code]

    @property
    def english(self) -> str:
        return self.render(lambda text: text)

    def render(self, translate: Callable[[str], str]) -> str:
        """The message with ``translate`` applied to its template, to its :class:`Term` fields and to
        the messages among its fields (RF-6)."""

        values = {k: translate(v) if isinstance(v, Term) else v.render(translate) if isinstance(v, Said) else v
                  for k, v in self.fields.items()}
        return translate(self.template).format(**values)

    def as_dict(self) -> dict:
        """The message as the API gives it (RF-7): its code, its English and its fields as texts; the
        fields that are messages also under ``said``, and the names of those that are terms under
        ``terms``, when there are some."""

        written = {"code": self.code, "message": self.english,
                   "fields": {k: v.english if isinstance(v, Said) else str(v) for k, v in self.fields.items()}}
        nested = {k: v.as_dict() for k, v in self.fields.items() if isinstance(v, Said)}
        if nested:
            written["said"] = nested
        terms = [k for k, v in self.fields.items() if isinstance(v, Term)]
        if terms:
            written["terms"] = terms
        return written


def said_of(message: Mapping, catalogue: Messages) -> Said:
    """A message the API gave as a dict (:meth:`Said.as_dict`) as a message of ``catalogue`` again,
    with the fields that are messages (``said``) as messages and those that are terms (``terms``) as
    terms (RF-7). Its code is not checked: writing it is what tells an unknown one."""

    fields = dict(message.get("fields", {}))
    for key in message.get("terms", ()):
        if isinstance(fields.get(key), str):
            fields[key] = Term(fields[key])
    fields.update({key: said_of(value, catalogue) for key, value in message.get("said", {}).items()})
    return Said(message["code"], fields, catalogue)


class ProjectError(Exception):
    """An error the user must read: it carries its :class:`Said` (RF-9)."""

    def __init__(self, said: Said) -> None:
        super().__init__(said.english)
        self.said = said


class FieldError(ProjectError):
    """A datum that is not valid; ``path`` names it (``model.slope.face.dip``) (RF-9)."""

    def __init__(self, said: Said, path: str) -> None:
        super().__init__(said)
        self.path = path


# ------------------------------------------------------------ RF-10: the codes the core says

#: every code the automation says, with the fields it gives; the program writes their templates
CODES: dict[str, tuple[str, ...]] = {
    "api.internal": ("operation", "kind", "detail"),
    "api.unknown_operation": ("name",),
    "api.argument_unknown": ("operation", "argument", "arguments"),
    "api.argument_missing": ("operation", "argument"),
    "api.project_needed": ("count",),
    "job.unknown": ("job_id",),
    "mcp.outside_workdir": ("path", "workdir"),
    "compute.cancelled": (),
}


def check_messages(messages: Messages) -> list[str]:
    """What a program's catalogue lacks for the automation (RF-10): each code of :data:`CODES` that
    is missing, and each field a template uses that the core does not give. For the program's suite;
    empty when nothing lacks."""

    problems = []
    for code, given in CODES.items():
        if code not in messages:
            problems.append(f"{code}: missing from the catalogue")
            continue
        used = [name for _, name, _, _ in string.Formatter().parse(messages.templates[code]) if name]
        for name in dict.fromkeys(used):
            if name not in given:
                problems.append(f"{code}: the template uses {{{name}}}, which the core does not give "
                                f"(it gives: {', '.join(given) or 'nothing'})")
    return problems
