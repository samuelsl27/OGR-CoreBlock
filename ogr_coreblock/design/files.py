# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The file of user design standards (spec 009, RF-8, RF-10, RF-17).

UTF-8 text in JSON, readable and versioned, without personal data::

    {"format": "ogr-coreblock-design-standards", "version": 1,
     "standards": [{"name": "Mine", "factors": {"permanent_unfavourable": 1.35, ...}}]}

with the fifteen factors of each standard by their keys (:data:`~ogr_coreblock.design.FACTORS`). A
file with any fault is refused whole: half a standard would give numbers without a warning.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import NamedTuple

from .standards import FACTORS, DesignStandard


class StandardFileError(ValueError):
    """A file of standards that is refused (RF-17). ``reason`` is a key the interface translates:
    ``not_json``, ``unknown_format``, ``newer_version``, ``bad_structure``, ``missing_name``,
    ``unknown_factor``, ``missing_factor`` or ``invalid_factor``; ``factor`` the key of the factor
    and ``index`` the position of the standard in the file, when they apply (else None)."""

    def __init__(self, reason: str, *, factor: str | None = None, index: int | None = None):
        where = [f"standard {index}"] if index is not None else []
        where += [f"factor {factor!r}"] if factor is not None else []
        detail = f" ({', '.join(where)})" if where else ""
        super().__init__(f"the file of design standards is refused: {reason}{detail}")
        self.reason = reason
        self.factor = factor
        self.index = index


class ImportResult(NamedTuple):
    """What a file gives (RF-10): its ``standards``, all of the user, with unique names, and the
    pairs (name in the file, name given) of those it ``renamed``."""

    standards: tuple[DesignStandard, ...]
    renamed: tuple[tuple[str, str], ...]


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class StandardsFile:
    """Writes and reads the file of user design standards (RF-8, RF-10, RF-17)."""

    #: the name of the format, in the field ``format``
    FORMAT = "ogr-coreblock-design-standards"
    #: the version this core writes and the newest it reads
    VERSION = 1

    @staticmethod
    def write(standards: Iterable[DesignStandard]) -> str:
        """The text of a file with ``standards`` (RF-8): name and the fifteen factors by key, in the
        order of :class:`~ogr_coreblock.design.Factor`. Whether a standard is predefined is not
        written: what is read is always of the user."""

        data = {
            "format": StandardsFile.FORMAT,
            "version": StandardsFile.VERSION,
            "standards": [
                {"name": s.name, "factors": {info.key: value for info, value in zip(FACTORS, s.factors)}}
                for s in standards
            ],
        }
        return json.dumps(data, ensure_ascii=False, indent=2) + "\n"

    @staticmethod
    def read(text: str, existing: Iterable[str] = ()) -> ImportResult:
        """The user standards of the file ``text`` (RF-8). A name that is in ``existing`` or earlier
        in the same file gets the first free «name (k)» (RF-10). Any fault refuses the whole file with
        :class:`StandardFileError` (RF-17)."""

        try:
            data = json.loads(text)
        except (TypeError, ValueError):
            raise StandardFileError("not_json") from None
        if not isinstance(data, dict) or data.get("format") != StandardsFile.FORMAT:
            raise StandardFileError("unknown_format")
        version = data.get("version")
        if not isinstance(version, int) or isinstance(version, bool) or version < 1:
            raise StandardFileError("bad_structure")
        if version > StandardsFile.VERSION:
            raise StandardFileError("newer_version")
        items = data.get("standards")
        if not isinstance(items, list):
            raise StandardFileError("bad_structure")

        taken = [str(name).strip() for name in existing]
        standards, renamed = [], []
        for index, item in enumerate(items):
            name, factors = StandardsFile._parse(item, index)
            unique = DesignStandard.unique_name(name, taken)
            if unique != name:
                renamed.append((name, unique))
            taken.append(unique)
            standards.append(DesignStandard(unique, factors, predefined=False))
        return ImportResult(tuple(standards), tuple(renamed))

    @staticmethod
    def _parse(item, index: int) -> tuple[str, tuple[float, ...]]:
        """The name and the factors of the standard ``index`` of a file, checked."""

        if not isinstance(item, dict) or not isinstance(item.get("factors", {}), dict):
            raise StandardFileError("bad_structure", index=index)
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise StandardFileError("missing_name", index=index)
        given = item.get("factors", {})
        keys = {info.key for info in FACTORS}
        for key in given:
            if key not in keys:
                raise StandardFileError("unknown_factor", factor=str(key), index=index)
        for info in FACTORS:
            if info.key not in given:
                raise StandardFileError("missing_factor", factor=info.key, index=index)
        values = []
        for info in FACTORS:
            value = given[info.key]
            if not _number(value) or DesignStandard.invalid_factor({info.key: value}) is not None:
                raise StandardFileError("invalid_factor", factor=info.key, index=index)
            values.append(float(value))
        return name.strip(), tuple(values)
