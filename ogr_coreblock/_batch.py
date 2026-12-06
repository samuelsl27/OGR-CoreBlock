# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Batches: how every calculation of the core takes and gives its cases (AGENTS.md, rule 3).

Spec 002 (RF-7, RF-20) and plan 002: a calculation takes arrays whose first dimension is the
number of cases N (an angle has shape ``(N,)``, a vector ``(N, 3)``, a matrix ``(N, 3, 3)``) and
gives arrays of N results. A scalar is a batch of one, and a batch of one spreads over the others
(one declination for N azimuths). A case that cannot be computed does not stop the batch: it gets
a code (:class:`ogr_coreblock.orientation.Code`), ``valid`` False and NaN in its values. Shapes
that do not fit together are the caller's mistake, not a case's: they raise ``ValueError``.
"""

from __future__ import annotations

import numpy as np


def to_batch(*items: tuple[object, int | tuple[int, ...]]) -> tuple[list[np.ndarray], int]:
    """The arrays of ``items`` as batches of a common size N, and N.

    Each item is ``(value, core)``: ``core`` is the shape of one case, either as a tuple (``()``
    for an angle, ``(2,)`` for a point of the stereonet, ``(3,)`` for a vector) or as the number of
    its dimensions of 3 components (0 for an angle, 1 for a vector, 2 for a matrix). A value with
    exactly the dimensions of one case is one case; with one more, a batch. Batches of 1 spread to
    N; any other mismatch raises ``ValueError``."""

    arrays = []
    for value, core in items:
        shape = tuple(core) if isinstance(core, tuple) else (3,) * core
        array = np.asarray(value, dtype=float)
        if array.ndim == len(shape):
            array = array[np.newaxis]
        if array.ndim != len(shape) + 1:
            raise ValueError(f"expected {len(shape)} or {len(shape) + 1} dimensions, got shape {array.shape}")
        if array.shape[1:] != shape:
            raise ValueError(f"a case must have shape {shape}, got shape {array.shape}")
        arrays.append(array)
    sizes = {len(array) for array in arrays} - {1}
    if len(sizes) > 1:
        raise ValueError(f"the batches have different sizes: {sorted(sizes)}")
    n = sizes.pop() if sizes else (len(arrays[0]) if arrays else 0)
    return [np.broadcast_to(array, (n, *array.shape[1:])) for array in arrays], n


class Codes:
    """The code of each case of a batch: 0 while it is valid, the first problem found after."""

    def __init__(self, n: int):
        self.code = np.zeros(n, dtype=np.int64)

    def flag(self, mask: np.ndarray, code: int) -> None:
        """Give ``code`` to the cases of ``mask`` that have none yet: the first problem wins."""

        self.code[(self.code == 0) & np.asarray(mask, dtype=bool)] = int(code)

    def not_finite(self, array: np.ndarray, code: int) -> None:
        """Flag the cases where some component of ``array`` is NaN or infinite."""

        # all over the dimensions of one case; works for N = 0 too (a reshape to (0, -1) does not)
        finite = np.isfinite(array).all(axis=tuple(range(1, np.ndim(array))))
        self.flag(~finite, code)

    @property
    def valid(self) -> np.ndarray:
        return self.code == 0

    def nan(self, values: np.ndarray) -> np.ndarray:
        """``values`` (first dimension N) with NaN in the invalid cases."""

        out = np.array(values, dtype=float)
        out[~self.valid] = np.nan
        return out

    def false(self, flags: np.ndarray) -> np.ndarray:
        """``flags`` (booleans of the N cases) with False in the invalid cases."""

        return np.asarray(flags, dtype=bool) & self.valid
