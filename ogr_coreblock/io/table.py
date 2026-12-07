# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Joints from a CSV table (spec 011, RF-5, RF-6)."""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

import numpy as np

from ..orientation.codes import Code
from ..statistics.sets import DEFAULT_MIN_BIAS
from . import _rows
from .model import JointImport, JointImportError, JointSet, JointSource, OrientationFormat, RowIssue
from .stereonet import _decode

#: the names a header may give each column, in English or Spanish, written as :func:`_key` leaves them
_HEADERS = {
    "dip": ("dip", "buzamiento", "buz"),
    "dip_direction": ("dipdirection", "dipdir", "dd", "dipazimuth", "direcciondebuzamiento",
                      "direcciondelbuzamiento", "dirbuzamiento", "dirbuz"),
    "strike": ("strike", "rumbo"),
    "trend": ("trend", "poletrend", "trenddelpolo", "direcciondelpolo"),
    "plunge": ("plunge", "poleplunge", "plungedelpolo", "inmersion", "inmersiondelpolo"),
    "set": ("set", "jointset", "setid", "family", "familia"),
    "quantity": ("quantity", "weight", "count", "cantidad", "peso"),
}
_SEPARATORS = (";", "\t", ",")


def _key(header: str) -> str:
    """A header without what is in brackets (units), accents, case, spaces or signs."""

    header = re.sub(r"\(.*?\)|\[.*?\]", "", header)
    header = "".join(c for c in unicodedata.normalize("NFKD", header) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", header.lower())


def read_joint_csv(path, orientation=None, strike_rule: str = "right", declination: float = 0.0) -> JointImport:
    """The joints of a CSV table (spec 011, RF-5, RF-6).

    The separator is a semicolon, a tab or a comma, the first of them found in the first line that is
    not empty; with a semicolon or a tab, a comma is a decimal mark. A BOM is left out, and so are the
    rows with nothing in them. With a header (in English or Spanish, see ``_HEADERS``), the orientation
    is dip and dip direction, strike (by ``strike_rule``, "right" or "left") and dip, or trend and plunge
    of the pole, whichever columns there are; optional columns give the set (a name: the sets are
    numbered 1, 2… in the order they appear) and the quantity (or weight). Without a header (the first
    two values of the first row are numbers), the first two columns are in ``orientation``
    (:class:`OrientationFormat`, dip and dip direction by default). ``declination`` is added to every
    azimuth, in degrees. A row that cannot be read is left out with its line and code (RF-6); one out of
    range is normalised with a notice. A table without the columns of an orientation raises
    :class:`JointImportError` (``csv_columns_unknown``) with its first line."""

    lines = _decode(Path(path).read_bytes()).splitlines()
    first_index = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first_index is None:
        raise JointImportError("csv_columns_unknown", None)
    separator = next((s for s in _SEPARATORS if s in lines[first_index]), ",")
    rows = list(csv.reader(lines, delimiter=separator))
    head = [cell.strip() for cell in rows[first_index]]
    headed = len(head) < 2 or _rows.number(head[0]) is None or _rows.number(head[1]) is None
    if headed:
        found = {}
        for index, cell in enumerate(head):
            for name, keys in _HEADERS.items():
                if _key(cell) in keys and name not in found:
                    found[name] = index
                    break
        if "dip" in found and "dip_direction" in found:
            row_format, columns = OrientationFormat.DIP_DIRECTION, (found["dip"], found["dip_direction"])
        elif "strike" in found and "dip" in found:
            row_format = OrientationFormat.STRIKE_LEFT if strike_rule == "left" else OrientationFormat.STRIKE_RIGHT
            columns = (found["strike"], found["dip"])
        elif "trend" in found and "plunge" in found:
            row_format, columns = OrientationFormat.POLE_TREND_PLUNGE, (found["trend"], found["plunge"])
        else:
            raise JointImportError("csv_columns_unknown", lines[first_index].strip())
        used = set(columns) | {found[name] for name in ("set", "quantity") if name in found}
        extra = len(head) > len(used)
        set_column, quantity_column = found.get("set"), found.get("quantity")
        start = first_index + 1
    else:
        row_format = OrientationFormat(orientation) if orientation is not None else OrientationFormat.DIP_DIRECTION
        columns, set_column, quantity_column = (0, 1), None, None
        extra = len(head) > 2
        start = first_index

    kept, skipped, names = [], [], {}
    for index in range(start, len(rows)):
        cells = [cell.strip() for cell in rows[index]]
        if not any(cells):
            continue
        line, text = index + 1, ", ".join(cells)

        def cell(column):
            return cells[column] if column is not None and column < len(cells) else ""

        first, second = _rows.number(cell(columns[0])), _rows.number(cell(columns[1]))
        if first is None or second is None:
            skipped.append(RowIssue(line, Code.ORIENTATION_NOT_NUMERIC, text))
            continue
        quantity = 1.0
        if quantity_column is not None and cell(quantity_column):
            quantity = _rows.number(cell(quantity_column))
            if quantity is None or quantity < 0.0:
                skipped.append(RowIssue(line, Code.QUANTITY_INVALID, text))
                continue
        name = cell(set_column)
        set_id = names.setdefault(name, len(names) + 1) if name else 0
        kept.append((line, first, second, quantity, set_id, text))

    p = len(kept)
    dip, dip_direction, outside = _rows.planes(np.full(p, int(row_format)), [k[1] for k in kept],
                                               [k[2] for k in kept], float(declination))
    notices = tuple(RowIssue(k[0], Code.ORIENTATION_NORMALIZED, k[5]) for k, flag in zip(kept, outside) if flag)
    return JointImport(
        JointSource.CSV, "", row_format, float(declination), DEFAULT_MIN_BIAS, dip=dip, dip_direction=dip_direction,
        quantity=np.array([k[3] for k in kept], dtype=float).reshape(p), terzaghi=np.ones(p),
        set_id=np.array([k[4] for k in kept], dtype=int).reshape(p), line=np.array([k[0] for k in kept], dtype=int).reshape(p),
        traverse=("",) * p, sets=tuple(JointSet(number, name) for name, number in names.items()), user_planes=(),
        skipped=tuple(skipped), notices=notices, not_imported=("extra_columns",) if extra else ())
