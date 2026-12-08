# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The chart of the editors: matplotlib inside the editor (spec 016, RF-11, RF-14, RF-18, RF-19,
RF-23; the owner's decision of 2026-12-06).

``ogr_ui.xy_chart`` opens a chart in a window of its own; an editor needs it beside its fields, so it
is redrawn as the data change (B2). The chart takes the colours of the theme each time it draws
(``canvas_bg``, ``ink``, ``grid_major``) and writes its numbers with a decimal point, as every number
of the suite, even if a program asked matplotlib for the locale. With no data it says why in the
middle (RF-19). The curves it was given are kept (:meth:`series`, :meth:`marks`): what the tests read.
"""

from __future__ import annotations

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import ScalarFormatter
from ogr_ui.themes import theme_color
from PySide6.QtCore import QEvent, Signal
from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

#: the font size of the axes, ticks and legend, in points
_FONT = 8
#: the room of the numbers and the title of the y axis, and of the x axis, in pixels
_LEFT, _BOTTOM = 70, 46


class Chart(QWidget):
    """An XY chart for an editor: curves, vertical marks and a message when there is nothing to draw."""

    #: the x under the cursor, in the units of the axis, while it moves over the axes
    cursor_moved = Signal(float)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.figure = Figure(figsize=(5.0, 3.4))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.canvas.setMinimumSize(280, 200)
        self.axes = self.figure.add_subplot(111)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)
        self._series: list[tuple[str, np.ndarray, np.ndarray, str]] = []
        self._marks: list[tuple[float, str, str]] = []
        self._labels = ("", "")
        self._message = ""
        #: how many times it has drawn (the tests see a theme change by it)
        self.draws = 0
        self.canvas.mpl_connect("motion_notify_event", self._moved)
        self.redraw()

    # ---- data
    def plot(self, series, xlabel: str = "", ylabel: str = "", marks=()) -> None:
        """Draw ``series``, [(label, xs, ys, colour)], with the axis titles and the vertical ``marks``,
        [(x, colour, label)]; the labels and titles are already translated. A series with an empty
        label has no entry in the legend."""

        self._series = [(str(label), np.asarray(xs, dtype=float), np.asarray(ys, dtype=float), colour)
                        for label, xs, ys, colour in series]
        self._marks = [(float(x), colour, str(label)) for x, colour, label in marks]
        self._labels = (xlabel, ylabel)
        self._message = ""
        self.redraw()

    def set_message(self, message: str) -> None:
        """Nothing to draw: say ``message`` in the middle (RF-19)."""

        self._series, self._marks, self._message = [], [], message
        self.redraw()

    def series(self) -> list:
        return list(self._series)

    def marks(self) -> list:
        return list(self._marks)

    def message(self) -> str:
        return self._message

    # ---- drawing
    def _margins(self) -> None:
        """Margins in pixels, the same at any size: room for the numbers and the title of each axis. A
        layout engine would find them, at tens of milliseconds a draw (spec 016: < 100 ms)."""

        width, height = max(self.canvas.width(), 1), max(self.canvas.height(), 1)
        self.figure.subplots_adjust(left=min(0.45, _LEFT / width), right=1.0 - min(0.2, 12 / width),
                                    bottom=min(0.45, _BOTTOM / height), top=1.0 - min(0.2, 10 / height))

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().resizeEvent(event)
        self._margins()

    def redraw(self) -> None:
        """Draw again what it holds, with the colours of the active theme."""

        self._margins()
        background, ink, grid = theme_color("canvas_bg"), theme_color("ink"), theme_color("grid_major")
        ax = self.axes
        ax.clear()
        self.figure.set_facecolor(background)
        ax.set_facecolor(background)
        for spine in ax.spines.values():
            spine.set_color(ink)
        ax.tick_params(colors=ink, labelsize=_FONT)
        if self._message:
            ax.set_xticks([])
            ax.set_yticks([])
            ax.text(0.5, 0.5, self._message, transform=ax.transAxes, ha="center", va="center", color=ink,
                    fontsize=_FONT + 1, wrap=True)
        else:
            labelled = False
            for label, xs, ys, colour in self._series:
                ax.plot(xs, ys, color=colour, linewidth=1.6, label=label or None)
                labelled |= bool(label)
            for x, colour, label in self._marks:
                ax.axvline(x, color=colour, linewidth=1.0, linestyle="--", label=label or None)
                labelled |= bool(label)
            ax.grid(True, color=grid, linewidth=0.6, alpha=0.7)
            ax.set_xlabel(self._labels[0], color=ink, fontsize=_FONT + 1)
            ax.set_ylabel(self._labels[1], color=ink, fontsize=_FONT + 1)
            if labelled:
                legend = ax.legend(fontsize=_FONT, facecolor=background, edgecolor=grid, framealpha=0.9)
                for text in legend.get_texts():
                    text.set_color(ink)
            # the numbers with a decimal point, even if a program asked matplotlib for the locale
            for axis in (ax.xaxis, ax.yaxis):
                formatter = axis.get_major_formatter()
                if isinstance(formatter, ScalarFormatter):
                    formatter.set_useLocale(False)
        self.canvas.draw()
        self.draws += 1

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().changeEvent(event)
        if event.type() in (QEvent.PaletteChange, QEvent.StyleChange):
            self.redraw()

    def _moved(self, event) -> None:
        if event.inaxes is self.axes and event.xdata is not None and not self._message:
            self.cursor_moved.emit(float(event.xdata))
