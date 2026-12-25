# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The canvas of the stereonet: it paints the scene, its legend and its labels with ``QPainter``,
and reads the mouse and the keyboard (spec 014).

One function, :meth:`StereonetCanvas.render`, paints into any device: the screen, a PNG, an SVG, the
clipboard (RF-15). Colours are read from the theme of OGR-GUI when painting (RF-16); texts go through
``tr()`` (RF-17). The disc of radius R px centred at (cx, cy) shows the unit disc of spec 003 with
North up: a point (x, y) of the disc is the pixel (cx + R x, cy − R y).
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass
from typing import Optional

import numpy as np
import shiboken6
from ogr_ui.i18n import on_language_changed, tr
from ogr_ui.themes import current_theme, theme_color
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QTransform,
)
from PySide6.QtWidgets import QWidget

from ogr_coreblock.orientation import border_point, plane_normal

from ..colours import state_colour
from .model import StereonetData, StereonetOptions
from .scene import (
    Scene,
    build_scene,
    line_label,
    place_labels,
    plane_from_pole_point,
    plane_label,
    plane_through_point,
    snap,
    status_text,
)

#: how close the cursor must be to an element to take it, in px (Fitts)
HIT_TOLERANCE = 6.0
#: how far the mouse moves before a press is a drag and not a click, in px
CLICK_SLOP = 3.0
SYMBOL_SIZE = 7.0
TICK = 6.0
#: how far the background goes around the letters of a label, in pixels (spec 014, change of 2026-12-18)
HALO = 2.5
#: the net keeps at least this share of the shorter side of the canvas when it makes room for the legend
NET_SHARE = 0.6
_STYLES = {"solid": Qt.SolidLine, "dash": Qt.DashLine, "dot": Qt.DotLine, "dashdot": Qt.DashDotLine}
_LIVE: "weakref.WeakSet" = weakref.WeakSet()


def _retranslate_all(_language: str) -> None:
    # OGR-GUI stops at the first listener that fails: a widget whose Qt side is gone (closed and
    # deleted while Python still holds it) is dropped here, and does not stop the others
    for widget in list(_LIVE):
        if not shiboken6.isValid(widget):
            _LIVE.discard(widget)
            continue
        widget.retranslate()


# one listener for every canvas alive, so a closed canvas leaves no listener behind (rule 5)
on_language_changed(_retranslate_all)


@dataclass
class Layout:
    """Where things go in a rectangle: the disc (centre and radius in px), the square of the net
    with its letters, and the legend (None when it is off or has no room)."""

    centre: QPointF
    radius: float
    net_rect: QRectF
    legend_rect: Optional[QRectF]
    legend_fits: bool


def _colour(text: Optional[str], fallback: QColor) -> QColor:
    colour = QColor(text) if text else QColor()
    return colour if colour.isValid() else QColor(fallback)


def _paths(curves_px: np.ndarray) -> list:
    """One ``QPainterPath`` per curve of an array (N, M, 2) in pixels, its pieces split at NaN."""

    paths = []
    for curve in curves_px:
        path = QPainterPath()
        finite = np.isfinite(curve[:, 0]) & np.isfinite(curve[:, 1])
        drawing = False
        for (x, y), ok in zip(curve.tolist(), finite.tolist()):
            if not ok:
                drawing = False
            elif drawing:
                path.lineTo(x, y)
            else:
                path.moveTo(x, y)
                drawing = True
        paths.append(path)
    return paths


def _segment_distance(point: np.ndarray, curve: np.ndarray) -> float:
    """The distance in px from ``point`` to a polyline with NaN gaps."""

    a, b = curve[:-1], curve[1:]
    ok = np.isfinite(a).all(axis=1) & np.isfinite(b).all(axis=1)
    if not ok.any():
        return np.inf
    a, b = a[ok], b[ok]
    ab = b - a
    length = np.einsum("ij,ij->i", ab, ab)
    t = np.clip(np.einsum("ij,ij->i", point - a, ab) / np.where(length > 0.0, length, 1.0), 0.0, 1.0)
    nearest = a + t[:, None] * ab
    return float(np.min(np.hypot(*(nearest - point).T)))


def draw_symbol(painter: QPainter, kind: str, x: float, y: float, size: float) -> None:
    """A symbol of the list of the model centred at (x, y), with the painter's pen and brush."""

    h = size / 2.0
    if kind == "square":
        painter.drawRect(QRectF(x - h, y - h, size, size))
    elif kind == "circle":
        painter.drawEllipse(QPointF(x, y), h, h)
    elif kind == "triangle":  # pointing down, like the reference legends of intersections
        painter.drawPolygon(QPolygonF([QPointF(x - h, y - h * 0.8), QPointF(x + h, y - h * 0.8), QPointF(x, y + h)]))
    elif kind == "diamond":
        painter.drawPolygon(QPolygonF([QPointF(x, y - h), QPointF(x + h, y), QPointF(x, y + h), QPointF(x - h, y)]))
    elif kind == "cross":
        painter.drawLine(QPointF(x - h, y - h), QPointF(x + h, y + h))
        painter.drawLine(QPointF(x - h, y + h), QPointF(x + h, y - h))
    else:  # plus
        painter.drawLine(QPointF(x - h, y), QPointF(x + h, y))
        painter.drawLine(QPointF(x, y - h), QPointF(x, y + h))


