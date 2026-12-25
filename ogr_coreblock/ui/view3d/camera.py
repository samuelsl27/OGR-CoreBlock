# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The camera of the 3D view (spec 015, RF-4 to RF-7), with numbers only: no Qt and no VTK.

A camera looks along ``direction`` (unit, from the eye to the focal point) with ``up`` the top of the
screen (unit, square to it); ``right`` = direction × up. In parallel projection ``scale`` is half the
height of the picture in metres; in perspective, ``angle`` is the vertical view angle and ``distance``
the eye's distance to the focal point. The view copies it to a ``vtkCamera`` before painting, and the
projection and the rays here are the formulas VTK uses (vertical angle, aspect of the panel), so what
is drawn over the picture and what the mouse picks fall where VTK paints (NFR «Exactitud»).

Screen coordinates are pixels of a panel of ``width`` × ``height`` from its top left corner, y down
(as in Qt). Azimuths in degrees, clockwise from North; axes x East, y North, z up (spec 002).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

#: the vertical view angle of the perspective, VTK's default
VIEW_ANGLE = 30.0
#: spec 015 [SIN FUENTE]: how far the cursor turns the view
DEGREES_PER_PIXEL = 0.4
#: spec 015, RF-6: what is left round the fitted scene, as a share of half the panel
MARGIN = 0.1
#: the faces of the view cube (RF-4)
CUBE_FACES = ("top", "bottom", "north", "south", "east", "west")
_FACE_NORMALS = {"top": (0, 0, 1), "bottom": (0, 0, -1), "north": (0, 1, 0), "south": (0, -1, 0),
                 "east": (1, 0, 0), "west": (-1, 0, 0)}
_Z = np.array([0.0, 0.0, 1.0])


def horizontal(trend: float) -> np.ndarray:
    """The horizontal unit vector of azimuth ``trend`` (spec 002)."""

    t = math.radians(trend)
    return np.array([math.sin(t), math.cos(t), 0.0])


def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


@dataclass
class Camera:
    focal: np.ndarray
    direction: np.ndarray
    up: np.ndarray
    distance: float = 10.0
    parallel: bool = False
    scale: float = 1.0
    angle: float = VIEW_ANGLE
    view: str = "free"  # the view it was set to, until it is turned (spec 015, RF-5)

    @property
    def right(self) -> np.ndarray:
        return np.cross(self.direction, self.up)

    @property
    def position(self) -> np.ndarray:
        return self.focal - self.distance * self.direction

    def copy(self) -> "Camera":
        return Camera(self.focal.copy(), self.direction.copy(), self.up.copy(), self.distance, self.parallel,
                      self.scale, self.angle, self.view)

    def same(self, other: "Camera") -> bool:
        return (np.allclose(self.focal, other.focal) and np.allclose(self.direction, other.direction)
                and np.allclose(self.up, other.up) and math.isclose(self.distance, other.distance)
                and self.parallel == other.parallel and math.isclose(self.scale, other.scale))


def view_direction(view: str, front_trend: float) -> tuple[np.ndarray, np.ndarray]:
    """(direction, up) of a view (RF-5) from the azimuth of the front elevation: the front looks
    horizontally towards ``front_trend``; the side towards ``front_trend − 90°``, from the right of the
    front; the plan straight down with ``front_trend`` up the screen; the perspective [SIN FUENTE]
    towards ``front_trend + 30°``, 30° down."""

    if view == "front":
        return horizontal(front_trend), _Z.copy()
    if view == "side":
        return horizontal(front_trend - 90.0), _Z.copy()
    if view == "plan":
        return -_Z, horizontal(front_trend)
    if view == "perspective":
        plunge = math.radians(30.0)
        d = horizontal(front_trend + 30.0) * math.cos(plunge) - _Z * math.sin(plunge)
        up = _unit(_Z - np.dot(_Z, d) * d)
        return d, up
    raise ValueError(f"unknown view {view!r}")


def cube_direction(face: str) -> tuple[np.ndarray, np.ndarray]:
    """(direction, up) that look at ``face`` of the view cube from outside (RF-4): towards its centre,
    z up; north up for the top and the bottom."""

    normal = np.array(_FACE_NORMALS[face], dtype=float)
    up = np.array([0.0, 1.0, 0.0]) if face in ("top", "bottom") else _Z.copy()
    return -normal, up


