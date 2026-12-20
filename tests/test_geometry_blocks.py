# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004: convex blocks as intersections of half-spaces, and their measures.

The external reference cases are in ``test_geometry_validation.py``; here are the closed-form
cases, the edges, the identities and the options (rule 7).
"""

from __future__ import annotations

import math

import numpy as np

from ogr_coreblock.geometry import BlockLayout, FaceKind


def _raises_value_error(function, *args, **kwargs) -> bool:
    try:
        function(*args, **kwargs)
    except ValueError:
        return True
    return False


# ------------------------------------------------------------ T1: labels (RF-1, RF-3, RF-19)


def test_the_default_layout_is_one_part_of_joints():
    layout = BlockLayout.default(5)
    assert layout.m == 5 and layout.n_parts == 1
    assert layout.kinds == (FaceKind.JOINT,) * 5
    assert layout.sources == (0, 1, 2, 3, 4)
    assert layout.parts == ((1, 1, 1, 1, 1),)


def test_a_layout_keeps_kinds_sources_and_parts():
    layout = BlockLayout([FaceKind.JOINT, FaceKind.JOINT, FaceKind.FREE, FaceKind.PARTITION],
                         sources=[1, 2, 7, 0], parts=[[1, 1, 1, 1], [1, 1, 0, -1]])
    assert layout.kinds == (0, 0, 1, 3) and layout.sources == (1, 2, 7, 0)
    assert layout.parts == ((1, 1, 1, 1), (1, 1, 0, -1))
    assert layout.n_parts == 2 and layout.m == 4


def test_a_layout_that_does_not_fit_is_a_programming_error():
    joint, free, partition = FaceKind.JOINT, FaceKind.FREE, FaceKind.PARTITION
    assert _raises_value_error(BlockLayout, [joint, 9])  # unknown kind
    assert _raises_value_error(BlockLayout, [joint, joint], sources=[0])  # lengths
    assert _raises_value_error(BlockLayout, [joint, joint], parts=[[1]])  # lengths
    assert _raises_value_error(BlockLayout, [joint, joint], parts=[[0, 0]])  # an empty part
    assert _raises_value_error(BlockLayout, [joint, joint], parts=[[1, 2]])  # not −1, 0, 1
    assert _raises_value_error(BlockLayout, [joint, free], parts=[[1, -1]])  # only partitions flip
    assert not _raises_value_error(BlockLayout, [joint, partition], parts=[[1, 1], [1, -1]])
    assert _raises_value_error(BlockLayout, [])
    assert _raises_value_error(BlockLayout.default(4).check, 5)
    assert not _raises_value_error(BlockLayout.default(4).check, 4)


def test_a_cut_adds_a_clip_half_space_to_every_part():
    layout = BlockLayout([FaceKind.JOINT, FaceKind.PARTITION], parts=[[1, 1], [1, -1]])
    cut = layout.cut()
    assert cut.m == 3 and cut.kinds[-1] == FaceKind.CLIP and cut.sources[-1] == -1
    assert cut.parts == ((1, 1, 1), (1, -1, 1))
    other = layout.cut(kind=FaceKind.FREE, source=4)
    assert other.kinds[-1] == FaceKind.FREE and other.sources[-1] == 4


# ------------------------------------------------------------ T5–T7: one convex part (RF-2, RF-4, RF-5, RF-15–RF-17)

from ogr_coreblock.orientation import Code  # noqa: E402

CUBE_NORMALS = np.vstack([np.eye(3), -np.eye(3)])
CUBE_DS = np.full(6, 0.5)  # the unit cube centred at the origin


def _part(normals, ds, rel_tol=1e-9):
    from ogr_coreblock.geometry._hull import convex_part

    normals = np.asarray(normals, dtype=float)
    ds = np.asarray(ds, dtype=float)
    if normals.ndim == 2:
        normals, ds = normals[None], ds[None]
    return convex_part(normals, ds, rel_tol)


def _vertex_set(part, row=0):
    vertices = part.vertices[row]
    return {tuple(np.round(v, 9)) for v in vertices[~np.isnan(vertices[:, 0])]}


def test_the_cube_has_its_eight_vertices():
    part = _part(CUBE_NORMALS, CUBE_DS)
    assert part.code[0] == Code.OK
    assert _vertex_set(part) == {(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)}
    assert part.vertices.shape == (1, 2 * 6 - 4, 3)


def test_a_plane_through_a_vertex_adds_no_vertex():
    corner = np.array([1.0, 1.0, 1.0])
    part = _part(np.vstack([CUBE_NORMALS, corner]), np.append(CUBE_DS, 1.5))
    assert part.code[0] == Code.OK and len(_vertex_set(part)) == 8


def test_unbounded_sets_say_where_they_go():
    s = np.sqrt(0.5)
    few = _part(np.eye(3), np.ones(3))
    assert few.code[0] == Code.UNBOUNDED_BLOCK
    assert np.all(np.eye(3) @ few.unbounded_direction[0] <= 1e-9)
    # a trough of two joints of equal strike (along y), a floor and one end: open towards −y
    trough = np.array([[s, 0, s], [-s, 0, s], [0, 0, -1.0], [0, 1.0, 0]])
    part = _part(trough, [1.0, 1.0, 1.0, 1.0])
    assert part.code[0] == Code.UNBOUNDED_BLOCK
    assert np.allclose(part.unbounded_direction[0], [0.0, -1.0, 0.0], atol=1e-9)
    assert np.isnan(part.vertices[0]).all()


def test_half_spaces_with_no_common_point_are_empty():
    ds = CUBE_DS.copy()
    ds[0], ds[3] = -1.0, -1.0  # x <= −1 and x >= 1
    part = _part(CUBE_NORMALS, ds)
    assert part.code[0] == Code.EMPTY_BLOCK and np.isnan(part.vertices[0]).all()


def test_far_from_the_origin_the_vertices_keep_their_precision():
    shift = np.array([5.0e5, 4.2e6, 1.0e3])  # UTM-like coordinates
    near = _part(CUBE_NORMALS, CUBE_DS)
    far = _part(CUBE_NORMALS, CUBE_DS + CUBE_NORMALS @ shift)
    assert far.code[0] == Code.OK
    a = np.array(sorted(map(tuple, near.vertices[0][:8])))
    b = np.array(sorted(map(tuple, far.vertices[0][:8] - shift)))
    assert np.allclose(a, b, rtol=0, atol=1e-9)


def test_the_relative_tolerance_merges_close_vertices():
    # a plane that cuts the corner (½, ½, ½) of the cube 1e-10 m in along each edge: within the
    # default tolerance (1e-9 of the size) it passes through the corner; with 1e-12 it cuts it off
    corner = np.array([1.0, 1.0, 1.0])
    normals, ds = np.vstack([CUBE_NORMALS, corner]), np.append(CUBE_DS, 1.5 - 1e-10)
    assert (~np.isnan(_part(normals, ds).vertices[0, :, 0])).sum() == 8
    assert (~np.isnan(_part(normals, ds, rel_tol=1e-12).vertices[0, :, 0])).sum() == 10


def _polygon(part, face, row=0):
    indices = part.faces[row, face]
    return part.vertices[row][indices[indices >= 0]]


def test_the_faces_of_the_cube_go_anticlockwise_seen_from_outside():
    part = _part(CUBE_NORMALS, CUBE_DS)
    assert part.faces.shape == (1, 6, 5)
    for face, normal in enumerate(CUBE_NORMALS):
        polygon = _polygon(part, face)
        assert len(polygon) == 4
        for k in range(4):
            a, b, c = polygon[k], polygon[(k + 1) % 4], polygon[(k + 2) % 4]
            assert np.cross(b - a, c - b) @ normal > 0.0, (face, k)
        assert np.allclose(polygon @ normal, 0.5)
    assert not part.redundant.any()


def test_euler_and_the_edges_of_their_two_faces():
    rng = np.random.default_rng(4)
    checked = 0
    for _ in range(20):
        normals = rng.normal(size=(9, 3))
        part = _part(normals, rng.uniform(0.5, 2.0, 9))
        if part.code[0] != Code.OK:
            continue
        checked += 1
        v = (~np.isnan(part.vertices[0, :, 0])).sum()
        e = (part.edges[0, :, 0] >= 0).sum()
        f = (~part.redundant[0]).sum()
        assert v - e + f == 2, (v, e, f)
        for (a, b), (i, j) in zip(part.edges[0], part.edge_faces[0]):
            if a < 0:
                continue
            for face in (i, j):
                assert a in part.faces[0, face] and b in part.faces[0, face]
    assert checked >= 10, checked


def test_half_spaces_that_give_no_face_are_redundant():
    normals = np.vstack([CUBE_NORMALS, [1.0, 0, 0], [1.0, 1.0, 0], CUBE_NORMALS[0]])
    ds = np.append(CUBE_DS, [2.0, 1.0, 0.5])  # far away; touching an edge; the face x = ½ again
    part = _part(normals, ds)
    assert part.code[0] == Code.OK
    assert part.redundant[0].tolist() == [False] * 6 + [True, True, True]
    assert (part.faces[0, 6:] == -1).all()


def test_a_slab_of_no_thickness_is_flat():
    ds = CUBE_DS.copy()
    ds[3] = -0.5  # x <= ½ and x >= ½
    part = _part(CUBE_NORMALS, ds)
    assert part.code[0] == Code.FLAT_BLOCK


def _random_blocks(rng, n, m=8):
    """n random bounded blocks of m half-spaces about the origin (most of them bounded)."""

    normals = rng.normal(size=(n, m, 3))
    return normals, rng.uniform(0.5, 2.0, (n, m)) * np.linalg.norm(normals, axis=2)


def test_the_faces_close_the_block():
    rng = np.random.default_rng(5)
    part = _part(*_random_blocks(rng, 200))
    ok = part.code == Code.OK
    assert ok.sum() > 150
    total = np.einsum("nf,nfd->nd", part.face_area, np.nan_to_num(part.face_normal))
    assert np.abs(total[ok]).max() < 1e-12


def test_the_volume_agrees_with_an_independent_convex_hull():
    from scipy.spatial import ConvexHull

    rng = np.random.default_rng(6)
    part = _part(*_random_blocks(rng, 1000))
    checked = 0
    for row in np.nonzero(part.code == Code.OK)[0]:
        vertices = part.vertices[row]
        hull = ConvexHull(vertices[~np.isnan(vertices[:, 0])])
        assert abs(part.volume[row] - hull.volume) <= 1e-10 * hull.volume, row
        checked += 1
    assert checked > 700


def test_the_centroid_is_the_mean_of_the_volume():
    # a box [0, 2] × [0, 1] × [0, 3] seen from a far reference: centroid (1, ½, 3/2)
    normals = CUBE_NORMALS
    ds = np.array([2.0, 1.0, 3.0, 0.0, 0.0, 0.0])
    part = _part(normals, ds)
    assert abs(part.volume[0] - 6.0) < 1e-12
    assert np.allclose(part.centroid[0], [1.0, 0.5, 1.5], rtol=0, atol=1e-12)
    assert np.allclose(part.face_centroid[0, 0], [2.0, 0.5, 1.5], rtol=0, atol=1e-12)
    assert np.allclose(part.face_normal[0], CUBE_NORMALS, atol=1e-15)


def test_degenerate_blocks_have_no_volume_and_unbounded_ones_have_none_defined():
    empty, flat = CUBE_DS.copy(), CUBE_DS.copy()
    empty[0], empty[3] = -1.0, -1.0
    flat[3] = -0.5
    part = _part(np.stack([CUBE_NORMALS] * 2), np.stack([empty, flat]))
    assert part.code.tolist() == [Code.EMPTY_BLOCK, Code.FLAT_BLOCK]
    assert (part.volume == 0.0).all() and (part.face_area == 0.0).all() and (part.edge_length == 0.0).all()
    assert np.isnan(part.centroid).all() and np.isnan(part.face_centroid).all()
    unbounded = _part(np.eye(3), np.ones(3))
    assert np.isnan(unbounded.volume).all() and np.isnan(unbounded.face_area).all()


# ------------------------------------------------------------ T8: the public block (RF-2, RF-3, RF-6, RF-7, RF-18)


def test_the_block_of_a_cube():
    from ogr_coreblock.geometry import block

    result = block(CUBE_NORMALS, CUBE_DS)
    assert result.valid[0] and result.code[0] == Code.OK
    assert abs(result.volume[0] - 1.0) < 1e-12
    assert result.vertices.shape == (1, 1, 8, 3) and result.faces.shape == (1, 1, 6, 5)
    assert result.edges.shape == (1, 1, 12, 2)
    # x = ½ and y = ½ share an edge of length 1; x = ½ and x = −½ share none
    assert abs(result.edge_length[0, 0, 1] - 1.0) < 1e-12 and result.edge_length[0, 0, 3] == 0.0
    assert np.allclose(result.edge_length[0], result.edge_length[0].T)
    assert np.allclose(result.persistence[0], np.sqrt(2.0), rtol=1e-12, atol=0)


def test_a_batch_mixes_good_degenerate_unbounded_and_bad_blocks():
    from ogr_coreblock.geometry import block

    empty, flat = CUBE_DS.copy(), CUBE_DS.copy()
    empty[0], empty[3] = -1.0, -1.0
    flat[3] = -0.5
    open_ = CUBE_DS.copy()
    normals = np.stack([CUBE_NORMALS] * 6)
    normals[2, 3] = normals[2, 0]  # x <= ½ twice: open towards −x
    normals[4, 1] = np.nan
    normals[5, 2] = 0.0
    ds = np.stack([CUBE_DS, empty, open_, flat, CUBE_DS, CUBE_DS])
    result = block(normals, ds)
    assert result.code.tolist() == [Code.OK, Code.EMPTY_BLOCK, Code.UNBOUNDED_BLOCK, Code.FLAT_BLOCK,
                                    Code.VECTOR_NOT_FINITE, Code.VECTOR_ZERO]
    assert result.valid.tolist() == [True, False, False, False, False, False]
    assert result.volume[0] == 1.0 or abs(result.volume[0] - 1.0) < 1e-12
    assert result.volume[1] == 0.0 and result.volume[3] == 0.0
    assert np.isnan(result.volume[[2, 4, 5]]).all()
    assert np.allclose(result.unbounded_direction[2], [-1.0, 0.0, 0.0], atol=1e-9)
    assert (result.faces[4:] == -1).all() and not result.redundant[4:].any()
    alone = block(CUBE_NORMALS, CUBE_DS)
    for field, a, b in zip(result._fields, result, alone):
        assert np.allclose(np.asarray(a)[0], np.asarray(b)[0], equal_nan=True), field


def test_bad_options_are_programming_errors():
    from ogr_coreblock.geometry import BlockLayout, block

    assert _raises_value_error(block, CUBE_NORMALS, CUBE_DS, rel_tol=0.0)
    assert _raises_value_error(block, CUBE_NORMALS, CUBE_DS, rel_tol=0.1)
    assert _raises_value_error(block, CUBE_NORMALS, CUBE_DS, layout=BlockLayout.default(5))


def test_a_cut_is_one_more_half_space():
    from ogr_coreblock.geometry import block, cut

    halves = cut(CUBE_NORMALS, CUBE_DS, [0.0, 0.0, 2.0], 0.0)  # keep z <= 0
    assert halves.valid[0] and halves.normals.shape == (1, 7, 3) and halves.ds.shape == (1, 7)
    result = block(halves.normals, halves.ds, layout=BlockLayout.default(6).cut())
    assert abs(result.volume[0] - 0.5) < 1e-12
    assert result.redundant[0, 2] and not result.redundant[0, 6]  # the top is gone, the cut is a face
    nothing = cut(CUBE_NORMALS, CUBE_DS, [0.0, 0.0, 1.0], -1.0)  # keep z <= −1: nothing left
    assert block(nothing.normals, nothing.ds).code[0] == Code.EMPTY_BLOCK
    whole = cut(CUBE_NORMALS, CUBE_DS, [0.0, 0.0, 1.0], 3.0)  # cuts nothing
    assert abs(block(whole.normals, whole.ds).volume[0] - 1.0) < 1e-12
    bad = cut(CUBE_NORMALS, CUBE_DS, [0.0, 0.0, 0.0], 1.0)
    assert bad.code[0] == Code.VECTOR_ZERO and np.isnan(bad.normals).all()


# ------------------------------------------------------------ T9: blocks of convex parts (RF-19)

J, F, C, P = FaceKind.JOINT, FaceKind.FREE, FaceKind.CLIP, FaceKind.PARTITION


def _split_cube():
    """The cube [−½, ½]³ as two parts split by the partition x <= 0, and one more half-space x >= 3
    used only by a third part, which is therefore empty."""

    normals = np.vstack([CUBE_NORMALS, [1.0, 0, 0], [-1.0, 0, 0]])
    ds = np.append(CUBE_DS, [0.0, -3.0])
    layout = BlockLayout([J] * 6 + [P, C], parts=[[1] * 6 + [1, 0], [1] * 6 + [-1, 0], [1] * 6 + [0, 1]])
    return normals, ds, layout


def test_a_cube_in_two_parts_measures_as_the_whole_cube():
    from ogr_coreblock.geometry import block

    whole = block(CUBE_NORMALS, CUBE_DS)
    normals, ds, layout = _split_cube()
    split = block(normals, ds, layout=layout)
    assert split.valid[0] and split.vertices.shape[1] == 3
    assert abs(split.volume[0] - 1.0) < 1e-12
    assert np.allclose(split.centroid[0], 0.0, atol=1e-12)
    assert np.allclose(split.face_area[0, :6], whole.face_area[0], rtol=1e-12, atol=0)
    assert np.allclose(split.face_centroid[0, :6], whole.face_centroid[0], rtol=0, atol=1e-12)
    assert np.allclose(split.edge_length[0, :6, :6], whole.edge_length[0], rtol=1e-12, atol=0)
    assert np.allclose(split.persistence[0, :6], whole.persistence[0], rtol=1e-12, atol=0)
    assert split.face_area[0, 6] == 0.0 and split.redundant[0, 6:].all()
    assert (split.faces[0, :, 6] == -1).all()  # the partition is not a face
    used = split.edge_faces[0][split.edge_faces[0, :, :, 0] >= 0]
    assert not np.isin(used, [6]).any()  # nor are its edges


def test_a_block_in_the_shape_of_an_l():
    from ogr_coreblock.geometry import block

    # A = [0, 1] × [0, 1], B = [0, 1] × [1, 2], C = [1, 2] × [0, 1], all with 0 <= z <= 1; the
    # partitions y <= 1 (A | B) and x <= 1 (A | C) are exactly where the parts meet
    normals = np.array([[-1.0, 0, 0], [1, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 1, 0], [0, 0, -1],
                        [0, 0, 1], [0, 1, 0], [1, 0, 0]])
    ds = np.array([0.0, 2.0, 1.0, 0.0, 2.0, 1.0, 0.0, 1.0, 1.0, 1.0])
    layout = BlockLayout([F, F, F, F, F, F, F, F, P, P],
                         parts=[[1, 0, 0, 1, 0, 0, 1, 1, 1, 1],
                                [1, 0, 1, 0, 1, 0, 1, 1, -1, 0],
                                [0, 1, 0, 1, 0, 1, 1, 1, 0, -1]])
    result = block(normals, ds, layout=layout)
    assert result.valid[0] and abs(result.volume[0] - 3.0) < 1e-12
    assert np.allclose(result.centroid[0], [2.5 / 3, 2.5 / 3, 0.5], rtol=0, atol=1e-12)
    assert np.allclose(result.face_area[0], [2, 1, 1, 2, 1, 1, 3, 3, 0, 0], rtol=0, atol=1e-12)
    assert abs(result.edge_length[0, 0, 6] - 2.0) < 1e-12  # x = 0 on the floor, through A and B
    assert abs(result.edge_length[0, 3, 7] - 2.0) < 1e-12  # y = 0 on the roof, through A and C
    assert abs(result.persistence[0, 7] - np.hypot(2.0, 2.0)) < 1e-12  # the L of the roof
    # the re-entrant edge x = 1, y = 1 lies between two parts: it is not an edge of either
    assert result.edge_length[0, 2, 5] == 0.0


def test_empty_and_unbounded_parts():
    from ogr_coreblock.geometry import block

    normals, ds, layout = _split_cube()
    empty_ds = ds.copy()
    empty_ds[:6] = -1.0  # every part empty
    assert block(normals, empty_ds, layout=layout).code[0] == Code.EMPTY_BLOCK
    open_normals = normals.copy()
    open_normals[3] = [1.0, 0, 0]  # no x >= −½: the first part is open towards −x
    result = block(open_normals, ds, layout=layout)
    assert result.code[0] == Code.UNBOUNDED_BLOCK
    assert np.allclose(result.unbounded_direction[0], [-1.0, 0.0, 0.0], atol=1e-9)


# ------------------------------------------------------------ T18: a fan of many parts (RF-19, RF-23)


def fan_block(parts: int, radius: float = 5.0, height: float = 2.0):
    """A regular polygon of ``parts`` sides inscribed in a circle of ``radius`` round the z axis,
    between z = 0 and z = ``height``, as ``parts`` triangles from the axis: the composite block of a
    tunnel wedge in I-005 (spec 004, change of 2026-12-08). The half-spaces are the top (z <= h), the
    bottom (z >= 0) and a third joint that cuts nothing (x <= 2R), the ``parts`` free sides and the
    ``parts`` radial partitions: 6 per part. Part k lies between the partitions at θₖ and θₖ₊₁."""

    step = 2.0 * np.pi / parts
    theta = step * np.arange(parts)
    middle = theta + step / 2.0
    sides = np.stack([np.cos(middle), np.sin(middle), np.zeros(parts)], axis=1)
    radial = np.stack([-np.sin(theta), np.cos(theta), np.zeros(parts)], axis=1)
    normals = np.vstack([[[0.0, 0.0, 1.0], [0.0, 0.0, -1.0], [1.0, 0.0, 0.0]], sides, radial])
    ds = np.concatenate([[height, 0.0, 2.0 * radius], np.full(parts, radius * np.cos(step / 2.0)),
                         np.zeros(parts)])
    m = 3 + 2 * parts
    rows = []
    for k in range(parts):
        row = [0] * m
        row[0] = row[1] = row[2] = 1
        row[3 + k] = 1
        row[3 + parts + k] = -1  # on the side of θₖ towards larger angles
        row[3 + parts + (k + 1) % parts] = 1  # and below θₖ₊₁
        rows.append(row)
    layout = BlockLayout([J, J, J] + [F] * parts + [P] * parts, parts=rows)
    return normals, ds, layout


def test_a_fan_of_triangles_measures_as_its_regular_polygon():
    from ogr_coreblock.geometry import block

    radius, height = 5.0, 2.0
    for parts in (4, 60):
        normals, ds, layout = fan_block(parts, radius, height)
        result = block(normals, ds, layout=layout)
        assert result.valid[0], parts
        polygon = parts / 2.0 * radius**2 * np.sin(2.0 * np.pi / parts)  # closed form
        side = 2.0 * radius * np.sin(np.pi / parts)
        assert abs(result.volume[0] / (polygon * height) - 1.0) < 1e-12, parts
        assert np.allclose(result.centroid[0], [0.0, 0.0, height / 2.0], rtol=0, atol=1e-12 * radius)
        assert np.allclose(result.face_area[0, :2], polygon, rtol=1e-12, atol=0)
        assert np.allclose(result.face_area[0, 3:3 + parts], side * height, rtol=1e-12, atol=0)
        assert np.allclose(result.edge_length[0, 0, 3:3 + parts], side, rtol=1e-12, atol=0)
        # the diameter of a regular polygon with an even number of sides
        assert abs(result.persistence[0, 0] / (2.0 * radius) - 1.0) < 1e-12, parts
        assert result.redundant[0, 2] and result.face_area[0, 2] == 0.0  # the third joint cuts nothing
        assert result.redundant[0, 3 + parts:].all()  # the partitions are not faces


def _tilted_fan(parts: int, radius: float = 5.0, height: float = 2.0):
    """The fan turned round a skew axis, with its top tilted so that it cuts every part differently."""

    normals, ds, layout = fan_block(parts, radius, height)
    normals = normals.copy()
    normals[0] = [0.15, -0.1, 1.0]
    c, s = np.cos(0.7), np.sin(0.7)
    turn = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]) @ np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
    return normals @ turn.T, ds, layout


def _reunited(normals, ds, layout):
    """What RF-19 says the composite block measures, from ``block`` of each part on its own: volumes
    summed, centroid weighted, areas and traces summed per half-space without the partitions, and the
    persistence by brute force over the points of each face of every part (spec 004, RF-23)."""

    from ogr_coreblock.geometry import block

    normals, ds = np.asarray(normals, dtype=float), np.atleast_2d(ds)
    normals = normals[None] if normals.ndim == 2 else normals
    n, m = ds.shape
    keep = np.array([kind != FaceKind.PARTITION for kind in layout.kinds])
    volume, moment = np.zeros(n), np.zeros((n, 3))
    area, edge = np.zeros((n, m)), np.zeros((n, m, m))
    points = [[[] for _ in range(m)] for _ in range(n)]
    for row in layout.parts:
        row = np.asarray(row)
        index = np.nonzero(row)[0]
        sign = row[index].astype(float)
        part = block(normals[:, index] * sign[:, None], ds[:, index] * sign)
        own = keep[index]
        for case in range(n):
            if part.code[case] != 0:
                continue
            volume[case] += part.volume[case]
            moment[case] += part.volume[case] * part.centroid[case]
            area[case, index[own]] += part.face_area[case, own]
            both = own[:, None] & own[None, :]
            edge[case, index[:, None], index[None, :]] += np.where(both, part.edge_length[case], 0.0)
            for local in np.nonzero(own)[0]:
                corners = part.faces[case, 0, local]
                points[case][index[local]].extend(part.vertices[case, 0, corners[corners >= 0]])
    persistence = np.zeros((n, m))
    for case in range(n):
        for face in range(m):
            here = points[case][face]
            for a in range(len(here)):
                for b in range(a + 1, len(here)):
                    persistence[case, face] = max(persistence[case, face], math.dist(here[a], here[b]))
    return volume, moment / volume[:, None], area, edge, persistence


def _same_as_reunited(result, reunited, case=0, reference_case=0):
    volume, centroid, area, edge, persistence = reunited
    size = np.cbrt(volume[reference_case])
    return (abs(result.volume[case] / volume[reference_case] - 1.0) < 1e-12
            and np.allclose(result.centroid[case], centroid[reference_case], rtol=0, atol=1e-12 * size)
            and np.allclose(result.face_area[case], area[reference_case], rtol=1e-12, atol=1e-12 * size**2)
            and np.allclose(result.edge_length[case], edge[reference_case], rtol=1e-12, atol=1e-12 * size)
            # the same pairs of points; the distance computed another way differs in the last bit
            and np.allclose(result.persistence[case], persistence[reference_case], rtol=1e-15, atol=0))


def test_a_composite_block_measures_as_its_parts_put_together():
    from ogr_coreblock.geometry import block

    normals, ds, layout = _tilted_fan(12)
    result = block(normals, ds, layout=layout)
    assert result.valid[0] and _same_as_reunited(result, _reunited(normals, ds, layout))


def test_a_composite_block_with_parts_of_five_and_six_half_spaces():
    from ogr_coreblock.geometry import block

    normals, ds, layout = _tilted_fan(10)
    # the odd parts leave out the third joint, which cuts nothing: parts of 5 and of 6 half-spaces
    rows = [tuple(0 if (k % 2 and i == 2) else v for i, v in enumerate(row)) for k, row in enumerate(layout.parts)]
    layout = BlockLayout(layout.kinds, parts=rows)
    assert sorted({sum(map(abs, row)) for row in layout.parts}) == [5, 6]
    result = block(normals, ds, layout=layout)
    assert result.valid[0] and _same_as_reunited(result, _reunited(normals, ds, layout))


def test_each_composite_block_of_a_batch_measures_as_on_its_own():
    from ogr_coreblock.geometry import block

    first, ds_first, layout = _tilted_fan(8)
    second, ds_second, _ = _tilted_fan(8, radius=3.0, height=4.0)
    normals = np.stack([first, first, second])
    ds = np.stack([ds_first, ds_first, ds_second])
    ds[1, 5] = np.nan  # an invalid case in the middle
    batch = block(normals, ds, layout=layout)
    assert batch.valid.tolist() == [True, False, True] and batch.code[1] == Code.DISTANCE_NOT_FINITE
    assert np.isnan(batch.volume[1]) and np.isnan(batch.persistence[1]).all()
    reunited = _reunited(normals[[0, 2]], ds[[0, 2]], layout)
    assert _same_as_reunited(batch, reunited, case=0, reference_case=0)
    assert _same_as_reunited(batch, reunited, case=2, reference_case=1)
    for case in (0, 2):
        alone = block(normals[case], ds[case], layout=layout)
        assert np.array_equal(alone.volume, batch.volume[case:case + 1])
        assert np.array_equal(alone.persistence, batch.persistence[case:case + 1])


def test_the_parts_computed_in_pieces_measure_the_same():
    from ogr_coreblock.geometry import block, polyhedra

    first, ds_first, layout = _tilted_fan(8)
    second, ds_second, _ = _tilted_fan(8, radius=3.0, height=4.0)
    normals, ds = np.stack([first, second, first]), np.stack([ds_first, ds_second, ds_first])
    whole = block(normals, ds, layout=layout)
    saved = polyhedra._PIECE
    try:
        for piece in (1, 5):  # 3 cases × 8 parts in pieces of 1 and of 5 cases
            polyhedra._PIECE = piece
            pieces = block(normals, ds, layout=layout)
            for field in ("volume", "centroid", "face_area", "edge_length", "persistence", "code"):
                assert np.array_equal(getattr(whole, field), getattr(pieces, field)), (piece, field)
    finally:
        polyhedra._PIECE = saved


def test_the_persistence_of_faces_without_points_and_of_bad_cases():
    from ogr_coreblock.geometry import block, polyhedra

    normals, ds, layout = _tilted_fan(6)
    batch_normals, batch_ds = np.stack([normals, normals]), np.stack([ds, ds])
    batch_normals[1, 4] = np.nan  # a bad case
    result = block(batch_normals, batch_ds, layout=layout)
    assert (result.persistence[0, 2] == 0.0) and (result.persistence[0, 3 + 6:] == 0.0).all()  # no points
    assert (result.persistence[0, :2] > 0.0).all() and np.isnan(result.persistence[1]).all()
    saved = polyhedra._PAIRS
    try:
        polyhedra._PAIRS = 1  # one face at a time
        assert np.array_equal(block(batch_normals, batch_ds, layout=layout).persistence, result.persistence,
                              equal_nan=True)
    finally:
        polyhedra._PAIRS = saved


# ------------------------------------------------------------ T10: traces, apex height, extent (RF-6, RF-8, RF-9)

A_, B_, C_ = 2.0, 3.0, 5.0
TRIRECTANGULAR = (np.array([[-1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0], [1 / A_, 1 / B_, 1 / C_]]),
                  np.array([0.0, 0.0, 0.0, 1.0]))  # joints x >= 0, y >= 0; free faces z >= 0 and the oblique one


def test_the_traces_of_the_joints_on_the_free_faces():
    from ogr_coreblock.geometry import block, trace_lengths

    result = block(*TRIRECTANGULAR)
    free = np.array([False, False, True, True])
    traces = trace_lengths(result.edge_length, over=free)
    assert traces.valid[0]
    # the face x = 0 meets z = 0 along (0, 0, 0)–(0, b, 0) and the oblique face along (0, b, 0)–(0, 0, c)
    assert abs(traces.total[0, 0] - (B_ + np.hypot(B_, C_))) < 1e-12
    assert abs(traces.longest[0, 0] - np.hypot(B_, C_)) < 1e-12
    only_floor = trace_lengths(result.edge_length, over=[False, False, True, False])  # rule 7
    assert abs(only_floor.total[0, 0] - B_) < 1e-12
    everything = trace_lengths(result.edge_length)
    assert abs(everything.total[0, 0] - (B_ + C_ + np.hypot(B_, C_))) < 1e-12
    bad = trace_lengths(np.full((1, 4, 4), np.nan))
    assert bad.code[0] == Code.LENGTH_NOT_FINITE and np.isnan(bad.total).all()
    assert _raises_value_error(trace_lengths, result.edge_length, over=[True, False])


def test_the_apex_height_of_a_pyramid_on_its_base():
    from ogr_coreblock.geometry import apex_height, block

    result = block(*TRIRECTANGULAR)
    vertices = result.vertices[:, 0]
    height = apex_height(vertices, [[0.0, 0.0, -1.0]], [0.0])
    assert height.valid[0] and abs(height.height[0] - C_) < 1e-12
    assert np.allclose(height.point[0], [0.0, 0.0, C_], atol=1e-12)
    assert np.allclose(vertices[0, height.vertex[0]], [0.0, 0.0, C_], atol=1e-12)
    # with two planes the distance of a vertex is the one to the nearer plane: every vertex of this
    # tetrahedron is on z = 0 or on x = 0, so the height is 0
    both = apex_height(vertices, [[0.0, 0.0, -1.0], [-1.0, 0.0, 0.0]], [0.0, 0.0])
    assert abs(both.height[0] - 0.0) < 1e-12
    padded = np.vstack([vertices[0], np.full((3, 3), np.nan)])
    assert abs(apex_height(padded, [[0.0, 0.0, -1.0]], [0.0]).height[0] - C_) < 1e-12
    nothing = apex_height(np.full((4, 3), np.nan), [[0.0, 0.0, 1.0]], [0.0])
    assert nothing.code[0] == Code.POINT_NOT_FINITE and nothing.vertex[0] == -1


def test_the_extent_of_a_block_in_a_direction():
    from ogr_coreblock.geometry import block, extent

    cube = block(CUBE_NORMALS, CUBE_DS)
    diagonal = extent(cube.vertices[:, 0], [1.0, 1.0, 1.0])
    assert diagonal.valid[0] and abs(diagonal.length[0] - np.sqrt(3.0)) < 1e-12
    assert abs(extent(cube.vertices[:, 0], [0.0, 0.0, 7.0]).length[0] - 1.0) < 1e-12
    assert extent(cube.vertices[:, 0], [0.0, 0.0, 0.0]).code[0] == Code.VECTOR_ZERO


# ------------------------------------------------------------ T11: angles between traces (RF-20)


def test_the_angles_of_the_corners_of_a_cube_and_of_a_regular_tetrahedron():
    from ogr_coreblock.geometry import face_angle

    assert abs(face_angle([0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]).angle[0] - 90.0) < 1e-12
    corners = np.array([[1.0, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]])
    angle = face_angle(-corners[0], -corners[1], -corners[2]).angle[0]
    assert abs(angle - 60.0) < 1e-12


def test_an_obtuse_angle_stays_obtuse():
    from ogr_coreblock.geometry import face_angle

    # a prism on the triangle A (0, 0), B (2, 0), C (1, 1/√3), whose angle at C is 120°: on its top
    # face, the traces of the sides BC and CA meet at 120°
    a, b, c = np.array([0.0, 0.0]), np.array([2.0, 0.0]), np.array([1.0, 1.0 / np.sqrt(3.0)])
    centre = (a + b + c) / 3.0

    def outward(p, q):
        normal = np.array([q[1] - p[1], p[0] - q[0]])
        normal = normal if normal @ (p - centre) > 0 else -normal
        return np.append(normal, 0.0)

    angle = face_angle([0.0, 0.0, 1.0], outward(b, c), outward(c, a)).angle[0]
    assert abs(angle - 120.0) < 1e-12
    assert abs(face_angle([0.0, 0.0, 1.0], outward(a, b), outward(b, c)).angle[0] - 30.0) < 1e-12


def test_traces_that_do_not_meet_have_no_angle():
    from ogr_coreblock.geometry import face_angle

    parallel = face_angle([[0, 0, 1.0], [0, 0, 1.0]], [[1.0, 0, 0], [0, 0, 1.0]], [[-1.0, 0, 0], [0, 1.0, 0]])
    assert parallel.code.tolist() == [Code.PARALLEL, Code.PARALLEL]
    assert np.isnan(parallel.angle).all()


# ------------------------------------------------------------ T12: a segment through a block (RF-21)


def test_a_segment_through_the_centre_of_the_cube():
    from ogr_coreblock.geometry import segment_crossing

    result = segment_crossing(CUBE_NORMALS, CUBE_DS, [-1.0, 0, 0], [1.0, 0, 0])
    assert result.valid[0] and result.hits[0]
    assert abs(result.t_in[0] - 0.25) < 1e-12 and abs(result.t_out[0] - 0.75) < 1e-12
    assert result.face_in[0] == 3 and result.face_out[0] == 0  # in by x = −½, out by x = ½
    assert abs(result.length[0] - 1.0) < 1e-12
    assert np.allclose(result.point_in[0], [-0.5, 0, 0]) and np.allclose(result.point_out[0], [0.5, 0, 0])


def test_segments_that_miss_start_or_end_inside():
    from ogr_coreblock.geometry import segment_crossing

    starts = [[-1.0, 2.0, 0], [0.0, 0, 0], [-1.0, 0, 0], [-1.0, 0.5 + 1e-3, 0]]
    ends = [[1.0, 2.0, 0], [2.0, 0, 0], [0.0, 0, 0], [1.0, 0.5 + 1e-3, 0]]
    result = segment_crossing(CUBE_NORMALS, CUBE_DS, starts, ends)
    assert result.valid.all()
    assert result.hits.tolist() == [False, True, True, False]
    assert result.length[0] == 0.0 and np.isnan(result.t_in[0]) and result.face_in[0] == -1
    assert result.t_in[1] == 0.0 and result.face_in[1] == -1 and result.face_out[1] == 0
    assert abs(result.length[1] - 0.5) < 1e-12
    assert result.face_in[2] == 3 and result.face_out[2] == -1 and result.t_out[2] == 1.0


def test_a_segment_through_a_block_of_parts_ignores_the_partitions():
    from ogr_coreblock.geometry import segment_crossing

    normals, ds, layout = _split_cube()
    result = segment_crossing(normals, ds, [-1.0, 0.1, 0.2], [1.0, 0.1, 0.2], layout=layout)
    assert result.hits[0] and abs(result.length[0] - 1.0) < 1e-12
    assert result.face_in[0] == 3 and result.face_out[0] == 0
    inside_out = segment_crossing(normals, ds, [0.25, 0.1, 0.2], [1.0, 0.1, 0.2], layout=layout)
    assert inside_out.face_in[0] == -1 and inside_out.face_out[0] == 0
    assert abs(inside_out.length[0] - 0.25) < 1e-12


def test_a_null_segment_is_flagged():
    from ogr_coreblock.geometry import segment_crossing

    result = segment_crossing(CUBE_NORMALS, CUBE_DS, [[0.0, 0, 0], [np.nan, 0, 0]], [[0.0, 0, 0], [1.0, 0, 0]])
    assert result.code.tolist() == [Code.VECTOR_ZERO, Code.POINT_NOT_FINITE]
    assert not result.hits.any() and (result.face_in == -1).all() and np.isnan(result.length).all()


def test_the_tolerance_moves_the_answer_of_the_angle_between_traces():
    from ogr_coreblock.geometry import face_angle

    tilt = np.radians(1e-5)  # two traces on z = 0 that are 1e-5° from parallel
    g, h = [1.0, 0.0, 0.0], [-np.cos(tilt), np.sin(tilt), 0.0]
    assert face_angle([0.0, 0.0, 1.0], g, h).code[0] == Code.PARALLEL
    close = face_angle([0.0, 0.0, 1.0], g, h, tol=1e-6)
    assert close.valid[0] and abs(close.angle[0] - 1e-5) < 1e-9


def test_a_wedge_that_does_not_reach_the_crest_is_told_by_its_edges_and_by_the_crest():
    # a socket wedge (S-004, RF-7) is one that does not reach the crest: spec 004 tells it without a
    # rule of its own, by the edge between the slope face and the upper face, or by crossing the
    # crest with the block (RF-6, RF-21). Problem 6 of the verification manual of the slope wedge
    # program, and the same wedge cut 1 m below the upper face (so that it no longer reaches it).
    from ogr_coreblock.geometry import block, cut, segment_crossing
    from ogr_coreblock.orientation import plane_normal

    n1, n2, nu, nf = plane_normal([47.0, 52.0, 5.0, 60.0], [203.0, 287.0, 225.0, 230.0]).vector
    crest_point = np.cross(nf, n1) * 6.7978 / np.cross(nf, n1)[2]
    normals, ds = np.array([-n1, -n2, nu, nf]), np.array([0.0, 0.0, nu @ crest_point, 0.0])
    along = np.cross(nf, nu) / np.linalg.norm(np.cross(nf, nu))
    crest = (crest_point - 100.0 * along, crest_point + 100.0 * along)
    wedge = block(normals, ds)
    assert wedge.edge_length[0, 2, 3] > 1.0  # an edge on the crest
    assert segment_crossing(normals, ds, *crest).hits[0]
    below = cut(normals, ds, nu, nu @ crest_point - 1.0)
    socket = block(below.normals, below.ds)
    assert socket.valid[0] and socket.edge_length[0, 2, 3] == 0.0 and socket.redundant[0, 2]
    assert not segment_crossing(below.normals, below.ds, *crest).hits[0]


# ------------------------------------------------------------ thin parts (change of 2026-12-20, RF-15 to RF-17)


def _box(a, b, c):
    """The box [0, a] × [0, b] × [0, c]."""

    return CUBE_NORMALS, np.array([a, b, c, 0.0, 0.0, 0.0])


def test_a_needle_and_a_long_sliver_are_blocks_not_planes():
    """A part is flat by its thickness, not by its volume against L³ (OGR InfraBlock's R01-03: the tail of a tunnel
    wedge 718 m long was lost). Closed forms: a needle 1 mm × 1 mm × 300 m and the sliver tetrahedron (0, 0, 0),
    (L, 0, 0), (0, w, 0), (0, 0, w) with L = 718 m and w = 1 cm, of volume L·w²/6. Before the change both were flat,
    and the ends of the needle (1 mm², below 1e-9·L²) were no faces."""

    from ogr_coreblock.geometry import block

    needle = block(*_box(300.0, 1e-3, 1e-3))
    assert needle.code[0] == Code.OK and not needle.redundant[0].any()
    assert abs(needle.volume[0] - 3e-4) <= 1e-12 * 3e-4
    assert np.allclose(needle.face_area[0], [1e-6, 0.3, 0.3, 1e-6, 0.3, 0.3], rtol=1e-12, atol=0)
    length, w = 718.0, 1e-2
    a, b, c = np.array([length, 0.0, 0.0]), np.array([0.0, w, 0.0]), np.array([0.0, 0.0, w])
    slanted = np.cross(b - a, c - a)
    sliver = block(np.vstack([-np.eye(3), slanted]), np.array([0.0, 0.0, 0.0, slanted @ a]))
    assert sliver.code[0] == Code.OK
    assert abs(sliver.volume[0] - length * w * w / 6.0) <= 1e-9 * length * w * w / 6.0
    expected = [length * w / 2.0, length * w / 2.0, w * w / 2.0, np.linalg.norm(slanted) / 2.0]
    assert np.allclose(sorted(sliver.face_area[0]), sorted(expected), rtol=1e-9, atol=0)


def test_a_block_no_thicker_than_the_tolerance_is_still_flat():
    """A slab 1 m × 1 m is flat when its thickness is below the tolerance of a point on a plane (``rel_tol``·L, L ≈ √2
    m), not otherwise; ``rel_tol`` moves the answer (rule 7)."""

    from ogr_coreblock.geometry import block

    assert block(*_box(1.0, 1.0, 1e-10)).code[0] == Code.FLAT_BLOCK
    thin = block(*_box(1.0, 1.0, 1e-8))
    assert thin.code[0] == Code.OK and abs(thin.volume[0] - 1e-8) <= 1e-12 * 1e-8
    assert block(*_box(1.0, 1.0, 1e-8), rel_tol=1e-6).code[0] == Code.FLAT_BLOCK


def _spike(alpha=1.5e-6, height=1e-6, reach=3.0):
    """A sliver 0 ≤ y ≤ x·tan α, x ≤ ``reach``, 0 ≤ z ≤ ``height``: its two sides make an angle α (radians) below the
    default angular tolerance (sin 1e-4° = 1.745e-6), like the spike of a region of OGR InfraBlock (R01-03)."""

    normals = np.array([[0.0, -1.0, 0.0], [-math.tan(alpha), 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0],
                        [0.0, 0.0, 1.0]])
    return normals, np.array([0.0, 0.0, reach, 0.0, height])


def test_the_angular_tolerance_of_unbounded_is_an_argument():
    """With the default (1e-4°, the «parallel» of spec 002) the sliver is unbounded along −x, as before; with a finer
    ``angle_tol`` it is the prism it is, of volume ½·r·(r·tan α)·h (rule 7). ``block_measures`` and ``scale_block``
    take it too; a tolerance outside [0°, 90°) is the caller's mistake."""

    from ogr_coreblock.geometry import block, block_measures, scale_block

    normals, ds = _spike()
    default = block(normals, ds)
    assert default.code[0] == Code.UNBOUNDED_BLOCK
    assert np.allclose(default.unbounded_direction[0], [-1.0, 0.0, 0.0], atol=1e-5)
    fine = block(normals, ds, angle_tol=1e-6)
    exact = 0.5 * 3.0 * (3.0 * math.tan(1.5e-6)) * 1e-6
    assert fine.code[0] == Code.OK and abs(fine.volume[0] - exact) <= 1e-9 * exact
    assert block_measures(normals, ds).code[0] == Code.UNBOUNDED_BLOCK
    assert abs(block_measures(normals, ds, angle_tol=1e-6).volume[0] - exact) <= 1e-9 * exact
    centre = np.array([2.0, 1e-6, 0.5e-6])
    assert scale_block(normals, ds, centre, volume_limit=1.0).code[0] == Code.UNBOUNDED_BLOCK
    scaled = scale_block(normals, ds, centre, volume_limit=exact / 8.0, angle_tol=1e-6)
    assert scaled.valid[0] and abs(scaled.factor[0] - 0.5) < 1e-6, (scaled.code[0], scaled.factor[0])
    for wrong in (-1.0, 90.0):
        assert _raises_value_error(block, normals, ds, angle_tol=wrong)
