# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What Qt paints over the picture of VTK in each panel of the 3D view (spec 015): the axes, the north
arrow and the view cube (RF-4), the labels of the blocks (RF-2), the name of the panel (RF-5) and the
messages (RF-15, RF-18), with the fonts and the colours of the theme and every text through ``tr()``
(RF-14, RF-16). The view cube is drawn here and its faces are hit here."""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
from ogr_ui.i18n import tr
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF

from .camera import Camera, cube_polygons, north_on_screen, screen_axes
from .mesh import BlockMesh, label_anchors, label_box, place_by_points, place_labels, point_anchors
from .rulers import axis_ticks, edge_axes, edge_coordinates

#: the half side of the view cube on the screen and its centre from the top right corner, in px
CUBE_SIZE = 22.0
CUBE_INSET = 48.0
#: the width of the halo of a label by the point of its block, px (RF-42) [SIN FUENTE]
LABEL_HALO = 3.0
AXES_LENGTH = 30.0
AXES_INSET = 44.0
NORTH_RADIUS = 18.0
NORTH_INSET = 30.0
#: the axes in the usual colours (x red, y green, z blue), that read on both themes
AXIS_COLOURS = {"east": "#e53935", "north": "#43a047", "up": "#1e88e5"}


def panel_name(view: str) -> str:
    """The name of a view, translated and readable (RF-5; in a reference program they come out
    garbled)."""

    names = {"plan": tr("Plan"), "perspective": tr("Perspective"), "front": tr("Front"), "side": tr("Side"),
             "top": tr("Top"), "bottom": tr("Bottom"), "north": tr("North"), "south": tr("South"),
             "east": tr("East"), "west": tr("West")}
    return names.get(view, "")


def cube_face_text(face: str) -> str:
    """The text of a face of the view cube (RF-4)."""

    texts = {"top": tr("Top"), "bottom": tr("Bottom"), "north": tr("N"), "south": tr("S"), "east": tr("E"),
             "west": tr("W")}
    return texts[face]


def axis_text(axis: str) -> str:
    return {"east": tr("E"), "north": tr("N"), "up": tr("Up")}[axis]


def _small(painter: QPainter, delta: float = -1.0) -> QFont:
    return _smaller(painter.font(), delta)


def _smaller(font: QFont, delta: float = -1.0) -> QFont:
    font = QFont(font)
    if font.pointSizeF() > 0:
        font.setPointSizeF(max(6.5, font.pointSizeF() + delta))
    return font


def cube_centre(rect: QRectF) -> QPointF:
    return QPointF(rect.right() - CUBE_INSET, rect.top() + CUBE_INSET)


def cube_faces_on_screen(rect: QRectF, camera: Camera) -> list:
    """(face, polygon) of the faces of the view cube a panel shows, the farthest first."""

    centre = cube_centre(rect)
    out = []
    for face, corners, facing in cube_polygons(camera):
        polygon = QPolygonF([QPointF(centre.x() + x * CUBE_SIZE, centre.y() + y * CUBE_SIZE) for x, y in corners])
        out.append((face, polygon, facing))
    return out


def cube_face_at(rect: QRectF, camera: Camera, point: QPointF):
    """The face of the view cube under ``point``, or None (RF-4)."""

    for face, polygon, _ in reversed(cube_faces_on_screen(rect, camera)):
        if polygon.containsPoint(point, Qt.OddEvenFill):
            return face
    return None


def draw_cube(painter: QPainter, rect: QRectF, camera: Camera, colours: dict) -> None:
    painter.save()
    painter.setFont(_small(painter, -1.5))
    base = QColor(colours["cube"])
    for face, polygon, facing in cube_faces_on_screen(rect, camera):
        fill = QColor(base).lighter(int(100 + 25 * facing)) if colours["dark"] else QColor(base).darker(
            int(100 + 25 * (1.0 - facing)))
        painter.setPen(QPen(QColor(colours["ink"]), 1.0))
        painter.setBrush(QBrush(fill))
        painter.drawPolygon(polygon)
        if facing > 0.35:
            box = polygon.boundingRect()
            painter.setPen(QColor(colours["ink"]))
            painter.drawText(box, Qt.AlignCenter, cube_face_text(face))
    painter.restore()


def draw_axes(painter: QPainter, rect: QRectF, camera: Camera, colours: dict) -> None:
    """The axes East, North and up from the bottom left corner (RF-4)."""

    painter.save()
    painter.setFont(_small(painter))
    origin = QPointF(rect.left() + AXES_INSET, rect.bottom() - AXES_INSET)
    axes = screen_axes(camera)
    # the nearest axis last, on top
    order = sorted(axes, key=lambda k: -float(np.dot(np.eye(3)[["east", "north", "up"].index(k)], camera.direction)))
    for name in order:
        v = axes[name]
        tip = QPointF(origin.x() + v[0] * AXES_LENGTH, origin.y() + v[1] * AXES_LENGTH)
        painter.setPen(QPen(QColor(AXIS_COLOURS[name]), 2.0, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(origin, tip)
        length = float(np.hypot(*v))
        if length > 0.15:
            text_at = QPointF(origin.x() + v[0] / length * (AXES_LENGTH * length + 9),
                              origin.y() + v[1] / length * (AXES_LENGTH * length + 9))
            painter.setPen(QColor(colours["ink"]))
            painter.drawText(QRectF(text_at.x() - 20, text_at.y() - 8, 40, 16), Qt.AlignCenter, axis_text(name))
    painter.restore()


def draw_north(painter: QPainter, rect: QRectF, camera: Camera, colours: dict) -> None:
    """The arrow of the horizontal North at the top left corner (RF-4); a dot when the view looks
    along it."""

    painter.save()
    centre = QPointF(rect.left() + NORTH_INSET, rect.top() + NORTH_INSET)
    ink = QColor(colours["ink"])
    painter.setPen(QPen(ink, 1.0))
    painter.setBrush(Qt.NoBrush)
    painter.drawEllipse(centre, NORTH_RADIUS, NORTH_RADIUS)
    v = north_on_screen(camera)
    length = float(np.hypot(*v))
    painter.setBrush(QBrush(ink))
    if length < 0.05:
        painter.drawEllipse(centre, 3.0, 3.0)
        u = np.array([0.0, -1.0])
    else:
        u = v / length
        tip = QPointF(centre.x() + u[0] * NORTH_RADIUS * length, centre.y() + u[1] * NORTH_RADIUS * length)
        side = np.array([-u[1], u[0]]) * 4.0
        back = QPointF(centre.x() - u[0] * NORTH_RADIUS * 0.5 * length, centre.y() - u[1] * NORTH_RADIUS * 0.5 * length)
        painter.drawPolygon(QPolygonF([tip, QPointF(back.x() + side[0], back.y() + side[1]),
                                       QPointF(back.x() - side[0], back.y() - side[1])]))
    painter.setFont(_small(painter))
    at = QPointF(centre.x() + u[0] * (NORTH_RADIUS + 9), centre.y() + u[1] * (NORTH_RADIUS + 9))
    painter.drawText(QRectF(at.x() - 10, at.y() - 8, 20, 16), Qt.AlignCenter, tr("N"))
    painter.restore()


class PointLabel(NamedTuple):
    """A label by the point its program gives (RF-42): the ``key`` of its block, its ``text``, its ``box``
    in the panel and whether another block hides the point (``behind``)."""

    key: str
    text: str
    box: QRectF
    behind: bool


def furniture(rect: QRectF, rulers: bool) -> tuple:
    """(what is left of a panel beside its rulers, [the boxes of the cube and of the North]) (RF-42)."""

    inner = rect.adjusted(RULER_BAND, 0.0, 0.0, -RULER_BAND) if rulers else QRectF(rect)
    half = 1.75 * CUBE_SIZE  # a cube of half side 1 seen along its diagonal, √3
    centre = cube_centre(rect)
    cube = QRectF(centre.x() - half, centre.y() - half, 2.0 * half, 2.0 * half)
    half = NORTH_RADIUS + 2.0
    north = QRectF(inner.left() + NORTH_INSET - half, inner.top() + NORTH_INSET - half, 2.0 * half, 2.0 * half)
    return inner, [cube, north]


def point_labels(font: QFont, rect: QRectF, camera: Camera, mesh: BlockMesh, offsets, visible, names,
                 rulers: bool = False, legend=(), opaque: bool = True) -> list:
    """The :class:`PointLabel` of the blocks whose program gives the point of their label (RF-42), in the
    order of the blocks, for a panel ``rect`` with its corner at the origin, with ``rulers`` or not and with
    the ``legend`` of the segments drawn in it (RF-44). Blocks that are not ``opaque`` (in wireframe, RF-45)
    hide no point."""

    metrics = QFontMetricsF(font)
    anchors = point_anchors(camera, rect.width(), rect.height(), mesh, offsets, visible, [bool(n) for n in names],
                            opaque)
    if not anchors:
        return []
    area, others = furniture(rect, rulers)
    others = others + [box for _name, _colour, box in legend_boxes(_smaller(font), area, legend)]
    sizes = [(metrics.horizontalAdvance(names[b]) + 4.0, metrics.height()) for b, _xy, _away, _behind in anchors]
    boxes = place_by_points([(xy, away) for _b, xy, away, _behind in anchors], sizes, area.getRect(),
                            [box.getRect() for box in others])
    return [PointLabel(mesh.keys[b], names[b], QRectF(*box), behind)
            for (b, _xy, _away, behind), box in zip(anchors, boxes)]


def label_boxes(painter: QPainter, rect: QRectF, camera: Camera, mesh: BlockMesh, offsets, visible, names,
                taken=()) -> list:
    """(text, box) of the labels of the blocks without a point of their own in a panel (RF-2): one that
    would cover another, or one of the boxes ``taken``, is not drawn."""

    metrics = QFontMetricsF(painter.font())
    visible = np.asarray(visible, dtype=bool) & ~np.isfinite(mesh.label_points).all(axis=1)
    anchors = label_anchors(camera, rect.width(), rect.height(), mesh, offsets, visible)
    boxes, texts = [], []
    for b, anchor, outward in anchors:
        text = names[b]
        if not text:
            continue
        size = (metrics.horizontalAdvance(text) + 4.0, metrics.height())
        x, y, w, h = label_box(anchor, outward, size)
        boxes.append((x + rect.left(), y + rect.top(), w, h))
        texts.append(text)
    return [(texts[k], QRectF(*boxes[k])) for k in place_labels(boxes, taken)]


def draw_labels(painter: QPainter, rect: QRectF, camera: Camera, mesh: BlockMesh, offsets, visible, names,
                colours: dict, rulers: bool = False, legend=(), opaque: bool = True) -> list:
    """Draw the labels of a panel with its corner at the origin; returns (text, box) of each. Those by the
    point of their program (RF-42) go first, with a halo of the background, paler when another block hides
    the point; the rest (RF-2) go where these leave room."""

    painter.save()
    by_point = point_labels(painter.font(), rect, camera, mesh, offsets, visible, names, rulers, legend, opaque)
    placed = label_boxes(painter, rect, camera, mesh, offsets, visible, names,
                         [label.box.getRect() for label in by_point])
    painter.setPen(QColor(colours["ink"]))
    for text, box in placed:
        painter.drawText(box, Qt.AlignCenter, text)
    ascent = QFontMetricsF(painter.font()).ascent()
    for label in by_point:
        path = QPainterPath()
        path.addText(QPointF(label.box.left() + 2.0, label.box.top() + ascent), painter.font(), label.text)
        painter.strokePath(path, QPen(QColor(colours["background"]), LABEL_HALO, Qt.SolidLine, Qt.RoundCap,
                                      Qt.RoundJoin))
        painter.fillPath(path, QColor(colours["muted" if label.behind else "ink"]))
    painter.restore()
    return [(label.text, label.box) for label in by_point] + placed


#: spec 015, change of 2026-12-11 [SIN FUENTE]: the side of a handle, and of one snapped to a vertex (RF-26, RF-28)
HANDLE_SIDE = 9.0
SNAPPED_SIDE = 13.0


def draw_handles(painter: QPainter, handles, colours: dict) -> None:
    """The handles (RF-26): squares at their points, in their colour; a handle snapped to a vertex
    larger and filled (RF-28: form as well as colour, B4). ``handles``: (QPointF, colour or None,
    snapped); None is the ink of the theme (change of 2026-12-15 (2): the selection colour was taken for
    the blue a program gives to another handle)."""

    painter.save()
    for point, colour, snapped in handles:
        colour = QColor(colour or colours["ink"])
        side = SNAPPED_SIDE if snapped else HANDLE_SIDE
        box = QRectF(point.x() - side / 2.0, point.y() - side / 2.0, side, side)
        if snapped:
            painter.setPen(QPen(QColor(colours["ink"]), 1.0))
            painter.setBrush(colour)
        else:
            painter.setPen(QPen(colour, 2.0))
            painter.setBrush(QColor(colours["background"]))
        painter.drawRect(box)
    painter.restore()


#: spec 015, change of 2026-12-11 [SIN FUENTE]: the width of the band of a ruler and of its marks (RF-32)
RULER_BAND = 22.0
RULER_TICK = 5.0


def ruler_ticks(painter: QPainter, rect: QRectF, camera: Camera, origin, factor: float, axes=None) -> tuple:
    """The numbered marks of the two rulers of a panel (RF-32): (along the bottom, x in the canvas;
    down the left, y in the canvas), each (pixel, value, text), only those beside the picture; with the
    program's ``axes``, with their signs (RF-38)."""

    metrics = QFontMetricsF(_small(painter))
    (h0, dh), (v0, dv) = edge_coordinates(camera, rect.width(), rect.height(), origin, factor, axes)
    width = metrics.horizontalAdvance
    bottom = [(rect.left() + p, v, t) for p, v, t in axis_ticks(h0, dh, rect.width(), width)
              if RULER_BAND <= p <= rect.width()]
    left = [(rect.top() + p, v, t) for p, v, t in axis_ticks(v0, dv, rect.height(), width)
            if 0.0 <= p <= rect.height() - RULER_BAND]
    return bottom, left


