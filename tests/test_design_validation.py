# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009: the design standards against external references («Validación numérica»; AGENTS.md,
rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints. The reference
programs are not named (AGENTS.md, rule 9). The factor of safety is homogeneous in the unit of
force: a case given in MN is computed in MN. Not to be changed to make a change pass (AGENTS.md,
«No hagas»).
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import line_vector, plane_normal
from ogr_coreblock.strength import StrengthModel
from test_mechanics_validation import TUNNEL, TUNNEL_PARAMS, _mohr_coulomb, _slope_wedge, _tunnel_normals

MC = StrengthModel.MOHR_COULOMB


def _designed_equilibrium(standard, normals, areas, params, weight, active=0.0, **options):
    """``block_equilibrium`` (spec 006) of a block of Mohr-Coulomb faces with the design values of
    ``standard``: its joints and its weight through spec 009."""

    from ogr_coreblock.design import design_joint, design_weight
    from ogr_coreblock.mechanics import block_equilibrium

    m = len(params)
    joints = design_joint(np.full(m, int(MC)), params, np.zeros(m), standard)
    return block_equilibrium(normals, areas, MC, joints.params, joints.waviness,
                             design_weight(weight, standard).value[0], active,
                             strength_factor=joints.strength_factor, **options)


# ------------------------------------------------------------ «none» is the calculation without a standard


def test_none_is_the_calculation_without_a_standard_to_the_bit_on_orwa_and_the_tunnel_case():
    """RF-2: ORWA, its default case (FS 1.751, spec 006), and the six wedges of the starting case of
    the reference program for tunnels (spec 006, ``TUNNEL``), their joints and weights through the
    design functions with «none»: every field of the equilibrium is the same, bit to bit."""

    from ogr_coreblock.design import NONE
    from ogr_coreblock.mechanics import block_equilibrium

    wedge = _slope_wedge((45.0, 105.0), (70.0, 235.0), (12.0, 195.0), (65.0, 185.0), 33.0)
    cases = [(wedge.face_normal[0, :2], wedge.face_area[0, :2], _mohr_coulomb([2.0, 5.0], [20.0, 30.0]),
              2.6 * wedge.volume[0])]
    cases += [(_tunnel_normals(case["code"]), case["areas"], TUNNEL_PARAMS, case["weight"]) for case in TUNNEL.values()]
    for normals, areas, params, weight in cases:
        plain = block_equilibrium(normals, areas, MC, params, 0.0, weight)
        designed = _designed_equilibrium(NONE, normals, areas, params, weight)
        for field, a, b in zip(plain._fields, plain, designed):
            assert np.array_equal(a, b, equal_nan=True), field
    assert abs(block_equilibrium(*cases[0][:2], MC, cases[0][2], 0.0, cases[0][3]).fs[0] - 1.751) <= 0.001


# ------------------------------------------------------------ the design angles of the tutorials


def test_the_design_friction_angles_of_the_tutorials():
    """The friction angles the tutorials of design with Eurocode 7 of the reference programs (for
    wedges in slopes, planar sliding and toppling) write by hand: arctan(tan 35°/1.25) = 29.256° (and
    29.2561° in the panel of the program of planar sliding), arctan(tan 40°/1.25) = 33.87°,
    arctan(tan 33°/1.25) = 27.45° and arctan(tan 35°/1.1) = 32.48° (to the digits they print); and the
    hand calculation of the spec, c = 10 kPa with M2: 8 kPa."""

    from ogr_coreblock.design import STANDARDS, design_joint

    m2 = STANDARDS["eurocode_7_da1_c2"]
    result = design_joint(MC, [[10.0, 35.0, 0.0, 0.0], [0.0, 40.0, 0.0, 0.0], [0.0, 33.0, 0.0, 0.0]], 0.0, m2)
    assert abs(result.params[0, 0] - 8.0) <= 1e-12
    assert abs(result.params[0, 1] - 29.256) <= 0.0005 and abs(result.params[0, 1] - 29.2561) <= 0.00005
    assert abs(result.params[1, 1] - 33.87) <= 0.005 and abs(result.params[2, 1] - 27.45) <= 0.005
    tenth = design_joint(MC, [0.0, 35.0, 0.0, 0.0], 0.0, m2.derive("γ 1.1", shearing_resistance=1.1))
    assert abs(tenth.params[0, 1] - 32.48) <= 0.005


# ------------------------------------------------------------ the tutorial of the wedge program

