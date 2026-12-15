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

import importlib

# Change of 2026-12-15 (2): each name is imported when it is asked for (PEP 562), not all at once, so that
# a program that uses only the number box and the dialog loads neither the statistics (scipy) nor the
# charts (matplotlib). The names and where they come from do not change.
_WHERE = {
    "BoltPropertiesDialog": "bolts",
    "BoltPropertiesEditor": "bolts",
    "BoltProperty": "model",
    "Chart": "chart",
    "ColourButton": "fields",
    "DesignStandardDialog": "standards",
    "DesignStandardEditor": "standards",
    "DistributionDialog": "distribution",
    "DistributionEditor": "distribution",
    "DistributionValue": "model",
    "EditorDialog": "fields",
    "ExtraColumn": "model",
    "FactorsTable": "standards",
    "JointOrientationDialog": "orientations",
    "JointOrientationTable": "orientations",
    "JointPropertiesDialog": "joint_properties",
    "JointPropertiesEditor": "joint_properties",
    "JointProperty": "model",
    "JointRow": "model",
    "OrientationValues": "orientations",
    "Shotcrete": "model",
    "ShotcreteDialog": "shotcrete",
    "ShotcreteEditor": "shotcrete",
    "ShotcretePropertiesDialog": "shotcrete",
    "ShotcretePropertiesEditor": "shotcrete",
    "ShotcreteProperty": "model",
    "StandardChoice": "standards",
    "Units": "display",
    "UserBoltTable": "bolts",
    "ValueBox": "fields",
    "shotcrete_strength_from_compressive": "model",
}

#: the modules of the package, which ``ogr_coreblock.ui.editors.<module>`` also gives
_MODULES = ("bolts", "chart", "display", "distribution", "fields", "joint_properties", "lists", "model",
            "orientations", "reasons", "shotcrete", "standards")


def __getattr__(name: str):
    if name in _WHERE:
        value = getattr(importlib.import_module("." + _WHERE[name], __name__), name)
        globals()[name] = value
        return value
    if name in _MODULES:
        return importlib.import_module("." + name, __name__)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(_WHERE) | set(_MODULES))


__all__ = [
    "BoltPropertiesDialog",
    "BoltPropertiesEditor",
    "BoltProperty",
    "Chart",
    "ColourButton",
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
    "ShotcretePropertiesDialog",
    "ShotcretePropertiesEditor",
    "ShotcreteProperty",
    "StandardChoice",
    "Units",
    "UserBoltTable",
    "ValueBox",
    "shotcrete_strength_from_compressive",
]