def ruler_marks(painter: QPainter, rect: QRectF, camera: Camera, origin, factor: float, symbol: str,
                axes=None) -> tuple:
    """(bottom marks, left marks, names) of the rulers of a panel. With the program's ``axes`` (RF-38)
    each ruler has its name with the unit, «Z (m)», at the end its numbers grow towards; the marks that
    the name would cover are not numbered. Names: (text, box in the canvas, vertical)."""

    font = _small(painter)
    metrics = QFontMetricsF(font)
    painter.save()
    painter.setFont(font)
    bottom, left = ruler_ticks(painter, rect, camera, origin, factor, axes)
    painter.restore()
    if axes is None:
        return bottom, left, []
    (bx, by) = edge_axes(camera, axes)
    (_h0, dh), (_v0, dv) = edge_coordinates(camera, rect.width(), rect.height(), origin, factor, axes)
    names, band, pad = [], RULER_BAND, 6.0
    text = tr("%s (%s)") % (bx[0], symbol)
    w = metrics.horizontalAdvance(text) + 4.0
    x = rect.right() - w - 2.0 if dh > 0.0 else rect.left() + band + 2.0
    box = QRectF(x, rect.bottom() - band + RULER_TICK, w, band - RULER_TICK)
    names.append((text, box, False))
    bottom = [m for m in bottom if not (box.left() - pad - metrics.horizontalAdvance(m[2]) / 2.0 <= m[0]
                                        <= box.right() + pad + metrics.horizontalAdvance(m[2]) / 2.0)]
    text = tr("%s (%s)") % (by[0], symbol)
    w = metrics.horizontalAdvance(text) + 4.0
    y = rect.top() + 2.0 if dv < 0.0 else rect.bottom() - band - w - 2.0
    box = QRectF(rect.left(), y, band - RULER_TICK, w)
    names.append((text, box, True))
    left = [m for m in left if not (box.top() - pad - metrics.horizontalAdvance(m[2]) / 2.0 <= m[0]
                                    <= box.bottom() + pad + metrics.horizontalAdvance(m[2]) / 2.0)]
    return bottom, left, names


