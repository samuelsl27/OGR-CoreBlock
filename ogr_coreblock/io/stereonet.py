# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The project format of the stereonet program, versions 7 and 8 (spec 011, RF-1–RF-4, RF-6, RF-7, RF-14).

There is no public description of the format: this reads what the 37 sample files of versions 8.002 to
8.029 show, and the 11 of version 7, which writes the same texts with fewer keys. A project is a ZIP archive with a data text, a views text, a report and pictures; the
views text is also kept loose next to the data. Each text is recognised by its first line («… Data
File:», «… View States File:») and its version, never by the name of the file.

The data text has labelled sections: «project settings» (pairs «Key: value»: the global orientation
format, the declination, the minimum bias angle), «traverses» (items «n Key: "value"»: identifier,
type, data format and orientation of each traverse), «columns» (their names) and the data, where a row
is as many lines «row: value» as there are columns. The first two columns are the orientation; the
quantity, traverse and set columns are found by their names.

Version 9 has another project format, which is not read, and exports a results file, which is: see
:mod:`ogr_coreblock.io.results`. :func:`read_joint_file` tells them apart by their content.
"""

from __future__ import annotations

import io
import lzma
import re
import struct
import zipfile
import zlib
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from ..orientation.codes import Code
from ..statistics.sets import DEFAULT_MIN_BIAS, TraverseKind, terzaghi_weights
from . import _rows, results
from .model import JointImport, JointImportError, JointSet, JointSource, OrientationFormat, RowIssue, UserPlane

#: the first line of a data text and of a views text, whatever the name of the program before it
_DATA_HEAD = re.compile(r"^\S+ Data File:$")
_VIEWS_HEAD = re.compile(r"^\S+ View States File:$")

#: the global orientation formats of the samples (the left-hand strike has none: spec 011, «Fuera de
#: alcance»)
_GLOBAL_FORMATS = {"DIP/DIPDIRECTION": OrientationFormat.DIP_DIRECTION, "STRIKE/DIPR": OrientationFormat.STRIKE_RIGHT,
                   "TREND/PLUNGE": OrientationFormat.POLE_TREND_PLUNGE}
#: the data formats of a traverse that the samples show
_TRAVERSE_FORMATS = {"0": OrientationFormat.DIP_DIRECTION, "1": OrientationFormat.STRIKE_RIGHT}
#: the types of traverse: 0 linear, 4 linear borehole with televiewer (a line for the weights), 1 planar;
#: those whose rows are not imported, with the key of the summary (RF-14)
_LINE_TYPES = {"0", "4"}
_PLANE_TYPES = {"1"}
_NOT_IMPORTED_TYPES = {"2": "oriented_core", "5": "oriented_core", "6": "curved_borehole", "3": "clinorule"}
#: the columns that are read besides the two of orientation (RF-3)
_QUANTITY, _TRAVERSE, _SET = "Quantity", "Traverse", "Set"


def _value(text: str) -> str:
    """A value with its quotes and spaces taken off."""

    text = text.strip()
    return text[1:-1] if len(text) >= 2 and text[0] == text[-1] == '"' else text


def _version(lines: list[str], head: re.Pattern) -> str:
    """The version of a text whose first line matches ``head``; :class:`JointImportError` if it is not
    such a text or not of version 7 or 8."""

    first = next((line.strip() for line in lines if line.strip()), "")
    if not head.match(first):
        raise JointImportError("not_a_joint_file", first[:80])
    version = next((_value(line.split(":", 1)[1]) for line in lines[1:5] if line.strip().startswith("version:")),
                   "")
    try:
        major = int(float(version))
    except ValueError:
        major = None
    if major not in (7, 8):
        raise JointImportError("version_unknown", version)
    return version


class _Data:
    """The sections of a data text that are read."""

    def __init__(self, text: str):
        lines = text.splitlines()
        self.version = _version(lines, _DATA_HEAD)
        self.settings: dict[str, str] = {}
        self.traverses: dict[str, dict[str, str]] = {}
        self.columns: list[str] = []
        self.rows: list[tuple[int, list[str]]] = []
        self.counts: dict[str, int] = {}
        section, block = "", ""
        items: dict[str, dict[str, str]] = {}
        rows: dict[str, tuple[int, list[str]]] = {}
        for number, raw in enumerate(lines, start=1):
            line = raw.strip()
            if not line:
                continue
            if section == "data start" and line.startswith("num:"):
                continue                                   # the number of rows, at the margin too
            if raw[0] not in " \t":                       # a section at the margin
                section = line[:-1] if line.endswith(":") else line
                block = ""
                continue
            if line.endswith(" start:") or line.endswith(" end:"):
                block = line[:-len(" start:")] if line.endswith(" start:") else ""
                continue
            if section == "project settings" and ":" in line:
                key, value = line.split(":", 1)
                self.settings[key.strip()] = _value(value)
            elif section == "traverses" and block == "items":
                match = re.match(r'^(\d+) (\w+): (.*)$', line)
                if match:
                    items.setdefault(match.group(1), {})[match.group(2)] = _value(match.group(3))
            elif section == "traverses" or section == "filters":
                match = re.match(r"^num (collars|survey) \S+: (\d+)$|^num filters: (\d+)$", line)
                if match:
                    key = "filters" if match.group(3) is not None else "boreholes"
                    self.counts[key] = self.counts.get(key, 0) + int(match.group(2) or match.group(3))
            elif section == "columns" and block == "column names":
                self.columns.append(_value(line.split(":", 1)[1]) if ":" in line else "")
            elif section == "data start" and ":" in line:
                key, value = raw.split(":", 1)
                key = key.strip()
                if key == "num":
                    continue
                if key not in rows:
                    rows[key] = (number, [])
                rows[key][1].append(value[1:] if value.startswith(" ") else value)
        if "data start" not in {line.strip()[:-1] for line in lines if line.strip().endswith(":")}:
            raise JointImportError("no_data", None)
        self.traverses = {item.get("ID", ""): item for item in items.values()}
        self.rows = list(rows.values())

    def setting(self, key: str, default: float) -> float:
        number = _rows.number(self.settings.get(key, ""))
        return default if number is None else number


def _read_data(text: str, declination: float | None, min_bias: float | None):
    """The poles of a data text, the rows left out and the notices, and what it brings that is not
    imported (RF-2, RF-3, RF-6, RF-10, RF-14)."""

    data = _Data(text)
    token = data.settings.get("Orientation", "")
    if token not in _GLOBAL_FORMATS:
        raise JointImportError("orientation_format_unknown", token)
    global_format = _GLOBAL_FORMATS[token]
    data.global_format = global_format
    declination = data.setting("Declination", 0.0) if declination is None else float(declination)
    min_bias = data.setting("Min Bias Angle", DEFAULT_MIN_BIAS) if min_bias is None else float(min_bias)
    columns = data.columns
    where = {name: columns.index(name) if name in columns else None for name in (_QUANTITY, _TRAVERSE, _SET)}
    not_imported = set()
    if len(columns) > 2 + sum(index is not None for index in where.values()):
        not_imported.add("extra_columns")
    if data.counts.get("filters"):
        not_imported.add("filters")
    if data.counts.get("boreholes"):
        not_imported.add("borehole_surveys")

    kept, skipped, notices = [], [], []
    for line, values in data.rows:
        values = values + [""] * (len(columns) - len(values))

        def cell(name):
            return values[where[name]].strip() if where[name] is not None else ""

        text_of_row = ", ".join(v.strip() for v in values)
        traverse_id = cell(_TRAVERSE)
        traverse = data.traverses.get(traverse_id) if traverse_id else None
        if traverse_id and traverse is None:
            skipped.append(RowIssue(line, Code.TRAVERSE_UNKNOWN, text_of_row))
            continue
        row_format, kind = global_format, None
        if traverse is not None:
            kind = traverse.get("Type", "")
            if kind in _NOT_IMPORTED_TYPES or kind not in _LINE_TYPES | _PLANE_TYPES:
                not_imported.add(_NOT_IMPORTED_TYPES.get(kind, "traverse_type_unknown"))
                skipped.append(RowIssue(line, Code.TRAVERSE_NOT_IMPORTED, text_of_row))
                continue
            code = traverse.get("Orientation", "")
            if code:
                if code not in _TRAVERSE_FORMATS:
                    skipped.append(RowIssue(line, Code.DATA_FORMAT_UNKNOWN, text_of_row))
                    continue
                row_format = _TRAVERSE_FORMATS[code]
        first, second = _rows.number(values[0]) if values else None, _rows.number(values[1]) if len(values) > 1 else None
        if first is None or second is None:
            skipped.append(RowIssue(line, Code.ORIENTATION_NOT_NUMERIC, text_of_row))
            continue
        quantity = 1.0
        if where[_QUANTITY] is not None:
            quantity = _rows.number(cell(_QUANTITY))
            if quantity is None or quantity < 0.0:
                skipped.append(RowIssue(line, Code.QUANTITY_INVALID, text_of_row))
                continue
        set_id = 0
        if cell(_SET):
            number = _rows.number(cell(_SET))
            if number is not None and number >= 1.0 and number == int(number):
                set_id = int(number)
            else:
                notices.append(RowIssue(line, Code.SET_ID_INVALID, text_of_row))
        kept.append((line, row_format, first, second, quantity, set_id, traverse_id, kind, text_of_row))

    p = len(kept)
    formats = np.array([k[1] for k in kept], dtype=int)
    first = np.array([k[2] for k in kept], dtype=float)
    second = np.array([k[3] for k in kept], dtype=float)
    dip, dip_direction, outside = _rows.planes(formats, first, second, declination)
    for k, flag in zip(kept, outside):
        if flag:
            notices.append(RowIssue(k[0], Code.ORIENTATION_NORMALIZED, k[8]))
    terzaghi = _weights(data, kept, dip, dip_direction, declination, min_bias)
    notices.sort(key=lambda issue: issue.line)
    poles = dict(dip=dip, dip_direction=dip_direction, quantity=np.array([k[4] for k in kept], dtype=float).reshape(p),
                 terzaghi=terzaghi, set_id=np.array([k[5] for k in kept], dtype=int).reshape(p),
                 line=np.array([k[0] for k in kept], dtype=int).reshape(p), traverse=tuple(k[6] for k in kept))
    return data.version, global_format, declination, min_bias, poles, tuple(skipped), tuple(notices), not_imported


def _weights(data: _Data, kept, dip, dip_direction, declination: float, min_bias: float) -> np.ndarray:
    """The Terzaghi weight of each pole (RF-10): along the line of a linear traverse or over the plane
    of a planar one (in the data format of the traverse), with the declination added to it; 1 without a
    traverse."""

    # one orientation per traverse: a project has a handful of traverses and thousands of rows
    by_traverse: dict[tuple, tuple[int, tuple[float, float]]] = {}
    for identifier, traverse in data.traverses.items():
        a, b = _rows.number(traverse.get("Coord1", "")), _rows.number(traverse.get("Coord2", ""))
        kind = traverse.get("Type", "")
        if a is None or b is None:
            by_traverse[identifier] = (-1, (0.0, 0.0))
        elif kind in _LINE_TYPES:
            by_traverse[identifier] = (TraverseKind.LINE, (a + declination, b))
        else:
            row_format = _TRAVERSE_FORMATS.get(traverse.get("Orientation", ""), data.global_format)
            plane_dip, plane_dd, _ = _rows.planes([row_format], [a], [b], declination)
            by_traverse[identifier] = (TraverseKind.PLANE, (float(plane_dip[0]), float(plane_dd[0])))
    p = len(kept)
    kinds = np.zeros(p, dtype=int)
    orientation = np.zeros((p, 2))
    for i, k in enumerate(kept):
        if k[6]:
            kinds[i], orientation[i] = by_traverse[k[6]]
    weights = np.ones(p)
    has = kinds > 0
    if has.any():
        weights[has] = terzaghi_weights(dip[has], dip_direction[has], kinds[has], orientation[has], min_bias).weight
    weights[kinds < 0] = np.nan
    return weights


class _Views:
    """The sets (number and name), the user planes and what else the first view state of a views text
    holds (RF-3, RF-4, RF-14). A set is named by the label of its unweighted mean plane; a user plane is
    kept as the trend and plunge of its pole."""

    def __init__(self, text: str):
        lines = text.splitlines()
        _version(lines, _VIEWS_HEAD)
        self.names: dict[int, str] = {}
        self.user_planes: list[UserPlane] = []
        self.not_imported: set[str] = set()
        stack: list[str] = []
        state = 0
        current_set, plane = None, None
        for raw in lines:
            line = raw.strip()
            if line.endswith(" start:"):
                block = line[:-len(" start:")]
                stack.append(block)
                if block.startswith("view state "):
                    state += 1
                if re.fullmatch(r"user plane \d+", block):
                    plane = {}
                continue
            if line.endswith(" end:"):
                block = line[:-len(" end:")]
                if re.fullmatch(r"user plane \d+", block) and plane is not None and state == 1:
                    self._user_plane(plane)
                if stack:
                    stack.pop()
                continue
            if ":" not in line:
                continue
            key, value = (part.strip() for part in line.split(":", 1))
            if key == "num states" and (_rows.number(value) or 0) > 1:
                self.not_imported.add("other_view_states")
            if state != 1:
                continue
            top = stack[-1] if stack else ""
            if re.fullmatch(r"set \d+", top) and key == "ID":
                number = _rows.number(value)
                current_set = int(number) if number is not None else None
                if current_set is not None:
                    self.names.setdefault(current_set, "")
            elif re.fullmatch(r"set \d+", top) and key == "num windows" and (_rows.number(value) or 0) > 0:
                self.not_imported.add("set_windows")
            elif top == "mean plane unweighted" and key == "label" and current_set is not None:
                self.names[current_set] = _value(value)
            elif plane is not None and re.fullmatch(r"user plane \d+", top) and key not in plane:
                plane[key] = value
            elif key in ("num tools", "num views") and (_rows.number(value) or 0) > 0:
                self.not_imported.add("tools" if key == "num tools" else "views")

    def _user_plane(self, plane: dict) -> None:
        trend, plunge = _rows.number(plane.get("trend", "")), _rows.number(plane.get("plunge", ""))
        if trend is None or plunge is None:
            return
        dip, dip_direction, _ = _rows.planes([OrientationFormat.POLE_TREND_PLUNGE], [trend], [plunge], 0.0)
        number = _rows.number(plane.get("plane id", ""))
        self.user_planes.append(UserPlane(int(number) if number is not None else len(self.user_planes) + 1,
                                          _value(plane.get("label", "")), float(dip[0]), float(dip_direction[0])))


#: what an archive may unpack to, in all and as a multiple of its own size (RF-7, «Seguridad»)
_ARCHIVE_LIMIT = 256 * 2 ** 20
_ARCHIVE_RATIO = 100
_PICTURES = (".png", ".jpg", ".jpeg", ".bmp", ".gif")
#: what the library raises with an archive that is cut, damaged, encrypted or of an unknown method: its
#: own error is only one of them (a name that is not text is a ValueError, damaged bzip2 an OSError…)
_UNREADABLE = (zipfile.BadZipFile, zlib.error, lzma.LZMAError, struct.error, EOFError, OSError, RuntimeError,
               ValueError)


def _decode(raw: bytes) -> str:
    """Text as UTF-8 (without its BOM) or, when it is not, as cp1252."""

    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def _first_line(text: str) -> str:
    return next((line.strip() for line in text.splitlines() if line.strip()), "")


def _unsafe(name: str) -> bool:
    parts = re.split(r"[\\/]", name)
    return name.startswith(("/", "\\")) or bool(re.match(r"^[A-Za-z]:", name)) or ".." in parts


@contextmanager
def _unpacking(member: str | None = None):
    """Says ``archive_damaged`` for what the library cannot open or unpack: the ``member`` or, without
    it, the detail (RF-7). Only for calls to the library: :class:`JointImportError` is a ValueError."""

    try:
        yield
    except _UNREADABLE as error:
        raise JointImportError("archive_damaged", member or str(error)) from error


def _archive(raw: bytes) -> tuple[str | None, str | None, set[str], list[str]]:
    """The data text, the views text and the keys of the other members of a ZIP archive, read in
    memory; its names, for the error. Unsafe names and a size out of proportion raise
    :class:`JointImportError` before anything is unpacked, and so does any damaged member."""

    with _unpacking():
        archive = zipfile.ZipFile(io.BytesIO(raw))
    with archive:
        infos = archive.infolist()
        for info in infos:
            if _unsafe(info.filename):
                raise JointImportError("archive_unsafe", info.filename)
        total = sum(info.file_size for info in infos)
        if total > _ARCHIVE_LIMIT or total > _ARCHIVE_RATIO * max(len(raw), 1):
            raise JointImportError("archive_too_large", str(total))
        data = views = None
        others: set[str] = set()
        for info in infos:
            with _unpacking(info.filename):
                content = archive.read(info)
            text = _decode(content)
            first = _first_line(text)
            if data is None and _DATA_HEAD.match(first):
                data = text
            elif views is None and _VIEWS_HEAD.match(first):
                views = text
            elif info.filename.lower().endswith((".htm", ".html")):
                others.add("report")
            elif info.filename.lower().endswith(_PICTURES):
                others.add("images")
            else:
                others.add("other_files")
    return data, views, others, [info.filename for info in infos]


def read_joint_file(path, views=None, declination=None, min_bias=None) -> JointImport:
    """The joints of a project of the stereonet program, version 7 or 8, or of the results file that its
    version 9 exports (spec 011, RF-1–RF-4, RF-6, RF-7, RF-10, RF-14, RF-16–RF-19).

    ``path``, the project archive (ZIP) or its data text alone, recognised by their content; ``views``,
    a views text given apart, which replaces the one of the archive (RF-1); ``declination`` and
    ``min_bias``, in degrees, replace those of the file when given (data already corrected, another
    minimum bias angle). Every pole keeps its row, its set, its quantity and its Terzaghi weight; the
    sets are those of the views and of the set column, named by the views; the rows that cannot be read
    are left out with their line and code, and the notices are listed apart (RF-6). A file that is not
    one of these, of another version or orientation format, or an archive that is damaged, unsafe or
    unpacks to too much, raises :class:`JointImportError` with its reason and what was found (RF-7). The
    archive is read in memory: nothing is written to the disk.

    A results file brings its weights computed and has no views text, so ``min_bias`` or ``views`` with it
    raise :class:`JointImportError`; ``declination``, if given, is added to its azimuths."""

    raw = Path(path).read_bytes()
    if results.is_archive(raw):
        for name, value in (("views", views), ("min_bias", min_bias)):
            if value is not None:
                raise JointImportError("option_not_applicable", name)
        return results.read_results(raw, _ARCHIVE_LIMIT, _unsafe, declination)
    not_imported: set[str] = set()
    views_text = None
    if raw.startswith(b"PK\x03\x04"):
        source = JointSource.ARCHIVE
        data_text, views_text, others, names = _archive(raw)
        if data_text is None:
            raise JointImportError("not_a_joint_file", ", ".join(names))
        not_imported |= others
    else:
        source = JointSource.DATA
        data_text = _decode(raw)
    if views is not None:
        views_text = _decode(Path(views).read_bytes())
    version, global_format, declination, min_bias, poles, skipped, notices, data_keys = _read_data(
        data_text, declination, min_bias)
    not_imported |= data_keys
    names: dict[int, str] = {}
    user_planes: tuple = ()
    if views_text is not None:
        parsed = _Views(views_text)
        names, user_planes = dict(parsed.names), tuple(parsed.user_planes)
        not_imported |= parsed.not_imported
    for number in poles["set_id"]:
        if number > 0:
            names.setdefault(int(number), "")
    sets = tuple(JointSet(number, names[number]) for number in sorted(names))
    return JointImport(source, version, global_format, declination, min_bias, sets=sets, user_planes=user_planes,
                       skipped=skipped, notices=notices, not_imported=tuple(sorted(not_imported)), **poles)
