# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the calculations of spec 008 return (RF-1, RF-8, RF-14–RF-18, RF-20).

Every result is a named tuple of arrays whose first dimension is the number of cases N (a block
with its M bolts or its m faces), with ``valid`` (bool) and ``code`` (int, a
:class:`~ogr_coreblock.orientation.Code`) per case. An invalid case has NaN in its real values,
``NONE`` (0) in its modes and −1 in its faces. Forces in kN, lengths in m, areas in m², points and
vectors in the global axes x East, y North, z up.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np


class BoltCrossingResult(NamedTuple):
    """How M bolts cross their block (RF-1, RF-2).

    Per bolt (N, M): ``inside``, the length Lw inside the block from the face it enters by to the
    joint it leaves by; ``anchored``, the length La from that joint to the end of the bolt (0 when it
    does not act); ``face``, the half-space it leaves by (−1 if none); ``normal`` (N, M, 3), the
    outward unit normal of that half-space (NaN if none); ``entry`` and ``exit`` (N, M, 3), the
    points where it enters and leaves the block (NaN if it misses it, and ``exit`` NaN if it ends
    inside); ``reason``, 0 when the bolt acts or why it does not (``BOLT_MISSES_BLOCK``,
    ``BOLT_NOT_FROM_FREE_FACE``, ``BOLT_ENDS_INSIDE``, ``BOLT_NOT_THROUGH_JOINT``)."""

    inside: np.ndarray
    anchored: np.ndarray
    face: np.ndarray
    normal: np.ndarray
    entry: np.ndarray
    exit: np.ndarray
    reason: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class CapacityResult(NamedTuple):
    """The tensile capacity of bolts from their force diagrams (RF-3–RF-8).

    ``capacity`` (N, M) in kN and ``failure`` (N, M), the :class:`BoltFailure` that limits it
    (``NONE`` without anchorage)."""

    capacity: np.ndarray
    failure: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class BoltForceResult(NamedTuple):
    """The forces of M bolts on their block (RF-10–RF-15).

    Per bolt (N, M): ``capacity``, the tensile capacity of its diagram (kN); ``efficiency``, its
    orientation efficiency (1 when not used, NaN without anchorage); ``deformation``, its
    :class:`DeformationMode`; ``failure``, its :class:`BoltFailure`; ``magnitude`` and ``force``
    (N, M, 3), the force it applies: tension along the bolt or shear against the movement. Per case
    (N, 3): ``active`` and ``passive``, the sums of the forces of the active and of the passive
    bolts, which spec 006 takes in ``active`` and ``passive``."""

    capacity: np.ndarray
    efficiency: np.ndarray
    deformation: np.ndarray
    failure: np.ndarray
    magnitude: np.ndarray
    force: np.ndarray
    active: np.ndarray
    passive: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class BoltDiagramResult(NamedTuple):
    """The force diagrams of N bolts placed in space (RF-24).

    ``base`` (N, K, 3), the points of the bolt where it is evaluated, from the head (m); ``up`` (N, 3), the
    unit vector the diagram rises along; ``capacity`` (N, K) at each point (kN); ``failure`` (N, K − 1), the
    :class:`BoltFailure` of each stretch between two of them."""

    base: np.ndarray
    up: np.ndarray
    capacity: np.ndarray
    failure: np.ndarray
    valid: np.ndarray
    code: np.ndarray

    def strokes(self, scale) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(starts, ends, failure) of the K + 1 strokes of each diagram, (N, K + 1, 3) twice and (N, K + 1):
        the line from the head up to the diagram, the diagram and the line from it down to the end, each with
        the mode it is coloured by. ``scale``: metres drawn for each kN, one for all or one per bolt (as 0.2 ·
        the longest bolt / the largest capacity drawn)."""

        scale = np.broadcast_to(np.asarray(scale, dtype=float), self.capacity.shape[:1])
        points = self.base + (scale[:, None] * self.capacity)[:, :, None] * self.up[:, None, :]
        starts = np.concatenate([self.base[:, :1], points], axis=1)
        ends = np.concatenate([points, self.base[:, -1:]], axis=1)
        return starts, ends, np.concatenate([self.failure[:, :1], self.failure, self.failure[:, -1:]], axis=1)


class IntersectionMarkResult(NamedTuple):
    """The marks of where N bolts cross their joints (RF-25): ``point`` (N, 3) and the three strokes of the
    cross, ``starts`` and ``ends`` (N, 3, 3), in m."""

    point: np.ndarray
    starts: np.ndarray
    ends: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class ShotcreteResult(NamedTuple):
    """The shotcrete on the faces of a block (RF-16, RF-17).

    Per face (N, m): ``perimeter``, the length of its edges with joints (m); ``capacity``, its shear
    capacity τ · t · perimeter (kN), 0 on a face without shotcrete. Per case: ``force`` (N, 3), the
    sum of the capacities, each normal to its face and towards the rock, a passive force; ``weight``
    (N, 3), the weight of the shotcrete, vertical and downwards, an active force; ``area`` (N,), the
    area with shotcrete (m²)."""

    perimeter: np.ndarray
    capacity: np.ndarray
    force: np.ndarray
    weight: np.ndarray
    area: np.ndarray
    valid: np.ndarray
    code: np.ndarray


class PressureForceResult(NamedTuple):
    """The force of a support pressure on the faces of a block (RF-18).

    ``force`` (N, m, 3), p · A of each face along its direction; ``active`` and ``passive`` (N, 3),
    the sums of the faces declared active and passive."""

    force: np.ndarray
    active: np.ndarray
    passive: np.ndarray
    valid: np.ndarray
    code: np.ndarray
