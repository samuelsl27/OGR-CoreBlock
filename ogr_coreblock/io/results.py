# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The results file that version 9 of the stereonet program exports (spec 011, RF-16–RF-19).

There is no public description of its contents: this reads what the sample files of versions 9.1 and 9.2
show. It is an uncompressed TAR archive with a data document and an index in BSON, a public format
(bsonspec.org), and a database that is not read. The members are recognised by their content: the data
document says its type, and the index, the version.

Each pole has its plane (dip and dip direction, in radians), its quantity, its Terzaghi weight and the
names of its traverse and of its set. The user planes, the traverses and the statistics of spacing and
persistence are empty in the samples: with something in them they are said, never guessed (RF-18).
"""

from __future__ import annotations

import io
import math
import re
import tarfile

import numpy as np

from ..orientation.codes import Code
from . import _bson, _rows
from .model import JointImport, JointImportError, JointSet, JointSource, OrientationFormat, RowIssue

#: the type a data document says it is, whatever the name of the program before it
_DATA_TYPE = re.compile(r"^\w+Results$")
#: what a data document brings besides its poles and its sets, with the key of the summary (RF-18)
_NOT_IMPORTED = {"UserPlanes": "user_planes", "Traverses": "traverses", "SpacingStatistics": "spacing_statistics",
                 "PersistenceStatistics": "persistence_statistics"}
#: the fields that are read; ``IsMetric`` is the unit of lengths that are not imported
_DATA_FIELDS = {"_t", "IsMetric", "Poles", "Sets"}
_POLE_FIELDS = {"Plane", "Quantity", "Weight", "Traverse", "Set"}
_SET_FIELDS = {"Name", "Color"}
#: what the change from radians to degrees may leave outside a range, in degrees: it is not a notice
_ROUNDING = 1e-9


def is_archive(raw: bytes) -> bool:
    """Whether ``raw`` begins with the header of a TAR archive, by its checksum: the samples are of the
    old format, which has no other mark."""

    try:
        tarfile.TarInfo.frombuf(raw[:tarfile.BLOCKSIZE], "utf-8", "surrogateescape")
    except tarfile.HeaderError:
        return False
    return True


def _documents(raw: bytes, limit: int, unsafe) -> tuple[dict | None, dict | None, bool, list[str]]:
    """The data document and the index of the archive, whether it holds anything else, and its names, for
    the error. Everything is read in memory, and nothing before its names, kinds and sizes are checked."""

    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
            members, total = [], 0
            while True:
                # one by one, because the size of a member is checked before looking for the next
                member = archive.next()
                if member is None:
                    break
                if unsafe(member.name) or member.issparse() or not (member.isfile() or member.isdir()):
                    raise JointImportError("archive_unsafe", member.name)
                total += member.size
                if total > limit:
                    raise JointImportError("archive_too_large", str(total))
                members.append(member)
            data = index = None
            others = False
            for member in members:
                if member.isdir():
                    continue
                content = archive.extractfile(member).read()
                document = None
                if _bson.is_document(content):
                    try:
                        document = _bson.decode(content)
                    except _bson.BsonError as error:
                        raise JointImportError("archive_damaged", member.name) from error
                kind = document.get("_t") if document is not None else None
                if data is None and isinstance(kind, str) and _DATA_TYPE.match(kind):
                    data = document
                elif index is None and document is not None and "version" in document:
                    index = document
                else:
                    others = True
    except tarfile.TarError as error:
        raise JointImportError("archive_damaged", str(error)) from error
    return data, index, others, [member.name for member in members]


def _version(index: dict | None) -> str:
    """The version of the index, «major.minor»; :class:`JointImportError` if it is not of version 9."""

    version = index.get("version") if index is not None else None
    major, minor = (version.get("major"), version.get("minor")) if isinstance(version, dict) else (None, None)
    if not isinstance(major, int) or not isinstance(minor, int):
        raise JointImportError("version_unknown", None)
    if major != 9:
        raise JointImportError("version_unknown", f"{major}.{minor}")
    return f"{major}.{minor}"


def _number(value) -> float | None:
    """A finite number, or None (a boolean is not one)."""

    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value)


def _degrees(value) -> float | None:
    """An angle of the file, in degrees."""

    number = _number(value)
    return None if number is None else math.degrees(number)


def _within(angle: float, top: float) -> float:
    """``angle``, or the end of [0, ``top``] it passes only by the rounding of its change of unit."""

    end = min(max(angle, 0.0), top)
    return end if abs(angle - end) <= _ROUNDING else angle


def _empty(value) -> bool:
    """Whether a field brings nothing: null, zero, "" or an empty list or document."""

    return value is None or (not value and value is not False)


def _text(pole: dict, dip, dip_direction) -> str:
    """What was read of a pole, for its notice: its angles in degrees."""

    values = [dip, dip_direction, pole.get("Quantity"), pole.get("Traverse"), pole.get("Set")]
    return ", ".join(f"{v:.6g}" if isinstance(v, float) else str(v) for v in values if v is not None)


def read_results(raw: bytes, limit: int, unsafe, declination=None) -> JointImport:
    """The joints of a results file, whose bytes are ``raw`` (RF-16–RF-19).

    ``limit``, the most bytes its members may add up to; ``unsafe(name)``, whether the name of a member is;
    ``declination``, in degrees, added to every azimuth if given (the file does not say which one its
    project had). The line of a pole is its position in the list, from 1. The weights are those of the
    file: ``min_bias`` is NaN, because the file does not give it."""

    data, index, others, names = _documents(raw, limit, unsafe)
    if data is None:
        raise JointImportError("not_a_joint_file", ", ".join(names))
    version = _version(index)
    poles = data.get("Poles")
    if not isinstance(poles, list):
        raise JointImportError("no_data", None)
    declination = 0.0 if declination is None else float(declination)

    not_imported = {"other_files"} if others else set()
    for field, value in data.items():
        if field not in _DATA_FIELDS and not _empty(value):
            not_imported.add(_NOT_IMPORTED.get(field, "other_data"))
    set_names: list[str] = []
    numbers: dict[str, int] = {}                                      # 0: the name of several sets
    for item in data.get("Sets") or ():
        item = item if isinstance(item, dict) else {}
        name = item.get("Name")
        name = name if isinstance(name, str) else ""
        set_names.append(name)
        if name:
            numbers[name] = 0 if name in numbers else len(set_names)
        if any(field not in _SET_FIELDS and not _empty(value) for field, value in item.items()):
            not_imported.add("set_statistics")

    kept, skipped, notices = [], [], []
    for line, pole in enumerate(poles, start=1):
        pole = pole if isinstance(pole, dict) else {}
        plane = pole.get("Plane")
        plane = plane if isinstance(plane, dict) else {}
        dip, dip_direction = _degrees(plane.get("Dip")), _degrees(plane.get("DipDirection"))
        text = _text(pole, dip, dip_direction)
        if any(field not in _POLE_FIELDS and not _empty(value) for field, value in pole.items()):
            not_imported.add("extra_columns")
        if dip is None or dip_direction is None:
            skipped.append(RowIssue(line, Code.ORIENTATION_NOT_NUMERIC, text))
            continue
        quantity = _number(pole.get("Quantity"))
        if quantity is None or quantity < 0.0:
            skipped.append(RowIssue(line, Code.QUANTITY_INVALID, text))
            continue
        weight = _number(pole.get("Weight"))
        if weight is None or weight <= 0.0:
            weight = math.nan
            notices.append(RowIssue(line, Code.TERZAGHI_WEIGHT_INVALID, text))
        name, set_id = pole.get("Set"), 0
        if isinstance(name, str) and name:
            if name not in numbers:                                   # as a number of the set column without views
                set_names.append(name)
                numbers[name] = len(set_names)
            set_id = numbers[name]
            if set_id == 0:
                notices.append(RowIssue(line, Code.SET_NAME_AMBIGUOUS, text))
        elif name is not None and name != "":
            notices.append(RowIssue(line, Code.SET_ID_INVALID, text))
        traverse = pole.get("Traverse")
        kept.append((line, _within(dip, 90.0), _within(dip_direction, 360.0), quantity, weight, set_id,
                     traverse if isinstance(traverse, str) else "", text))

    p = len(kept)

    def column(i, dtype=float):
        return np.array([k[i] for k in kept], dtype=dtype).reshape(p)

    dip, dip_direction, outside = _rows.planes(np.full(p, int(OrientationFormat.DIP_DIRECTION)), column(1), column(2),
                                               declination)
    notices += [RowIssue(k[0], Code.ORIENTATION_NORMALIZED, k[7]) for k, flag in zip(kept, outside) if flag]
    notices.sort(key=lambda issue: issue.line)
    return JointImport(
        JointSource.RESULTS, version, OrientationFormat.DIP_DIRECTION, declination, math.nan, dip=dip,
        dip_direction=dip_direction, quantity=column(3), terzaghi=column(4), set_id=column(5, int), line=column(0, int),
        traverse=tuple(k[6] for k in kept),
        sets=tuple(JointSet(number, name) for number, name in enumerate(set_names, start=1)), user_planes=(),
        skipped=tuple(skipped), notices=tuple(notices), not_imported=tuple(sorted(not_imported)))