def ring_radius(size: float) -> float:
    """The radius of the ring of a failure round a symbol of ``size`` px: 3 px beyond its sides, and beyond
    the corners of a square (change of 2026-12-25, RF-24)."""

    return max(size / 2.0 + 3.0, size / np.sqrt(2.0) + 1.5)


class StereonetCanvas(QWidget):
    """The net itself (RF-1 to RF-6, RF-10, RF-11, RF-13 to RF-16, RF-21)."""

    #: (key, dip, dip direction) at each step of a drag, and when Escape puts it back (RF-11, RF-13)
    plane_moving = Signal(str, float, float)
    #: (key, dip, dip direction) when a drag ends with another orientation (RF-11)
    plane_edited = Signal(str, float, float)
    #: the key of the element clicked (RF-14)
    item_clicked = Signal(str)
    #: the text for the program's status bar, empty when the cursor leaves the net (RF-10)
    status_text = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._data = StereonetData()
        self._options = StereonetOptions()
        self._scene: Optional[Scene] = None
        self._cache: dict = {}
        self._legend_offset = QPointF(0.0, 0.0)
        self._drag: Optional[dict] = None
        self._press: Optional[tuple] = None
        self._legend_drag: Optional[tuple] = None
        self._last_status = ""
        #: how many times the theme or the palette told the canvas to repaint (RF-16, for the tests)
        self.theme_repaints = 0
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setMinimumSize(160, 160)
        _LIVE.add(self)

    # ------------------------------------------------------------ data and options

    def data(self) -> StereonetData:
        return self._data

    def set_data(self, data: StereonetData) -> None:
        """Draw ``data`` (RF-2 to RF-6). A drag in progress ends without its edit."""

        self._drag = None
        self._data = data
        self._rebuild()

    def options(self) -> StereonetOptions:
        return self._options

    def set_options(self, options: StereonetOptions) -> None:
        self._options = options
        self._rebuild()

    def scene(self) -> Scene:
        if self._scene is None:
            self._scene = build_scene(self._data, self._options)
        return self._scene

    def _rebuild(self, keep: bool = False) -> None:
        self._scene = build_scene(self._data, self._options, previous=self._scene if keep else None)
        self.update()

    def failures_shown(self) -> bool:
        """Failures are highlighted only when the program computed them and the option is on (RF-5,
        RF-19)."""

        return self._options.show_failures and self._data.failures_computed

    def retranslate(self) -> None:
        self.update()

    # ------------------------------------------------------------ layout and transform

    def _fonts(self, device) -> tuple:
        font = QFont(self.font())
        bold = QFont(font)
        bold.setBold(True)
        return font, bold, QFontMetricsF(font, device), QFontMetricsF(bold, device)

    def layout_in(self, rect: QRectF, device=None) -> Layout:
        """Where the net and the legend go in ``rect`` (RF-6): the legend beside the net, on the right
        or below, whichever leaves the larger net, as long as the net keeps 60 % of the shorter side;
        else no legend. The user's offset moves the legend, kept inside ``rect``."""

        device = device or self
        _font, _bold, fm, _bm = self._fonts(device)
        margin = fm.height() + TICK + 8.0
        # a strip at the bottom for the caption of the projection (RF-1), so it never covers the net
        w, h = rect.width(), rect.height() - (fm.height() + 6.0)
        legend = None
        fits = True
        side, origin = min(w, h), None
        if self._options.legend and not self._data.is_empty():
            lw, lh = self.legend_size(device)
            gap = 8.0
            # each side only if the legend fits there whole
            right = min(w - lw - gap, h) if lh <= h else 0.0
            below = min(w, h - lh - gap) if lw <= w else 0.0
            floor = NET_SHARE * min(w, h)
            if max(right, below) >= floor:
                if right >= below:
                    side = right
                    origin = QPointF(rect.left(), rect.top() + (h - side) / 2.0)
                    legend = QRectF(rect.left() + side + gap, origin.y(), lw, lh)
                else:
                    side = below
                    origin = QPointF(rect.left() + (w - side) / 2.0, rect.top())
                    legend = QRectF(origin.x(), rect.top() + side + gap, lw, lh)
                legend.translate(self._legend_offset)
                legend.moveLeft(min(max(legend.left(), rect.left()), rect.right() - legend.width()))
                legend.moveTop(min(max(legend.top(), rect.top()), rect.bottom() - legend.height()))
            else:
                fits = False
        if origin is None:
            origin = QPointF(rect.left() + (w - side) / 2.0, rect.top() + (h - side) / 2.0)
        net_rect = QRectF(origin.x(), origin.y(), side, side)
        radius = max(side / 2.0 - margin, 10.0)
        return Layout(net_rect.center(), radius, net_rect, legend, fits)

    def current_layout(self) -> Layout:
        return self.layout_in(QRectF(self.rect()))

    @staticmethod
    def to_pixels(points, layout: Layout) -> np.ndarray:
        """Points of the unit disc (..., 2) to pixels: (cx + R x, cy − R y)."""

        p = np.asarray(points, dtype=float)
        out = np.empty_like(p)
        out[..., 0] = layout.centre.x() + layout.radius * p[..., 0]
        out[..., 1] = layout.centre.y() - layout.radius * p[..., 1]
        return out

    @staticmethod
    def to_disc(pixels, layout: Layout) -> np.ndarray:
        """The inverse of :meth:`to_pixels`."""

        p = np.asarray(pixels, dtype=float)
        out = np.empty_like(p)
        out[..., 0] = (p[..., 0] - layout.centre.x()) / layout.radius
        out[..., 1] = (layout.centre.y() - p[..., 1]) / layout.radius
        return out

    def _pixels(self, name: str, array, layout: Layout, kind: str = "array"):
        """The pixels (or paths, or polygon) of a part of the scene, kept while the part and the
        layout do not change («Rendimiento»)."""

        key = (name, id(array), layout.centre.x(), layout.centre.y(), layout.radius, kind)
        hit = self._cache.get(name)
        if hit is not None and hit[0] == key and hit[1] is array:
            return hit[2]
        pixels = self.to_pixels(array, layout)
        if kind == "paths":
            value = _paths(pixels)
        elif kind == "polygon":
            value = QPolygonF([QPointF(x, y) for x, y in pixels.tolist()])
        else:
            value = pixels
        self._cache[name] = (key, array, value)
        return value

    # ------------------------------------------------------------ legend (RF-6)

    def legend_rows(self) -> dict:
        """What the legend says: the planes (name, colour, failures, dip, dip direction), the sets
        and the symbols in use (kind, text, size in px), as the net draws them (RF-23)."""

        data, options = self._data, self._options
        planes = [(p.name, p.colour, p.style, list(p.failures), p.dip, p.dip_direction) for p in data.planes]
        families = [(f.name, f.colour) for f in data.families]
        symbols = []
        if data.planes and options.show_poles and any(p.show_pole for p in data.planes):
            symbols.append((options.pole_symbol, tr("Pole"), options.pole_size))
        if data.intersections and options.show_intersections:
            for kind in dict.fromkeys(self.intersection_symbol(i) for i in data.intersections):
                symbols.append((kind, tr("Intersection"), options.intersection_size))
        for kind in dict.fromkeys(ln.symbol for ln in data.lines):
            symbols.append((kind, tr("Line"), SYMBOL_SIZE))
        failed = any(p.failed for p in data.planes) or any(i.failed for i in data.intersections) \
            or any(ln.failed for ln in data.lines)
        if failed and self.failures_shown():
            symbols.append(("ring", tr("Failure"), SYMBOL_SIZE))
        return {"planes": planes, "families": families, "symbols": symbols}

    def intersection_symbol(self, item) -> str:
        """The symbol an intersection is drawn with: that of the options if they choose one, or its own
        (change of 2026-12-25, RF-23)."""

        return self._options.intersection_symbol or item.symbol

    @staticmethod
    def _symbol_room(rows: dict, line: float) -> tuple:
        """(width of the column of the symbols, height of each of their rows) in the legend: those of
        always, wider and taller only for a symbol that does not fit (RF-24)."""

        sizes = [size for _kind, _text, size in rows["symbols"]]
        return max([12.0, *sizes]), [max(line, size + 4.0) for size in sizes]

    def _legend_columns(self) -> list:
        rows = self.legend_rows()
        columns = [tr("Name"), tr("Colour")]
        if any(r[3] for r in rows["planes"]):
            columns.append(tr("Failures"))
        return columns + [tr("Dip (°)"), tr("Dip direction (°)")]

    def _legend_table(self, fm: QFontMetricsF, bm: QFontMetricsF) -> tuple:
        """The column widths and the row height of the table of planes."""

        from .scene import angle_text

        rows = self.legend_rows()
        header = self._legend_columns()
        with_failures = tr("Failures") in header
        widths = [bm.horizontalAdvance(h) + 12.0 for h in header]
        for name, _colour, _style, failures, dip, dd in rows["planes"]:
            cells = [name, ""]
            if with_failures:
                cells.append(max(failures, key=fm.horizontalAdvance) if failures else "")
            cells += [angle_text(dip), angle_text(dd % 360.0)]
            for k, cell in enumerate(cells):
                widths[k] = max(widths[k], fm.horizontalAdvance(cell) + 12.0)
        return header, widths, fm.height() + 4.0

    def legend_size(self, device=None) -> tuple:
        """(width, height) of the legend in px for ``device``."""

        _font, _bold, fm, bm = self._fonts(device or self)
        rows = self.legend_rows()
        pad, line = 8.0, fm.height() + 4.0
        width, height = 0.0, pad
        if rows["planes"]:
            header, widths, row = self._legend_table(fm, bm)
            width = max(width, sum(widths))
            height += bm.height() + 4.0 + row
            for plane in rows["planes"]:
                height += row * max(1, len(plane[3]))
        column, heights = self._symbol_room(rows, line)
        sections = ((tr("Joint sets"), [name for name, _colour in rows["families"]], 12.0,
                     [line] * len(rows["families"])),
                    (tr("Symbols"), [text for _kind, text, _size in rows["symbols"]], column, heights))
        for title, texts, mark, lines in sections:
            if texts:
                height += bm.height() + 6.0
                width = max(width, bm.horizontalAdvance(title),
                            *(mark + 18.0 + fm.horizontalAdvance(t) for t in texts))
                height += sum(lines)
        return width + 2.0 * pad, height + pad

    def _draw_legend(self, painter: QPainter, rect: QRectF, ink: QColor, background: QColor, failure: QColor) -> None:
        from .scene import angle_text

        font, bold, fm, bm = self._fonts(painter.device())
        rows = self.legend_rows()
        painter.save()
        painter.setPen(QPen(ink, 1.0))
        painter.setBrush(background)
        painter.drawRect(rect)
        painter.setBrush(Qt.NoBrush)  # the swatches keep their colour under their border
        pad = 8.0
        x0, y = rect.left() + pad, rect.top() + pad
        line = fm.height() + 4.0

        def title(text):
            nonlocal y
            painter.setFont(bold)
            painter.setPen(ink)
            painter.drawText(QRectF(rect.left(), y, rect.width(), bm.height()), Qt.AlignHCenter, text)
            y += bm.height() + 4.0

        if rows["planes"]:
            header, widths, row = self._legend_table(fm, bm)
            with_failures = tr("Failures") in header
            title(tr("Planes"))
            x = x0
            for text, w in zip(header, widths):
                painter.drawText(QRectF(x, y, w, row), Qt.AlignCenter, text)
                x += w
            y += row
            painter.setFont(font)
            for name, colour, style, failures, dip, dd in rows["planes"]:
                lines = max(1, len(failures))
                x = x0
                painter.setPen(ink)
                painter.drawText(QRectF(x, y, widths[0], row), Qt.AlignCenter, name)
                x += widths[0]
                swatch = QRectF(x + widths[1] / 2.0 - 6.0, y + row / 2.0 - 6.0, 12.0, 12.0)
                painter.fillRect(swatch, _colour(colour, ink))
                painter.drawRect(swatch)
                x += widths[1]
                if with_failures:
                    for k, text in enumerate(failures):
                        painter.drawText(QRectF(x, y + k * row, widths[2], row), Qt.AlignCenter, text)
                    x += widths[2]
                painter.drawText(QRectF(x, y, widths[-2], row), Qt.AlignCenter, angle_text(dip))
                x += widths[-2]
                painter.drawText(QRectF(x, y, widths[-1], row), Qt.AlignCenter, angle_text(dd % 360.0))
                y += row * lines
        if rows["families"]:
            y += 2.0
            title(tr("Joint sets"))
            painter.setFont(font)
            for name, colour in rows["families"]:
                swatch = QRectF(x0, y + line / 2.0 - 6.0, 12.0, 12.0)
                painter.fillRect(swatch, _colour(colour, ink))
                painter.setPen(ink)
                painter.drawRect(swatch)
                painter.drawText(QRectF(x0 + 22.0, y, rect.width(), line), Qt.AlignVCenter | Qt.AlignLeft, name)
                y += line
        if rows["symbols"]:
            y += 2.0
            title(tr("Symbols"))
            painter.setFont(font)
            column, heights = self._symbol_room(rows, line)
            for (kind, text, size), row in zip(rows["symbols"], heights):
                cx, cy = x0 + column / 2.0, y + row / 2.0
                if kind == "ring":
                    painter.setPen(QPen(failure, 2.0))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawEllipse(QPointF(cx, cy), ring_radius(size), ring_radius(size))
                else:
                    painter.setPen(QPen(ink, 1.2))
                    painter.setBrush(background)
                    draw_symbol(painter, kind, cx, cy, size)
                    painter.setBrush(Qt.NoBrush)
                painter.setPen(ink)
                painter.drawText(QRectF(x0 + column + 10.0, y, rect.width(), row), Qt.AlignVCenter | Qt.AlignLeft,
                                 text)
                y += row
        painter.restore()

    # ------------------------------------------------------------ painting

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt API)
        painter = QPainter(self)
        try:
            self.render_into(painter, QRectF(self.rect()))
        finally:
            painter.end()

    def render_into(self, painter: QPainter, rect: QRectF) -> None:
        """Paint the whole net with its legend into ``rect`` of ``painter``'s device (RF-1 to RF-6,
        RF-15, RF-16, RF-21)."""

        theme = current_theme()
        background = QColor(theme_color("canvas_bg", theme))
        ink = QColor(theme_color("ink", theme))
        muted = QColor(theme_color("muted", theme))
        grid_colour = QColor(theme_color("grid_minor", theme))
        failure = QColor(state_colour("failure", theme))
        layout = self.layout_in(rect, painter.device())
        scene = self.scene()
        options, data = self._options, self._data
        font, _bold, fm, _bm = self._fonts(painter.device())
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setFont(font)
        painter.fillRect(rect, background)
        cx, cy, r = layout.centre.x(), layout.centre.y(), layout.radius
        painter.setClipRect(rect)

        if scene.grid is not None:
            painter.setPen(QPen(grid_colour, 0.8))
            for path in self._pixels("grid", scene.grid, layout, "paths"):
                painter.drawPath(path)
        for path, cone in zip(self._pixels("cones", scene.cone_curves, layout, "paths"), data.cones):
            painter.setPen(QPen(_colour(cone.colour, ink), 1.2, _STYLES[cone.style]))
            painter.drawPath(path)
        for points, cloud in zip(scene.cloud_points, data.clouds):
            if len(points):
                painter.setPen(QPen(_colour(cloud.colour, muted), 2.0))
                painter.drawPoints(self._pixels(("cloud", cloud.key), points, layout, "polygon"))

        show_failures = self.failures_shown()
        plane_paths = self._pixels("planes", scene.plane_curves, layout, "paths")
        anchors = self.to_pixels(scene.anchors, layout)
        if options.show_planes:
            for k, (path, plane) in enumerate(zip(plane_paths, data.planes)):
                colour = _colour(plane.colour, ink)
                width = 3.0 if show_failures and plane.failed else 1.5
                painter.setPen(QPen(colour, width, _STYLES[plane.style]))
                painter.setBrush(Qt.NoBrush)
                painter.drawPath(path)
                ax, ay = anchors[k]
                tx, ty = scene.ticks[k]
                painter.setPen(QPen(colour, 1.5))
                painter.drawLine(QPointF(ax, ay), QPointF(ax + TICK * tx, ay - TICK * ty))
                if show_failures and plane.failed:
                    self._ring(painter, failure, ax, ay)

        traces = self.to_pixels(scene.line_traces, layout)
        for trace, line in zip(traces, data.lines):
            if np.isfinite(trace).all():
                painter.setPen(QPen(_colour(line.colour, ink), 1.0, Qt.DashDotLine))
                painter.drawLine(QPointF(*trace[0]), QPointF(*trace[1]))

        if options.show_poles:
            poles = self.to_pixels(scene.poles, layout)
            for k, plane in enumerate(data.planes):
                if plane.show_pole:
                    fill = _colour(scene.pole_fills[k], ink)
                    # a cross has no inside to fill with the colour of the set: its strokes take it (RF-23)
                    border = fill if options.pole_symbol in ("cross", "plus") else _colour(plane.colour, ink)
                    self._point(painter, options.pole_symbol, poles[k], border, fill,
                                show_failures and plane.failed, failure, options.pole_size)
        if options.show_intersections:
            crossing = self.to_pixels(scene.intersection_points, layout)
            for k, item in enumerate(data.intersections):
                colour = _colour(item.colour, ink)
                self._point(painter, self.intersection_symbol(item), crossing[k], colour, colour,
                            show_failures and item.failed, failure, options.intersection_size)
        points = self.to_pixels(scene.line_points, layout)
        for k, line in enumerate(data.lines):
            colour = _colour(line.colour, ink)
            self._point(painter, line.symbol, points[k], colour, colour, show_failures and line.failed, failure)

        # the border, its ticks every 10° (longer every 90°) and the letters (RF-1)
        painter.setPen(QPen(ink, 1.5))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(layout.centre, r, r)
        azimuths = np.arange(0.0, 360.0, 10.0)
        border = border_point(azimuths).point
        for (bx, by), azimuth in zip(border.tolist(), azimuths.tolist()):
            length = TICK + 3.0 if azimuth % 90.0 == 0.0 else TICK - 1.0
            painter.drawLine(QPointF(cx + r * bx, cy - r * by), QPointF(cx + (r + length) * bx, cy - (r + length) * by))
        obstacles = []
        painter.setPen(ink)
        for text, (bx, by) in zip((tr("N"), tr("E"), tr("S"), tr("W")), ((0, 1), (1, 0), (0, -1), (-1, 0))):
            w, h = fm.horizontalAdvance(text) + 2.0, fm.height()
            reach = r + TICK + 5.0
            x = cx + reach * bx + (0.0 if bx > 0 else (-w if bx < 0 else -w / 2.0))
            y = cy - reach * by + (-h if by > 0 else (0.0 if by < 0 else -h / 2.0))
            box = QRectF(x, y, w, h)
            painter.drawText(box, Qt.AlignCenter, text)
            obstacles.append((box.x(), box.y(), box.width(), box.height()))
        caption = f"{tr('Equal angle') if options.method == 'equal_angle' else tr('Equal area')}  ·  " \
                  f"{tr('Lower hemisphere') if options.hemisphere == 'lower' else tr('Upper hemisphere')}"
        painter.setPen(muted)
        box = QRectF(rect.left() + 4.0, rect.bottom() - fm.height() - 4.0, fm.horizontalAdvance(caption) + 4.0, fm.height())
        painter.drawText(box, Qt.AlignLeft | Qt.AlignVCenter, caption)
        obstacles.append((box.x(), box.y(), box.width(), box.height()))
        if layout.legend_rect is not None:
            lr = layout.legend_rect
            obstacles.append((lr.x(), lr.y(), lr.width(), lr.height()))

        # the symbols drawn are obstacles too: a label never covers a pole or an intersection
        drawn = [(points, SYMBOL_SIZE)]
        if options.show_poles:
            drawn.append((self.to_pixels(scene.poles, layout)[[p.show_pole for p in data.planes]], options.pole_size))
        if options.show_intersections:
            drawn.append((self.to_pixels(scene.intersection_points, layout), options.intersection_size))
        for where, size in drawn:
            half = size / 2.0 + 1.0  # at 7 px, less than the gap of a label to its anchor: it sits beside its own
            for x, y in where.tolist():
                if np.isfinite(x) and np.isfinite(y):
                    obstacles.append((x - half, y - half, 2.0 * half, 2.0 * half))
        self._draw_labels(painter, layout, rect, anchors, points, obstacles, fm, ink, background)

        if data.is_empty():  # RF-21
            painter.setPen(muted)
            painter.drawText(QRectF(cx - r, cy - fm.height(), 2.0 * r, 2.0 * fm.height()), Qt.AlignCenter,
                             tr("Add joints to see them here"))
        if layout.legend_rect is not None:
            self._draw_legend(painter, layout.legend_rect, ink, background, failure)
        painter.restore()

    def _ring(self, painter: QPainter, failure: QColor, x: float, y: float, size: float = SYMBOL_SIZE) -> None:
        painter.setPen(QPen(failure, 2.0))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(x, y), ring_radius(size), ring_radius(size))

    def _point(self, painter, kind, xy, border: QColor, fill: QColor, failed: bool, failure: QColor,
               size: float = SYMBOL_SIZE) -> None:
        x, y = xy
        if not (np.isfinite(x) and np.isfinite(y)):
            return
        painter.setPen(QPen(border, 1.5))
        painter.setBrush(QBrush(failure if failed else fill))
        draw_symbol(painter, kind, x, y, size)
        if failed:  # never the colour alone (B4): a ring too
            self._ring(painter, failure, x, y, size)

    def _largest_symbol(self) -> float:
        """The size of the largest symbol the net draws now, in px (RF-24)."""

        o = self._options
        return max(SYMBOL_SIZE, o.pole_size if o.show_poles else 0.0,
                   o.intersection_size if o.show_intersections else 0.0)

    def label_places(self, layout: Layout, rect: QRectF, anchors, points, obstacles, fm) -> list:
        """(text, colour, rect) of each label that fits: the planes' then the named lines' (RF-2, RF-3)."""

        texts, shorts, colours, where = [], [], [], []
        if self._options.show_planes:
            for k, plane in enumerate(self._data.planes):
                texts.append(plane_label(plane))
                shorts.append(plane.name or plane_label(plane))
                colours.append(plane.colour)
                where.append(anchors[k])
        for k, line in enumerate(self._data.lines):
            text = line_label(line)
            if text:
                texts.append(text)
                shorts.append(line.name)
                colours.append(line.colour)
                where.append(points[k])
        if not texts:
            return []
        size = [(fm.horizontalAdvance(t) + 2.0, fm.height()) for t in texts]
        short = [(fm.horizontalAdvance(t) + 2.0, fm.height()) for t in shorts]
        area = (rect.left(), rect.top(), rect.width(), rect.height())
        placed = place_labels(np.array(where), size, short, (layout.centre.x(), layout.centre.y()), area, obstacles,
                              gap=SYMBOL_SIZE / 2.0 + 3.0, far_gap=self._largest_symbol() / 2.0 + 3.0)
        out = []
        for found, text, short_text, colour in zip(placed, texts, shorts, colours):
            if found is not None:
                out.append((text if found[0] == "full" else short_text, colour, QRectF(*found[1])))
        return out

    def _draw_labels(self, painter, layout, rect, anchors, points, obstacles, fm, ink, background) -> None:
        # spec 014, change of 2026-12-18 (RF-22): a halo of the background round the letters, so that a label
        # reads where a great circle crosses it, and the circle is still seen beside it. The outline of the
        # text comes from a path at the resolution Qt takes by default, scaled to the device's (the PNG and
        # the SVG are not drawn at the screen's)
        font = painter.font()
        plain = QFontMetricsF(font)
        halo = QPen(background, 2.0 * HALO, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        for text, colour, box in self.label_places(layout, rect, anchors, points, obstacles, fm):
            width = fm.horizontalAdvance(text)
            # on a whole pixel: Qt puts the text there anyway, and the outline must be where the letters are
            origin = QPointF(round(box.center().x() - width / 2.0),
                             round(box.center().y() - fm.height() / 2.0 + fm.ascent()))
            outline = QPainterPath()
            outline.addText(0.0, 0.0, font, text)
            scale = width / plain.horizontalAdvance(text) if plain.horizontalAdvance(text) > 0.0 else 1.0
            painter.strokePath(QTransform().translate(origin.x(), origin.y()).scale(scale, scale).map(outline), halo)
            painter.setPen(_colour(colour, ink))
            painter.drawText(origin, text)

    # ------------------------------------------------------------ the element under the cursor

    def hit(self, pos: QPointF) -> Optional[tuple]:
        """(kind, key) of what is at ``pos``: ``("legend", "")``, ``("pole", plane)``,
        ``("intersection", key)``, ``("line", key)`` or ``("plane", plane)``; None if nothing."""

        layout = self.current_layout()
        if layout.legend_rect is not None and layout.legend_rect.contains(pos):
            return ("legend", "")
        scene, options, data = self.scene(), self._options, self._data
        p = np.array([pos.x(), pos.y()])
        best = None

        def consider(points, kinds, size):
            nonlocal best
            if len(points) == 0:
                return
            away = self.to_pixels(points, layout) - p
            distance = np.hypot(*away.T)
            # within reach of its centre, or anywhere in the box of a symbol larger than that (RF-24)
            inside = (distance <= HIT_TOLERANCE) | (np.abs(away).max(axis=1) <= size / 2.0)
            distance = np.where(np.isfinite(distance) & inside, distance, np.inf)
            k = int(np.argmin(distance))
            if np.isfinite(distance[k]) and (best is None or distance[k] < best[0]) and kinds[k] is not None:
                best = (float(distance[k]), kinds[k])

        if options.show_poles:
            consider(scene.poles, [("pole", pl.key) if pl.show_pole else None for pl in data.planes],
                     options.pole_size)
        if options.show_intersections:
            consider(scene.intersection_points, [("intersection", i.key) for i in data.intersections],
                     options.intersection_size)
        consider(scene.line_points, [("line", ln.key) for ln in data.lines], SYMBOL_SIZE)
        if best is not None:
            return best[1]
        if options.show_planes and len(scene.plane_curves):
            curves = self.to_pixels(scene.plane_curves, layout)
            distances = [_segment_distance(p, c) for c in curves]
            k = int(np.argmin(distances))
            if distances[k] <= HIT_TOLERANCE:
                return ("plane", data.planes[k].key)
        return None

    def _name_of(self, hit: Optional[tuple]) -> Optional[str]:
        if hit is None or hit[0] == "legend":
            return None
        item = self._data.item(hit[1])
        if hit[0] in ("pole", "plane"):
            return plane_label(item)
        if hit[0] == "line":
            return line_label(item) or None
        return item.name or None

    def _emit_status(self, text: str) -> None:
        if text != self._last_status:
            self._last_status = text
            self.status_text.emit(text)

    # ------------------------------------------------------------ mouse and keyboard (RF-10, RF-11, RF-13, RF-14)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.button() != Qt.LeftButton:
            super().mousePressEvent(event)
            return
        pos = event.position()
        hit = self.hit(pos)
        self._press = (QPointF(pos), hit)
        if hit is not None and hit[0] == "legend":
            self._legend_drag = (QPointF(pos), QPointF(self._legend_offset))
        elif hit is not None and hit[0] in ("pole", "plane"):
            plane = self._data.plane(hit[1])
            if plane.editable:
                self._drag = dict(key=plane.key, part=hit[0], original=(plane.dip, plane.dip_direction),
                                  normal=plane_normal(plane.dip, plane.dip_direction).vector[0], moved=False)
                self.setFocus(Qt.MouseFocusReason)
        event.accept()

    def _moved(self, pos: QPointF) -> bool:
        if self._press is None:
            return False
        start = self._press[0]
        return abs(pos.x() - start.x()) + abs(pos.y() - start.y()) > CLICK_SLOP

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (Qt API)
        pos = event.position()
        if self._legend_drag is not None:
            start, offset = self._legend_drag
            self._legend_offset = offset + (pos - start)
            self.update()
            return
        if self._drag is not None:
            if self._drag["moved"] or self._moved(pos):
                self._drag["moved"] = True
                free = bool(event.modifiers() & Qt.ControlModifier)
                self.drag_to(pos, free)
            return
        hit = self.hit(pos)
        if hit is not None and hit[0] in ("pole", "plane") and self._data.plane(hit[1]).editable:
            self.setCursor(Qt.OpenHandCursor)
        elif hit is not None and hit[0] == "legend":
            self.setCursor(Qt.SizeAllCursor)
        else:
            self.unsetCursor()
        layout = self.current_layout()
        point = self.to_disc([pos.x(), pos.y()], layout)
        self._emit_status(status_text(point, self._options.method, self._options.hemisphere, self._name_of(hit)))

    def drag_to(self, pos: QPointF, free: bool = False) -> None:
        """One step of the drag in progress to ``pos`` (RF-11): the plane of the pole there, or the
        plane turned the least to hold the line there; to the degree unless ``free``."""

        drag = self._drag
        point = self.to_disc([pos.x(), pos.y()], self.current_layout())
        o = self._options
        if drag["part"] == "pole":
            found = plane_from_pole_point(point, o.method, o.hemisphere)
        else:
            found = plane_through_point(drag["normal"], point, o.method, o.hemisphere)
        if found is None:
            return
        dip, dd = snap(*found, free=free)
        plane = self._data.plane(drag["key"])
        if (dip, dd) != (plane.dip, plane.dip_direction):
            self._set_plane(drag["key"], dip, dd)
            self.plane_moving.emit(drag["key"], dip, dd)
        self._emit_status(plane_label(self._data.plane(drag["key"])))

    def _set_plane(self, key: str, dip: float, dip_direction: float) -> None:
        self._data = self._data.with_plane(key, dip, dip_direction)
        self._rebuild(keep=True)

    def edit_plane(self, key: str, dip: float, dip_direction: float) -> None:
        """Set the orientation of one plane, as a field does (RF-12); no signal."""

        self._set_plane(key, dip, dip_direction)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.button() != Qt.LeftButton:
            super().mouseReleaseEvent(event)
            return
        moved = self._moved(event.position())
        press, self._press = self._press, None
        if self._legend_drag is not None:
            self._legend_drag = None
            return
        drag, self._drag = self._drag, None
        if drag is not None and drag["moved"]:
            plane = self._data.plane(drag["key"])
            if (plane.dip, plane.dip_direction) != drag["original"]:
                self.plane_edited.emit(plane.key, plane.dip, plane.dip_direction)
            return
        if press is not None and press[1] is not None and press[1][0] != "legend" and not moved                 and (drag is None or not drag["moved"]):
            self.item_clicked.emit(press[1][1])

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.key() == Qt.Key_Escape and self._drag is not None:
            drag, self._drag = self._drag, None
            self._press = None
            dip, dd = drag["original"]
            if drag["moved"]:
                self._set_plane(drag["key"], dip, dd)
                self.plane_moving.emit(drag["key"], dip, dd)
            self._emit_status("")
            event.accept()  # only the drag: the dialog around stays open (RF-13, B8)
            return
        super().keyPressEvent(event)  # ignored: Escape reaches the dialog as always

    def leaveEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self._emit_status("")
        super().leaveEvent(event)

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if event.type() in (QEvent.PaletteChange, QEvent.StyleChange, QEvent.ApplicationPaletteChange):
            self.theme_repaints += 1  # RF-16: the colours are read when painting
            self.update()
        super().changeEvent(event)

    # ------------------------------------------------------------ output (RF-15)

    def render_image(self, width: int, height: int, dpi: float = 96.0) -> QImage:
        """The net with its legend as an image of ``width`` × ``height`` px at ``dpi``."""

        image = QImage(int(width), int(height), QImage.Format_ARGB32)
        dots = int(round(float(dpi) / 0.0254))
        image.setDotsPerMeterX(dots)
        image.setDotsPerMeterY(dots)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        try:
            self.render_into(painter, QRectF(0.0, 0.0, float(width), float(height)))
        finally:
            painter.end()
        return image

    def save_image(self, path, width: int, height: int, dpi: float = 96.0) -> None:
        """Save the net as PNG or SVG, by the extension of ``path``; another one is a ``ValueError``."""

        path = str(path)
        suffix = path.rsplit(".", 1)[-1].lower() if "." in path else ""
        if suffix == "png":
            if not self.render_image(width, height, dpi).save(path, "PNG"):
                raise OSError(f"could not write {path}")
        elif suffix == "svg":
            from PySide6.QtCore import QRect
            from PySide6.QtSvg import QSvgGenerator

            generator = QSvgGenerator()
            generator.setFileName(path)
            generator.setSize(QSize(int(width), int(height)))
            generator.setViewBox(QRect(0, 0, int(width), int(height)))
            generator.setResolution(int(round(dpi)))
            generator.setTitle(tr("Stereonet"))
            painter = QPainter(generator)
            try:
                self.render_into(painter, QRectF(0.0, 0.0, float(width), float(height)))
            finally:
                painter.end()
        else:
            raise ValueError(f"the stereonet is saved as .png or .svg, not {path!r}")

    def copy_to_clipboard(self) -> QImage:
        """Put the net, at the size of the canvas, on the clipboard as an image."""

        size = self.size()
        image = self.render_image(max(size.width(), 200), max(size.height(), 200))
        QGuiApplication.clipboard().setImage(image)
        return image

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        return QSize(640, 480)


__all__ = ["Layout", "StereonetCanvas", "draw_symbol"]
