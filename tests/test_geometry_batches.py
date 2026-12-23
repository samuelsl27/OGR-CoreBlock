# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Specs 004 and 013: every calculation of ``ogr_coreblock.geometry`` in batches, the invariances of a block
and the performance (RF-15, RF-18, «Rendimiento»)."""

from __future__ import annotations

import importlib
import time

import numpy as np

from ogr_coreblock.geometry import apex_height, block, cut, extent, segment_crossing
from ogr_coreblock.orientation import Code
from ogr_coreblock.public import PUBLIC

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = (
    "test_ten_thousand_cut_tetrahedra_with_all_their_measures_in_less_than_a_second",
    "test_ten_thousand_blocks_scaled_to_two_limits_in_less_than_two_seconds",
    "test_two_hundred_thousand_segments_cross_their_blocks_in_less_than_half_a_second",
    "test_a_block_of_sixty_parts_with_all_its_measures_in_less_than_twenty_milliseconds",
    "test_a_block_of_a_hundred_parts_with_all_its_measures_in_less_than_thirty_five_milliseconds",
    "test_one_block_of_two_parts_with_all_its_measures_in_less_than_a_millisecond",
)


def _calculations():
    """(name, function, example) of every public calculation of spec 004."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.geometry."):
            module, _, attribute = entry.name.rpartition(".")
            yield entry.name, getattr(importlib.import_module(module), attribute), entry.example


def test_every_calculation_of_the_spec_is_checked():
    assert len(list(_calculations())) == 16  # 12 of spec 004 and 4 of spec 013 and those of spec 013


def test_an_empty_batch_gives_empty_results():
    rng = np.random.default_rng(40)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg))) for arg in case))
        for field, value in zip(result._fields, result):
            assert np.shape(value)[0] == 0, (name, field, np.shape(value))


def test_an_invalid_case_inside_a_batch_does_not_change_the_others():
    rng = np.random.default_rng(41)
    for name, function, example in _calculations():
        cases = [example(rng) for _ in range(5)]
        args = [np.stack([np.asarray(case[i], dtype=float) for case in cases]) for i in range(len(cases[0]))]
        args[0][2] = np.nan  # the first datum of the middle case
        batch = function(*args)
        assert not batch.valid[2] and batch.code[2] != Code.OK, name
        for field, value in zip(batch._fields, batch):
            if field in ("valid", "code"):
                continue
            row = np.asarray(value)[2]
            if row.dtype.kind == "f":
                assert np.isnan(row).all(), (name, field, row)
            elif row.dtype.kind == "b":
                assert not row.any(), (name, field, row)
            else:  # indices: −1; the reason of a removability: 0
                assert (row == (0 if field == "reason" else -1)).all(), (name, field, row)
        for i in (0, 1, 3, 4):
            alone = function(*(arg[i] for arg in args))
            for field, a, b in zip(batch._fields, batch, alone):
                assert np.allclose(np.asarray(a)[i], np.asarray(b)[0], equal_nan=True), (name, field, i)


# ------------------------------------------------------------ invariances (RF-15)


def _tetrahedra_with_two_cuts(rng, n):
    """n random tetrahedra about the origin (sizes of about 1 m), each cut by two planes (a crack
    and a berm): 6 half-spaces."""

    corners = np.array([[1.0, 1.0, 1.0], [1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]])
    normals = -corners + rng.normal(scale=0.2, size=(n, 4, 3))
    ds = rng.uniform(0.5, 2.0, (n, 4))
    cuts = rng.normal(size=(n, 2, 3))
    return np.concatenate([normals, cuts], axis=1), np.concatenate([ds, rng.uniform(0.2, 1.0, (n, 2))], axis=1)


def _rotation(rng):
    q, r = np.linalg.qr(rng.normal(size=(3, 3)))
    q = q * np.sign(np.diag(r))
    return q if np.linalg.det(q) > 0 else -q


def test_a_block_does_not_change_with_rotations_and_translations():
    rng = np.random.default_rng(42)
    normals, ds = _tetrahedra_with_two_cuts(rng, 200)
    base = block(normals, ds)
    ok = base.valid
    assert ok.sum() > 150
    size = np.cbrt(np.where(ok, base.volume, 1.0))
    for _ in range(3):
        rotation = _rotation(rng)
        shift = rng.uniform(-10.0, 10.0, 3)  # up to 10 times the size
        moved = block(normals @ rotation.T, ds + (normals @ rotation.T) @ shift)
        assert (moved.valid == ok).all()
        assert np.allclose(moved.volume[ok], base.volume[ok], rtol=1e-12, atol=0)
        assert np.allclose(moved.face_area[ok], base.face_area[ok], rtol=0, atol=1e-12 * size[ok, None] ** 2 * 10)
        assert np.allclose(moved.centroid[ok], base.centroid[ok] @ rotation.T + shift, rtol=0,
                           atol=1e-12 * 10 * size[ok, None] * 10)
        assert np.allclose(moved.persistence[ok], base.persistence[ok], rtol=0, atol=1e-12 * 10 * size[ok, None])