def draw_rulers(painter: QPainter, rect: QRectF, camera: Camera, origin, factor: float, symbol: str,
                colours: dict, axes=None) -> QRectF:
    """The rulers of a panel (RF-32): a band along its bottom and another along its left, with the
    background of the theme, marks, numbers (those of the left ruler turned) and the unit in the corner;
    with the program's ``axes`` (RF-38), their signs and, at the end of each, the name of its axis with
    the unit instead. Returns the rectangle left for what is drawn over the picture (axes, north, name)."""

    painter.save()
    font = _small(painter)
    painter.setFont(font)
    bottom, left, names = ruler_marks(painter, rect, camera, origin, factor, symbol, axes)
    band = RULER_BAND
    background, ink, muted = QColor(colours["background"]), QColor(colours["ink"]), QColor(colours["muted"])
    across = QRectF(rect.left(), rect.bottom() - band, rect.width(), band)
    down = QRectF(rect.left(), rect.top(), band, rect.height())
    painter.fillRect(across, background)
    painter.fillRect(down, background)
    painter.setPen(QPen(muted, 1.0))
    painter.drawLine(QPointF(rect.left() + band, rect.bottom() - band), QPointF(rect.right(), rect.bottom() - band))
    painter.drawLine(QPointF(rect.left() + band, rect.top()), QPointF(rect.left() + band, rect.bottom() - band))
    metrics = QFontMetricsF(font)
    for x, _value, text in bottom:
        painter.setPen(QPen(ink, 1.0))
        painter.drawLine(QPointF(x, rect.bottom() - band), QPointF(x, rect.bottom() - band + RULER_TICK))
        w = metrics.horizontalAdvance(text)
        painter.drawText(QRectF(x - w / 2.0 - 1.0, rect.bottom() - band + RULER_TICK, w + 2.0, band - RULER_TICK),
                         Qt.AlignHCenter | Qt.AlignVCenter, text)
    for y, _value, text in left:
        painter.setPen(QPen(ink, 1.0))
        painter.drawLine(QPointF(rect.left() + band - RULER_TICK, y), QPointF(rect.left() + band, y))
        w = metrics.horizontalAdvance(text)
        painter.save()
        painter.translate(rect.left() + (band - RULER_TICK) / 2.0, y)
        painter.rotate(-90.0)
        painter.drawText(QRectF(-w / 2.0 - 1.0, -(band - RULER_TICK) / 2.0, w + 2.0, band - RULER_TICK),
                         Qt.AlignHCenter | Qt.AlignVCenter, text)
        painter.restore()
    painter.setPen(QPen(muted, 1.0))
    for text, box, vertical in names:
        if vertical:
            painter.save()
            painter.translate(box.center())
            painter.rotate(-90.0)
            painter.drawText(QRectF(-box.height() / 2.0, -box.width() / 2.0, box.height(), box.width()),
                             Qt.AlignCenter, text)
            painter.restore()
        else:
            painter.drawText(box, Qt.AlignCenter, text)
    if not names:
        painter.drawText(QRectF(rect.left(), rect.bottom() - band, band, band), Qt.AlignCenter, symbol)
    painter.restore()
    return rect.adjusted(band, 0.0, 0.0, -band)