#: the views whose panels have rulers when they look like them (change of 2026-12-11, RF-33)
ORTHOGONAL_VIEWS = ("plan", "front", "side")
#: how far a unit direction may be from that of its view and still be it (RF-35)
VIEW_TOLERANCE = 1e-6


def matches_view(camera: Camera, front_trend: float) -> bool:
    """Whether ``camera`` is in parallel projection looking like the view it says it is, an orthogonal
    view (plan, front, side) or a face of the view cube, within ``VIEW_TOLERANCE`` in its unit direction
    (change of 2026-12-11, RF-33, RF-35). Turning sets the view to free; panning and zooming keep it."""

    if not camera.parallel:
        return False
    if camera.view in ORTHOGONAL_VIEWS:
        direction = view_direction(camera.view, front_trend)[0]
    elif camera.view in CUBE_FACES:
        direction = cube_direction(camera.view)[0]
    else:
        return False
    return float(np.linalg.norm(np.asarray(camera.direction, dtype=float) - direction)) <= VIEW_TOLERANCE


def checked_camera(camera: Camera) -> Camera:
    """A copy of a camera the program gives (RF-35), its direction made unit and its up square to it
    and unit; ``ValueError`` naming the field if it is not finite, if its direction is null or parallel
    to up, or if its distance, scale or angle cannot be drawn (RF-36)."""

    def vector(name, value):
        v = np.array(value, dtype=float).reshape(-1)
        if v.shape != (3,) or not np.isfinite(v).all():
            raise ValueError(f"{name} must be three finite numbers, not {value!r}")
        return v

    focal = vector("focal", camera.focal)
    direction = vector("direction", camera.direction)
    if not np.linalg.norm(direction) > 0.0:
        raise ValueError("direction must not be null")
    direction = direction / np.linalg.norm(direction)
    up = vector("up", camera.up)
    size = float(np.linalg.norm(up))
    square = up - np.dot(up, direction) * direction
    if not size > 0.0 or np.linalg.norm(square) <= 1e-9 * size:
        raise ValueError("up must not be null nor parallel to the direction")
    out = camera.copy()
    out.focal, out.direction, out.up = focal, direction, square / np.linalg.norm(square)
    for name, low, high in (("distance", 0.0, math.inf), ("scale", 0.0, math.inf), ("angle", 0.0, 180.0)):
        value = float(getattr(camera, name))
        if not (math.isfinite(value) and low < value < high):
            raise ValueError(f"{name} must be a finite number in ({low:g}, {high:g}), not {value!r}")
        setattr(out, name, value)
    out.parallel = bool(camera.parallel)
    out.view = str(camera.view)
    return out


def _bounds(points) -> tuple[np.ndarray, float]:
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    if len(points) == 0:
        return np.zeros(3), 1.0
    low, high = points.min(axis=0), points.max(axis=0)
    centre = (low + high) / 2.0
    radius = float(np.linalg.norm(points - centre, axis=1).max())
    return centre, radius if radius > 0.0 else 1.0


def fit(camera: Camera, points, width: float, height: float, margin: float = MARGIN) -> Camera:
    """The camera that frames ``points`` without changing where it looks (RF-6): the focal point at
    the centre of their box; in parallel projection, the scale that leaves ``margin`` of half the panel
    round the outermost point; in perspective, the distance that puts their sphere inside the smaller
    of the two view angles with the same margin."""

    out = camera.copy()
    centre, radius = _bounds(points)
    out.focal = centre
    aspect = max(width, 1.0) / max(height, 1.0)
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    if out.parallel:
        if len(points):
            rel = points - centre
            half_h = float(np.abs(rel @ out.up).max())
            half_w = float(np.abs(rel @ out.right).max())
            extent = max(half_h, half_w / aspect)
        else:
            extent = radius
        out.scale = (extent if extent > 0.0 else radius) / (1.0 - margin)
        out.distance = 4.0 * radius
    else:
        half_v = math.radians(out.angle) / 2.0
        half_h = math.atan(math.tan(half_v) * aspect)
        out.distance = radius / math.sin(min(half_v, half_h)) / (1.0 - margin)
    return out