def test_a_block_far_from_the_origin_keeps_its_measures():
    rng = np.random.default_rng(43)
    normals, ds = _tetrahedra_with_two_cuts(rng, 200)
    base = block(normals, ds)
    ok = base.valid
    # 10⁶ m away (spec 004, changed on 2026-12-06): 1e-8 of the size L of the block, about 10 times
    # the error that writing each d ~ 10⁶ m to 16 digits brings by itself (half an ulp moves the
    # planes by ~1e-10 m); the reference point adds nothing to it
    shift = np.array([6.0e5, 8.0e5, 0.0])
    far = block(normals, ds + normals @ shift)
    assert (far.valid == ok).all()
    size = np.cbrt(base.volume[ok])
    assert (np.abs(far.volume[ok] - base.volume[ok]) <= 1e-8 * size ** 3).all()
    assert (np.abs(far.face_area[ok] - base.face_area[ok]) <= 1e-8 * size[:, None] ** 2).all()
    assert (np.abs(far.persistence[ok] - base.persistence[ok]) <= 1e-8 * size[:, None]).all()
    assert (np.abs(far.centroid[ok] - shift - base.centroid[ok]) <= 1e-8 * size[:, None]).all()


# ------------------------------------------------------------ performance (spec 004, «Rendimiento»)


def _best_of_three(function, *args) -> float:
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        function(*args)
        best = min(best, time.perf_counter() - start)
    return best


def test_ten_thousand_cut_tetrahedra_with_all_their_measures_in_less_than_a_second():
    rng = np.random.default_rng(44)
    normals, ds = _tetrahedra_with_two_cuts(rng, 10_000)

    def measure(normals, ds):
        result = block(normals, ds)
        apex_height(result.vertices[:, 0], normals[:, 4:5], ds[:, 4:5])
        extent(result.vertices[:, 0], [0.0, 0.0, 1.0])

    assert (seconds := _best_of_three(measure, normals, ds)) < 1.0, seconds


def test_two_hundred_thousand_segments_cross_their_blocks_in_less_than_half_a_second():
    rng = np.random.default_rng(45)
    normals, ds = _tetrahedra_with_two_cuts(rng, 10_000)
    normals, ds = np.repeat(normals, 20, axis=0), np.repeat(ds, 20, axis=0)  # 20 bolts per block
    starts = rng.uniform(-2.0, 2.0, (len(ds), 3))
    ends = starts + rng.normal(size=(len(ds), 3)) * 3.0
    assert (seconds := _best_of_three(segment_crossing, normals, ds, starts, ends)) < 0.5, seconds


def test_a_block_of_sixty_parts_with_all_its_measures_in_less_than_twenty_milliseconds():
    """Spec 004, RF-24: the composite block of a tunnel wedge of I-005, 6 half-spaces per part."""

    from test_geometry_blocks import fan_block

    normals, ds, layout = fan_block(60)
    assert block(normals, ds, layout=layout).valid[0]
    assert (seconds := _best_of_three(lambda: block(normals, ds, layout=layout))) < 0.020, seconds


def test_a_block_of_a_hundred_parts_with_all_its_measures_in_less_than_thirty_five_milliseconds():
    """Spec 004, RF-24: the time does not grow with the square of the parts any more."""

    from test_geometry_blocks import fan_block

    normals, ds, layout = fan_block(100)
    assert block(normals, ds, layout=layout).valid[0]
    assert (seconds := _best_of_three(lambda: block(normals, ds, layout=layout))) < 0.035, seconds


def _roof_wedge():
    """A wedge over a roof of two sides: three joints that meet at its apex, two free sides and the
    partition between its two convex parts, 6 half-spaces in all (spec 004, RF-25)."""

    from ogr_coreblock.geometry import BlockLayout, FaceKind

    dip, ways = np.radians(55.0), np.radians([90.0, 210.0, 330.0])
    joints = np.stack([np.sin(dip) * np.cos(ways), np.sin(dip) * np.sin(ways), np.full(3, np.cos(dip))], axis=1)
    normals = np.vstack([joints, [[0.3, 0.0, -1.0], [-0.3, 0.0, -1.0], [1.0, 0.0, 0.0]]])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    kinds = [FaceKind.JOINT] * 3 + [FaceKind.FREE] * 2 + [FaceKind.PARTITION]
    layout = BlockLayout(kinds, parts=[[1, 1, 1, 1, 0, -1], [1, 1, 1, 0, 1, 1]])
    return normals, np.array([1.7, 1.7, 1.7, 0.0, 0.0, 0.0]), layout