#: The default model of the reference program for wedges in slopes (its first tutorial, Info Viewer):
#: slope 65/185 of 33 m, upper face 12/185, joints 45/125 and 70/225 (Mohr-Coulomb, c = 0, φ = 35°),
#: γ = 0.026 MN/m³: weight 80.258 MN, FS 0.9886, sliding on both joints.
WEDGE_JOINTS = -plane_normal([45.0, 70.0], [125.0, 225.0]).vector
WEDGE_PARAMS = _mohr_coulomb([0.0, 0.0], [35.0, 35.0])
WEDGE_WEIGHT = 80.258


def _bolted(standard):
    """The FS of the default wedge with the bolt of the tutorial: a «simple bolt force» of 1 MN,
    active, trend 5° plunge 25° and 56 m long, through specs 008 and 006 with ``standard``."""

    from ogr_coreblock.design import design_bolts
    from ogr_coreblock.mechanics import sliding_direction
    from ogr_coreblock.support import BoltType, bolt_forces

    bolt = line_vector(5.0, 25.0).vector[0]
    params = design_bolts([BoltType.SIMPLE], [[1.0, 0.0, 0.0, 0.0, np.inf, 0.0]], None, standard).params[0]
    movement = sliding_direction(WEDGE_JOINTS, WEDGE_WEIGHT).direction[0]
    forces = bolt_forces([BoltType.SIMPLE], params, [10.0], [46.0], [56.0], [bolt], [WEDGE_JOINTS[0]], movement,
                         active=True)
    return _designed_equilibrium(standard, WEDGE_JOINTS, [1.0, 1.0], WEDGE_PARAMS, WEDGE_WEIGHT,
                                 forces.active[0]).fs[0]


def _loaded(standard, *, variable=True):
    """The FS of the default wedge with the external load of the tutorial, 20 MN, trend 115° plunge
    55°, variable and unfavourable, through spec 006 with ``standard``."""

    from ogr_coreblock.design import LoadAction, LoadEffect, design_load

    load = 20.0 * line_vector(115.0, 55.0).vector[0]
    action = LoadAction.VARIABLE if variable else LoadAction.PERMANENT
    designed = design_load(load, action, LoadEffect.UNFAVOURABLE, standard).value[0]
    return _designed_equilibrium(standard, WEDGE_JOINTS, [1.0, 1.0], WEDGE_PARAMS, WEDGE_WEIGHT, designed).fs[0]


def test_the_default_wedge_of_the_tutorial():
    """Its FS 0.9886 (±0.0001), the start of the tutorial."""

    from ogr_coreblock.design import NONE

    assert abs(_designed_equilibrium(NONE, WEDGE_JOINTS, [1.0, 1.0], WEDGE_PARAMS, WEDGE_WEIGHT).fs[0]
               - 0.9886) <= 0.0001


def test_design_approach_1_combination_2_of_the_tutorial():
    """Tutorial of design with Eurocode 7 of the reference program for wedges in slopes, §4–5: the
    default wedge with an active simple bolt of 1 MN has FS 1.0110 without a standard and 0.8072
    with DA1-C2 (φ by arctan(tan φ/1.25), the bolt / 1.1), ±0.0001."""

    from ogr_coreblock.design import NONE, STANDARDS

    assert abs(_bolted(NONE) - 1.0110) <= 0.0001
    assert abs(_bolted(STANDARDS["eurocode_7_da1_c2"]) - 0.8072) <= 0.0001


def test_design_approach_2_of_the_tutorial_and_its_equivalent_model():
    """Same tutorial, §6: the default wedge with an external load of 20 MN (115°/55°), variable and
    unfavourable: FS 0.8562 without a standard and 0.7686 with DA2; its equivalent model, step by step:
    the whole unit weight ×1.35 (single source principle) 0.8838, then the strength of the joints / 1.1
    (γRe) 0.8034, then the load ×1.5 0.7686 (±0.0001)."""

    from ogr_coreblock.design import NONE, STANDARDS

    da2 = STANDARDS["eurocode_7_da2"]
    assert abs(_loaded(NONE) - 0.8562) <= 0.0001
    weight_only = NONE.derive("weight", permanent_unfavourable=1.35)
    assert abs(_loaded(weight_only) - 0.8838) <= 0.0001
    resistance = weight_only.derive("weight and resistance", earth_resistance=1.1)
    assert abs(_loaded(resistance) - 0.8034) <= 0.0001
    assert abs(_loaded(da2) - 0.7686) <= 0.0001
    # the same load, permanent and unfavourable, takes γG = 1.35 instead of γQ = 1.5
    assert _loaded(da2, variable=False) > _loaded(da2)


# ------------------------------------------------------------ the factors of the predefined standards

