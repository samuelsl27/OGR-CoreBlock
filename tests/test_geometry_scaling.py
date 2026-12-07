# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013: the measures of a block that can be limited, scaling it about a centre, the factor of
each limit and the one that governs, and the reduction of a socket wedge to a line (RF-1–RF-9). The
external cases are in ``tests/test_geometry_scaling_validation.py``; the batches and the performance
in ``tests/test_geometry_batches.py``."""

from __future__ import annotations

import numpy as np


# ------------------------------------------------------------ T1: types (RF-5, RF-6)


def test_the_parameters_in_the_order_of_the_ties():
    from ogr_coreblock.geometry import ScaleParameter

    assert [(p.name, int(p)) for p in ScaleParameter] == [
        ("NONE", 0), ("TRACE_LENGTH", 1), ("PERSISTENCE", 2), ("VOLUME", 3), ("WEIGHT", 4),
        ("EXPOSED_AREA", 5), ("APEX_HEIGHT", 6), ("EXTENT", 7)]


def test_the_results_have_the_fields_of_the_plan():
    from ogr_coreblock.geometry import LineScaleResult, MeasuresResult, ScaleResult

    measures = ("trace", "persistence", "volume", "weight", "exposed_area", "apex_height", "extent")
    assert MeasuresResult._fields == (*measures, "valid", "code")
    assert ScaleResult._fields == ("factor", "governing", "face", "ds", *measures, "valid", "code")
    assert LineScaleResult._fields == ("factor", "found", "valid", "code")


# ------------------------------------------------------------ T2: the measures (RF-1)

from ogr_coreblock.geometry import BlockLayout, FaceKind  # noqa: E402

J, F, C, P = FaceKind.JOINT, FaceKind.FREE, FaceKind.CLIP, FaceKind.PARTITION


def trirectangular(a=1.0, b=2.0, c=3.0):
    """The tetrahedron x, y, z ≥ 0, x/a + y/b + z/c ≤ 1: its outward normals and ds, the faces x = 0,
    y = 0, z = 0 and the oblique one, in this order."""

    normals = np.array([[-1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0], [b * c, a * c, a * b]])
    return normals, np.array([0.0, 0.0, 0.0, a * b * c])


def test_the_measures_of_a_tetrahedron_with_one_free_face_by_hand():
    """Free: the oblique face. Its apex height is the distance from the origin to it, 1/√(1/a² + 1/b²
    + 1/c²) = 6/7; the traces of the others on it are the edges BC, AC, AB."""

    from ogr_coreblock.geometry import block_measures

    normals, ds = trirectangular()
    m = block_measures(normals, ds, 26.0, [0.0, 0.0, 1.0], layout=BlockLayout((J, J, J, F)))
    assert m.valid[0], m.code
    assert np.allclose(m.trace[0], [np.sqrt(13.0), np.sqrt(10.0), np.sqrt(5.0), 0.0], rtol=1e-12)
    assert np.allclose(m.persistence[0], [np.sqrt(13.0), np.sqrt(10.0), np.sqrt(5.0), np.sqrt(13.0)], rtol=1e-12)
    assert np.isclose(m.volume[0], 1.0, rtol=1e-12) and np.isclose(m.weight[0], 26.0, rtol=1e-12)
    assert np.isclose(m.exposed_area[0], 3.5, rtol=1e-12)
    assert np.isclose(m.apex_height[0], 6.0 / 7.0, rtol=1e-12)
    assert np.isclose(m.extent[0], 3.0, rtol=1e-12)


def test_longest_and_total_trace_on_two_free_faces():
    """Rule 7: with the faces x = 0 and z = 0 free, the trace of y = 0 is OC = 3 and OA = 1, the
    longest 3 and the total 4; of the oblique face, BC = √13 and AB = √5."""

    from ogr_coreblock.geometry import block_measures

    normals, ds = trirectangular()
    layout = BlockLayout((F, J, F, J))
    longest = block_measures(normals, ds, layout=layout).trace[0]
    total = block_measures(normals, ds, layout=layout, trace="total").trace[0]
    assert np.allclose(longest[[1, 3]], [3.0, np.sqrt(13.0)], rtol=1e-12)
    assert np.allclose(total[[1, 3]], [4.0, np.sqrt(13.0) + np.sqrt(5.0)], rtol=1e-12)
    try:
        block_measures(normals, ds, layout=layout, trace="shortest")
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown kind of trace was accepted")


def test_without_free_faces_weight_or_direction():
    from ogr_coreblock.geometry import block_measures

    normals, ds = trirectangular()
    m = block_measures(normals, ds)  # every half-space a joint
    assert m.valid[0] and np.all(m.trace[0] == 0.0) and m.exposed_area[0] == 0.0
    assert np.isnan(m.apex_height[0]) and np.isnan(m.weight[0]) and np.isnan(m.extent[0])
    assert np.isclose(m.volume[0], 1.0)
    assert np.isnan(block_measures(normals, ds, -1.0).weight[0])


def two_cubes():
    """The box [0, 2] × [0, 1] × [0, 1] as two unit cubes with a partition at x = 1; its top, z = 1,
    free."""

    normals = np.array([[-1.0, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1], [1, 0, 0]])
    ds = np.array([0.0, 2.0, 0.0, 1.0, 0.0, 1.0, 1.0])
    layout = BlockLayout((J, J, J, J, J, F, P), parts=((1, 0, 1, 1, 1, 1, 1), (0, 1, 1, 1, 1, 1, -1)))
    return normals, ds, layout


def test_the_measures_of_a_block_of_two_parts():
    from ogr_coreblock.geometry import block_measures

    normals, ds, layout = two_cubes()
    m = block_measures(normals, ds, layout=layout, direction=[1.0, 0.0, 0.0])
    assert m.valid[0], m.code
    assert np.isclose(m.volume[0], 2.0) and np.isclose(m.exposed_area[0], 2.0)
    assert np.isclose(m.apex_height[0], 1.0) and np.isclose(m.extent[0], 2.0)
    assert np.isclose(m.persistence[0, 5], np.sqrt(5.0)) and np.isclose(m.trace[0, 2], 2.0)


def test_an_invalid_block_has_its_code_and_nan():
    from ogr_coreblock.geometry import block_measures
    from ogr_coreblock.orientation import Code

    normals, ds = trirectangular()
    m = block_measures(normals[:3], ds[:3])  # an open corner: unbounded
    assert not m.valid[0] and m.code[0] == Code.UNBOUNDED_BLOCK
    assert np.isnan(m.volume[0]) and np.isnan(m.trace[0]).all()


# ------------------------------------------------------------ T3: the scaled half-spaces (RF-2, RF-3)


def _vertex_set(result):
    vertices = result.vertices[0].reshape(-1, 3)
    return sorted(map(tuple, np.round(vertices[np.isfinite(vertices).all(axis=1)], 12)))


def test_with_the_still_faces_through_the_centre_it_is_the_homothety():
    """Faces x = 0 and z = 0 free, centre (0, 1, 0) on both: the scaled block has the vertices
    c + s (v − c), and its measures are s, s² and s³ times those of the block."""

    from ogr_coreblock.geometry import block, block_measures, scaled_half_spaces

    normals, ds = trirectangular()
    layout = BlockLayout((F, J, F, J))
    centre = np.array([0.0, 1.0, 0.0])
    big = block(normals, ds, layout)
    m1 = block_measures(normals, ds, 26.0, [1.0, 1.0, 1.0], layout=layout)
    for s in (1.0, 0.7, 0.25, 1e-3):
        scaled = scaled_half_spaces(normals, ds, centre, s, layout=layout)
        assert scaled.valid[0], scaled.code
        assert np.array_equal(scaled.normals[0], normals)
        small = block(scaled.normals, scaled.ds, layout)
        expected = sorted(map(tuple, np.round(centre + s * (big.vertices[0, 0][:4] - centre), 12)))
        assert _vertex_set(small) == expected, (s, _vertex_set(small))
        ms = block_measures(scaled.normals, scaled.ds, 26.0, [1.0, 1.0, 1.0], layout=layout)
        for field, power in (("trace", 1), ("persistence", 1), ("apex_height", 1), ("extent", 1),
                             ("exposed_area", 2), ("volume", 3), ("weight", 3)):
            a, b = getattr(ms, field)[0], getattr(m1, field)[0] * s ** power
            assert np.allclose(a, b, rtol=1e-12, atol=1e-15, equal_nan=True), (s, field, a, b)


def test_what_moves_changes_the_block():
    """Rule 7: with a centre that is not on the free faces, moving them too gives another block."""

    from ogr_coreblock.geometry import scaled_half_spaces

    normals, ds = trirectangular()
    layout = BlockLayout((F, J, F, J))
    centre = [0.1, 0.1, 0.1]
    joints = scaled_half_spaces(normals, ds, centre, 0.5, layout=layout).ds[0]
    every = scaled_half_spaces(normals, ds, centre, 0.5, layout=layout, moves=[True] * 4).ds[0]
    assert np.allclose(joints[[0, 2]], ds[[0, 2]]) and not np.allclose(every[[0, 2]], ds[[0, 2]])
    assert np.allclose(joints[[1, 3]], every[[1, 3]])
    assert np.allclose(every, normals @ centre + 0.5 * (ds - normals @ centre))
    # without a layout every half-space is a joint and moves
    assert np.allclose(scaled_half_spaces(normals, ds, centre, 0.5).ds[0], every)


def test_a_factor_of_one_changes_nothing_and_bad_data_have_their_codes():
    from ogr_coreblock.geometry import scaled_half_spaces
    from ogr_coreblock.orientation import Code

    normals, ds = trirectangular()
    assert np.array_equal(scaled_half_spaces(normals, ds, [0.1, 0.1, 0.1], 1.0).ds[0], ds)
    cases = [([np.nan, 0.0, 0.0], 0.5, Code.POINT_NOT_FINITE),
             ([0.0, -1.0, 0.0], 0.5, Code.SCALE_CENTRE_OUTSIDE),
             ([0.1, 0.1, 0.1], 0.0, Code.SCALE_FACTOR_INVALID),
             ([0.1, 0.1, 0.1], 1.5, Code.SCALE_FACTOR_INVALID),
             ([0.1, 0.1, 0.1], np.nan, Code.SCALE_FACTOR_INVALID)]
    result = scaled_half_spaces(normals, ds, [c for c, _, _ in cases], [s for _, s, _ in cases])
    assert list(result.code) == [code for _, _, code in cases], result.code
    assert np.isnan(result.ds).all() and not result.valid.any()
    # a centre on a joint plane (the edge of the block) is inside it
    assert scaled_half_spaces(normals, ds, [0.0, 1.0, 0.0], 0.5).valid[0]


# ------------------------------------------------------------ T4: scaling to limits (RF-4–RF-8)

#: the oblique face free and the centre on it, inside the three joints: the scaling is a homothety
OBLIQUE = BlockLayout((J, J, J, F))
ON_OBLIQUE = np.array([1.0 / 3.0, 2.0 / 3.0, 1.0])
UP = np.array([0.0, 0.0, 1.0])

#: each limit by its name, the measure it limits and the power of s it scales with
LIMITS = (("trace_limit", "trace", 1), ("persistence_limit", "persistence", 1), ("volume_limit", "volume", 3),
          ("weight_limit", "weight", 3), ("area_limit", "exposed_area", 2), ("apex_limit", "apex_height", 1),
          ("extent_limit", "extent", 1))


def _parameters():
    from ogr_coreblock.geometry import ScaleParameter as S

    return {"trace": S.TRACE_LENGTH, "persistence": S.PERSISTENCE, "volume": S.VOLUME, "weight": S.WEIGHT,
            "exposed_area": S.EXPOSED_AREA, "apex_height": S.APEX_HEIGHT, "extent": S.EXTENT}


PARAMETER = _parameters()


def _maximum():
    from ogr_coreblock.geometry import block_measures

    normals, ds = trirectangular()
    return normals, ds, block_measures(normals, ds, 26.0, UP, layout=OBLIQUE)


def _limits(maximum, ratios: dict) -> dict:
    """The limit of each parameter that gives its factor in ``ratios`` (by the name of the limit), the
    others absent; a trace or persistence limit on face 0 only."""

    limits = {}
    for name, field, power in LIMITS:
        if name in ratios:
            value = getattr(maximum, field)[0]
            if value.ndim:
                row = np.full(4, np.nan)
                row[0] = value[0] * ratios[name] ** power
                limits[name] = row
            else:
                limits[name] = value * ratios[name] ** power
    return limits


def test_each_parameter_governs_when_it_is_the_most_restrictive():
    from ogr_coreblock.geometry import ScaleParameter, scale_block

    normals, ds, maximum = _maximum()
    names = [name for name, _, _ in LIMITS]
    for name, field, _ in LIMITS:
        ratios = {other: 0.8 for other in names}
        ratios[name] = 0.5
        result = scale_block(normals, ds, ON_OBLIQUE, unit_weight=26.0, direction=UP, layout=OBLIQUE,
                             **_limits(maximum, ratios))
        assert result.valid[0], (name, result.code)
        assert np.isclose(result.factor[0], 0.5, rtol=1e-12), (name, result.factor)
        assert result.governing[0] == PARAMETER[field], (name, result.governing)
        assert result.face[0] == (0 if field in ("trace", "persistence") else -1), (name, result.face)
        limit = _limits(maximum, {name: 0.5})[name]
        value = getattr(result, field)[0]
        assert np.isclose(np.ravel(value)[0], np.ravel(limit)[0], rtol=1e-12), (name, value, limit)


def test_the_factor_of_each_kind_of_limit_is_the_ratio_to_its_power():
    """Linear: limit/current; area: its square root; volume and weight: its cube root."""

    from ogr_coreblock.geometry import scale_block

    normals, ds, maximum = _maximum()
    for name, field, power in LIMITS:
        result = scale_block(normals, ds, ON_OBLIQUE, unit_weight=26.0, direction=UP, layout=OBLIQUE,
                             **_limits(maximum, {name: 0.3}))
        assert np.isclose(result.factor[0], 0.3, rtol=1e-12), (name, result.factor)
        # the scaled block is the homothetic one: every measure times s to its power
        for _, other, k in LIMITS:
            a, b = getattr(result, other)[0], getattr(maximum, other)[0] * 0.3 ** k
            assert np.allclose(a, b, rtol=1e-12, atol=1e-15), (name, other, a, b)


def test_without_limits_or_with_loose_ones_the_block_is_not_scaled():
    from ogr_coreblock.geometry import ScaleParameter, scale_block

    normals, ds, maximum = _maximum()
    for limits in ({}, _limits(maximum, {name: 1.5 for name, _, _ in LIMITS}),
                   _limits(maximum, {name: 1.0 for name, _, _ in LIMITS})):
        result = scale_block(normals, ds, ON_OBLIQUE, unit_weight=26.0, direction=UP, layout=OBLIQUE, **limits)
        assert result.factor[0] == 1.0 and result.governing[0] == ScaleParameter.NONE and result.face[0] == -1
        assert np.allclose(result.ds[0], ds) and np.isclose(result.volume[0], maximum.volume[0])


def test_a_parameter_that_is_zero_never_governs():
    """The trace of the free face on itself is 0: its limit does nothing."""

    from ogr_coreblock.geometry import ScaleParameter, scale_block

    normals, ds, _ = _maximum()
    result = scale_block(normals, ds, ON_OBLIQUE, trace_limit=[np.nan, np.nan, np.nan, 0.1], layout=OBLIQUE)
    assert result.factor[0] == 1.0 and result.governing[0] == ScaleParameter.NONE


def test_a_tie_goes_to_the_first_in_the_order():
    """Faces 0 and 3 have the same persistence, √13, and the trace of face 0 is √13 too."""

    from ogr_coreblock.geometry import ScaleParameter, scale_block

    normals, ds, _ = _maximum()
    half = np.sqrt(13.0) / 2.0
    result = scale_block(normals, ds, ON_OBLIQUE, persistence_limit=[half, np.nan, np.nan, half], layout=OBLIQUE)
    assert result.governing[0] == ScaleParameter.PERSISTENCE and result.face[0] == 0
    result = scale_block(normals, ds, ON_OBLIQUE, [half, np.nan, np.nan, np.nan], [half, np.nan, np.nan, half],
                         layout=OBLIQUE)
    assert result.governing[0] == ScaleParameter.TRACE_LENGTH and result.face[0] == 0
    assert np.isclose(result.factor[0], 0.5, rtol=1e-12)


def test_the_scaled_half_spaces_are_those_of_the_result():
    from ogr_coreblock.geometry import block_measures, scale_block, scaled_half_spaces

    normals, ds, _ = _maximum()
    result = scale_block(normals, ds, ON_OBLIQUE, volume_limit=0.2, layout=OBLIQUE)
    again = scaled_half_spaces(normals, ds, ON_OBLIQUE, result.factor, layout=OBLIQUE)
    assert np.allclose(again.ds, result.ds, rtol=1e-14)
    assert np.isclose(block_measures(normals, result.ds, layout=OBLIQUE).volume[0], 0.2, rtol=1e-12)


def test_bad_limits_have_their_codes():
    from ogr_coreblock.geometry import scale_block
    from ogr_coreblock.orientation import Code

    normals, ds, _ = _maximum()
    cases = [(dict(volume_limit=0.0), Code.SCALE_LIMIT_INVALID),
             (dict(apex_limit=-1.0), Code.SCALE_LIMIT_INVALID),
             (dict(area_limit=np.inf), Code.SCALE_LIMIT_INVALID),
             (dict(trace_limit=[np.nan, -2.0, np.nan, np.nan]), Code.SCALE_LIMIT_INVALID),
             (dict(weight_limit=10.0), Code.UNIT_WEIGHT_INVALID),
             (dict(weight_limit=10.0, unit_weight=-26.0), Code.UNIT_WEIGHT_INVALID),
             (dict(extent_limit=1.0), Code.VECTOR_NOT_FINITE),
             (dict(extent_limit=1.0, direction=[0.0, 0.0, 0.0]), Code.VECTOR_ZERO)]
    for limits, code in cases:
        result = scale_block(normals, ds, ON_OBLIQUE, layout=OBLIQUE, **limits)
        assert result.code[0] == code and not result.valid[0], (limits, result.code)
        assert np.isnan(result.factor[0]) and result.governing[0] == -1 and np.isnan(result.ds[0]).all()
    result = scale_block(normals, ds, [0.0, -1.0, 0.0], volume_limit=0.5, layout=OBLIQUE)
    assert result.code[0] == Code.SCALE_CENTRE_OUTSIDE
    # a weight or extent that is not limited needs no unit weight or direction
    assert scale_block(normals, ds, ON_OBLIQUE, volume_limit=0.5, layout=OBLIQUE).valid[0]


# ------------------------------------------------------------ T5: scaling that is not a homothety (RF-4)

CLIPPED = BlockLayout((J, J, J, F, C))


def _clipped():
    """The tetrahedron with its oblique face free, clipped by z ≤ 2: a plane that does not go
    through the centre (1/3, 2/3, 1), so the scaling is not a homothety."""

    normals, ds = trirectangular()
    return np.vstack([normals, [0.0, 0.0, 1.0]]), np.append(ds, 2.0)


def test_a_limit_is_met_by_bisection_when_a_still_face_is_off_the_centre():
    from ogr_coreblock.geometry import ScaleParameter, block_measures, scale_block

    normals, ds = _clipped()
    maximum = block_measures(normals, ds, direction=UP, layout=CLIPPED)
    assert np.isclose(maximum.extent[0], 2.0)
    for limits, field, parameter, target in ((dict(volume_limit=0.3), "volume", ScaleParameter.VOLUME, 0.3),
                                             (dict(extent_limit=1.0), "extent", ScaleParameter.EXTENT, 1.0),
                                             (dict(area_limit=1.0), "exposed_area", ScaleParameter.EXPOSED_AREA, 1.0)):
        result = scale_block(normals, ds, ON_OBLIQUE, direction=UP, layout=CLIPPED, **limits)
        assert result.valid[0] and 0.0 < result.factor[0] < 1.0, (field, result)
        assert result.governing[0] == parameter
        value = getattr(result, field)[0]
        assert value <= target and np.isclose(value, target, rtol=1e-9), (field, value)
        # it is not the homothety: the clip plane did not move
        assert result.ds[0, 4] == 2.0


def _random_clipped_blocks(rng, count):
    """Random tetrahedra about the origin with their first face free and a clip plane that cuts
    them away from the centroid of the free face, each with that centroid as the centre (on the free
    face, as a program puts it)."""

    from ogr_coreblock.geometry import block

    corners = np.array([[1.0, 1.0, 1.0], [1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]])
    blocks = []
    while len(blocks) < count:
        normals = -corners + rng.normal(scale=0.2, size=(4, 3))
        ds = rng.uniform(0.5, 2.0, 4)
        clip = rng.normal(size=3)
        tetra = block(normals, ds)
        if not tetra.valid[0]:
            continue
        vertices = tetra.vertices[0, 0][:4]
        heights = vertices @ clip
        cut = np.quantile(heights, 0.7)  # cuts off a corner, not through the centroid
        normals = np.vstack([normals, clip])
        ds = np.append(ds, cut)
        clipped = block(normals, ds, BlockLayout((F, J, J, J, C)))
        centre = clipped.face_centroid[0, 0]
        if clipped.valid[0] and np.isfinite(centre).all() and abs(centre @ clip - cut) > 1e-3:
            blocks.append((normals, ds, centre))
    return blocks


def test_the_measures_of_nested_blocks_grow_with_the_factor_in_a_hundred_random_blocks():
    """«Validación numérica»: with the centre inside, the scaled blocks are nested, and their volume,
    weight, exposed area, apex height, extent and the measures of the still faces (the free one and
    the clip) do not shrink as s grows."""

    from ogr_coreblock.geometry import block_measures, scaled_half_spaces

    layout = BlockLayout((F, J, J, J, C))
    rng = np.random.default_rng(1300)
    factors = np.linspace(0.1, 1.0, 10)
    for normals, ds, centre in _random_clipped_blocks(rng, 100):
        scaled = scaled_half_spaces(normals, ds, np.tile(centre, (10, 1)), factors, layout=layout)
        m = block_measures(scaled.normals, scaled.ds, 26.0, [0.3, -0.5, 0.8], layout=layout)
        assert m.valid.all(), m.code
        for field, columns in (("volume", None), ("weight", None), ("exposed_area", None), ("apex_height", None),
                               ("extent", None), ("persistence", [0, 4]), ("trace", [4])):
            values = getattr(m, field).reshape(10, -1)
            values = values if columns is None else values[:, columns]
            step = np.diff(values, axis=0)
            assert (step >= -1e-9 * np.abs(values).max()).all(), (field, values)


def test_a_trace_that_does_not_grow_with_the_factor_gets_the_largest_factor_that_fits():
    """The trace of a joint on the free face of a clipped block can shrink as s grows (the clip
    takes part of the free face): the factor is the largest that fits, checked on a fine grid."""

    from ogr_coreblock.geometry import block_measures, scale_block, scaled_half_spaces

    layout = BlockLayout((F, J, J, J, C))
    rng = np.random.default_rng(1300)
    grid = np.linspace(0.01, 1.0, 991)
    checked = 0
    for normals, ds, centre in _random_clipped_blocks(rng, 60):
        scaled = scaled_half_spaces(normals, ds, np.tile(centre, (len(grid), 1)), grid, layout=layout)
        traces = block_measures(scaled.normals, scaled.ds, layout=layout).trace
        for face in (1, 2, 3):
            curve = traces[:, face]
            if np.all(np.diff(curve) >= 0.0) or curve[-1] == 0.0:
                continue
            limit = 0.9 * curve[-1]  # the block of factor 1 does not fit; the curve rose above it before
            row = np.full(5, np.nan)
            row[face] = limit
            result = scale_block(normals, ds, centre, row, layout=layout)
            fitting = grid[curve <= limit]
            assert result.trace[0, face] <= limit * (1 + 1e-9), (result.trace[0, face], limit)
            assert result.factor[0] >= fitting.max() - 1e-12, (result.factor[0], fitting.max())
            checked += 1
    assert checked >= 5, checked


# ------------------------------------------------------------ T6: a socket wedge down to a line (RF-9)


def unit_cube():
    normals = np.array([[-1.0, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1]])
    return normals, np.array([0.0, 1.0, 0.0, 1.0, 0.0, 1.0])


def test_the_cube_scaled_from_outside_touches_a_line_at_one_half():
    """The cube [0, 1]³ scaled from c = (3, 0.5, 0.5) spans x ∈ [3 − 3s, 3 − 2s]: it touches the line
    x = 2, y = 0.5 for s ∈ [1/3, 1/2], so the largest is 1/2."""

    from ogr_coreblock.geometry import scale_to_line

    normals, ds = unit_cube()
    result = scale_to_line(normals, ds, [3.0, 0.5, 0.5], [2.0, 0.5, -7.0], [0.0, 0.0, 2.0])
    assert result.valid[0] and result.found[0] and np.isclose(result.factor[0], 0.5, atol=1e-12), result


def test_a_line_the_block_already_touches_and_one_it_never_will():
    from ogr_coreblock.geometry import scale_to_line

    normals, ds = unit_cube()
    through = scale_to_line(normals, ds, [3.0, 0.5, 0.5], [0.5, 0.5, 0.0], [0.0, 0.0, 1.0])
    assert through.found[0] and through.factor[0] == 1.0
    # the centre inside: the scaled blocks are nested and never reach a line the cube misses
    never = scale_to_line(normals, ds, [0.5, 0.5, 0.5], [2.0, 0.5, 0.0], [0.0, 0.0, 1.0])
    assert never.valid[0] and not never.found[0] and np.isnan(never.factor[0])
    # the centre on the line: the line is the same for every s
    on_line = scale_to_line(normals, ds, [2.0, 0.5, 0.5], [2.0, 0.5, 0.0], [0.0, 0.0, 1.0])
    assert not on_line.found[0]


def test_a_block_of_two_parts_reaches_the_line_with_its_second_part():
    """The box [0, 2] × [0, 1] × [0, 1] (two cubes, the partition and the top still) scaled from
    (5, 0.5, 0.5) spans x ∈ [5 − 5s, 5 − 3s]: it touches x = 3 up to s = 2/3."""

    from ogr_coreblock.geometry import scale_to_line

    normals, ds, layout = two_cubes()
    result = scale_to_line(normals, ds, [5.0, 0.5, 0.5], [3.0, 0.5, 0.0], [0.0, 0.0, 1.0], layout=layout)
    assert result.found[0] and np.isclose(result.factor[0], 2.0 / 3.0, atol=1e-12), result


def test_bad_data_of_the_line_have_their_codes():
    from ogr_coreblock.geometry import scale_to_line
    from ogr_coreblock.orientation import Code

    normals, ds = unit_cube()
    cases = [([np.nan, 0.5, 0.5], [2.0, 0.5, 0.0], [0.0, 0.0, 1.0], Code.POINT_NOT_FINITE),
             ([3.0, 0.5, 0.5], [2.0, np.nan, 0.0], [0.0, 0.0, 1.0], Code.POINT_NOT_FINITE),
             ([3.0, 0.5, 0.5], [2.0, 0.5, 0.0], [0.0, np.nan, 1.0], Code.VECTOR_NOT_FINITE),
             ([3.0, 0.5, 0.5], [2.0, 0.5, 0.0], [0.0, 0.0, 0.0], Code.VECTOR_ZERO)]
    result = scale_to_line(normals, ds, *(np.array([case[i] for case in cases]) for i in range(3)))
    assert list(result.code) == [code for *_, code in cases], result.code
    assert np.isnan(result.factor).all() and not result.found.any()
