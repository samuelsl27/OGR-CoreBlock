# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, RF-17 (rule 2 of AGENTS.md): every visible text of ``ogr_coreblock.ui`` goes through
``tr()`` of OGR-GUI and has its Spanish, registered when the subpackage is imported without changing
any translation of OGR-GUI."""

from __future__ import annotations

from pathlib import Path

from ogr_ui import i18n
from ogr_ui.testing import texts

UI = Path(__file__).resolve().parent.parent / "ogr_coreblock" / "ui"

#: texts that are the same in both languages, each a decision: the points of the compass, the names of
#: distributions and the «3σ» that spec 010 fixes the same in both, the models of spec 005, and the bolt
#: types, failure mode and efficiency methods spec 008 fixes the same in both
SAME_IN_SPANISH = ("N", "E", "S", "Normal", "Triangular", "Beta", "Lognormal", "Gamma", "Fisher", "3σ",
                   "Mohr-Coulomb", "Barton-Bandis", "Split set", "Swellex", "Stripping", "Cosine Tension/Shear",
                   "Linear Tension/Shear", "General", "m",  # and the metre of the rulers (spec 015, RF-32)
                   "%s (%s)")  # and an axis with its unit on a ruler (spec 015, RF-38)


def test_importing_the_interface_registers_its_spanish_without_changing_ogr_gui():
    import ogr_coreblock.ui  # noqa: F401  (registers on import)
    from ogr_coreblock.ui.i18n import ES

    assert ES, "the Spanish table is empty"
    package = i18n.package_translations("es")
    changed = sorted(k for k, v in ES.items() if k in package and package[k] != v)
    assert not changed, changed
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        assert all(i18n.tr(key) == value for key, value in ES.items())
    finally:
        i18n.set_language(previous)


def test_no_visible_text_is_outside_tr():
    left = texts.counted(UI)
    assert not left, left
    assert not texts.field_census(UI), texts.field_census(UI)


def test_every_key_has_its_spanish_and_none_is_left_in_english():
    from ogr_coreblock.ui.i18n import ES

    keys = texts.wrapped_keys(UI)
    assert not texts.missing_translations(keys, ES), texts.missing_translations(keys, ES)
    assert not texts.identical_translations(ES, SAME_IN_SPANISH), texts.identical_translations(ES, SAME_IN_SPANISH)
    unused = sorted(set(ES) - keys)
    assert not unused, f"translations of no text: {unused}"


# ------------------------------------------------------------ spec 014, RF-16 and RF-17: live


def test_changing_the_language_says_the_commands_and_the_dialog_in_it():
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.ui.stereonet import StereonetData, StereonetWidget, StereoPlane

    QApplication.instance() or QApplication([])
    widget = StereonetWidget(data=StereonetData(planes=(StereoPlane("j", "J", 40.0, 10.0, "red", editable=True),)))
    widget.set_fields_visible(True)
    dialog = widget.open_options()
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        assert widget.actions()["show_planes"].text() == "Mostrar planos"
        assert widget.actions()["options"].text() == "Opciones de la estereográfica..."
        assert dialog.windowTitle() == "Opciones de la estereográfica"
        assert dialog.radios["equal_area"].text() == "Igual área"
        assert widget.fields._dip_header.text() == "Buzamiento"
        i18n.set_language("en")
        assert widget.actions()["show_planes"].text() == "Show planes"
        assert dialog.windowTitle() == "Stereonet options"
    finally:
        i18n.set_language(previous)
        dialog.close()


def test_changing_the_theme_repaints_with_the_background_of_the_new_theme():
    from ogr_ui.themes import apply_theme, current_theme, theme_color
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.ui.stereonet import StereonetCanvas

    app = QApplication.instance() or QApplication([])
    previous = current_theme(app)
    canvas = StereonetCanvas()
    canvas.resize(300, 300)
    canvas.show()
    try:
        apply_theme(app, "light")
        app.processEvents()
        before = canvas.theme_repaints
        apply_theme(app, "dark")
        app.processEvents()
        assert canvas.theme_repaints > before  # the canvas was told and asked to repaint
        image = canvas.grab().toImage()
        assert QColor(image.pixel(2, 2)) == QColor(theme_color("canvas_bg", "dark"))
    finally:
        apply_theme(app, previous)
        canvas.close()


def test_a_widget_already_deleted_does_not_stop_the_others_from_changing_language():
    """Found running the suite in one process: OGR-GUI stops calling listeners at the first that
    fails, and a widget deleted by Qt while Python held it failed."""

    import shiboken6
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.ui.stereonet import StereonetWidget

    QApplication.instance() or QApplication([])
    gone = StereonetWidget()
    shiboken6.delete(gone)  # the Qt side is gone; the Python object is still here
    alive = StereonetWidget()
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        assert alive.actions()["copy"].text() == "Copiar al portapapeles"
    finally:
        i18n.set_language(previous)
    assert gone is not None


# ------------------------------------------------------------ spec 015, RF-14 and RF-16: the 3D view, live


def test_the_3d_view_changes_language_in_its_commands_controls_and_panels():
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.ui.view3d import View3DOptions, View3DWidget, set_rendering_allowed

    QApplication.instance() or QApplication([])
    allowed = set_rendering_allowed(False)
    widget = View3DWidget(options=View3DOptions(layout="quad"))
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        assert widget.actions()["four_views"].text() == "Cuatro vistas"
        assert widget.actions()["reset_separation"].text() == "Devolver los bloques a su sitio"
        assert widget.controls.separation_label.text() == "Separar bloques"
        assert widget.canvas.message() == "La vista 3D no puede arrancar: este equipo no da gráficos OpenGL 3.2 " \
            "para dibujarla. Actualiza el controlador gráfico o usa un equipo con gráficos 3D; todo lo demás " \
            "sigue funcionando."
        # change of 2026-12-11: the command of the rulers and its tip (RF-33)
        assert widget.actions()["show_rulers"].text() == "Reglas en las vistas ortogonales"
        assert widget.actions()["show_rulers"].toolTip() == \
            "Salen en la planta, el alzado y el perfil y en las caras del cubo, mientras no se giran"
        i18n.set_language("en")
        assert widget.actions()["four_views"].text() == "Four views"
        assert widget.controls.opacity_label.text() == "Surroundings opacity"
        assert widget.actions()["show_rulers"].text() == "Rulers in orthogonal views"
        assert widget.actions()["show_rulers"].toolTip().startswith("Shown in the plan")
    finally:
        i18n.set_language(previous)
        set_rendering_allowed(allowed)


def test_the_3d_view_says_why_a_handle_cannot_be_taken_in_the_language_chosen():
    from dataclasses import replace

    import numpy as np
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.ui.view3d import (Block3D, Handle3D, Segments3D, View3DCanvas, View3DData, View3DOptions,
                                         set_rendering_allowed)
    from ogr_coreblock.ui.view3d.camera import project

    QApplication.instance() or QApplication([])
    allowed = set_rendering_allowed(False)
    cube = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
    faces = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    bolt = Segments3D("bolt", "Bolt", [[0.5, -0.3, 0.2]], [[0.5, -0.3, 0.9]], "red", block="b")  # in the panel
    data = View3DData(blocks=(Block3D("b", "B", cube, faces, direction=(1, 0, 0)),), segments=(bolt,),
                      handles=(Handle3D("h", [("bolt", 0, "end")]),))
    canvas = View3DCanvas()
    canvas.resize(600, 400)
    canvas.set_options(View3DOptions(view="front", separation=0.05))
    canvas.set_data(data)
    previous = i18n.current_language()
    try:
        rect = canvas.panels()[0][2]
        (x, y), = project(canvas.camera(), canvas.handle_point(data.handles[0])[None], rect.width(), rect.height())[0]
        for language, text in (("es", "Devuelve los bloques a su sitio para mover los extremos"),
                               ("en", "Put the blocks back in place to move the ends")):
            i18n.set_language(language)
            canvas._tip = ""
            canvas._hover(QPointF(x, y), canvas.mapToGlobal(QPointF(x, y).toPoint()))
            assert canvas.hover_text() == text
    finally:
        i18n.set_language(previous)
        set_rendering_allowed(allowed)
        canvas.set_options(replace(canvas.options(), separation=0.0))


def test_the_3d_view_repaints_with_the_background_of_the_new_theme():
    from ogr_ui.themes import apply_theme, current_theme, theme_color
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.ui.view3d import View3DCanvas

    app = QApplication.instance() or QApplication([])
    previous = current_theme(app)
    canvas = View3DCanvas()
    canvas.resize(300, 200)
    canvas.show()
    try:
        apply_theme(app, "light")
        app.processEvents()
        before = canvas.theme_repaints
        apply_theme(app, "dark")
        app.processEvents()
        assert canvas.theme_repaints > before  # told, and asked to repaint
        image = canvas.grab().toImage()
        # a pixel clear of the message in the middle, the axes, the north arrow and the cube
        assert QColor(image.pixel(200, 175)) == QColor(theme_color("canvas_bg", "dark"))
    finally:
        apply_theme(app, previous)
        canvas.close()


# ------------------------------------------------------------ spec 016, RF-23: the editors, live


def test_an_open_editor_changes_language_without_losing_what_was_edited():
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.strength import StrengthModel
    from ogr_coreblock.ui.editors import JointPropertiesDialog, JointProperty

    QApplication.instance() or QApplication([])
    dialog = JointPropertiesDialog((JointProperty.default("p1", "Strong", "#e69f00"),))
    editor = dialog.editor
    editor.name.setText("Hard")
    editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[0].setValue(12.0)
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        assert dialog.windowTitle() == "Propiedades de junta"
        assert editor.model_combo.itemText(2) == "Curva potencial"
        assert editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[1].toolTip() == ""
        assert editor._parameters[StrengthModel.MOHR_COULOMB][0].label.text() == "Cohesión (c):"
        assert editor.chart.axes.get_xlabel() == "Tensión normal σn (kPa)"
        assert editor.actions()["copy_values"].text() == "Copiar valores a"
        assert editor.name.text() == "Hard" and editor.values()[0].parameter("cohesion") == 12.0
        i18n.set_language("en")
        assert dialog.windowTitle() == "Joint properties"
    finally:
        i18n.set_language(previous)
        dialog.close()


def test_the_tables_and_reasons_of_the_editors_change_language():
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.ui.editors import BoltPropertiesEditor, BoltProperty, JointOrientationTable, JointProperty
    from ogr_coreblock.ui.editors.model import JointRow

    QApplication.instance() or QApplication([])
    table = JointOrientationTable()
    table.set_properties((JointProperty.default("p1", "Strong", "#e69f00"),))
    table.set_rows((JointRow(45.0, 125.0, "p1"), JointRow(50.0, 10.0, "gone")))
    bolts = BoltPropertiesEditor((BoltProperty.default("b1", "Bolt", "#0072b2"),))
    previous = i18n.current_language()
    try:
        i18n.set_language("es")
        assert table.view.model().headerData(1, Qt.Horizontal) == "Dirección de buzamiento (°)"
        assert table.actions()["delete_rows"].text() == "Borrar las filas seleccionadas"
        assert table.invalid_reason() == "Fila 2: elige una propiedad de junta"
        assert bolts.kind_combo.currentText() == "Anclado mecánicamente"
        assert bolts.tabs.tabText(1) == "Coeficientes de diseño (Ninguna)"
    finally:
        i18n.set_language(previous)


def test_an_open_editor_takes_the_new_theme():
    from matplotlib.colors import to_hex
    from ogr_ui.themes import apply_theme, current_theme, theme_color
    from PySide6.QtWidgets import QApplication

    from ogr_coreblock.statistics import Distribution
    from ogr_coreblock.ui.editors import DistributionDialog, DistributionValue

    app = QApplication.instance() or QApplication([])
    previous = current_theme(app)
    dialog = DistributionDialog(DistributionValue(Distribution.NORMAL, 35.0, 2.0, 6.0, 6.0))
    dialog.show()
    try:
        apply_theme(app, "dark")
        app.processEvents()
        assert to_hex(dialog.editor.chart.figure.get_facecolor()) == theme_color("canvas_bg", "dark")
        assert dialog.editor.value() == DistributionValue(Distribution.NORMAL, 35.0, 2.0, 6.0, 6.0)
    finally:
        apply_theme(app, previous)
        dialog.close()
