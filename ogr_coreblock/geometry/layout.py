# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What each half-space of a block is, and how the block is made of convex parts (spec 004).

A block is the intersection of the half-spaces nᵢ · x ≤ dᵢ (RF-1). Its layout says, for each
half-space i, its kind (:class:`FaceKind`) and an index the program chooses (the number of the
joint, the segment of the section, the clipping surface), and which convex parts use it (RF-19).
The layout is the same for every block of a batch (RF-18): the samples change the normals and the
d, never what each half-space is.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class FaceKind(IntEnum):
    """The kind of a half-space of a block (spec 004, RF-1). The values are public interface."""

    #: a joint: the block slides on it, water pushes on it
    JOINT = 0
    #: a free face: the slope face, the upper face, the surface of the excavation
    FREE = 1
    #: a plane that clips the block without being a joint: a truncation, a berm, a tunnel end
    CLIP = 2
    #: a plane that splits a non-convex block into convex parts: not a face of the block (RF-19)
    PARTITION = 3


@dataclass(frozen=True, init=False)
class BlockLayout:
    """The kinds, the indices and the convex parts of the m half-spaces of a block.

    ``kinds``: m :class:`FaceKind` values. ``sources``: m integers chosen by the program (by
    default 0 … m − 1). ``parts``: one row of m values per convex part: 0 if the part does not use
    the half-space, 1 if it uses it as given, −1 if it uses it turned round (only a partition may be
    turned round: it is the side of one part and the other side of the next). By default one part
    that uses them all. A layout that does not fit raises ``ValueError``."""

    kinds: tuple[int, ...]
    sources: tuple[int, ...]
    parts: tuple[tuple[int, ...], ...]

    def __init__(self, kinds, sources=None, parts=None):
        kinds = tuple(int(kind) for kind in kinds)
        m = len(kinds)
        if m == 0:
            raise ValueError("a block needs at least one half-space")
        known = {int(kind) for kind in FaceKind}
        if any(kind not in known for kind in kinds):
            raise ValueError(f"unknown kind of half-space in {kinds}; the kinds are {sorted(known)}")
        sources = tuple(range(m)) if sources is None else tuple(int(source) for source in sources)
        if len(sources) != m:
            raise ValueError(f"{len(sources)} sources for {m} half-spaces")
        parts = ((1,) * m,) if parts is None else tuple(tuple(int(v) for v in part) for part in parts)
        if not parts:
            raise ValueError("a block needs at least one part")
        for part in parts:
            if len(part) != m:
                raise ValueError(f"a part has {len(part)} values for {m} half-spaces")
            if any(v not in (-1, 0, 1) for v in part):
                raise ValueError(f"a part uses a half-space with 1, turned round with −1 or not at all with 0, not {part}")
            if not any(part):
                raise ValueError("a part uses no half-space")
            if any(v == -1 and kind != FaceKind.PARTITION for v, kind in zip(part, kinds)):
                raise ValueError("only a partition may be turned round in a part")
        object.__setattr__(self, "kinds", kinds)
        object.__setattr__(self, "sources", sources)
        object.__setattr__(self, "parts", parts)

    @classmethod
    def default(cls, m: int) -> BlockLayout:
        """m joints numbered 0 … m − 1 in one convex part."""

        return cls((FaceKind.JOINT,) * int(m))

    @property
    def m(self) -> int:
        """The number of half-spaces."""

        return len(self.kinds)

    @property
    def n_parts(self) -> int:
        return len(self.parts)

    def check(self, m: int) -> None:
        """``ValueError`` unless the layout is for m half-spaces."""

        if int(m) != self.m:
            raise ValueError(f"the layout is for {self.m} half-spaces, the block has {m}")

    def cut(self, kind: int = FaceKind.CLIP, source: int = -1) -> BlockLayout:
        """The layout with one more half-space at the end, of the given kind, used as given by every
        part (spec 004, RF-3): the layout of :func:`~ogr_coreblock.geometry.cut`."""

        return BlockLayout(self.kinds + (int(kind),), self.sources + (int(source),),
                           tuple(part + (1,) for part in self.parts))