def kept(camera: Camera, width: float, height: float, new_width: float, new_height: float) -> Camera:
    """The camera of a panel that goes from ``width`` × ``height`` to ``new_width`` × ``new_height`` px
    keeping its focal point and what fits in the short side of the panel (change of 2026-12-16, RF-40).

    With a = width / height: in parallel projection the half height goes from s₀ to
    s₀·min(1, a₀) / min(1, a₁) (the half of the short side, in metres, stays); in perspective the distance
    goes from d₀ to d₀·sin(min(θv, θh₀)) / sin(min(θv, θh₁)), θv half the vertical view angle and
    θh = atan(tan θv · a), so the sphere :func:`fit` puts inside the smaller of the two angles is still
    inside it with the same margin. A panel that stays landscape keeps the camera as it was."""

    out = camera.copy()
    a0 = max(width, 1.0) / max(height, 1.0)
    a1 = max(new_width, 1.0) / max(new_height, 1.0)
    if out.parallel:
        out.scale = camera.scale * min(1.0, a0) / min(1.0, a1)
    else:
        half_v = math.radians(out.angle) / 2.0

        def smaller(aspect):
            return min(half_v, math.atan(math.tan(half_v) * aspect))

        out.distance = camera.distance * math.sin(smaller(a0)) / math.sin(smaller(a1))
    return out


def standard(view: str, front_trend: float, points, width: float, height: float) -> Camera:
    """The camera of a view (RF-5) fitted to ``points``: parallel for the three elevations, perspective
    for the perspective."""

    direction, up = view_direction(view, front_trend)
    camera = Camera(np.zeros(3), direction, up, parallel=(view != "perspective"), view=view)
    return fit(camera, points, width, height)


def on_cube(camera: Camera, face: str, points, width: float, height: float) -> Camera:
    """The camera that looks at ``face`` of the view cube, in parallel projection, fitted (RF-4)."""

    direction, up = cube_direction(face)
    out = Camera(np.zeros(3), direction, up, parallel=True, view=face)
    return fit(out, points, width, height)


def project(camera: Camera, points, width: float, height: float) -> tuple[np.ndarray, np.ndarray]:
    """The pixels (n, 2) of ``points`` (n, 3) in a panel and their depth along the view (> 0 in front
    of the eye)."""

    points = np.asarray(points, dtype=float).reshape(-1, 3)
    right, up, d = camera.right, camera.up, camera.direction
    rel = points - camera.position
    depth = rel @ d
    if camera.parallel:
        k = (height / 2.0) / camera.scale
        rel = points - camera.focal
        x = width / 2.0 + (rel @ right) * k
        y = height / 2.0 - (rel @ up) * k
    else:
        t = math.tan(math.radians(camera.angle) / 2.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            k = (height / 2.0) / (depth * t)
        x = width / 2.0 + (rel @ right) * k
        y = height / 2.0 - (rel @ up) * k
    return np.stack([x, y], axis=1), depth


def ray(camera: Camera, x: float, y: float, width: float, height: float) -> tuple[np.ndarray, np.ndarray]:
    """(origin, unit direction) of the line of sight through the pixel (x, y)."""

    right, up, d = camera.right, camera.up, camera.direction
    if camera.parallel:
        s = camera.scale / (height / 2.0)
        origin = camera.position + right * (x - width / 2.0) * s + up * (height / 2.0 - y) * s
        return origin, d.copy()
    t = math.tan(math.radians(camera.angle) / 2.0) / (height / 2.0)
    return camera.position.copy(), _unit(d + right * (x - width / 2.0) * t + up * (height / 2.0 - y) * t)


def _rotate(v: np.ndarray, axis: np.ndarray, angle: float) -> np.ndarray:
    """Rodrigues: ``v`` turned by ``angle`` radians about the unit ``axis``."""

    c, s = math.cos(angle), math.sin(angle)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1.0 - c)


