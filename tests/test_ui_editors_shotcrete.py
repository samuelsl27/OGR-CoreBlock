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
