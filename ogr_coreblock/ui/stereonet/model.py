# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What a program gives the stereonet and the options of the net (spec 014). No Qt here.

Orientations in degrees (AGENTS.md): planes as dip δ ∈ [0°, 90°] and dip direction α (spec 002,
RF-2), lines as trend and plunge ∈ [−90°, 90°] (spec 002, RF-3). Each element has a ``key``, the
identifier the widget sends back (a click, an edit), and a ``name``, the text it shows. Colours are
any text ``QColor`` reads (``"#1f77b4"``, ``"red"``). Everything is checked when it is built: a value
out of range is a ``ValueError`` naming the field (RF-20), a mistake of the program and not of the
user, as in spec 003 (RF-18).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, fields
from typing import Optional

import numpy as np

STYLES = ("solid", "dash", "dot", "dashdot")
SYMBOLS = ("square", "triangle", "circle", "diamond", "cross", "plus")
#: the smallest and the largest size of a symbol the options take, in px (change of 2026-12-25, RF-23) [SIN FUENTE]
SYMBOL_SIZES = (3.0, 20.0)
TRACES = ("none", "radius", "diameter")
METHODS = ("equal_angle", "equal_area")
HEMISPHERES = ("lower", "upper")
GRIDS = ("none", "polar", "equatorial", "custom")
FRICTION_KINDS = ("poles", "planes")


def _finite(name: str, value, low: float = -math.inf, high: float = math.inf) -> float:
    value = float(value)
    if not (math.isfinite(value) and low <= value <= high):
        raise ValueError(f"{name} must be a finite number in [{low:g}, {high:g}], not {value!r}")
    return value


def _one_of(name: str, value: str, allowed: tuple) -> None:
    if value not in allowed:
        raise ValueError(f"{name} must be one of {allowed}, not {value!r}")


def _text(name: str, value) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty text, not {value!r}")


@dataclass(frozen=True)
class StereoPlane:
    """A plane drawn as its great circle, with its pole, its dip mark and its label (RF-2, RF-3).

    ``failed`` highlights it as a failure (RF-5); ``failures`` are the texts of its column of the
    legend, already translated by the program («Wedge - Failed»); ``family`` is the key of its
    :class:`StereoFamily`, whose colour fills its pole; ``editable`` lets the user drag it (RF-11)."""

    key: str
    name: str
    dip: float
    dip_direction: float
    colour: str
    style: str = "solid"
    show_pole: bool = True
    editable: bool = False
    failed: bool = False
    failures: tuple = ()
    family: Optional[str] = None

    def __post_init__(self):
        _text("key", self.key)
        _text("colour", self.colour)
        object.__setattr__(self, "dip", _finite("dip", self.dip, 0.0, 90.0))
        object.__setattr__(self, "dip_direction", _finite("dip_direction", self.dip_direction))
        _one_of("style", self.style, STYLES)
        object.__setattr__(self, "failures", tuple(str(f) for f in self.failures))


@dataclass(frozen=True)
class StereoIntersection:
    """The line of intersection of two planes, given by their keys (RF-3). The widget computes it
    (spec 002, RF-13), so it follows a plane that is being dragged. ``colour`` None is the ink of the
    theme. ``symbol`` is its symbol unless the options choose one for all of them
    (``StereonetOptions.intersection_symbol``, RF-23)."""

    key: str
    planes: tuple
    name: str = ""
    colour: Optional[str] = None
    symbol: str = "triangle"
    failed: bool = False

    def __post_init__(self):
        _text("key", self.key)
        planes = tuple(self.planes)
        if len(planes) != 2 or planes[0] == planes[1]:
            raise ValueError(f"planes must be the keys of two different planes, not {self.planes!r}")
        object.__setattr__(self, "planes", planes)
        if self.colour is not None:
            _text("colour", self.colour)
        _one_of("symbol", self.symbol, SYMBOLS)


