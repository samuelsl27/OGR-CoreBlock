# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What Qt paints over the picture of VTK in each panel of the 3D view (spec 015): the axes, the north
arrow and the view cube (RF-4), the labels of the blocks (RF-2), the name of the panel (RF-5) and the
messages (RF-15, RF-18), with the fonts and the colours of the theme and every text through ``tr()``
(RF-14, RF-16). The view cube is drawn here and its faces are hit here."""

from __future__ import annotations

import numpy as np
from ogr_ui.i18n import tr
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPen, QPolygonF

from .camera import Camera, cube_polygons, north_on_screen, screen_axes
from .mesh import BlockMesh, label_anchors, label_box, place_labels

#: the half side of the view cube on the screen and its centre from the top right corner, in px
CUBE_SIZE = 22.0
CUBE_INSET = 48.0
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
    font = QFont(painter.font())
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


def label_boxes(painter: QPainter, rect: QRectF, camera: Camera, mesh: BlockMesh, offsets, visible, names) -> list:
    """(text, box) of the labels drawn in a panel (RF-2): one that would cover another is not."""

    metrics = QFontMetricsF(painter.font())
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
    return [(texts[k], QRectF(*boxes[k])) for k in place_labels(boxes)]


def draw_labels(painter: QPainter, rect: QRectF, camera: Camera, mesh: BlockMesh, offsets, visible, names,
                colours: dict) -> list:
    painter.save()
    placed = label_boxes(painter, rect, camera, mesh, offsets, visible, names)
    painter.setPen(QColor(colours["ink"]))
    for text, box in placed:
        painter.drawText(box, Qt.AlignCenter, text)
    painter.restore()
    return placed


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
