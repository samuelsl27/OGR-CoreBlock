# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 3D view a program places in its window or in a dialog (spec 015).

It holds the canvas (:class:`~.canvas.View3DCanvas`), the controls under it (the slider that separates
the blocks, RF-8, and the opacity of the context, RF-1) and the colour legend of a scalar field
(RF-3). Its commands are named actions (RF-19) that make its context menu and that the program puts in
its own menu bar (B7). It never changes the program's model: it says what changed with signals.
"""

from __future__ import annotations

import weakref
from dataclasses import replace
from typing import Optional

import shiboken6
from ogr_ui.contours import ContourMode
from ogr_ui.disabled_reasons import gate
from ogr_ui.i18n import on_language_changed, tr
from ogr_ui.widgets import NumberBox
from ogr_ui.widgets.legend import ColourScaleLegend
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QSlider, QToolButton, QVBoxLayout, QWidget

from ..entry_selection import EntrySelection
from .canvas import View3DCanvas
from .model import View3DData, View3DOptions

_LIVE: "weakref.WeakSet" = weakref.WeakSet()


def _retranslate_all(_language: str) -> None:
    # as spec 014: OGR-GUI stops at the first listener that fails, so a widget already deleted by Qt is
    # dropped here and does not stop the others
    for widget in list(_LIVE):
        if not shiboken6.isValid(widget):
            _LIVE.discard(widget)
            continue
        widget.retranslate()


on_language_changed(_retranslate_all)  # one listener for all the widgets alive (rule 5)

#: (key, option) of the layers that are switched on and off (RF-12)
_LAYERS = (("show_context", "show_context"), ("show_edges", "show_edges"), ("show_labels", "show_labels"),
           ("show_segments", "show_segments"), ("show_arrows", "show_arrows"), ("show_fields", "show_fields"),
           ("show_rulers", "show_rulers"), ("wireframe", "wireframe"))
#: the groups of the menu, separated by a line
MENU_GROUPS = (
    ("view_perspective", "view_plan", "view_front", "view_side", "four_views"),
    ("zoom_fit", "zoom_fit_all", "previous_view"),
    ("wireframe", "show_context", "show_edges", "show_labels", "show_segments", "show_arrows", "show_fields",
     "show_rulers"),
    ("hide_block", "show_all_blocks", "reset_separation"),
    ("copy",),
)


def command_text(key: str) -> str:
    """The text of a command in the active language (RF-16)."""

    texts = {
        "view_perspective": tr("Perspective view"),
        "view_plan": tr("Plan view"),
        "view_front": tr("Front view"),
        "view_side": tr("Side view"),
        "four_views": tr("Four views"),
        "zoom_fit": tr("Zoom to fit"),
        "zoom_fit_all": tr("Zoom to fit all"),
        "previous_view": tr("Previous view"),
        "wireframe": tr("Wireframe"),
        "show_context": tr("Show surroundings"),
        "show_edges": tr("Show edges"),
        "show_labels": tr("Show block labels"),
        "show_segments": tr("Show bolts"),
        "show_arrows": tr("Show arrows"),
        "show_fields": tr("Show contours"),
        "show_rulers": tr("Rulers in orthogonal views"),
        "hide_block": tr("Hide block"),
        "show_all_blocks": tr("Show all blocks"),
        "reset_separation": tr("Reset block translation"),
        "copy": tr("Copy to clipboard"),
    }
    return texts[key]


def rulers_tip() -> str:
    """Where the rulers are drawn (RF-33): the command is never grey, its name and this tip say where."""

    return tr("Shown in the plan, front and side views and on the faces of the view cube, while they are not "
              "turned")


class PercentBox(NumberBox):
    """A box of a percentage, no decimals, that selects its text on entering (B8)."""

    def __init__(self, low: float, high: float, parent=None) -> None:
        super().__init__(parent)
        self.setDecimals(0)
        self.setRange(low, high)
        self.setSingleStep(5.0)
        self.setSuffix(" %")
        self.setKeyboardTracking(False)
        self._entry = EntrySelection(self)

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        self._entry.entered()  # selected after the click, unless a key came first (B8)


class _Controls(QWidget):
    """The slider that separates the blocks (RF-8) and the opacity of the context (RF-1)."""

    def __init__(self, owner: "View3DWidget") -> None:
        super().__init__(owner)
        self._owner = owner
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(8)
        self.separation_label = QLabel(tr("Separate blocks"))
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(-100, 100)
        self.slider.setSingleStep(1)
        self.slider.setPageStep(10)
        self.slider.setMinimumWidth(160)
        self.separation = PercentBox(-100.0, 100.0)
        self.reset = QToolButton()
        self.opacity_label = QLabel(tr("Surroundings opacity"))
        self.opacity = PercentBox(0.0, 100.0)
        for w in (self.separation_label, self.slider, self.separation, self.reset):
            layout.addWidget(w)
        layout.addStretch(1)
        layout.addWidget(self.opacity_label)
        layout.addWidget(self.opacity)
        self.slider.valueChanged.connect(self._slid)
        self.separation.valueChanged.connect(self._typed)
        self.opacity.valueChanged.connect(self._opacity)

    def retranslate(self) -> None:
        self.separation_label.setText(tr("Separate blocks"))
        self.opacity_label.setText(tr("Surroundings opacity"))
        self._say_opacity()

    def _say_opacity(self) -> None:
        # RF-45: the lines of the wireframe are opaque, so this box only hides them, at 0 %
        self.opacity.setToolTip(tr("In wireframe the lines of the surroundings are opaque: only 0 % hides them")
                                if self._owner.options().wireframe else "")

    def show_options(self, options: View3DOptions) -> None:
        self._say_opacity()
        for box, value in ((self.slider, round(options.separation * 100.0)),
                           (self.separation, round(options.separation * 100.0)),
                           (self.opacity, round(options.opacity * 100.0))):
            box.blockSignals(True)
            box.setValue(value)
            box.blockSignals(False)

    def _slid(self, value: int) -> None:
        self._owner._set_option(separation=value / 100.0)

    def _typed(self, value: float) -> None:
        self._owner._set_option(separation=value / 100.0)

    def _opacity(self, value: float) -> None:
        self._owner._set_option(opacity=value / 100.0)


class View3DWidget(QWidget):
    """The 3D view with its commands, its controls and its legend (spec 015).

    Signals: ``selection_changed(key)`` on a click, empty in the void (RF-10); ``options_changed(
    View3DOptions)`` (RF-22); ``status_text(text)``, the data tip of the block under the cursor for the
    program's status bar (RF-11). Change of 2026-12-11: ``segment_selection_changed(layer, index)``
    (RF-23: the empty selection of the block or of the segment let go comes first),
    ``handle_moved(key, point)``, ``handle_released(key, point)`` and ``handle_cancelled(key)`` (RF-29,
    RF-30), as the canvas's."""

    selection_changed = Signal(str)
    options_changed = Signal(object)
    status_text = Signal(str)
    segment_selection_changed = Signal(str, int)
    handle_moved = Signal(str, object)
    handle_released = Signal(str, object)
    handle_cancelled = Signal(str)

    def __init__(self, parent=None, data: Optional[View3DData] = None,
                 options: Optional[View3DOptions] = None) -> None:
        super().__init__(parent)
        self.canvas = View3DCanvas(self)
        self.legend = ColourScaleLegend(self)
        self.legend.hide()
        self.controls = _Controls(self)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(4)
        top.addWidget(self.canvas, 1)
        top.addWidget(self.legend, 0)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(top, 1)
        layout.addWidget(self.controls, 0)
        self._actions = self._build_actions()
        self.controls.reset.setDefaultAction(self._actions["reset_separation"])
        self.canvas.setContextMenuPolicy(Qt.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(self._context_menu)
        self.canvas.selection_changed.connect(self._selected)
        self.canvas.status_text.connect(self.status_text)
        self.canvas.options_changed.connect(self._canvas_options)
        self.canvas.view_changed.connect(self._sync_actions)
        self.canvas.segment_selection_changed.connect(self._segment_selected)
        self.canvas.handle_moved.connect(self.handle_moved)
        self.canvas.handle_released.connect(self.handle_released)
        self.canvas.handle_cancelled.connect(self.handle_cancelled)
        if options is not None:
            self.canvas.set_options(options)
        self.set_data(data if data is not None else View3DData())
        _LIVE.add(self)

    # ------------------------------------------------------------ data and options

    def data(self) -> View3DData:
        return self.canvas.data()

    def set_data(self, data: View3DData, keep_cameras: bool = False) -> None:
        """Draw ``data`` and frame it (RF-6); with ``keep_cameras``, without moving any camera (RF-37)."""

        self.canvas.set_data(data, keep_cameras)
        self._sync()

    def set_camera(self, key: str, camera, remember: bool = True) -> None:
        """The camera of a panel, as the program wants it (RF-35); see :meth:`View3DCanvas.set_camera`."""

        self.canvas.set_camera(key, camera, remember)

    def options(self) -> View3DOptions:
        return self.canvas.options()

    def set_options(self, options: View3DOptions) -> None:
        """Change the options; if they change, redraw and emit ``options_changed`` (RF-22)."""

        if options == self.canvas.options():
            return
        self.canvas.set_options(options)
        self._sync()
        self.options_changed.emit(options)

    def _set_option(self, **changes) -> None:
        self.set_options(replace(self.options(), **changes))

    def _canvas_options(self, options: View3DOptions) -> None:
        self._sync()
        self.options_changed.emit(options)

    def selection(self) -> Optional[str]:
        return self.canvas.selection()

    def set_selection(self, key: Optional[str]) -> None:
        """Highlight ``key`` without emitting (the program chose it elsewhere, RF-10)."""

        self.canvas.set_selection(key)
        self._sync_actions()

    def _selected(self, key: str) -> None:
        self._sync_actions()
        self.selection_changed.emit(key)

    def segment_selection(self):
        """The segment chosen, (layer, index), or None (RF-23)."""

        return self.canvas.segment_selection()

    def set_segment_selection(self, layer, index: int = -1) -> None:
        """Highlight a segment without emitting (RF-23); it lets the chosen block go."""

        self.canvas.set_segment_selection(layer, index)
        self._sync_actions()

    def segment_at(self, pos, purpose: str = "pick"):
        """The segment under a point of the canvas, (layer, index), or None (RF-24)."""

        return self.canvas.segment_at(pos, purpose)

    def _segment_selected(self, layer: str, index: int) -> None:
        self._sync_actions()
        self.segment_selection_changed.emit(layer, index)

    def set_block_visible(self, key: str, visible: bool) -> None:
        """Show or hide one block (RF-12)."""

        hidden = set(self.options().hidden)
        hidden.discard(key) if visible else hidden.add(key)
        self._set_option(hidden=tuple(hidden))

    def set_controls_visible(self, visible: bool) -> None:
        """Show the controls under the view (by default) or leave them to the program's panel."""

        self.controls.setVisible(bool(visible))

    # ------------------------------------------------------------ commands (RF-19)

    def _build_actions(self) -> dict:
        actions = {}
        for key, view in (("view_perspective", "perspective"), ("view_plan", "plan"), ("view_front", "front"),
                          ("view_side", "side")):
            action = QAction(command_text(key), self)
            action.triggered.connect(lambda _checked=False, v=view: self.show_view(v))
            actions[key] = action
        actions["four_views"] = QAction(command_text("four_views"), self)
        actions["four_views"].setCheckable(True)
        actions["four_views"].triggered.connect(lambda checked: self._set_option(layout="quad" if checked else "single"))
        for key, option in _LAYERS:
            action = QAction(command_text(key), self)
            action.setCheckable(True)
            action.triggered.connect(lambda checked, o=option: self._set_option(**{o: checked}))
            actions[key] = action
        actions["show_rulers"].setToolTip(rulers_tip())
        actions["show_rulers"].setStatusTip(rulers_tip())
        simple = {"zoom_fit": self.zoom_fit, "zoom_fit_all": self.zoom_fit_all, "previous_view": self.previous_view, "hide_block": self.hide_selected,
                  "show_all_blocks": self.show_all_blocks, "reset_separation": self.reset_separation,
                  "copy": self.copy_to_clipboard}
        for key, slot in simple.items():
            action = QAction(command_text(key), self)
            action.triggered.connect(lambda _checked=False, s=slot: s())
            actions[key] = action
        return actions

    def actions(self) -> dict:  # noqa: D401 (Qt has actions() too; this is ours, by key)
        """The commands by key (RF-19), for the program's menus; the same as the context menu."""

        return dict(self._actions)

    def fill_menu(self, menu: QMenu) -> QMenu:
        """Put the commands in ``menu`` (the program's «View» menu, or the context menu)."""

        self._sync_actions()
        for k, group in enumerate(MENU_GROUPS):
            if k:
                menu.addSeparator()
            for key in group:
                menu.addAction(self._actions[key])
        return menu

    def context_menu(self) -> QMenu:
        return self.fill_menu(QMenu(self))

    def _context_menu(self, pos) -> None:
        key = self.canvas.key_at(pos)
        if key is not None and key != self.selection():
            # the block under the cursor is the one the menu talks about («Hide block»)
            self.canvas.set_selection(key)
            self._selected(key)
        menu = self.context_menu()
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(self.canvas.mapToGlobal(pos))  # popup, not exec: nothing waits (AGENTS.md)

    def show_view(self, view: str) -> None:
        """Plan, front, side or perspective (RF-5); from the four views, that view alone."""

        self.canvas.show_view(view)
        self._sync_actions()

    def zoom_fit(self) -> None:
        """Frame the visible blocks, and make them what the view frames from now on (RF-6, change of
        2026-12-16, RF-39)."""

        self.canvas.zoom_fit("blocks")

    def zoom_fit_all(self) -> None:
        """Frame the visible blocks with the surroundings shown and the segments drawn, and make that what
        the view frames from now on (change of 2026-12-16, RF-19, RF-39)."""

        self.canvas.zoom_fit("all")

    def previous_view(self) -> None:
        self.canvas.previous_view()

    def hide_selected(self) -> None:
        key = self.selection()
        if key is not None:
            self.set_block_visible(key, False)

    def show_all_blocks(self) -> None:
        self._set_option(hidden=())

    def reset_separation(self) -> None:
        """Every block back to its place (RF-8): no separation and no drag."""

        self.canvas.reset_drags()
        if self.options().separation != 0.0:
            self._set_option(separation=0.0)
        self._sync_actions()

    def _sync(self) -> None:
        self.controls.show_options(self.options())
        self._sync_legend()
        self._sync_actions()

    def _sync_actions(self) -> None:
        options, data = self.options(), self.data()
        self._actions["four_views"].setChecked(options.layout == "quad")
        for key, option in _LAYERS:
            action = self._actions[key]
            action.blockSignals(True)
            action.setChecked(getattr(options, option))
            action.blockSignals(False)
        # B6: what cannot be used says why
        gate(self._actions["show_context"], bool(data.surfaces), tr("There are no surroundings in this view"))
        if not data.surfaces:
            gate(self._actions["zoom_fit_all"], False, tr("There are no surroundings in this view"))
        else:
            gate(self._actions["zoom_fit_all"], options.show_context, tr("The surroundings are hidden"))
        gate(self._actions["show_segments"], bool(data.segments), tr("There are no bolts in this view"))
        gate(self._actions["show_arrows"], bool(data.arrows), tr("There are no arrows in this view"))
        # RF-45: in wireframe there are no faces to paint the contours on, and the edges are always drawn
        if data.fields and options.wireframe:
            gate(self._actions["show_fields"], False, tr("The wireframe has no faces to show the contours on"))
        else:
            gate(self._actions["show_fields"], bool(data.fields), tr("There are no contours in this view"))
        blocks = bool(self.canvas.mesh.count)
        if blocks and options.wireframe:
            gate(self._actions["show_edges"], False, tr("The wireframe always shows the edges"))
        else:
            gate(self._actions["show_edges"], blocks, tr("There are no blocks in this view"))
        gate(self._actions["wireframe"], blocks or bool(data.surfaces), tr("There are no blocks in this view"))
        gate(self._actions["show_labels"], blocks, tr("There are no blocks in this view"))
        gate(self._actions["previous_view"], len(self.canvas.history(self.canvas.active_panel())) > 0,
             tr("There is no previous view"))
        gate(self._actions["hide_block"], self.selection() is not None, tr("Click a block first"))
        gate(self._actions["show_all_blocks"], bool(options.hidden), tr("No block is hidden"))
        moved = options.separation != 0.0 or bool((self.canvas.drags() != 0.0).any())
        gate(self._actions["reset_separation"], moved, tr("The blocks are in their places"))
        movable = bool((self.canvas.mesh.directions != 0.0).any())
        self.controls.slider.setEnabled(movable)
        self.controls.separation.setEnabled(movable)
        reason = "" if movable else tr("No block has a direction to move in")
        self.controls.slider.setToolTip(reason)
        self.controls.separation.setToolTip(reason)

    def _sync_legend(self) -> None:
        fields = self.data().fields if self.options().fields_shown else ()
        if not fields:
            self.legend.hide()
            return
        item = fields[0]
        s = item.settings
        banded = s.mode != ContourMode.SMOOTH
        n = max(1, s.intervals)
        self.legend.configure(s.vmin, s.vmax, s.colour_for, title=item.title or item.name, steps=n,
                              decimals=s.decimals, scientific=s.scientific,
                              bands=s.band_colours() if banded else None,
                              labels=[s.band_label(i) for i in range(n + 1)] if banded else None)
        self.legend.show()

    def retranslate(self) -> None:
        """Say the commands and the controls in the language just chosen (RF-16)."""

        for key, action in self._actions.items():
            action.setText(command_text(key))
        self._actions["show_rulers"].setToolTip(rulers_tip())
        self._actions["show_rulers"].setStatusTip(rulers_tip())
        self.controls.retranslate()
        self._sync_actions()
        self.canvas.update()

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.type() == QEvent.LanguageChange:
            self.retranslate()
        super().changeEvent(event)

    # ------------------------------------------------------------ output (RF-13)

    def copy_to_clipboard(self):
        return self.canvas.copy_to_clipboard()

    def render_image(self, width: int, height: int, transparent: bool = False):
        return self.canvas.render_image(width, height, transparent)

    def save_image(self, path, width: int, height: int, transparent: bool = False) -> None:
        self.canvas.save_image(path, width, height, transparent)
