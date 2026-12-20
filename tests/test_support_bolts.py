# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008: bolts — their capacity from the force diagram, the diagram along a bolt, how a bolt
crosses its block and the force it applies (RF-1–RF-15, RF-19, RF-21).

The closed forms are the equations of the theory pages of the help of the reference programs: for a
grouted dowel, pullout F1 = B · La, tensile F2 = T and stripping F3 = P + B · Lw, and the applied
force min(F1, F2, F3) (their eqs. 1–4); for a mechanically anchored bolt, min(T, P, A).
"""

from __future__ import annotations

import math

import numpy as np

from ogr_coreblock.orientation import Code

INF = math.inf


def _params(t=0.0, p=0.0, a=0.0, b=0.0, lb=INF, s=0.0):
    return np.array([t, p, a, b, lb, s])


def _capacity(kind, params, x, length, table=None):
    """The capacity of one bolt of ``length`` with its head on the free face and the joint at the
    distance ``x`` from the head (Lw = x, La = length − x)."""

    from ogr_coreblock.support import bolt_capacity

    x = np.atleast_1d(np.asarray(x, dtype=float))
    m = len(x)
    kind = np.full(m, int(kind))
    params = np.broadcast_to(params, (m, 6))
    tables = None if table is None else np.broadcast_to(np.asarray(table, dtype=float), (m, *np.shape(table)))
    result = bolt_capacity(kind, params, x, length - x, np.full(m, float(length)), tables)
    assert result.valid.all(), result.code
    return result.capacity[0], result.failure[0]


# ------------------------------------------------------------ T2: capacity (RF-3–RF-7)


def test_a_grouted_dowel_with_its_plate_weaker_than_its_bar_has_the_three_modes():
    """P < T: from the head, stripping P + B·x, then the bar T, then pullout B·(L − x)."""

    from ogr_coreblock.support import BoltFailure, BoltType

    t, p, b, length = 240.0, 100.0, 40.0, 10.0
    x = np.array([0.0, 1.0, 3.0, 3.5, 3.75, 4.0, 5.0, 8.0, 9.5])
    capacity, failure = _capacity(BoltType.GROUTED, _params(t, p, b=b), x, length)
    f1, f3 = b * (length - x), p + b * x
    assert np.allclose(capacity, np.minimum(np.minimum(f1, t), f3), rtol=0, atol=1e-12)
    F = BoltFailure
    assert list(failure) == [F.STRIPPING, F.STRIPPING, F.STRIPPING, F.TENSILE, F.TENSILE, F.TENSILE, F.PULLOUT,
                             F.PULLOUT, F.PULLOUT]
    assert capacity[0] == p


def test_a_plate_stronger_than_the_bar_suppresses_stripping():
    from ogr_coreblock.support import BoltFailure, BoltType

    x = np.linspace(0.0, 10.0, 41)
    capacity, failure = _capacity(BoltType.GROUTED, _params(100.0, 150.0, b=40.0), x, 10.0)
    assert not (failure == BoltFailure.STRIPPING).any()
    assert np.allclose(capacity, np.minimum(100.0, 40.0 * (10.0 - x)), rtol=0, atol=1e-12)


def test_the_bonded_length_is_measured_from_the_end_of_the_bolt():
    """RF-5: a dowel of 17 m bonded along its last 8 m. With the joint at 4.19 m from the head (the
    bolt of the verification manual) nothing of the bond is inside the block: stripping P alone; at
    12 m, 3 m of bond inside and the bar governs; at 16.5 m, pullout of the last 0.5 m."""

    from ogr_coreblock.support import BoltFailure, BoltType

    params = _params(240.0, 100.0, b=340.0, lb=8.0)
    capacity, failure = _capacity(BoltType.GROUTED, params, [4.19, 12.0, 16.5], 17.0)
    assert np.allclose(capacity, [100.0, 240.0, 340.0 * 0.5], rtol=0, atol=1e-9)
    assert list(failure) == [BoltFailure.STRIPPING, BoltFailure.TENSILE, BoltFailure.PULLOUT]
    # the whole bolt bonded: at 4.19 m the bar governs (rule 7 for Lb)
    whole, _ = _capacity(BoltType.GROUTED, _params(240.0, 100.0, b=340.0), 4.19, 17.0)
    assert whole[0] == 240.0
    longer, _ = _capacity(BoltType.GROUTED, _params(240.0, 100.0, b=340.0, lb=30.0), 4.19, 17.0)
    assert longer[0] == 240.0


def test_a_dowel_without_bond_holds_nothing():
    from ogr_coreblock.support import BoltFailure, BoltType

    capacity, failure = _capacity(BoltType.GROUTED, _params(240.0, 100.0, b=340.0, lb=0.0), [2.0, 5.0], 10.0)
    assert list(capacity) == [0.0, 0.0] and (failure == BoltFailure.PULLOUT).all()


def test_cable_split_set_and_swellex_are_bonded_along_their_whole_length():
    """RF-6: the bonded length is not looked at; a split set of the defaults never breaks in tension
    (50 + 30 x and 30 (3 − x) meet at 70 kN < 100 kN)."""

    from ogr_coreblock.support import BoltFailure, BoltType

    for kind in (BoltType.CABLE, BoltType.SPLIT_SET, BoltType.SWELLEX):
        bounded, _ = _capacity(kind, _params(240.0, 100.0, b=340.0, lb=1.0), 4.19, 17.0)
        assert bounded[0] == 240.0, kind
    x = np.linspace(0.0, 3.0, 61)
    capacity, failure = _capacity(BoltType.SPLIT_SET, _params(100.0, 50.0, b=30.0), x, 3.0)
    assert not (failure == BoltFailure.TENSILE).any()
    assert np.allclose(capacity, np.minimum(50.0 + 30.0 * x, 30.0 * (3.0 - x)), rtol=0, atol=1e-12)
    assert capacity.max() <= 70.0 + 1e-12
    peak, failure = _capacity(BoltType.SPLIT_SET, _params(100.0, 50.0, b=30.0), 2.0 / 3.0, 3.0)
    assert abs(peak[0] - 70.0) < 1e-12 and failure[0] != BoltFailure.TENSILE
    without_plate, failure = _capacity(BoltType.SWELLEX, _params(100.0, 0.0, b=120.0), 0.0, 3.0)
    assert without_plate[0] == 0.0 and failure[0] == BoltFailure.STRIPPING


def test_a_mechanically_anchored_bolt_is_the_least_of_its_three_capacities_anywhere():
    """RF-4: anchor → pullout, bar → tensile, plate → stripping; a tie is told as tensile, then
    pullout."""

    from ogr_coreblock.support import BoltFailure, BoltType

    x = [0.5, 3.0, 9.5]
    for params, value, mode in ((_params(100.0, 80.0, 120.0), 80.0, BoltFailure.STRIPPING),
                                (_params(100.0, 80.0, 50.0), 50.0, BoltFailure.PULLOUT),
                                (_params(70.0, 80.0, 90.0), 70.0, BoltFailure.TENSILE),
                                (_params(100.0, 100.0, 100.0), 100.0, BoltFailure.TENSILE),
                                (_params(100.0, 90.0, 90.0), 90.0, BoltFailure.PULLOUT)):
        capacity, failure = _capacity(BoltType.MECHANICAL, params, x, 10.0)
        assert (capacity == value).all() and (failure == mode).all(), (params, capacity, failure)


def test_a_simple_bolt_gives_its_force_wherever_the_joint_cuts_it():
    from ogr_coreblock.support import BoltFailure, BoltType

    capacity, failure = _capacity(BoltType.SIMPLE, _params(123.0), [0.0, 4.0, 9.9], 10.0)
    assert (capacity == 123.0).all() and (failure == BoltFailure.SIMPLE_FORCE).all()


def test_a_user_defined_bolt_interpolates_its_table_from_the_head_and_is_null_outside_it():
    """RF-7: distance from the head; NaN rows at the end are padding."""

    from ogr_coreblock.support import BoltFailure, BoltType

    table = [[0.0, 50.0], [2.0, 150.0], [4.0, 0.0], [np.nan, np.nan]]
    capacity, failure = _capacity(BoltType.USER_DEFINED, _params(), [0.0, 1.0, 2.0, 3.0, 4.0, 5.0], 6.0, table)
    assert np.allclose(capacity, [50.0, 100.0, 150.0, 75.0, 0.0, 0.0], rtol=0, atol=1e-12)
    assert (failure[:5] == BoltFailure.USER_DEFINED).all()
    late = [[1.0, 50.0], [3.0, 50.0]]
    capacity, _ = _capacity(BoltType.USER_DEFINED, _params(), [0.5, 2.0], 6.0, late)
    assert list(capacity) == [0.0, 50.0]


def test_without_anchored_length_no_bolt_holds_anything():
    """RF-2: La = 0 (the joint at the end of the bolt, or a bolt that does not act)."""

    from ogr_coreblock.support import BoltFailure, BoltType

    table = [[0.0, 50.0], [10.0, 50.0]]
    for kind in BoltType:
        capacity, failure = _capacity(kind, _params(100.0, 100.0, 100.0, 100.0), 10.0, 10.0, table)
        assert capacity[0] == 0.0 and failure[0] == BoltFailure.NONE, kind


def test_the_capacity_is_linear_in_the_parameters():
    """RF-19: dividing T, P and A by one factor and B by another divides each failure mode by its
    own, which is what spec 009 does with the factors of anchorage."""

    from ogr_coreblock.support import BoltType

    x = np.linspace(0.0, 10.0, 21)
    t, p, b, gt, gb = 240.0, 100.0, 40.0, 1.25, 1.4
    capacity, _ = _capacity(BoltType.GROUTED, _params(t / gt, p / gt, b=b / gb), x, 10.0)
    expected = np.minimum(np.minimum(b * (10.0 - x) / gb, t / gt), p / gt + b * x / gb)
    assert np.allclose(capacity, expected, rtol=1e-14, atol=0)


def test_the_plate_the_bond_and_the_table_move_the_capacity():
    """Rule 7 for the parameters of the diagram (Lb has its own test above)."""

    from ogr_coreblock.support import BoltType

    base, _ = _capacity(BoltType.GROUTED, _params(240.0, 100.0, b=40.0), [1.0, 8.0], 10.0)
    plate, _ = _capacity(BoltType.GROUTED, _params(240.0, 120.0, b=40.0), [1.0, 8.0], 10.0)
    bond, _ = _capacity(BoltType.GROUTED, _params(240.0, 100.0, b=50.0), [1.0, 8.0], 10.0)
    assert plate[0] > base[0] and plate[1] == base[1] and bond[1] > base[1]
    one, _ = _capacity(BoltType.USER_DEFINED, _params(), 1.0, 4.0, [[0.0, 10.0], [4.0, 10.0]])
    two, _ = _capacity(BoltType.USER_DEFINED, _params(), 1.0, 4.0, [[0.0, 20.0], [4.0, 20.0]])
    assert (one[0], two[0]) == (10.0, 20.0)


def test_each_bad_datum_of_a_bolt_has_its_code_and_the_others_are_kept():
    """RF-21: the first bad datum in the order of the arguments (type, parameters, lengths, table);
    an unused slot is not looked at."""

    from ogr_coreblock.support import BoltType, bolt_capacity

    good = _params(240.0, 100.0, b=340.0)
    cases = [
        (BoltType.GROUTED, good, 2.0, 8.0, 10.0, 0),
        (9, good, 2.0, 8.0, 10.0, Code.BOLT_TYPE_UNKNOWN),
        (BoltType.GROUTED, _params(np.nan, 100.0, b=340.0), 2.0, 8.0, 10.0, Code.BOLT_PARAMETER_INVALID),
        (BoltType.GROUTED, _params(240.0, -1.0, b=340.0), 2.0, 8.0, 10.0, Code.BOLT_PARAMETER_INVALID),
        (BoltType.GROUTED, _params(240.0, 100.0, b=INF), 2.0, 8.0, 10.0, Code.BOLT_PARAMETER_INVALID),
        (BoltType.GROUTED, _params(240.0, 100.0, b=340.0, lb=np.nan), 2.0, 8.0, 10.0, Code.BOLT_PARAMETER_INVALID),
        (BoltType.CABLE, _params(200.0, 100.0, a=np.nan, b=340.0, lb=np.nan), 2.0, 8.0, 10.0, 0),
        (BoltType.GROUTED, good, 2.0, 8.0, 0.0, Code.BOLT_LENGTH_INVALID),
        (BoltType.GROUTED, good, 3.0, 8.0, 10.0, Code.BOLT_LENGTH_INVALID),
        (BoltType.GROUTED, good, -1.0, 8.0, 10.0, Code.BOLT_LENGTH_INVALID),
        (BoltType.GROUTED, good, 2.0, np.nan, 10.0, Code.BOLT_LENGTH_INVALID),
        (9, _params(np.nan), 2.0, 8.0, 0.0, Code.BOLT_TYPE_UNKNOWN),
    ]
    kind = np.array([[c[0]] for c in cases])
    params = np.array([[c[1]] for c in cases])
    inside, anchored, length = (np.array([[c[k]] for c in cases], dtype=float) for k in (2, 3, 4))
    result = bolt_capacity(kind, params, inside, anchored, length)
    assert list(result.code) == [c[5] for c in cases]
    assert result.valid[0] and result.capacity[0, 0] == 240.0
    assert np.isnan(result.capacity[1:6]).all() and (result.failure[1:6] == 0).all()
    assert result.valid[6]


def test_a_bad_table_has_its_code_only_for_a_user_defined_bolt():
    from ogr_coreblock.support import BoltType, bolt_capacity

    bad_tables = [
        [[0.0, 50.0], [np.nan, np.nan], [np.nan, np.nan]],  # one point
        [[0.0, 50.0], [2.0, 40.0], [1.0, 10.0]],  # distances that go back
        [[0.0, 50.0], [2.0, 40.0], [2.0, 10.0]],  # a distance repeated
        [[0.0, 50.0], [2.0, -1.0], [3.0, 10.0]],  # a negative capacity
        [[0.0, 50.0], [np.nan, np.nan], [3.0, 10.0]],  # padding before a point
        [[0.0, 50.0], [2.0, np.inf], [3.0, 10.0]],  # an infinite capacity
    ]
    n = len(bad_tables)
    params = np.broadcast_to(_params(), (n, 1, 6))
    ones = np.ones((n, 1))
    for kind, code in ((BoltType.USER_DEFINED, Code.BOLT_TABLE_INVALID), (BoltType.MECHANICAL, 0)):
        result = bolt_capacity(np.full((n, 1), int(kind)), params, ones, ones, 3.0 * ones,
                               np.array(bad_tables)[:, None])
        assert (result.code == code).all(), (kind, result.code)


# ------------------------------------------------------------ T3: the force diagram (RF-8)


def test_the_diagram_of_a_grouted_dowel_is_that_of_the_figure_of_the_help():
    """The figure of the force diagram of a grouted dowel with P < T in the help of the reference
    programs: from the head, stripping (starting at the plate capacity), tensile, pullout (down to
    zero at the end of the bolt)."""

    from ogr_coreblock.support import BoltFailure, BoltType, force_diagram

    x = np.linspace(0.0, 10.0, 101)
    result = force_diagram(BoltType.GROUTED, _params(240.0, 100.0, b=40.0), 10.0, x)
    capacity, failure = result.capacity[0], result.failure[0]
    assert result.valid[0] and capacity.shape == (101,)
    assert capacity[0] == 100.0 and capacity[-1] == 0.0
    assert np.allclose(capacity, np.minimum(np.minimum(40.0 * (10.0 - x), 240.0), 100.0 + 40.0 * x)[:], atol=1e-12)
    modes = [int(f) for f in failure[:-1]]
    changes = [modes[0]] + [b for a, b in zip(modes, modes[1:]) if b != a]
    assert changes == [BoltFailure.STRIPPING, BoltFailure.TENSILE, BoltFailure.PULLOUT]
    assert failure[-1] == BoltFailure.NONE


def test_without_plate_the_diagram_starts_at_zero_and_an_anchored_bolt_is_flat():
    from ogr_coreblock.support import BoltType, force_diagram

    x = np.linspace(0.0, 3.0, 7)
    swellex = force_diagram(BoltType.SWELLEX, _params(100.0, 0.0, b=120.0), 3.0, x)
    assert swellex.capacity[0, 0] == 0.0 and swellex.capacity[0, 3] == 100.0
    anchored = force_diagram(BoltType.MECHANICAL, _params(100.0, 100.0, 100.0), 3.0, x)
    assert (anchored.capacity[0, :-1] == 100.0).all()


def test_the_diagrams_of_several_properties_and_a_distance_outside_the_bolt():
    from ogr_coreblock.support import BoltType, force_diagram

    kinds = [BoltType.MECHANICAL, BoltType.USER_DEFINED, BoltType.GROUTED]
    params = [_params(80.0, 90.0, 100.0), _params(), _params(240.0, 100.0, b=40.0)]
    tables = np.array([[[np.nan, np.nan]] * 2, [[0.0, 10.0], [4.0, 30.0]], [[np.nan, np.nan]] * 2])
    distances = np.array([[0.0, 2.0], [0.0, 2.0], [0.0, 5.0]])
    result = force_diagram(kinds, params, [4.0, 4.0, 4.0], distances, tables)
    assert list(result.code) == [0, 0, Code.BOLT_LENGTH_INVALID]
    assert list(result.capacity[0]) == [80.0, 80.0] and list(result.capacity[1]) == [10.0, 20.0]
    assert np.isnan(result.capacity[2]).all()


# ------------------------------------------------------------ T4: how a bolt crosses its block (RF-1, RF-2)


def slope_wedge(joint_1=(45.0, 125.0), joint_2=(70.0, 225.0), upper=(0.0, 180.0), face=(90.0, 180.0), height=10.0):
    """The tetrahedral slope wedge of Hoek and Bray (1981) as the verification manual of the slope
    wedge program builds it (as in ``test_mechanics_validation``): the joints and the slope face
    through the toe at the origin, the upper face through the crest on joint 1 at the height H.
    Half-spaces (outward normals and d): joint 1, joint 2, upper face, slope face; by default the
    wedge of its §2 (bolt model verification)."""

    from ogr_coreblock.geometry import FaceKind
    from ogr_coreblock.orientation import plane_normal

    n1, n2, nu, nf = plane_normal(*zip(joint_1, joint_2, upper, face)).vector
    crest = np.cross(nf, n1)
    crest = crest * height / crest[2]
    kinds = np.array([FaceKind.JOINT, FaceKind.JOINT, FaceKind.FREE, FaceKind.FREE])
    return np.array([-n1, -n2, nu, nf]), np.array([0.0, 0.0, nu @ crest, 0.0]), kinds


NORTH = np.array([0.0, 1.0, 0.0])


def test_the_bolt_of_the_verification_manual_crosses_joint_1():
    """§2 of the verification manual of the slope wedge program: a horizontal bolt of 17 m to the
    north with its head at (−5, 0, 6.5) on the vertical slope face leaves the wedge by joint 1 4.1917 m
    behind the face (the plane 0.5792 x − 0.4056 y + 0.7071 z = 0)."""

    from ogr_coreblock.support import bolt_crossing

    normals, ds, kinds = slope_wedge()
    result = bolt_crossing(normals, ds, kinds, [[-5.0, 0.0, 6.5]], [NORTH], [17.0])
    lw = (0.5792280 * -5.0 + 0.7071068 * 6.5) / 0.4055798
    assert result.valid[0] and result.reason[0, 0] == 0 and result.face[0, 0] == 0
    assert abs(result.inside[0, 0] - lw) < 1e-6 and abs(result.anchored[0, 0] - (17.0 - lw)) < 1e-6
    assert abs(result.inside[0, 0] - 4.1917) < 1e-4
    assert np.allclose(result.normal[0, 0], normals[0] / np.linalg.norm(normals[0]), atol=1e-12)
    assert np.allclose(result.entry[0, 0], [-5.0, 0.0, 6.5], atol=1e-9)
    assert np.allclose(result.exit[0, 0], [-5.0, lw, 6.5], atol=1e-6)


def test_a_head_off_the_face_or_rounded_into_it_still_enters_by_the_face():
    from ogr_coreblock.support import bolt_crossing

    normals, ds, kinds = slope_wedge()
    heads = [[-5.0, -0.5, 6.5], [-5.0, 1e-9, 6.5], [-5.0, -1e-9, 6.5]]
    result = bolt_crossing(normals, ds, kinds, heads, [NORTH] * 3, [17.0] * 3)
    assert (result.reason[0] == 0).all()
    assert np.allclose(result.inside[0], result.inside[0, 1], atol=1e-6)
    assert abs(result.anchored[0, 0] - (16.5 - result.inside[0, 0])) < 1e-9


def test_why_a_bolt_does_not_act():
    """RF-2: it misses the block, starts inside it, enters by a joint, ends inside it, or leaves by
    the upper face; then it has no anchored length."""

    from ogr_coreblock.support import bolt_crossing

    normals, ds, kinds = slope_wedge()
    up_north = np.array([0.0, 0.5, np.sqrt(0.75)])
    heads = [[-50.0, 0.0, 6.5], [-5.0, 2.0, 6.5], [-5.0, 6.0, 6.5], [-5.0, 0.0, 6.5], [-1.0, 0.0, 9.5]]
    directions = [NORTH, NORTH, -NORTH, NORTH, up_north]
    lengths = [17.0, 17.0, 17.0, 3.0, 5.0]
    result = bolt_crossing(normals, ds, kinds, heads, directions, lengths)
    assert list(result.reason[0]) == [Code.BOLT_MISSES_BLOCK, Code.BOLT_NOT_FROM_FREE_FACE,
                                      Code.BOLT_NOT_FROM_FREE_FACE, Code.BOLT_ENDS_INSIDE, Code.BOLT_NOT_THROUGH_JOINT]
    assert (result.anchored[0] == 0.0).all() and result.valid[0]
    assert result.inside[0, 0] == 0.0 and np.isnan(result.entry[0, 0]).all() and result.face[0, 0] == -1
    assert abs(result.inside[0, 3] - 3.0) < 1e-9 and result.face[0, 3] == -1
    assert result.face[0, 4] == 2  # it leaves by the upper face


def test_the_kinds_of_the_faces_decide_where_a_bolt_may_enter_and_leave():
    """Rule 7 for ``kinds``: with every face a joint the bolt of the manual enters by a joint."""

    from ogr_coreblock.geometry import FaceKind
    from ogr_coreblock.support import bolt_crossing

    normals, ds, kinds = slope_wedge()
    joints = np.full(4, int(FaceKind.JOINT))
    result = bolt_crossing(normals, ds, np.stack([kinds, joints]), [[-5.0, 0.0, 6.5]], [NORTH], [17.0])
    assert list(result.reason[:, 0]) == [0, Code.BOLT_NOT_FROM_FREE_FACE]


def test_a_bolt_through_a_block_of_two_convex_parts():
    """A box 2 × 1 × 1 in two parts split at x = 1 (a partition): a bolt from the free face x = 2 to
    the joint x = 0 and 1 m beyond is inside for 2 m, whatever the partition."""

    from ogr_coreblock.geometry import BlockLayout, FaceKind
    from ogr_coreblock.support import bolt_crossing

    J, F, C, P = FaceKind.JOINT, FaceKind.FREE, FaceKind.CLIP, FaceKind.PARTITION
    normals = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 0, 0]], dtype=float)
    ds = np.array([2.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0])
    kinds = [F, J, C, C, C, C, P]
    layout = BlockLayout(kinds, parts=[(0, 1, 1, 1, 1, 1, 1), (1, 0, 1, 1, 1, 1, -1)])
    result = bolt_crossing(normals, ds, kinds, [[2.0, 0.5, 0.5]], [[-1.0, 0.0, 0.0]], [3.0], layout=layout)
    assert result.reason[0, 0] == 0 and result.face[0, 0] == 1
    assert abs(result.inside[0, 0] - 2.0) < 1e-9 and abs(result.anchored[0, 0] - 1.0) < 1e-9
    try:
        bolt_crossing(normals, ds, [J] * 7, [[2.0, 0.5, 0.5]], [[-1.0, 0.0, 0.0]], [3.0], layout=layout)
    except ValueError:
        pass
    else:
        raise AssertionError("kinds that disagree with the layout are the caller's mistake")


def test_each_bad_datum_of_a_crossing_has_its_code():
    from ogr_coreblock.support import bolt_crossing

    normals, ds, kinds = slope_wedge()
    n = 6
    normals_n = np.repeat(normals[None], n, axis=0)
    ds_n = np.repeat(ds[None], n, axis=0)
    kinds_n = np.repeat(kinds[None], n, axis=0)
    heads = np.repeat(np.array([[[-5.0, 0.0, 6.5]]]), n, axis=0)
    directions = np.repeat(NORTH[None, None], n, axis=0)
    lengths = np.full((n, 1), 17.0)
    normals_n[1, 0, 0] = np.nan
    ds_n[2, 1] = np.inf
    kinds_n[3, 2] = 9
    heads[4, 0, 2] = np.nan
    directions[5, 0] = 0.0
    result = bolt_crossing(normals_n, ds_n, kinds_n, heads, directions, lengths)
    assert list(result.code) == [0, Code.VECTOR_NOT_FINITE, Code.DISTANCE_NOT_FINITE, Code.FACE_KIND_UNKNOWN,
                                 Code.POINT_NOT_FINITE, Code.VECTOR_ZERO]
    assert np.isnan(result.inside[1:]).all() and (result.face[1:] == -1).all()
    lengths[0, 0] = 0.0
    assert bolt_crossing(normals, ds, kinds, heads[0], directions[0], lengths[0]).code[0] == Code.BOLT_LENGTH_INVALID


# ------------------------------------------------------------ T5: the force of a bolt (RF-10–RF-15)


def _unit(*v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


DOWN = np.array([0.0, 0.0, -1.0])
#: a horizontal joint under the block (outward normal down): sliding along x, or opening upwards
SLIDING = _unit(1.0, 0.0, 0.0)
OPENING = _unit(0.6, 0.0, 0.8)
#: (movement, bolt direction, mode) for each of the six modes of Windsor (1996), as the figure of the
#: help draws them: on a joint the block slides on, D, E and F as the bolt gets longer, keeps its
#: length or gets shorter; on one it leaves, B along the movement, A lying closer to the joint than
#: the movement, C farther
SIX = (
    (OPENING, _unit(-1.0, 0.0, -0.5), "A"),
    (OPENING, -OPENING, "B"),
    (OPENING, DOWN, "C"),
    (SLIDING, _unit(-1.0, 0.0, -1.0), "D"),
    (SLIDING, DOWN, "E"),
    (SLIDING, _unit(1.0, 0.0, -1.0), "F"),
)


def _forces(kind, params, directions, movement, normals=DOWN, *, table=None, efficiency=1, shear=False,
            active=False, anchored=5.0, axis=None):
    """The forces of bolts of 10 m crossing a joint of outward normal ``normals`` 5 m from their head,
    on a block that moves along ``movement``, one bolt per row of ``directions``."""

    from ogr_coreblock.support import bolt_forces

    directions = np.atleast_2d(directions)
    m = len(directions)
    return bolt_forces(np.full(m, int(kind)), np.broadcast_to(params, (m, 6)), np.full(m, 10.0 - anchored),
                       np.full(m, float(anchored)), np.full(m, 10.0), directions,
                       np.broadcast_to(normals, (m, 3)), movement, table, efficiency=efficiency, shear=shear,
                       active=active, axis=axis)


def test_the_six_deformation_modes():
    """RF-10, with a mechanically anchored bolt of 100 kN."""

    from ogr_coreblock.support import BoltType, DeformationMode

    for movement, bolt, mode in SIX:
        result = _forces(BoltType.MECHANICAL, _params(100.0, 100.0, 100.0), bolt, movement)
        assert result.valid[0] and result.deformation[0, 0] == DeformationMode[mode], (mode, result.deformation)


def test_a_falling_block_opens_every_joint_and_a_stable_one_has_no_mode():
    from ogr_coreblock.support import BoltType, DeformationMode

    roof = _unit(0.5, 0.0, 0.866)
    falling = _forces(BoltType.MECHANICAL, _params(100.0, 100.0, 100.0), [0.0, 0.0, 1.0], DOWN, roof)
    assert falling.deformation[0, 0] == DeformationMode.B and abs(falling.efficiency[0, 0] - 1.0) < 1e-12
    stable = _forces(BoltType.MECHANICAL, _params(100.0, 100.0, 100.0), _unit(-1.0, 0.0, -1.0),
                     [np.nan] * 3)
    assert stable.deformation[0, 0] == DeformationMode.NONE and stable.efficiency[0, 0] == 1.0
    assert np.allclose(stable.force[0, 0], 100.0 * _unit(-1.0, 0.0, -1.0), atol=1e-12)


def test_the_table_of_the_applied_force_of_the_help():
    """RF-11, RF-13: table 1 of the help of the reference programs, its 24 cells, but for one: in F
    without efficiency and shear the bolt gets shorter and applies nothing, as the reference program
    measured does (spec 008, change of 2026-12-20); the help gives it the whole tension. Mechanically
    anchored, tensile capacity 100 kN, shear capacity 10 kN, «Cosine» efficiency; the tension goes
    along the bolt and the shear against the movement."""

    from ogr_coreblock.support import BoltType, EfficiencyMethod

    t, s = 100.0, 10.0
    params = _params(t, t, t, s=s)
    for movement, bolt, mode in SIX:
        e = float(np.clip(-bolt @ movement, 0.0, 1.0))
        expected = {  # (efficiency, shear) → (magnitude, along the bolt?)
            "A": {(0, 0): t, (1, 0): t * e, (1, 1): t * e, (0, 1): t},
            "D": {(0, 0): t, (1, 0): t * e, (1, 1): -s, (0, 1): -s},
            "E": {(0, 0): t, (1, 0): 0.0, (1, 1): -s, (0, 1): -s},
            "F": {(0, 0): 0.0, (1, 0): 0.0, (1, 1): -s, (0, 1): -s},
        }[{"B": "A", "C": "A"}.get(mode, mode)]
        for (eff, shear), value in expected.items():
            method = EfficiencyMethod.COSINE if eff else EfficiencyMethod.NONE
            result = _forces(BoltType.MECHANICAL, params, bolt, movement, efficiency=method, shear=bool(shear))
            force = (value * bolt) if value >= 0 else (s * -movement)
            assert np.allclose(result.force[0, 0], force, atol=1e-12), (mode, eff, shear, result.force)
            assert abs(result.magnitude[0, 0] - abs(value)) < 1e-12
            assert result.capacity[0, 0] == t


def test_the_efficiency_by_each_method():
    """RF-12: «Cosine» −b̂ · ŝ; «Linear» f / (f + g) with g = |(b̂ × ẑ) · ŝ| as the help writes it
    (a vertical bolt has g = 0 and e = 1: spec 008, «Decisiones»); the first program for tunnels, 1 in
    A–D and 0 in E and F; 0 in E and F, and never outside [0, 1]."""

    from ogr_coreblock.support import BoltType, DeformationMode, EfficiencyMethod

    params = _params(100.0, 100.0, 100.0)
    movement, bolt = _unit(2.0, 1.0, 0.0), _unit(-1.0, 0.0, -1.0)
    f = -bolt @ movement
    g = abs(np.cross(bolt, [0.0, 0.0, 1.0]) @ movement)
    for method, expected in ((EfficiencyMethod.COSINE, f), (EfficiencyMethod.LINEAR, f / (f + g)),
                             (EfficiencyMethod.BINARY, 1.0), (EfficiencyMethod.NONE, 1.0)):
        result = _forces(BoltType.MECHANICAL, params, bolt, movement, efficiency=method)
        assert result.deformation[0, 0] == DeformationMode.D
        assert abs(result.efficiency[0, 0] - expected) < 1e-12, method
        assert abs(result.magnitude[0, 0] - 100.0 * expected) < 1e-9, method
    assert abs(f / (f + g) - 2.0 / 3.0) < 1e-12 and abs(f - 0.6324555) < 1e-7
    vertical = _forces(BoltType.MECHANICAL, params, DOWN, OPENING, efficiency=EfficiencyMethod.LINEAR)
    assert vertical.efficiency[0, 0] == 1.0
    for method in (EfficiencyMethod.COSINE, EfficiencyMethod.LINEAR, EfficiencyMethod.BINARY):
        for movement, bolt, mode in SIX[4:]:
            assert _forces(BoltType.MECHANICAL, params, bolt, movement, efficiency=method).efficiency[0, 0] == 0.0
    shortening = _forces(BoltType.MECHANICAL, params, _unit(1.0, 0.0, -0.2), OPENING)
    assert shortening.deformation[0, 0] == DeformationMode.A and shortening.efficiency[0, 0] == 0.0


def test_the_linear_efficiency_takes_the_axis_of_the_excavation():
    """RF-12, change of 2026-12-17: ẑ of the «Linear» formula of the help, e = f / (f + g) with
    g = |(b̂ × ẑ) · ŝ|, is the axis of the excavation (of a tunnel, its axis), given by ``axis``; None
    is the vertical, as before. A tunnel along y, a block in its roof that falls and slides along it,
    a bolt radial to the tunnel and leaning forward: with the axis of the tunnel g is the part of ŝ
    along the tunnel seen across the bolt; with the vertical, another number (rule 7)."""

    from ogr_coreblock.support import BoltType, EfficiencyMethod

    params = _params(100.0, 100.0, 100.0)
    tunnel = np.array([0.0, 1.0, 0.0])
    movement, bolt = _unit(0.3, 0.5, -1.0), _unit(0.2, 0.3, 1.0)
    roof = _unit(0.0, 0.0, 1.0)
    f = -bolt @ movement
    for axis, z in ((None, [0.0, 0.0, 1.0]), (tunnel, tunnel), (3.0 * tunnel, tunnel), ([0.0, 0.0, 2.0], [0.0, 0.0, 1.0])):
        g = abs(np.cross(bolt, z) @ movement)
        result = _forces(BoltType.MECHANICAL, params, bolt, movement, roof, efficiency=EfficiencyMethod.LINEAR,
                         axis=axis)
        assert result.valid[0] and abs(result.efficiency[0, 0] - f / (f + g)) < 1e-12, axis
        assert abs(result.magnitude[0, 0] - 100.0 * f / (f + g)) < 1e-9
    vertical = _forces(BoltType.MECHANICAL, params, bolt, movement, roof, efficiency=EfficiencyMethod.LINEAR)
    along = _forces(BoltType.MECHANICAL, params, bolt, movement, roof, efficiency=EfficiencyMethod.LINEAR, axis=tunnel)
    assert abs(vertical.efficiency[0, 0] - along.efficiency[0, 0]) > 0.1
    # the other methods do not look at the axis
    for method in (EfficiencyMethod.COSINE, EfficiencyMethod.BINARY, EfficiencyMethod.NONE):
        one = _forces(BoltType.MECHANICAL, params, bolt, movement, roof, efficiency=method)
        other = _forces(BoltType.MECHANICAL, params, bolt, movement, roof, efficiency=method, axis=tunnel)
        assert one.efficiency[0, 0] == other.efficiency[0, 0], method


def test_the_axis_is_one_for_all_the_blocks_or_one_per_block():
    """RF-20 for ``axis``: (3,) spreads to the N blocks, (N, 3) gives each its own."""

    from ogr_coreblock.support import BoltType, EfficiencyMethod, bolt_forces

    params = _params(100.0, 100.0, 100.0)
    movement, bolt = _unit(0.3, 0.5, -1.0), _unit(0.2, 0.3, 1.0)
    axes = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])
    args = (np.full((3, 1), int(BoltType.MECHANICAL)), np.broadcast_to(params, (3, 1, 6)), np.full((3, 1), 5.0),
            np.full((3, 1), 5.0), np.full((3, 1), 10.0), np.broadcast_to(bolt, (3, 1, 3)),
            np.broadcast_to([0.0, 0.0, 1.0], (3, 1, 3)), np.broadcast_to(movement, (3, 3)))
    each = bolt_forces(*args, efficiency=EfficiencyMethod.LINEAR, axis=axes)
    for i, axis in enumerate(axes):
        one = bolt_forces(*args, efficiency=EfficiencyMethod.LINEAR, axis=axis)
        assert one.efficiency[i, 0] == each.efficiency[i, 0] and (one.efficiency[:, 0] == one.efficiency[0, 0]).all()
    assert len(set(each.efficiency[:, 0])) == 3


def test_a_bolt_that_gets_shorter_gives_nothing_with_any_efficiency():
    """RF-23, change of 2026-12-17: a bolt the block pushes into the rock (c = −b̂ · ŝ < 0) leaving
    the block by a joint that opens (A or C) gets efficiency 0, no force and fails by compression with
    the three methods; the binary one gave it the whole capacity (the reference program for tunnels
    gives it nothing). Without the efficiency, the tension of table 1, as before; a simple bolt, its
    force."""

    from ogr_coreblock.support import BoltFailure, BoltType, DeformationMode, EfficiencyMethod

    params = _params(100.0, 100.0, 100.0, s=10.0)
    for bolt in (_unit(1.0, 0.0, -0.2), _unit(0.8, 0.0, 0.1)):
        assert -bolt @ OPENING < 0.0
        for method in (EfficiencyMethod.COSINE, EfficiencyMethod.LINEAR, EfficiencyMethod.BINARY):
            for shear in (False, True):
                result = _forces(BoltType.MECHANICAL, params, bolt, OPENING, efficiency=method, shear=shear)
                assert result.deformation[0, 0] in (DeformationMode.A, DeformationMode.C)
                assert result.efficiency[0, 0] == 0.0 and result.magnitude[0, 0] == 0.0, (bolt, method)
                assert (result.force[0, 0] == 0.0).all() and result.failure[0, 0] == BoltFailure.COMPRESSION
        off = _forces(BoltType.MECHANICAL, params, bolt, OPENING, efficiency=EfficiencyMethod.NONE)
        assert np.allclose(off.force[0, 0], 100.0 * bolt, atol=1e-12) and off.failure[0, 0] == BoltFailure.TENSILE
        simple = _forces(BoltType.SIMPLE, _params(50.0, s=np.nan), bolt, OPENING, efficiency=EfficiencyMethod.BINARY)
        assert np.allclose(simple.force[0, 0], 50.0 * bolt, atol=1e-12)
        assert simple.failure[0, 0] == BoltFailure.SIMPLE_FORCE
    # a bolt that gets longer on a joint that opens keeps the binary efficiency, 1
    movement, bolt, _ = SIX[0]
    longer = _forces(BoltType.MECHANICAL, params, bolt, movement, efficiency=EfficiencyMethod.BINARY)
    assert longer.efficiency[0, 0] == 1.0 and longer.failure[0, 0] == BoltFailure.TENSILE


def test_the_failure_mode_of_a_bolt():
    """RF-15: compression in F without the shear, with or without the efficiency (spec 008, change of
    2026-12-20); shear where the shear is applied; otherwise the mode of the diagram, also in E
    without the efficiency."""

    from ogr_coreblock.support import BoltFailure, BoltType, EfficiencyMethod

    params = _params(100.0, 100.0, 100.0, s=10.0)
    movement, bolt, _ = SIX[5]
    assert _forces(BoltType.MECHANICAL, params, bolt, movement).failure[0, 0] == BoltFailure.COMPRESSION
    off = _forces(BoltType.MECHANICAL, params, bolt, movement, efficiency=EfficiencyMethod.NONE)
    assert off.failure[0, 0] == BoltFailure.COMPRESSION and off.magnitude[0, 0] == 0.0
    assert (off.force[0, 0] == 0.0).all() and off.active.tolist() == off.passive.tolist() == [[0.0] * 3]
    assert _forces(BoltType.MECHANICAL, params, bolt, movement, shear=True).failure[0, 0] == BoltFailure.SHEAR
    sheared = _forces(BoltType.MECHANICAL, params, bolt, movement, efficiency=EfficiencyMethod.NONE, shear=True)
    assert sheared.failure[0, 0] == BoltFailure.SHEAR and abs(sheared.magnitude[0, 0] - 10.0) < 1e-12
    movement, bolt, _ = SIX[4]
    level = _forces(BoltType.MECHANICAL, params, bolt, movement, efficiency=EfficiencyMethod.NONE)
    assert level.failure[0, 0] == BoltFailure.TENSILE and abs(level.magnitude[0, 0] - 100.0) < 1e-12
    movement, bolt, _ = SIX[5]
    simple = _forces(BoltType.SIMPLE, _params(50.0, s=np.nan), bolt, movement, efficiency=EfficiencyMethod.NONE)
    assert simple.failure[0, 0] == BoltFailure.SIMPLE_FORCE and np.allclose(simple.force[0, 0], 50.0 * bolt)
    still = _forces(BoltType.MECHANICAL, params, bolt, [np.nan] * 3, efficiency=EfficiencyMethod.NONE)
    assert still.failure[0, 0] == BoltFailure.TENSILE and np.allclose(still.force[0, 0], 100.0 * bolt)
    movement, bolt, _ = SIX[0]
    assert _forces(BoltType.MECHANICAL, params, bolt, movement, shear=True).failure[0, 0] == BoltFailure.TENSILE
    table = [[0.0, 30.0], [10.0, 30.0]]
    user = _forces(BoltType.USER_DEFINED, _params(), bolt, movement, table=np.array([table]))
    assert user.failure[0, 0] == BoltFailure.USER_DEFINED and abs(user.capacity[0, 0] - 30.0) < 1e-12


def test_a_simple_bolt_ignores_efficiency_and_shear():
    """RF-3: its force along the bolt in any mode."""

    from ogr_coreblock.support import BoltFailure, BoltType

    for movement, bolt, _ in SIX:
        result = _forces(BoltType.SIMPLE, _params(50.0, s=np.nan), bolt, movement, shear=True)
        assert result.valid[0] and np.allclose(result.force[0, 0], 50.0 * bolt, atol=1e-12)
        assert result.failure[0, 0] == BoltFailure.SIMPLE_FORCE and result.efficiency[0, 0] == 1.0


def test_a_bolt_without_anchorage_applies_nothing():
    from ogr_coreblock.support import BoltFailure, BoltType, DeformationMode

    movement, bolt, _ = SIX[3]
    result = _forces(BoltType.SIMPLE, _params(50.0), bolt, movement, [np.nan] * 3, anchored=0.0)
    assert result.valid[0] and (result.force[0, 0] == 0.0).all() and result.magnitude[0, 0] == 0.0
    assert result.failure[0, 0] == BoltFailure.NONE and result.deformation[0, 0] == DeformationMode.NONE
    assert np.isnan(result.efficiency[0, 0]) and result.capacity[0, 0] == 0.0


def test_the_sums_of_the_active_and_the_passive_bolts():
    """RF-14, rule 7 for ``active``."""

    from ogr_coreblock.support import BoltType

    movement = SLIDING
    bolts = np.array([_unit(-1.0, 0.0, -1.0), _unit(-1.0, 0.5, -1.0), _unit(-1.0, -0.5, -2.0)])
    result = _forces(BoltType.MECHANICAL, _params(100.0, 100.0, 100.0), bolts, movement,
                     active=np.array([True, False, True]))
    assert np.allclose(result.active[0], result.force[0, 0] + result.force[0, 2], atol=1e-12)
    assert np.allclose(result.passive[0], result.force[0, 1], atol=1e-12)
    passive = _forces(BoltType.MECHANICAL, _params(100.0, 100.0, 100.0), bolts, movement)
    assert np.allclose(passive.passive[0], result.force[0].sum(axis=0)) and (passive.active[0] == 0.0).all()


def test_each_bad_datum_of_the_forces_has_its_code():
    from ogr_coreblock.support import BoltType, EfficiencyMethod, bolt_forces

    movement, bolt, _ = SIX[3]
    base = dict(kind=[int(BoltType.MECHANICAL)], params=[_params(100.0, 100.0, 100.0)], inside=[5.0],
                anchored=[5.0], lengths=[10.0], directions=[bolt], normals=[DOWN], movement=movement)

    def code(efficiency=1, shear=False, axis=None, **changes):
        args = {**base, **changes}
        return bolt_forces(*args.values(), efficiency=efficiency, shear=shear, axis=axis).code[0]

    assert code() == 0
    assert code(kind=[0]) == Code.BOLT_TYPE_UNKNOWN
    assert code(shear=True, params=[_params(100.0, 100.0, 100.0, s=np.nan)]) == Code.BOLT_PARAMETER_INVALID
    assert code(params=[_params(100.0, 100.0, 100.0, s=np.nan)]) == 0
    assert code(lengths=[9.0]) == Code.BOLT_LENGTH_INVALID
    assert code(directions=[[0.0, 0.0, 0.0]]) == Code.VECTOR_ZERO
    assert code(normals=[[np.nan] * 3]) == Code.VECTOR_NOT_FINITE
    assert code(normals=[[np.nan] * 3], anchored=[0.0]) == 0
    assert code(movement=[np.nan, 0.0, 1.0]) == Code.VECTOR_NOT_FINITE
    assert code(movement=[0.0, 0.0, 0.0]) == Code.VECTOR_ZERO
    assert code(efficiency=7) == Code.EFFICIENCY_METHOD_UNKNOWN
    assert code(efficiency=EfficiencyMethod.BINARY) == 0
    assert code(axis=[0.0, 0.0, 0.0]) == Code.VECTOR_ZERO
    assert code(axis=[np.nan, 0.0, 1.0]) == Code.VECTOR_NOT_FINITE
    assert code(axis=[0.0, 3.0, 0.0]) == 0