def test_one_block_of_two_parts_with_all_its_measures_in_less_than_a_millisecond():
    """Spec 004, RF-25: the fixed cost of a call, which a sequential search pays every time. The best of
    many calls, because each is short."""

    normals, ds, layout = _roof_wedge()
    assert block(normals, ds, layout=layout).valid[0]
    seconds = min(_best_of_three(lambda: block(normals, ds, layout=layout)) for _ in range(100))
    assert seconds < 0.001, seconds


def test_the_short_ways_of_the_geometry_give_the_bits_of_numpy():
    """RF-25: what is written for a few rows changes no number, not even its last figure."""

    from ogr_coreblock.geometry._small import cross, pairs

    rng = np.random.default_rng(25)
    for shape_a, shape_b in (((3,), (3,)), ((7, 3), (7, 3)), ((4, 1, 3), (4, 5, 3)), ((0, 3), (0, 3))):
        a, b = rng.normal(size=shape_a) * 1e6, rng.normal(size=shape_b)
        assert np.array_equal(cross(a, b), np.cross(a, b)), (shape_a, shape_b)
    for m in (0, 1, 2, 6, 20):
        assert all(np.array_equal(got, want) for got, want in zip(pairs(m), np.triu_indices(m, 1))), m


def test_a_block_alone_and_in_a_batch_differ_only_in_the_last_figures():
    """RF-23, change of 2026-12-23: the same numbers at 1e-12 relative; not promised to the last bit."""

    normals, ds, layout = _roof_wedge()
    alone = block(normals, ds, layout=layout)
    assert alone.valid[0]
    for n in (2, 9, 64):
        batch = block(np.repeat(normals[None], n, axis=0), np.repeat(ds[None], n, axis=0), layout=layout)
        for field in ("volume", "face_area", "centroid", "persistence"):
            one, many = np.asarray(getattr(alone, field))[0], np.asarray(getattr(batch, field))
            assert np.allclose(many, one, rtol=1e-12, atol=1e-12, equal_nan=True), (field, n)


def test_a_cut_does_not_move_what_it_does_not_cut():
    # rule 7 for cut: the side kept moves the volume
    normals = np.vstack([np.eye(3), -np.eye(3)])
    ds = np.full(6, 0.5)
    lower = cut(normals, ds, [0.0, 0.0, 1.0], 0.25)
    upper = cut(normals, ds, [0.0, 0.0, -1.0], -0.25)
    assert abs(block(lower.normals, lower.ds).volume[0] - 0.75) < 1e-12
    assert abs(block(upper.normals, upper.ds).volume[0] - 0.25) < 1e-12


# ------------------------------------------------------------ spec 013: scaling (RF-10, «Rendimiento»)


def test_ten_thousand_blocks_scaled_to_two_limits_in_less_than_two_seconds():
    """Spec 013, «Rendimiento»: 10⁴ tetrahedra with a free face, scaled about a point of it (a
    homothety) to a limit of persistence of one joint and of volume, best of three."""

    from ogr_coreblock.geometry import BlockLayout, FaceKind, block, scale_block

    rng = np.random.default_rng(1310)
    n = 10_000
    corners = np.array([[1.0, 1.0, 1.0], [1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]])
    normals = -corners + rng.normal(scale=0.2, size=(n, 4, 3))
    ds = rng.uniform(0.5, 2.0, (n, 4))
    layout = BlockLayout((FaceKind.FREE, FaceKind.JOINT, FaceKind.JOINT, FaceKind.JOINT))
    centre = block(normals, ds, layout).face_centroid[:, 0]
    persistence = np.full((n, 4), np.nan)
    persistence[:, 1] = rng.uniform(0.5, 3.0, n)
    volume = rng.uniform(0.05, 2.0, n)
    best = np.inf
    for _ in range(3):
        start = time.perf_counter()
        result = scale_block(normals, ds, centre, persistence_limit=persistence, volume_limit=volume, layout=layout)
        best = min(best, time.perf_counter() - start)
    assert result.valid.mean() > 0.95 and (result.factor[result.valid] < 1.0).any()
    assert best < 2.0, best