@dataclass(frozen=True)
class StereoLine:
    """A line (the axis of a tunnel, a bolt, a direction of sliding): its point with its symbol, its
    label «name trend/plunge» when it has a name, and optionally its radial trace from the centre to
    the border (``"radius"``) or its diameter (``"diameter"``) (RF-3; spec 003, RF-16)."""

    key: str
    name: str
    trend: float
    plunge: float
    colour: str
    symbol: str = "cross"
    trace: str = "none"
    failed: bool = False

    def __post_init__(self):
        _text("key", self.key)
        _text("colour", self.colour)
        object.__setattr__(self, "trend", _finite("trend", self.trend))
        object.__setattr__(self, "plunge", _finite("plunge", self.plunge, -90.0, 90.0))
        _one_of("symbol", self.symbol, SYMBOLS)
        _one_of("trace", self.trace, TRACES)


@dataclass(frozen=True)
class StereoCone:
    """The cone of an axis (trend, plunge) and a semi-angle θ ∈ [0°, 180°] as a small circle (RF-4;
    spec 003, RF-10): the cones of confidence and variability of a set (spec 011), and the friction
    cones (:meth:`friction`)."""

    key: str
    name: str
    trend: float
    plunge: float
    semi_angle: float
    colour: str
    style: str = "solid"

    def __post_init__(self):
        _text("key", self.key)
        _text("colour", self.colour)
        object.__setattr__(self, "trend", _finite("trend", self.trend))
        object.__setattr__(self, "plunge", _finite("plunge", self.plunge, -90.0, 90.0))
        object.__setattr__(self, "semi_angle", _finite("semi_angle", self.semi_angle, 0.0, 180.0))
        _one_of("style", self.style, STYLES)

    @classmethod
    def friction(cls, key: str, name: str, phi: float, kind: str, colour: str, style: str = "solid"):
        """The friction cone of a friction angle φ ∈ [0°, 90°], about the vertical (spec 003, RF-11;
        Wyllie and Mah 2004, §2.6): of ``"poles"``, semi-angle φ from the centre; of ``"planes"``
        (great circles and intersections), semi-angle 90° − φ, so φ from the border."""

        phi = _finite("phi", phi, 0.0, 90.0)
        _one_of("kind", kind, FRICTION_KINDS)
        return cls(key, name, 0.0, 90.0, phi if kind == "poles" else 90.0 - phi, colour, style)


@dataclass(frozen=True, eq=False)
class StereoCloud:
    """The poles of many planes as small points: the samples of a probabilistic analysis (RF-3).
    Samples that spec 002 does not take (out of range, NaN) are left out when drawn (RF-20)."""

    key: str
    name: str
    dips: np.ndarray
    dip_directions: np.ndarray
    colour: str

    def __post_init__(self):
        _text("key", self.key)
        _text("colour", self.colour)
        dips = np.asarray(self.dips, dtype=float).ravel()
        directions = np.asarray(self.dip_directions, dtype=float).ravel()
        if dips.shape != directions.shape:
            raise ValueError("dips and dip_directions must have the same length, not "
                             f"{dips.size} and {directions.size}")
        object.__setattr__(self, "dips", dips)
        object.__setattr__(self, "dip_directions", directions)


@dataclass(frozen=True)
class StereoFamily:
    """A set of joints: its name and the colour that fills the poles of its planes and its row of
    the legend (RF-6; the same colour as in the 3D view and the tables, B4)."""

    key: str
    name: str
    colour: str

    def __post_init__(self):
        _text("key", self.key)
        _text("colour", self.colour)