#: Annex A of EN 1997-1:2004 (recommended values), as Frank et al. (2004), *Designers' Guide to EN
#: 1997-1*, pp. 31–33 and 192, reproduce them: actions A1 and A2 (table A.3), materials M1 and M2
#: (table A.4), resistance of slopes R1, R2, R3 (table A.14) and prestressed anchorages (table A.12,
#: the same temporary and permanent).
A1 = {"permanent_unfavourable": 1.35, "permanent_favourable": 1.0, "variable_unfavourable": 1.5,
      "variable_favourable": 0.0}
A2 = {"permanent_unfavourable": 1.0, "permanent_favourable": 1.0, "variable_unfavourable": 1.3,
      "variable_favourable": 0.0}
M1 = {"effective_cohesion": 1.0, "shearing_resistance": 1.0, "weight_density": 1.0}
M2 = {"effective_cohesion": 1.25, "shearing_resistance": 1.25, "weight_density": 1.0}
R_SLOPES = {"R1": 1.0, "R2": 1.1, "R3": 1.0}
R_ANCHORS = {"R1": 1.1, "R2": 1.1, "R3": 1.0}
APPROACHES = {"eurocode_7_da1_c1": (A1, M1, "R1"), "eurocode_7_da1_c2": (A2, M2, "R1"),
              "eurocode_7_da2": (A1, M1, "R2"), "eurocode_7_da3": (A2, M2, "R3")}


def test_the_predefined_standards_are_annex_a_of_en_1997_1():
    from ogr_coreblock.design import STANDARDS

    for key, (actions, materials, r) in APPROACHES.items():
        standard = STANDARDS[key]
        for name, value in {**actions, **materials}.items():
            assert standard.factor(name) == value, (key, name)
        assert standard.factor("earth_resistance") == R_SLOPES[r], key
        for name in ("anchorage_tensile_and_plate", "anchorage_bond", "anchorage_shear"):
            assert standard.factor(name) == R_ANCHORS[r], (key, name)
        # the «other models» follow the material set, as the dialogue shows for DA1-C2
        assert standard.factor("shear_strength_other_models") == materials["shearing_resistance"], key


#: The dialogues «Partial Factors» of the reference programs, row by row (key: value), where they show
#: a standard: DA1-C1 in the help of the program for toppling (its figure of the dialogue); DA1-C2 and
#: DA2 in the tutorials of design of the programs for wedges in slopes and for toppling (their one row
#: «Bolt tensile capacity» is the anchorage). Water and shotcrete only appear in some of them.
SCREENSHOTS = {
    "eurocode_7_da1_c1": dict(A1, effective_cohesion=1.0, shearing_resistance=1.0, weight_density=1.0,
                              shear_strength_other_models=1.0, earth_resistance=1.0,
                              anchorage_tensile_and_plate=1.1, seismic_coefficient=1.0, water_pressure=1.0),
    "eurocode_7_da1_c2": dict(A2, effective_cohesion=1.25, shearing_resistance=1.25, weight_density=1.0,
                              shear_strength_other_models=1.25, earth_resistance=1.0,
                              anchorage_tensile_and_plate=1.1, seismic_coefficient=1.0, water_pressure=1.0,
                              shotcrete_shear_strength=1.0),
    "eurocode_7_da2": dict(A1, effective_cohesion=1.0, shearing_resistance=1.0, weight_density=1.0,
                           shear_strength_other_models=1.0, earth_resistance=1.1, anchorage_tensile_and_plate=1.1,
                           seismic_coefficient=1.0, water_pressure=1.0, shotcrete_shear_strength=1.0),
}


def test_the_predefined_standards_are_those_of_the_dialogues_of_the_reference_programs():
    from ogr_coreblock.design import STANDARDS

    for key, rows in SCREENSHOTS.items():
        for name, value in rows.items():
            assert STANDARDS[key].factor(name) == value, (key, name)


# ------------------------------------------------------------ BS 8006-1:2010, section 7 (change of 2026-12-17, RF-4)

#: BS 8006-1:2010, *Code of practice for strengthened/reinforced soils and other fills*, section 7
#: (reinforced slopes), ultimate limit state, carried to the fifteen rows as the change of the spec says:
#: table 21: soil unit weight ffs = 1.5 (the weight, ×1.2 / 0.8), external dead loads ff = 1.2, external live
#: loads fq = 1.3, fms = 1.6 on c′ and 1.0 on tan φ′p, pull-out fp = 1.3; 7.4.4.3 puts ffs and fq on the
#: whole weight and surcharge, in the disturbing and the restoring moment: favourable as unfavourable;
#: 7.2.6: pore pressures without a factor; fm and fn (5.3.3, table 9) depend on the product and the
#: structure, and the sliding factors fs are not a bolt nor a joint face: 1. Seismic and shotcrete: not
#: treated, 1.
BS_8006_SECTION_7 = {
    "permanent_unfavourable": 1.2, "permanent_favourable": 1.2,
    "variable_unfavourable": 1.3, "variable_favourable": 1.3,
    "effective_cohesion": 1.6, "shearing_resistance": 1.0, "weight_density": 0.8,
    "shear_strength_other_models": 1.0, "earth_resistance": 1.0,
    "anchorage_tensile_and_plate": 1.0, "anchorage_bond": 1.3, "anchorage_shear": 1.0,
    "seismic_coefficient": 1.0, "water_pressure": 1.0, "shotcrete_shear_strength": 1.0,
}


