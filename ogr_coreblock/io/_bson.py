# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Reading a BSON document (bsonspec.org, version 1.1), for the results file of spec 011 (not public).

Only the ordinary types of data: number, text, document, array, binary, identifier, boolean, date (as
its milliseconds), null and the integers of 32 and 64 bits. The size of another type is not known here, so what
follows it cannot be read: the document is refused. Every length is checked against the document it is in
before it is used, and the documents inside others have a limit, because the file comes from outside.
"""

from __future__ import annotations

import struct

#: how many documents may be one inside another, the outer one included
MAX_DEPTH = 32

_INT32, _INT64, _DOUBLE = struct.Struct("<i"), struct.Struct("<q"), struct.Struct("<d")
#: the types of a fixed size: double, date, 32-bit integer and 64-bit integer
_FIXED = {0x01: _DOUBLE, 0x09: _INT64, 0x10: _INT32, 0x12: _INT64}


class BsonError(ValueError):
    """Bytes that are not a BSON document this module reads."""


def is_document(raw: bytes) -> bool:
    """Whether ``raw`` begins with its own size and ends with a zero, as a BSON document does."""

    return len(raw) >= 5 and _INT32.unpack_from(raw)[0] == len(raw) and raw[-1] == 0


def decode(raw: bytes) -> dict:
    """The document that ``raw`` is, whole; :class:`BsonError` if it is not one or it is damaged."""

    if not is_document(raw):
        raise BsonError("not a whole document")
    return _document(raw, 0, len(raw), False, 1)[0]


def _document(raw: bytes, start: int, limit: int, array: bool, depth: int):
    """The document (or array) at ``start``, which must end by ``limit``, and where it ends."""

    if depth > MAX_DEPTH:
        raise BsonError("too many levels")
    last = start + _length(raw, start, limit, 5) - 1                       # where its closing zero is
    if raw[last] != 0:
        raise BsonError("a document without its end")
    result = [] if array else {}
    at = start + 4
    while at < last:
        kind = raw[at]
        name_end = raw.find(b"\0", at + 1, last)
        if name_end < 0:
            raise BsonError("a name without its end")
        name = None if array else _text(raw[at + 1:name_end])
        at = name_end + 1
        if kind in _FIXED:
            end = at + _FIXED[kind].size
            _inside(end, last)
            value = _FIXED[kind].unpack_from(raw, at)[0]
        elif kind == 0x02:
            end = at + 4 + _length(raw, at, last, 1, extra=4)
            if raw[end - 1] != 0:
                raise BsonError("a text without its end")
            value = _text(raw[at + 4:end - 1])
        elif kind in (0x03, 0x04):
            value, end = _document(raw, at, last, kind == 0x04, depth + 1)
        elif kind == 0x05:
            end = at + 5 + _length(raw, at, last, 0, extra=5)
            value = raw[at + 5:end]
        elif kind == 0x07:
            end = at + 12
            _inside(end, last)
            value = raw[at:end]
        elif kind == 0x08:
            end = at + 1
            _inside(end, last)
            value = raw[at] != 0
        elif kind == 0x0A:
            value, end = None, at
        else:
            raise BsonError(f"type {kind:#04x}")
        if array:
            result.append(value)
        else:
            result[name] = value
        at = end
    return result, last + 1


def _length(raw: bytes, at: int, limit: int, least: int, extra: int = 0) -> int:
    """The length written at ``at``, at least ``least``, of something that begins ``extra`` bytes later and
    must end by ``limit``."""

    _inside(at + 4, limit)
    length = _INT32.unpack_from(raw, at)[0]
    if length < least:
        raise BsonError("a length that cannot be")
    _inside(at + extra + length, limit)
    return length


def _inside(end: int, limit: int) -> None:
    if end > limit:
        raise BsonError("cut")


def _text(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise BsonError("a text that is not UTF-8") from error