@dataclass(frozen=True, eq=False)
class StereonetData:
    """Everything the net draws (RF-2 to RF-6). ``failures_computed`` says that the program has
    computed failures: without it «Show failures» is disabled and says why (RF-19)."""

    planes: tuple = ()
    intersections: tuple = ()
    lines: tuple = ()
    cones: tuple = ()
    clouds: tuple = ()
    families: tuple = ()
    failures_computed: bool = False
    _by_key: dict = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self):
        for name in ("planes", "intersections", "lines", "cones", "clouds", "families"):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        seen = {}
        for item in (*self.planes, *self.intersections, *self.lines, *self.cones, *self.clouds):
            if item.key in seen:
                raise ValueError(f"the key {item.key!r} is repeated")
            seen[item.key] = item
        object.__setattr__(self, "_by_key", seen)
        planes = {p.key for p in self.planes}
        for item in self.intersections:
            for key in item.planes:
                if key not in planes:
                    raise ValueError(f"the intersection {item.key!r} names the plane {key!r}, which is not there")
        families = {f.key for f in self.families}
        if len(families) != len(self.families):
            raise ValueError("the key of a family is repeated")
        for plane in self.planes:
            if plane.family is not None and plane.family not in families:
                raise ValueError(f"the plane {plane.key!r} names the family {plane.family!r}, which is not there")

    def item(self, key: str):
        """The element of ``key`` (a plane, intersection, line, cone or cloud), or None."""

        return self._by_key.get(key)

    def plane(self, key: str) -> Optional[StereoPlane]:
        item = self._by_key.get(key)
        return item if isinstance(item, StereoPlane) else None

    def family(self, key: Optional[str]) -> Optional[StereoFamily]:
        return next((f for f in self.families if f.key == key), None)

    def is_empty(self) -> bool:
        """Nothing to draw (RF-21)."""

        return not (self.planes or self.intersections or self.lines or self.cones
                    or any(c.dips.size for c in self.clouds))

    def with_plane(self, key: str, dip: float, dip_direction: float) -> "StereonetData":
        """The same data with the orientation of one plane changed (an edit, RF-11 and RF-12)."""

        from dataclasses import replace

        planes = tuple(replace(p, dip=dip, dip_direction=dip_direction) if p.key == key else p
                       for p in self.planes)
        return StereonetData(planes, self.intersections, self.lines, self.cones, self.clouds,
                             self.families, self.failures_computed)


@dataclass(frozen=True)
class StereonetOptions:
    """The options of the net (RF-7, RF-8): by default equal angle, lower hemisphere, no grid (its
    custom axis 000/00) and the legend on, as the reference programs. ``grid`` is ``"none"``,
    ``"polar"`` (axis 000/90), ``"equatorial"`` (axis 000/00) or ``"custom"`` (axis ``grid_trend``/
    ``grid_plunge``) (spec 003, RF-12 and RF-13); its interval is 10°.

    Change of 2026-12-25 (RF-23): ``pole_symbol``, one of ``SYMBOLS``, and ``pole_size``, in px in
    ``SYMBOL_SIZES``, of the poles; ``intersection_symbol`` and ``intersection_size``, of the
    intersections. ``intersection_symbol`` None draws each one with its own (``StereoIntersection.symbol``);
    a symbol chosen here wins over it for all of them."""

    show_planes: bool = True
    show_poles: bool = True
    show_intersections: bool = True
    show_failures: bool = True
    method: str = "equal_angle"
    hemisphere: str = "lower"
    legend: bool = True
    grid: str = "none"
    grid_trend: float = 0.0
    grid_plunge: float = 0.0
    pole_symbol: str = "square"
    pole_size: float = 7.0
    intersection_symbol: Optional[str] = None
    intersection_size: float = 7.0

    def __post_init__(self):
        _one_of("method", self.method, METHODS)
        _one_of("hemisphere", self.hemisphere, HEMISPHERES)
        _one_of("grid", self.grid, GRIDS)
        object.__setattr__(self, "grid_trend", _finite("grid_trend", self.grid_trend))
        object.__setattr__(self, "grid_plunge", _finite("grid_plunge", self.grid_plunge, -90.0, 90.0))
        _one_of("pole_symbol", self.pole_symbol, SYMBOLS)
        if self.intersection_symbol is not None:
            _one_of("intersection_symbol", self.intersection_symbol, SYMBOLS)
        for name in ("pole_size", "intersection_size"):
            object.__setattr__(self, name, _finite(name, getattr(self, name), *SYMBOL_SIZES))
        for name in ("show_planes", "show_poles", "show_intersections", "show_failures", "legend"):
            object.__setattr__(self, name, bool(getattr(self, name)))

    def to_dict(self) -> dict:
        """The options as a dictionary of plain values, for the program to save (RF-9)."""

        return asdict(self)

    @classmethod
    def from_dict(cls, values: dict) -> "StereonetOptions":
        """The options of a dictionary: a key it lacks takes its default, an unknown one is ignored
        (a file of an older or newer program)."""

        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in dict(values).items() if k in names})