def test_bs_8006_section_7_is_table_21_of_the_standard():
    from ogr_coreblock.design import FACTORS, STANDARDS

    standard = STANDARDS["bs_8006_1_2010_section_7"]
    assert standard.name == "bs_8006_1_2010_section_7" and standard.predefined and standard.over_design
    assert {info.key for info in FACTORS} == set(BS_8006_SECTION_7)
    for name, value in BS_8006_SECTION_7.items():
        assert standard.factor(name) == value, name
    # the weight of the soil by ffs = 1.5 through the single source principle: W · γG / γγ (1.2 / 0.8 is
    # 1.5 less one ulp in binary)
    assert abs(standard.factor("permanent_unfavourable") / standard.factor("weight_density") - 1.5) <= 1e-15


def test_bs_8006_section_7_on_a_dry_plane_failure_by_hand():
    """Plane failure, dry, one metre, the upper face horizontal: slope of H = 20 m at ψf = 50°, joint at
    ψp = 35°, c = 10 kPa, φ = 32°, γ = 26 kN/m³. By hand (Hoek and Bray 1981): W = γH²(cot ψp − cot ψf)/2,
    L = H/sin ψp, FS = (c L + W cos ψp tan φ) / (W sin ψp) = 1.0908751045693506; with table 21 of BS 8006-1
    (c / 1.6, the weight ×1.5) FS = (c/1.6 · L + 1.5 W cos ψp tan φ) / (1.5 W sin ψp) = 0.975101413222629.
    Through spec 009 and the equilibrium of spec 006 with one face, to 1e-12 relative."""

    from ogr_coreblock.design import NONE, STANDARDS, design_joint, design_weight
    from ogr_coreblock.mechanics import block_equilibrium

    height, slope, joint, cohesion, friction, unit_weight = 20.0, 50.0, 35.0, 10.0, 32.0, 26.0
    weight = unit_weight * height ** 2 * (1.0 / np.tan(np.radians(joint)) - 1.0 / np.tan(np.radians(slope))) / 2.0
    length = height / np.sin(np.radians(joint))
    normal = -plane_normal(joint, 120.0).vector

    def fs(standard):
        joints = design_joint(int(MC), [cohesion, friction, 0.0, 0.0], 0.0, standard)
        return block_equilibrium(normal, [length], MC, joints.params, joints.waviness,
                                 design_weight(weight, standard).value[0],
                                 strength_factor=joints.strength_factor).fs[0]

    assert abs(fs(NONE) / 1.0908751045693506 - 1.0) <= 1e-12
    assert abs(fs(STANDARDS["bs_8006_1_2010_section_7"]) / 0.975101413222629 - 1.0) <= 1e-12


def test_bs_8006_section_7_on_the_loads_and_a_bolt():
    """Table 21: an external dead load ×1.2 (ff) and a live one ×1.3 (fq), favourable or unfavourable
    (7.4.4.3: one factor per load); a neutral one unchanged. A grouted bolt: its bond / 1.3 (fp,
    pull-out), its tensile, plate and shear capacities and its bonded length unchanged."""

    from ogr_coreblock.design import STANDARDS, LoadAction, LoadEffect, design_bolts, design_load
    from ogr_coreblock.support import BoltType

    standard = STANDARDS["bs_8006_1_2010_section_7"]
    force = np.array([100.0, -50.0, 30.0])
    for action, factor in ((LoadAction.PERMANENT, 1.2), (LoadAction.VARIABLE, 1.3)):
        for effect in (LoadEffect.UNFAVOURABLE, LoadEffect.FAVOURABLE):
            designed = design_load(force, action, effect, standard).value[0]
            assert np.array_equal(designed, force * factor), (action, effect)
        assert np.array_equal(design_load(force, action, LoadEffect.NEUTRAL, standard).value[0], force)
    bolt = np.array([240.0, 100.0, 0.0, 340.0, 4.0, 20.0])
    designed = design_bolts([BoltType.GROUTED], bolt[None], None, standard).params[0, 0]
    assert designed[3] == 340.0 / 1.3
    assert np.array_equal(designed[[0, 1, 2, 4, 5]], bolt[[0, 1, 2, 4, 5]])
