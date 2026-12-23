# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015: what a program gives the 3D view (RF-1 to RF-3, RF-17, RF-21) and its options (RF-22).
No Qt and no OpenGL here."""

from __future__ import annotations

import numpy as np

CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
CUBE_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def _raises(fn, word: str) -> None:
    try:
        fn()
    except ValueError as exc:
        assert word in str(exc), (word, str(exc))
    else:
        raise AssertionError(f"no ValueError naming {word!r}")


def _cube(key="b1", **kwargs):
    from ogr_coreblock.ui.view3d import Block3D

    return Block3D(key, key.upper(), CUBE, CUBE_FACES, **kwargs)


def test_a_block_keeps_its_vertices_and_faces_and_normalises_its_direction():
    block = _cube(direction=(0.0, 0.0, -2.0), colour="#ff0000")
    assert block.vertices.shape == (8, 3) and block.faces == CUBE_FACES
    assert np.allclose(block.direction, [0.0, 0.0, -1.0])
    assert block.drawable and not block.vertices.flags.writeable
    assert _cube().direction is None


def test_each_bad_value_of_a_block_is_a_value_error_that_names_it():
    from ogr_coreblock.ui.view3d import Block3D

    bad = CUBE.copy()
    bad[2, 1] = np.nan
    _raises(lambda: Block3D("b", "B", bad, CUBE_FACES), "vertices")
    _raises(lambda: Block3D("b", "B", CUBE[:, :2], CUBE_FACES), "vertices")
    _raises(lambda: Block3D("b", "B", CUBE, ((0, 1),)), "faces")
    _raises(lambda: Block3D("b", "B", CUBE, ((0, 1, 8),)), "faces")
    _raises(lambda: Block3D("", "B", CUBE, CUBE_FACES), "key")
    _raises(lambda: _cube(direction=(0.0, 0.0, 0.0)), "direction")
    _raises(lambda: _cube(direction=(np.inf, 0.0, 0.0)), "direction")
    _raises(lambda: _cube(face_colours=("red",)), "face_colours")
    _raises(lambda: _cube(colour=""), "colour")


def test_a_block_with_no_vertices_is_not_drawable():
    from ogr_coreblock.ui.view3d import Block3D

    empty = Block3D("b", "B", np.zeros((0, 3)), ())
    assert not empty.drawable


def test_surfaces_segments_arrows_and_fields_are_checked_too():
    from ogr_ui.contours import ContourSettings

    from ogr_coreblock.ui.view3d import Arrows3D, ScalarField3D, Segments3D, Surface3D

    surface = Surface3D("rock", "Rock", CUBE * 10, CUBE_FACES, "#d8c8a8")
    assert surface.opacity is None
    _raises(lambda: Surface3D("rock", "Rock", CUBE, CUBE_FACES, "#d8c8a8", opacity=1.5), "opacity")
    segments = Segments3D("bolts", "Bolts", [[0, 0, 0], [1, 1, 1]], [[0, 0, 1], [1, 1, 2]], ("red", "blue"))
    assert segments.colours == ("red", "blue")
    assert Segments3D("bolts", "Bolts", [[0, 0, 0]], [[0, 0, 1]], "red").colours == ("red",)
    _raises(lambda: Segments3D("bolts", "Bolts", [[0, 0, 0]], [[0, 0, 1], [1, 1, 1]], "red"), "ends")
    _raises(lambda: Segments3D("bolts", "Bolts", [[0, 0, 0]], [[0, 0, 1]], ("red", "blue")), "colours")
    _raises(lambda: Segments3D("bolts", "Bolts", [[0, 0, 0]], [[0, 0, 1]], "red", width=0.0), "width")
    Arrows3D("w", "Weight", [[0.5, 0.5, 0.5]], [[0, 0, -1]], "#333333", block="b1")
    _raises(lambda: Arrows3D("w", "Weight", [[0, 0, 0]], [[0, np.nan, 0]], "#333333"), "vectors")
    field = ScalarField3D("u", "Water", "b1", np.arange(6.0))
    assert isinstance(field.settings, ContourSettings) and field.at == "face"
    assert field.settings.vmin == 0.0 and field.settings.vmax > 0.0  # fitted to the values
    _raises(lambda: ScalarField3D("u", "Water", "b1", [1.0, np.nan]), "values")
    _raises(lambda: ScalarField3D("u", "Water", "b1", [1.0], at="edge"), "at")


def test_the_data_checks_its_keys_and_what_its_layers_are_tied_to():
    from ogr_coreblock.ui.view3d import Arrows3D, ScalarField3D, Segments3D, Surface3D, View3DData

    rock = Surface3D("rock", "Rock", CUBE * 10, CUBE_FACES, "#d8c8a8")
    data = View3DData(blocks=(_cube("b1"), _cube("b2")), surfaces=(rock,),
                      fields=(ScalarField3D("u", "Water", "b1", np.arange(6.0)),
                              ScalarField3D("v", "Water", "rock", np.arange(8.0), at="vertex")),
                      front_trend=45.0, title="FS: 1.2")
    assert data.block("b2").key == "b2" and data.front_trend == 45.0
    _raises(lambda: View3DData(blocks=(_cube("b1"), _cube("b1"))), "b1")
    _raises(lambda: View3DData(blocks=(_cube("rock"),), surfaces=(rock,)), "rock")
    _raises(lambda: View3DData(blocks=(_cube(),), arrows=(Arrows3D("w", "W", [[0, 0, 0]], [[0, 0, 1]], "k", block="b9"),)),
            "b9")
    _raises(lambda: View3DData(segments=(Segments3D("s", "S", [[0, 0, 0]], [[0, 0, 1]], "k", block="b9"),)), "b9")
    _raises(lambda: View3DData(blocks=(_cube(),), fields=(ScalarField3D("u", "W", "b9", [1.0]),)), "b9")
    _raises(lambda: View3DData(blocks=(_cube(),), fields=(ScalarField3D("u", "W", "b1", np.arange(5.0)),)), "values")
    _raises(lambda: View3DData(front_trend=np.nan), "front_trend")


def test_the_data_counts_the_blocks_it_cannot_draw():
    from ogr_coreblock.ui.view3d import Block3D, View3DData

    data = View3DData(blocks=(_cube("b1"), Block3D("b2", "B2", np.zeros((0, 3)), ()),
                              Block3D("b3", "B3", np.zeros((0, 3)), ())))
    assert [b.key for b in data.drawable_blocks()] == ["b1"] and data.undrawn() == 2


def test_the_options_by_default_and_their_checks():
    from ogr_coreblock.ui.view3d import View3DOptions

    options = View3DOptions()
    assert (options.layout, options.view, options.opacity, options.separation) == ("single", "perspective", 0.3, 0.0)
    assert options.show_context and options.show_edges and options.show_labels and options.show_fields
    assert options.hidden == ()
    _raises(lambda: View3DOptions(layout="triple"), "layout")
    _raises(lambda: View3DOptions(view="bottom"), "view")
    _raises(lambda: View3DOptions(opacity=-0.1), "opacity")
    _raises(lambda: View3DOptions(separation=1.5), "separation")
    assert View3DOptions(hidden=["b2", "b1"]).hidden == ("b1", "b2")


def test_the_options_go_to_a_dictionary_and_back():
    from ogr_coreblock.ui.view3d import View3DOptions

    options = View3DOptions(layout="quad", view="plan", opacity=0.5, separation=-0.25, show_edges=False,
                            hidden=("b3",))
    assert View3DOptions.from_dict(options.to_dict()) == options
    old = View3DOptions.from_dict({"opacity": 0.6, "unknown": 1})
    assert old == View3DOptions(opacity=0.6)


# ------------------------------------------------------------ change of 2026-12-11: segments, handles, rulers


def _bolts(**kwargs):
    from ogr_coreblock.ui.view3d import Segments3D

    return Segments3D("bolts", "Bolts", [[0, 0, 0], [1, 0, 0]], [[0, 0, 1], [1, 0, 1]], "red", **kwargs)


def test_segments_can_be_chosen_and_carry_a_tip_each_by_default_neither():
    segments = _bolts()
    assert segments.pickable is False and segments.tips is None
    chosen = _bolts(pickable=1, tips=["Bolt 1", "Bolt 2"])
    assert chosen.pickable is True and chosen.tips == ("Bolt 1", "Bolt 2")
    _raises(lambda: _bolts(tips=("Bolt 1",)), "tips")  # RF-36: as many texts as segments


def test_a_handle_by_default_and_its_constraints():
    from ogr_coreblock.ui.view3d import Handle3D

    handle = Handle3D("head", [("bolts", 0, "start"), ("bolts", 0, "end")])
    assert handle.ends == (("bolts", 0, "start"), ("bolts", 0, "end"))
    assert (handle.constraint, handle.surface, handle.plane_point, handle.plane_normal) == ("free", None, None, None)
    assert handle.snap == () and handle.colour is None
    on_plane = Handle3D("tip", [("bolts", 1, "end")], constraint="plane", plane_point=(0, 0, 2),
                        plane_normal=(0, 0, 3), snap=("segments", "blocks", "segments"), colour="#0000ff")
    assert np.allclose(on_plane.plane_normal, [0, 0, 1]) and np.allclose(on_plane.plane_point, [0, 0, 2])
    assert on_plane.snap == ("segments", "blocks")
    on_surface = Handle3D("head", [("bolts", 0, "start")], constraint="surface", surface="tunnel")
    assert on_surface.surface == "tunnel"


def test_each_bad_value_of_a_handle_is_a_value_error_that_names_it():
    from ogr_coreblock.ui.view3d import Handle3D

    end = [("bolts", 0, "start")]
    _raises(lambda: Handle3D("", end), "key")
    _raises(lambda: Handle3D("h", []), "ends")  # RF-36: a handle that moves no end
    _raises(lambda: Handle3D("h", [("bolts", 0, "middle")]), "ends")
    _raises(lambda: Handle3D("h", [("bolts", -1, "start")]), "ends")
    _raises(lambda: Handle3D("h", [("bolts", 0)]), "ends")
    _raises(lambda: Handle3D("h", end, constraint="line"), "constraint")
    _raises(lambda: Handle3D("h", end, constraint="surface"), "surface")
    _raises(lambda: Handle3D("h", end, constraint="plane", plane_point=(0, 0, 0)), "plane_normal")
    _raises(lambda: Handle3D("h", end, constraint="plane", plane_point=(0, 0, 0), plane_normal=(0, 0, 0)),
            "plane_normal")
    _raises(lambda: Handle3D("h", end, constraint="plane", plane_point=(0, 0, 0), plane_normal=(0, np.nan, 1)),
            "plane_normal")
    _raises(lambda: Handle3D("h", end, constraint="plane", plane_point=(0, np.inf, 0), plane_normal=(0, 0, 1)),
            "plane_point")
    _raises(lambda: Handle3D("h", end, snap=("vertices",)), "snap")
    _raises(lambda: Handle3D("h", end, colour=""), "colour")


def test_the_data_checks_its_handles_names_and_rulers():
    from ogr_coreblock.ui.view3d import Handle3D, Surface3D, View3DData

    tunnel = Surface3D("tunnel", "Tunnel", CUBE * 10, CUBE_FACES, "#cccccc")
    head = Handle3D("head", [("bolts", 0, "start"), ("bolts", 0, "end")], constraint="surface", surface="tunnel")
    data = View3DData(surfaces=(tunnel,), segments=(_bolts(),), handles=[head],
                      panel_names={"front": "Plan", "plan": ""}, ruler_origin=(10, 20, 0), ruler_unit=(3.28084, "ft"))
    assert data.handles == (head,) and data.panel_names == {"front": "Plan", "plan": ""}
    assert np.allclose(data.ruler_origin, [10, 20, 0]) and data.ruler_unit == (3.28084, "ft")
    plain = View3DData()
    assert plain.handles == () and plain.panel_names == {}
    assert np.allclose(plain.ruler_origin, 0.0) and plain.ruler_unit == (1.0, "")
    segments = (_bolts(),)
    _raises(lambda: View3DData(segments=segments, handles=(Handle3D("h", [("rods", 0, "end")]),)), "rods")
    _raises(lambda: View3DData(segments=segments, handles=(Handle3D("h", [("bolts", 2, "end")]),)), "2")
    _raises(lambda: View3DData(segments=segments, handles=(Handle3D("h", [("bolts", 0, "end")]),
                                                           Handle3D("h", [("bolts", 1, "end")]))), "h")
    _raises(lambda: View3DData(segments=segments, handles=(Handle3D("h", [("bolts", 0, "end")], constraint="surface",
                                                                    surface="rock"),)), "rock")
    _raises(lambda: View3DData(panel_names={"top": "Top"}), "panel_names")
    _raises(lambda: View3DData(ruler_origin=(0, np.nan, 0)), "ruler_origin")
    _raises(lambda: View3DData(ruler_unit=(0.0, "m")), "ruler_unit")
    _raises(lambda: View3DData(ruler_unit=(np.inf, "m")), "ruler_unit")
    _raises(lambda: View3DData(ruler_unit=(-1.0, "m")), "ruler_unit")


def test_the_rulers_are_off_by_default_and_an_older_dictionary_keeps_them_off():
    from ogr_coreblock.ui.view3d import View3DOptions

    assert View3DOptions().show_rulers is False
    options = View3DOptions(show_rulers=1)
    assert options.show_rulers is True and View3DOptions.from_dict(options.to_dict()) == options
    older = {k: v for k, v in View3DOptions(opacity=0.4).to_dict().items() if k != "show_rulers"}
    assert View3DOptions.from_dict(older) == View3DOptions(opacity=0.4)


def test_data_of_spec_015_built_as_before_is_the_same():
    from ogr_coreblock.ui.view3d import Segments3D, View3DData

    # positional, as a program of v0.1.2 builds them: the new fields go last, with their defaults
    segments = Segments3D("bolts", "Bolts", [[0, 0, 0]], [[0, 0, 1]], "red", 4.0, "b1")
    assert (segments.width, segments.block, segments.pickable, segments.tips) == (4.0, "b1", False, None)
    data = View3DData((_cube("b1"),), (), (segments,), (), (), 30.0, "Title")
    assert (data.front_trend, data.title, data.handles, data.panel_names) == (30.0, "Title", (), {})


# ------------------------------------------------------------ RF-21: a block of spec 004


def _half_spaces_of_the_cube():
    normals = np.array([[[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]], float)
    return normals, np.ones((1, 6))


def _signed_volume(vertices, faces):
    """Volume by the divergence theorem over the fan triangles of the faces (Goldman 1991)."""

    total = 0.0
    for face in faces:
        a = vertices[face[0]]
        for i in range(1, len(face) - 1):
            total += np.dot(a, np.cross(vertices[face[i]], vertices[face[i + 1]])) / 6.0
    return total


def test_a_block_of_spec_004_keeps_its_vertices_faces_and_volume():
    from ogr_coreblock.geometry import block

    from ogr_coreblock.ui.view3d import Block3D

    result = block(*_half_spaces_of_the_cube())
    view = Block3D.from_result(result, 0, key="c", name="1", colour="#e69f00", direction=(0, 0, -1))
    assert view.drawable and view.key == "c" and view.name == "1"
    assert view.vertices.shape == (8, 3) and len(view.faces) == 6
    assert np.allclose(np.sort(view.vertices, axis=0), np.sort(result.vertices[0, 0], axis=0))
    assert np.isclose(_signed_volume(view.vertices, view.faces), result.volume[0], rtol=1e-9)
    rng = np.random.default_rng(15)
    corners = np.array([[1.0, 1.0, 1.0], [1.0, -1.0, -1.0], [-1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]])
    tetra = block(-corners[None] + rng.normal(scale=0.1, size=(1, 4, 3)), np.full((1, 4), 1.0))
    view = Block3D.from_result(tetra, 0, key="t", name="2")
    assert view.vertices.shape == (4, 3) and len(view.faces) == 4
    assert np.isclose(_signed_volume(view.vertices, view.faces), tetra.volume[0], rtol=1e-9)


def test_a_block_of_two_parts_brings_both_and_colours_by_half_space():
    from ogr_coreblock.geometry import BlockLayout, FaceKind, block

    from ogr_coreblock.ui.view3d import Block3D

    # the cube [-1/2, 1/2]^3 in two parts split by the partition x <= 0, and a third part, empty, that
    # only uses x >= 3 (as the split cube of spec 004's tests)
    normals = np.array([[[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 0, 0],
                         [-1, 0, 0]]], float)
    ds = np.array([[0.5] * 6 + [0.0, -3.0]])
    j, p, c = FaceKind.JOINT, FaceKind.PARTITION, FaceKind.CLIP
    layout = BlockLayout([j] * 6 + [p, c], parts=[[1] * 6 + [1, 0], [1] * 6 + [-1, 0], [1] * 6 + [0, 1]])
    result = block(normals, ds, layout)
    assert result.valid[0]
    colours = tuple(f"#0000{k:02x}" for k in range(8))
    view = Block3D.from_result(result, 0, key="s", name="S", half_space_colours=colours)
    # two boxes of 8 vertices, 5 faces each (the partition is not a face)
    assert view.vertices.shape == (16, 3) and len(view.faces) == 10
    # the faces on the plane x = 0 add nothing to the divergence, so the parts give the whole volume
    assert np.isclose(_signed_volume(view.vertices, view.faces), result.volume[0], rtol=1e-9)
    assert view.face_colours is not None and len(view.face_colours) == len(view.faces)
    assert set(view.face_colours) == set(colours[:6])  # each face takes the colour of its half-space


def test_an_unbounded_block_of_spec_004_has_no_geometry():
    from ogr_coreblock.geometry import block

    from ogr_coreblock.ui.view3d import Block3D

    normals, ds = _half_spaces_of_the_cube()
    result = block(normals[:, :5], ds[:, :5])
    assert not result.valid[0]
    view = Block3D.from_result(result, 0, key="u", name="U")
    assert not view.drawable


# ------------------------------------------------------------ change of 2026-12-11 (2): the program's axes (RF-38)


def test_the_axes_of_the_rulers_are_none_by_default_and_checked():
    from ogr_coreblock.ui.view3d import View3DData

    assert View3DData().ruler_axes is None
    axes = (("X", (1, 0, 0)), ("Y", (0, 0, 1)), ("Z", (0, -1, 0)))
    data = View3DData(ruler_axes=axes)
    assert [name for name, _v in data.ruler_axes] == ["X", "Y", "Z"]
    assert np.allclose(data.ruler_axes[2][1], [0, -1, 0])
    s = np.sqrt(0.5)
    for bad in ((("X", (1, 0, 0)), ("Y", (0, 0, 1))),                              # not three
                (("X", (1, 0, 0)), ("", (0, 0, 1)), ("Z", (0, -1, 0))),              # a name empty
                (("X", (1, 0, 0)), ("Y", (0, np.nan, 1)), ("Z", (0, -1, 0))),        # not finite
                (("X", (2, 0, 0)), ("Y", (0, 0, 1)), ("Z", (0, -1, 0))),             # not unit
                (("X", (s, s, 0)), ("Y", (0, 0, 1)), ("Z", (0, -1, 0))),             # not square
                (("X", (1, 0, 0)), ("Y", (0, 0, 1)), ("Z", (0, -1))),                # not a vector of three
                (("X", (1, 0, 0)), ("Y", (0, 0, 1)))[:1] * 3):                       # the same three times
        _raises(lambda: View3DData(ruler_axes=bad), "ruler_axes")


def test_what_the_view_frames_is_the_block_by_default_and_goes_round_as_a_dictionary():
    # change of 2026-12-16 (RF-39): the target of the framing, an option of the view (RF-22)
    from ogr_coreblock.ui.view3d import View3DOptions

    assert View3DOptions().frame == "blocks"
    options = View3DOptions(frame="all")
    assert options.frame == "all" and View3DOptions.from_dict(options.to_dict()) == options
    older = {k: v for k, v in View3DOptions(opacity=0.4).to_dict().items() if k != "frame"}
    assert View3DOptions.from_dict(older) == View3DOptions(opacity=0.4)
    _raises(lambda: View3DOptions(frame="slope"), "frame")


def test_flat_fields_are_an_option_off_by_default_that_is_kept():
    """RF-43: an older program does not know it and sees the view as before."""

    from ogr_coreblock.ui.view3d import View3DOptions

    assert View3DOptions().flat_fields is False
    assert View3DOptions.from_dict(View3DOptions(flat_fields=True).to_dict()).flat_fields is True
    assert View3DOptions.from_dict({"view": "plan"}).flat_fields is False
