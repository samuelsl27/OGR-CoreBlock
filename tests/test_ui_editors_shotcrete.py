# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, T10: the shotcrete dialog, off screen.

RF-17: thickness, shear strength and unit weight with the defaults of spec 008, in the units of the
user, and the help that estimates the shear strength from the compressive strength: τ = 0.2·√f'c (MPa),
the simplified form of CSA A23.3 cited by the help of the tunnel reference program (35 MPa → ≈ 1.2 MPa).
"""

from __future__ import annotations

import math

from PySide6.QtWidgets import QApplication, QDialogButtonBox

from ogr_coreblock.units import UnitSystem


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_the_fields_have_the_defaults_of_the_core_with_their_units():
    from ogr_coreblock.ui.editors.model import Shotcrete
    from ogr_coreblock.ui.editors.shotcrete import ShotcreteEditor

    _app()
    editor = ShotcreteEditor()
    assert [b.text() for b in (editor.thickness, editor.strength, editor.unit_weight)] == [
        "0.1 m", "1000 kPa", "26 kN/m³"]
    assert editor.values() == Shotcrete()
    editor.thickness.setValue(0.15)
    assert editor.values() == Shotcrete(thickness=0.15)


def test_the_help_estimates_the_shear_strength_from_the_compressive_strength():
    from ogr_coreblock.ui.editors.model import Units
    from ogr_coreblock.ui.editors.shotcrete import ShotcreteEditor

    _app()
    editor = ShotcreteEditor(units=Units(UnitSystem.METRIC_MPA))
    assert editor.compressive.text() == "35 MPa"
    editor.estimate_button.click()
    # 8 decimals in the unit shown (MPa): 1e-8 MPa is 0.01 Pa
    assert math.isclose(editor.values().strength, 0.2 * math.sqrt(35.0) * 1000.0, rel_tol=1e-8)
    assert editor.strength.text() == "1.18321596 MPa"
    editor.compressive.setValue(25.0)
    editor.estimate_button.click()
    assert math.isclose(editor.values().strength, 1000.0, rel_tol=1e-9)  # 0.2·√25 = 1 MPa
    assert editor.formula.text().startswith("τ = 0.2·√f'c (MPa)")


def test_the_dialog_applies_the_shotcrete():
    from ogr_coreblock.ui.editors.model import Shotcrete
    from ogr_coreblock.ui.editors.shotcrete import ShotcreteDialog

    _app()
    dialog = ShotcreteDialog(Shotcrete(thickness=0.2))
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert dialog.windowTitle() == "Shotcrete properties" and not dialog.isModal()
        dialog.editor.unit_weight.setValue(24.0)
        dialog.buttons.button(QDialogButtonBox.Ok).click()
        assert got == [Shotcrete(0.2, 1000.0, 24.0)] and not dialog.isVisible()
    finally:
        dialog.close()


# ------------------------------------------------------------ change of 2026-12-15 (2): RF-26


def _properties():
    from ogr_coreblock.ui.editors.model import ShotcreteProperty

    return (ShotcreteProperty.default("s1", "Shotcrete 1", "#c9a227"),
            ShotcreteProperty("s2", "Shotcrete 2", "#6b8e23", thickness=0.2, strength=1500.0, unit_weight=24.0))


def test_the_shotcrete_properties_are_a_list_with_a_name_and_a_colour_and_the_editor_of_the_one_chosen():
    from ogr_coreblock.ui.editors.model import Shotcrete, ShotcreteProperty
    from ogr_coreblock.ui.editors.shotcrete import ShotcretePropertiesEditor

    _app()
    # the defaults of spec 008
    assert ShotcreteProperty.default("k", "n", "#000000").shotcrete() == Shotcrete()
    editor = ShotcretePropertiesEditor(_properties())
    assert editor.list.count() == 2 and editor.list.item(1).text() == "Shotcrete 2"
    assert editor.shotcrete.values() == Shotcrete()
    editor.list.setCurrentRow(1)
    assert editor.shotcrete.values() == Shotcrete(0.2, 1500.0, 24.0)
    # an edit of the editor is an edit of the property chosen, and only of it
    editor.shotcrete.thickness.setValue(0.25)
    editor.colour.set_colour("#4682b4")
    editor.name.setText("Lining")
    first, second = editor.values()
    assert first == _properties()[0]
    assert (second.key, second.name, second.colour, second.thickness, second.strength, second.unit_weight) == (
        "s2", "Lining", "#4682b4", 0.25, 1500.0, 24.0)
    # added with the defaults; copied without its key, name and colour
    editor.actions()["add"].trigger()
    added = editor.values()[-1]
    assert added.name == "Shotcrete property 3" and added.shotcrete() == Shotcrete()
    editor.list.setCurrentRow(1)
    editor.copy_values_to(added.key)
    copied = editor.values()[-1]
    assert copied.shotcrete() == Shotcrete(0.25, 1500.0, 24.0) and copied.name == "Shotcrete property 3"
    # an invalid field says why, with the name of its property
    editor.list.setCurrentRow(0)
    editor.shotcrete.thickness.lineEdit().setText("-1")
    assert editor.invalid_reason().startswith("Shotcrete 1: ")


def test_a_shotcrete_property_the_support_uses_cannot_be_deleted():
    from ogr_coreblock.ui.editors.shotcrete import ShotcretePropertiesEditor

    _app()
    editor = ShotcretePropertiesEditor(_properties(), used={"s1"})
    delete = editor.actions()["delete"]
    editor.list.setCurrentRow(0)
    assert not delete.isEnabled() and "uses this property" in delete.statusTip()
    editor.list.setCurrentRow(1)
    assert delete.isEnabled()
    delete.trigger()
    assert [p.key for p in editor.values()] == ["s1"]
    assert not delete.isEnabled() and delete.statusTip() == "A shotcrete property is always needed"


def test_the_dialog_applies_the_shotcrete_properties():
    from ogr_coreblock.ui.editors import ShotcretePropertiesDialog

    _app()
    dialog = ShotcretePropertiesDialog(_properties(), units=None, used={"s1"})
    got = []
    dialog.applied.connect(got.append)
    dialog.show()
    try:
        assert dialog.windowTitle() == "Shotcrete properties" and not dialog.isModal()
        dialog.editor.shotcrete.strength.setValue(1200.0)
        dialog.buttons.button(QDialogButtonBox.Apply).click()
        assert got[-1][0].strength == 1200.0 and dialog.isVisible()
    finally:
        dialog.close()


def test_the_colour_button_is_public():
    from ogr_coreblock.ui import editors
    from ogr_coreblock.ui.editors.fields import ColourButton

    assert editors.ColourButton is ColourButton and "ColourButton" in editors.__all__