#: spec 015, change of 2026-12-23 (RF-44) [SIN FUENTE]: the length of the stroke of a colour in the legend of
#: the segments and the space round it, px
LEGEND_STROKE = 18.0
LEGEND_PAD = 6.0


def legend_boxes(font: QFont, rect: QRectF, legend) -> list:
    """(name, colour, box) of each row of the legend of the segments in a panel ``rect`` (RF-44): under the
    North, down to the axes, and then in another column."""

    if not legend:
        return []
    metrics = QFontMetricsF(font)
    height = metrics.height() + 2.0
    top = rect.top() + 2.0 * NORTH_INSET + LEGEND_PAD
    room = rect.bottom() - AXES_INSET - AXES_LENGTH - 2.0 * LEGEND_PAD - top
    rows = max(1, int(room // height))
    out, x = [], rect.left() + LEGEND_PAD
    for first in range(0, len(legend), rows):
        column = legend[first:first + rows]
        width = LEGEND_STROKE + LEGEND_PAD + max(metrics.horizontalAdvance(name) for name, _ in column) + 2.0
        out += [(name, colour, QRectF(x, top + k * height, width, height)) for k, (name, colour) in enumerate(column)]
        x += width + 2.0 * LEGEND_PAD
    return out


def draw_legend(painter: QPainter, rect: QRectF, legend, colours: dict) -> list:
    """Draw the legend of the segments (RF-44), each name in the ink of the theme after a stroke of its
    colour, on the background, so that it reads over a block; returns its rows."""

    painter.save()
    font = _small(painter)
    painter.setFont(font)
    rows = legend_boxes(font, rect, legend)
    for name, colour, box in rows:
        painter.fillRect(box, QColor(colours["background"]))
        painter.setPen(QPen(QColor(colour), 3.0, Qt.SolidLine, Qt.FlatCap))
        y = box.center().y()
        painter.drawLine(QPointF(box.left(), y), QPointF(box.left() + LEGEND_STROKE, y))
        painter.setPen(QColor(colours["ink"]))
        painter.drawText(box.adjusted(LEGEND_STROKE + LEGEND_PAD, 0.0, 0.0, 0.0), Qt.AlignLeft | Qt.AlignVCenter, name)
    painter.restore()
    return rows


def draw_panel_name(painter: QPainter, rect: QRectF, name: str, colours: dict) -> None:
    if not name:
        return
    painter.save()
    painter.setPen(QColor(colours["muted"]))
    painter.drawText(rect.adjusted(8, 4, -8, -6), Qt.AlignBottom | Qt.AlignRight, name)
    painter.restore()


def draw_message(painter: QPainter, rect: QRectF, text: str, colours: dict, where=Qt.AlignCenter) -> None:
    painter.save()
    painter.setPen(QColor(colours["muted"]))
    painter.drawText(rect.adjusted(24, 24, -24, -24), int(where) | int(Qt.TextWordWrap), text)
    painter.restore()


def draw_title(painter: QPainter, rect: QRectF, text: str, colours: dict) -> None:
    if not text:
        return
    painter.save()
    font = QFont(painter.font())
    font.setBold(True)
    painter.setFont(font)
    painter.setPen(QColor(colours["ink"]))
    painter.drawText(rect.adjusted(90, 6, -110, 0), Qt.AlignTop | Qt.AlignHCenter, text)
    painter.restore()