def orbit(camera: Camera, dx: float, dy: float, degrees_per_pixel: float = DEGREES_PER_PIXEL) -> Camera:
    """The camera turned as a turntable about its focal point (RF-7), the near side of the scene
    following the cursor both ways: its sideways move ``dx`` turns it about the vertical; its move
    ``dy`` (down positive) turns it about the horizontal of the screen, down raising the eye. The top of
    the screen never points down: it stops looking straight down, or straight up from below."""

    out = camera.copy()
    out.view = "free"
    azimuth = math.radians(-dx * degrees_per_pixel)
    out.direction = _rotate(out.direction, _Z, azimuth)
    out.up = _rotate(out.up, _Z, azimuth)
    tilt = math.radians(-dy * degrees_per_pixel)  # about the right: positive turns the view up
    right = np.cross(out.direction, out.up)

    def turned(angle):
        return _rotate(out.direction, right, angle), _rotate(out.up, right, angle)

    # the eye rises when the view turns down (change of 2026-12-25 (2): dragging down raises it)
    d, up = turned(tilt)
    if up[2] < 0.0:
        low, high = 0.0, tilt
        for _ in range(60):  # the largest turn that keeps the top of the screen upright
            mid = (low + high) / 2.0
            if turned(mid)[1][2] >= 0.0:
                low = mid
            else:
                high = mid
        d, up = turned(low)
        up = up - np.dot(up, d) * d
        if up[2] < 0.0:
            up[2] = 0.0
    out.direction = _unit(d)
    out.up = _unit(up - np.dot(up, out.direction) * out.direction)
    return out


def pan(camera: Camera, dx: float, dy: float, width: float, height: float) -> Camera:
    """The camera moved so that what is at the depth of the focal point follows the cursor (RF-7)."""

    out = camera.copy()
    if out.parallel:
        s = out.scale / (height / 2.0)
    else:
        s = out.distance * math.tan(math.radians(out.angle) / 2.0) / (height / 2.0)
    out.focal = out.focal - out.right * dx * s + out.up * dy * s
    return out


def zoom(camera: Camera, factor: float) -> Camera:
    """The camera brought ``factor`` times closer (RF-7): the scale or the distance divided by it."""

    out = camera.copy()
    if out.parallel:
        out.scale /= factor
    else:
        out.distance /= factor
    return out


@dataclass
class History:
    """The cameras before each change of view, the last first (RF-7: back to the previous view)."""

    limit: int = 50
    _items: list = field(default_factory=list)

    def push(self, camera: Camera) -> None:
        if self._items and self._items[-1].same(camera):
            return
        self._items.append(camera.copy())
        del self._items[:-self.limit]

    def pop(self):
        return self._items.pop() if self._items else None

    def __len__(self) -> int:
        return len(self._items)


def screen_axes(camera: Camera) -> dict:
    """The unit vectors East, North and up on the screen (x right, y down), for the axes (RF-4)."""

    right, up = camera.right, camera.up
    out = {}
    for name, v in (("east", (1, 0, 0)), ("north", (0, 1, 0)), ("up", (0, 0, 1))):
        v = np.array(v, dtype=float)
        out[name] = np.array([np.dot(v, right), -np.dot(v, up)])
    return out


def north_on_screen(camera: Camera) -> np.ndarray:
    """The horizontal North on the screen (x right, y down); nil when the view looks along it."""

    v = np.array([0.0, 1.0, 0.0])
    return np.array([np.dot(v, camera.right), -np.dot(v, camera.up)])


def cube_polygons(camera: Camera) -> list:
    """The faces of the view cube that the camera sees, the farthest first (RF-4): (face, corners (4,
    2) on the screen for a cube of half side 1 about the origin, x right and y down, and how squarely
    it is seen, 0 to 1)."""

    right, up, d = camera.right, camera.up, camera.direction
    faces = []
    for face, normal in _FACE_NORMALS.items():
        n = np.array(normal, dtype=float)
        facing = -float(np.dot(n, d))
        if facing <= 1e-9:
            continue
        a, b = [np.array(v, dtype=float) for v in np.eye(3) if abs(np.dot(v, n)) < 0.5]
        corners = [n + sa * a + sb * b for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        screen = np.array([[np.dot(c, right), -np.dot(c, up)] for c in corners])
        faces.append((face, screen, facing))
    faces.sort(key=lambda f: f[2])
    return faces
