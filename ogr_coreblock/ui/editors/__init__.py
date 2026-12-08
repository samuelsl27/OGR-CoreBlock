# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The common editors of the programs of Block (spec 016).

The table of joint orientations, the joint properties with their curve τ–σn, the bolt properties with
their force diagram and the user-defined bolt, the shotcrete, the editor of a statistical distribution
and the design standard with its partial factors. They are editors of **data**: each takes values in
the internal units (kN, kPa, m, kN/m³, degrees), shows them in the units of the user, and gives them back
edited (``values()``; in a dialog, the signal ``applied``) for the program to apply and undo; none
touches the program's model (RF-4). Each dialog is not modal, with Apply, OK and Cancel (RF-3).
"""

from .bolts import BoltPropertiesDialog, BoltPropertiesEditor, UserBoltTable
from .chart import Chart
from .distribution import DistributionDialog, DistributionEditor
from .fields import EditorDialog, ValueBox
from .joint_properties import JointPropertiesDialog, JointPropertiesEditor
from .model import (
    BoltProperty,
    DistributionValue,
    ExtraColumn,
    JointProperty,
    JointRow,
    Shotcrete,
    Units,
    shotcrete_strength_from_compressive,
)
from .orientations import JointOrientationDialog, JointOrientationTable, OrientationValues
from .shotcrete import ShotcreteDialog, ShotcreteEditor
from .standards import DesignStandardDialog, DesignStandardEditor, FactorsTable, StandardChoice

__all__ = [
    "BoltPropertiesDialog",
    "BoltPropertiesEditor",
    "BoltProperty",
    "Chart",
    "DesignStandardDialog",
    "DesignStandardEditor",
    "DistributionDialog",
    "DistributionEditor",
    "DistributionValue",
    "EditorDialog",
    "ExtraColumn",
    "FactorsTable",
    "JointOrientationDialog",
    "JointOrientationTable",
    "JointProperty",
    "JointPropertiesDialog",
    "JointPropertiesEditor",
    "JointRow",
    "OrientationValues",
    "Shotcrete",
    "ShotcreteDialog",
    "ShotcreteEditor",
    "StandardChoice",
    "Units",
    "UserBoltTable",
    "ValueBox",
    "shotcrete_strength_from_compressive",
]
