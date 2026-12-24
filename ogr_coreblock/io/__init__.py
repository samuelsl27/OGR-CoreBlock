# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Importing joints (spec 011).

The orientations of the joints measured in the field, grouped into sets with a stereonet program,
come from the project format of that program (versions 7 and 8: an archive with a data text and a views
text), from the results file that its version 9 exports, or from a CSV table. The core reads them, recognising each text by its content and never by
the name of the file (:meth:`JointImport.from_file`, :meth:`JointImport.from_csv`), and gives every pole with its plane, set, quantity and Terzaghi weight, the sets
and the user planes, the rows it left out and why, and the statistics of each set (with
:func:`ogr_coreblock.statistics.set_statistics`). What each program does with them is its own.
"""

from __future__ import annotations

from .model import (
    ImportSummary,
    JointImport,
    JointImportError,
    JointSet,
    JointSource,
    OrientationFormat,
    RowIssue,
    UserPlane,
)

__all__ = [
    "ImportSummary",
    "JointImport",
    "JointImportError",
    "JointSet",
    "JointSource",
    "OrientationFormat",
    "RowIssue",
    "UserPlane",
]
