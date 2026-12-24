# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, «Validación numérica»: the sample files of the stereonet program against the reports they
carry (RF-1–RF-4, RF-8–RF-10, RF-14).

The samples are third-party material and are not versioned here (rule 9 and «Criterios de
finalización»): they are looked for in ``../Referencias/`` and in those of the programs, by the folder
they are in and their name, and each test is skipped with its reason when its file is not there. Each
project archive of version 8 carries the report the stereonet program wrote when it was saved; the
numbers below are transcribed from those reports. Means are printed with two decimals (±0.005°); K and
the cones with six significant figures (half a unit of the sixth). The cones are at 68.26 %, 95.44 %,
99.74 % and 50 %, the default levels.
"""

from __future__ import annotations

import math
import unittest
from pathlib import Path

import numpy as np

from ogr_coreblock.orientation import Code

ROOT = Path(__file__).resolve().parent.parent
BLOCK = ROOT.parent.parent
REFERENCES = {"core": ROOT.parent / "Referencias", "slopes": BLOCK / "SupraBlock" / "Referencias",
              "tunnels": BLOCK / "InfraBlock" / "Referencias"}


def sample(where: str, folder: str, stem: str) -> Path:
    """The archive ``stem`` in a folder whose name starts with ``folder``, under the references of
    ``where``; the test is skipped if it is not there."""

    base = REFERENCES[where]
    if base.is_dir():
        for path in sorted(base.rglob(f"{stem}.*")):
            if path.stem == stem and path.parent.name.startswith(folder) and path.read_bytes()[:4] == b"PK\x03\x04":
                return path
    raise unittest.SkipTest(f"the sample {stem!r} is not under {base}")


def _six(ours: float, reference: float) -> bool:
    """Equal to half a unit of the sixth significant figure of the reference."""

    return abs(ours - reference) <= 0.5 * 10.0 ** (math.floor(math.log10(abs(reference))) - 5) + 1e-12


def _check(path: Path, reference: dict, means: str):
    """Compare every set with ``reference``: {set: {"m" or "w": (mean, count, K, variability,
    confidence)}}, the means as trend and plunge of the pole (``means`` "pole") or dip and dip direction
    of the plane ("plane")."""

    from ogr_coreblock.io import JointImport

    result = JointImport.from_file(path)
    ids = [joint_set.id for joint_set in result.sets]
    for weighted, key in ((False, "m"), (True, "w")):
        stats = result.set_statistics(weighted=weighted)
        for number, rows in reference.items():
            i = ids.index(number)
            mean, count, k, variability, confidence = rows[key]
            first, second = (stats.trend[i], stats.plunge[i]) if means == "pole" else (stats.dip[i], stats.dip_direction[i])
            label = (path.stem, number, key)
            assert abs(first - mean[0]) <= 0.005 + 1e-9, (label, first, mean)
            assert abs(second - mean[1]) <= 0.005 + 1e-9, (label, second, mean)
            assert round(stats.weight_sum[i] if weighted else stats.count[i]) == count, label
            assert _six(stats.k[i], k), (label, stats.k[i], k)
            for j in range(4):
                assert _six(stats.variability[i, j], variability[j]), (label, "variability", j, stats.variability[i])
                assert _six(stats.confidence[i, j], confidence[j]), (label, "confidence", j, stats.confidence[i])
    return result


#: the tutorial of sets with windows of the stereonet program, version 8.022: 40 rows, 61 measures with
#: the quantity column, strike by the right-hand rule and dip/dip direction mixed by traverse, declination
#: −5.5°, one linear and two planar traverses; means as trend and plunge of the pole
WINDOW_SETS = {
    1: {"m": ((84.73, 43.11), 10, 78.0566, (9.83694, 16.1697, 22.5202, 7.6413), (3.12535, 5.12772, 7.12149, 2.42883)),
        "w": ((84.83, 43.49), 14, 74.7192, (10.0548, 16.5294, 23.0244, 7.81035), (3.19524, 5.24243, 7.28091, 2.48313))},
    2: {"m": ((325.12, 4.58), 22, 50.7021, (12.2135, 20.0993, 28.042, 9.48492), (2.62405, 4.30497, 5.9783, 2.03928)),
        "w": ((326.39, 5.18), 32, 50.9492, (12.1838, 20.05, 27.9725, 9.46183), (2.61756, 4.29431, 5.96349, 2.03423))},
    3: {"m": ((216.91, 20.33), 26, 68.3342, (10.5153, 17.29, 24.0915, 8.16769), (2.07409, 3.40252, 4.72468, 1.61189)),
        "w": ((215.33, 21.82), 52, 67.0689, (10.6143, 17.4536, 24.3211, 8.2445), (2.09384, 3.43494, 4.76971, 1.62725))},
}


def test_the_tutorial_of_sets_with_windows():
    result = _check(sample("core", "Tutorials", "Tutorial 03 Sets (Set Window)"), WINDOW_SETS, "pole")
    assert len(result.dip) == 40 and result.summary().measures == 61.0
    assert result.declination == -5.5 and result.skipped == ()


def test_the_tutorial_of_importing_into_the_tunnel_program_and_its_older_report():
    """The same data as the tutorial of sets with windows, saved by version 8.002: the same numbers as the
    report of version 8.022. Its own report, of version 6.016, is checked in the next test."""

    _check(sample("tunnels", "tutorials", "Tutorial 8"), WINDOW_SETS, "pole")


def test_the_tutorial_of_the_tunnel_program_report_differs_by_half_a_degree():
    """Its report, written by version 6.016, gives the azimuths of the means 0.5° greater: they match a
    declination of −5° instead of the −5.5° of the file (spec 011, «Decisiones»). The dips of the poles
    are the same."""

    from ogr_coreblock.io import JointImport

    result = JointImport.from_file(sample("tunnels", "tutorials", "Tutorial 8"))
    stats = result.set_statistics()
    report = {1: (85.23, 43.11), 2: (325.62, 4.58), 3: (217.41, 20.33)}
    for i, joint_set in enumerate(result.sets):
        trend, plunge = report[joint_set.id]
        assert abs(stats.trend[i] + 0.5 - trend) <= 0.005 + 1e-9 and abs(stats.plunge[i] - plunge) <= 0.005 + 1e-9


#: the tutorial of feature analysis: 303 poles, dip/dip direction, declination 7.5°, a planar traverse
FEATURE_SETS = {
    1: {"m": ((70.97, 329.20), 90, 30.116, (15.868, 26.1727, 36.6443, 12.3165), (1.69542, 2.78124, 3.8618, 1.31762)),
        "w": ((72.47, 329.15), 103, 29.4939, (16.0355, 26.4523, 37.0426, 12.4462), (1.71382, 2.81143, 3.90373, 1.33192))},
    2: {"m": ((70.35, 180.77), 48, 57.1248, (11.504, 18.9247, 26.3883, 8.93466), (1.67212, 2.74302, 3.80872, 1.29951)),
        "w": ((69.81, 180.21), 74, 58.5767, (11.3601, 18.6866, 26.0534, 8.82302), (1.65091, 2.70822, 3.7604, 1.28303))},
    3: {"m": ((75.21, 88.85), 62, 48.17, (12.5317, 20.6265, 28.785, 9.7316), (1.60488, 2.6327, 3.65552, 1.24726)),
        "w": ((74.57, 89.76), 78, 48.6155, (12.4739, 20.5307, 28.65, 9.6868), (1.59736, 2.62035, 3.63837, 1.24141))},
    4: {"m": ((56.70, 134.94), 26, 49.3612, (12.3789, 20.3734, 28.4282, 9.61317), (2.44713, 4.01464, 5.57495, 1.90179)),
        "w": ((55.57, 135.29), 87, 54.8605, (11.7398, 19.315, 26.9374, 9.11757), (2.31891, 3.80425, 5.28269, 1.80215))},
}


def test_the_tutorial_of_feature_analysis_and_its_user_plane():
    from ogr_coreblock.io import UserPlane

    result = _check(sample("core", "Tutorials", "Tutorial 07 Feature Analysis"), FEATURE_SETS, "plane")
    assert len(result.dip) == 303 and result.declination == 7.5
    (plane,) = result.user_planes
    assert isinstance(plane, UserPlane) and (plane.id, plane.label) == (1, "pit slope")
    assert abs(plane.dip - 45.0) < 1e-12 and abs(plane.dip_direction - 135.0) < 1e-12


#: the example of joint spacing: 377 poles, declination 53.9°, six linear traverses
SPACING_SETS = {
    1: {"m": ((88.70, 197.01), 69, 26.3597, (16.9687, 28.011, 39.2682, 13.1685), (2.0746, 3.40337, 4.72586, 1.61229)),
        "w": ((88.66, 196.98), 132, 26.3108, (16.9846, 28.0376, 39.3062, 13.1808), (2.0766, 3.40665, 4.73042, 1.61385))},
    2: {"m": ((74.09, 257.40), 29, 78.2093, (9.82731, 16.1538, 22.4979, 7.63383), (1.83408, 3.00874, 4.17776, 1.42538)),
        "w": ((72.63, 258.29), 56, 79.5709, (9.74266, 16.0141, 22.3021, 7.56814), (1.81813, 2.98256, 4.1414, 1.41298))},
    3: {"m": ((31.89, 114.19), 25, 52.846, (11.9623, 19.6833, 27.4559, 9.2901), (2.41029, 3.95418, 5.49097, 1.87316)),
        "w": ((30.88, 114.90), 77, 55.5053, (11.6712, 19.2014, 26.7775, 9.06434), (2.35079, 3.85655, 5.35535, 1.82692))},
    4: {"m": ((85.90, 294.04), 34, 42.4991, (13.3452, 21.9756, 30.6897, 10.3622), (2.31019, 3.78994, 5.26281, 1.79538)),
        "w": ((85.26, 293.79), 66, 40.2233, (13.7193, 22.5967, 31.5679, 10.6521), (2.37623, 3.8983, 5.41334, 1.84669))},
}


def test_the_example_of_joint_spacing():
    result = _check(sample("core", "Instalados", "Joint Spacing"), SPACING_SETS, "plane")
    assert len(result.dip) == 377 and result.declination == 53.9


#: the example of orthogonal sets: 1683 poles on 47 boreholes with televiewer (lines for the weights)
ORTHOGONAL_SETS = {
    1: {"m": ((1.02, 86.00), 1005, 102.115, (8.59792, 14.126, 19.6592, 6.67961), (0.272294, 0.446656, 0.620135, 0.21162)),
        "w": ((1.01, 88.21), 1054, 100.215, (8.67922, 14.26, 19.8466, 6.74271), (0.274889, 0.450913, 0.626046, 0.213637))},
    2: {"m": ((72.64, 307.23), 110, 28.8106, (16.2259, 26.7699, 37.4955, 12.5936), (1.56918, 2.57412, 3.57418, 1.21951)),
        "w": ((74.73, 307.35), 323, 30.4498, (15.7802, 26.0264, 36.4358, 12.2486), (1.52489, 2.50147, 3.47328, 1.1851))},
    3: {"m": ((88.52, 31.85), 120, 24.9558, (17.4431, 28.8047, 40.4044, 13.5355), (1.61873, 2.65542, 3.68707, 1.25802)),
        "w": ((88.35, 31.97), 420, 26.0904, (17.0567, 28.1582, 39.4787, 13.2366), (1.58172, 2.5947, 3.60274, 1.22926))},
}


def test_the_example_of_orthogonal_sets():
    result = _check(sample("core", "Instalados", "Orthogonal Sets"), ORTHOGONAL_SETS, "plane")
    assert len(result.dip) == 1683 and result.sets[0].name == "Bedding"


#: the tutorial of multiple joint sets of the slope program: 303 poles, a planar traverse, seven named
#: sets, one of them a single pole (its report prints garbage for K: here it is not defined)
MULTIPLE_SETS = {
    1: {"m": ((56.40, 125.55), 24, 64.2827, (10.8426, 17.8309, 24.8508, 8.4216), (2.22673, 3.65299, 5.07258, 1.73052)),
        "w": ((55.39, 126.17), 81, 69.94, (10.3936, 17.0889, 23.8092, 8.07322), (2.13346, 3.49994, 4.85999, 1.65803))},
    2: {"m": ((50.70, 255.73), 16, 28.3224, (16.366, 27.004, 37.8295, 12.7021), (4.14773, 6.80621, 9.45486, 3.22323)),
        "w": ((50.42, 255.71), 16, 28.245, (16.3886, 27.0416, 37.8832, 12.7196), (4.15361, 6.81586, 9.46829, 3.2278))},
    4: {"m": ((69.61, 173.53), 46, 68.3108, (10.5171, 17.293, 24.0956, 8.16909), (1.55974, 2.55865, 3.55268, 1.21218)),
        "w": ((69.19, 172.98), 72, 68.4763, (10.5044, 17.2719, 24.0661, 8.15919), (1.55783, 2.55551, 3.54832, 1.21069))},
    5: {"m": ((74.65, 81.58), 59, 53.0583, (11.9383, 19.6435, 27.3998, 9.27145), (1.56604, 2.56898, 3.56703, 1.21707)),
        "w": ((74.05, 82.48), 75, 53.2417, (11.9176, 19.6093, 27.3516, 9.25543), (1.56329, 2.56446, 3.56076, 1.21494))},
    6: {"m": ((70.72, 39.91), 16, 88.6546, (9.22891, 15.1664, 21.1148, 7.16941), (2.31718, 3.8014, 5.27873, 1.8008)),
        "w": ((70.65, 39.97), 16, 88.7953, (9.22158, 15.1543, 21.0979, 7.16371), (2.31532, 3.79835, 5.2745, 1.79936))},
    7: {"m": ((71.44, 321.22), 91, 29.0595, (16.1558, 26.6529, 37.3287, 12.5393), (1.71752, 2.8175, 3.91216, 1.3348)),
        "w": ((73.10, 321.29), 105, 28.3234, (16.3658, 27.0035, 37.8288, 12.7019), (1.74049, 2.85519, 3.96451, 1.35265))},
}


def test_the_tutorial_of_multiple_joint_sets_of_the_slope_program():
    result = _check(sample("slopes", "Tutorial 8 - Multiple", "Tutorial 8"), MULTIPLE_SETS, "plane")
    assert len(result.dip) == 303
    assert [s.name for s in result.sets] == ["Bedding", "Shear 1", "Shear 2", "Joint 1", "Joint 2", "Joint 3",
                                             "Joint 4"]
    single = result.set_statistics()
    assert single.count[2] == 1.0 and np.isnan(single.k[2])
    assert abs(single.dip[2] - 65.0) <= 0.005 and abs(single.dip_direction[2] - 53.0) <= 0.005
    assert {"extra_columns", "filters", "set_windows"} <= set(result.not_imported)


def _global_mean(result, weighted):
    """The global mean of the reports: the sum of the poles in the lower hemisphere, not aligned."""

    d, a = np.radians(result.dip), np.radians(result.dip_direction)
    poles = -np.stack([np.sin(d) * np.sin(a), np.sin(d) * np.cos(a), np.cos(d)], axis=-1)
    w = result.quantity * (result.terzaghi if weighted else 1.0)
    v = (poles * w[:, np.newaxis]).sum(axis=0)
    v /= np.linalg.norm(v)
    return np.degrees(np.arctan2(v[0], v[1])) % 360.0, np.degrees(np.arcsin(-v[2]))


def test_the_files_without_sets_by_their_global_mean():
    """The tutorial of importing into the slope program (114 poles, no sets: all without set) and the
    example in trend and plunge of the pole: the global mean of their reports, 7.09/45.01 and
    250.67/58.75 (trend and plunge)."""

    from ogr_coreblock.io import JointImport, OrientationFormat

    for (where, folder, stem), poles, mean in (
            (("slopes", "Tutorial 2 - Importing", "Tutorial 2"), 114, (7.09, 45.01)),
            (("core", "Instalados", "EXAMPSTR"), 60, (250.67, 58.75))):
        try:
            path = sample(where, folder, stem)
        except unittest.SkipTest:
            continue
        result = JointImport.from_file(path)
        assert len(result.dip) == poles and result.sets == () and (result.set_id == 0).all(), stem
        for weighted in (False, True):
            trend, plunge = _global_mean(result, weighted)
            assert abs(trend - mean[0]) <= 0.005 + 1e-9 and abs(plunge - mean[1]) <= 0.005 + 1e-9, (stem, trend, plunge)
    assert JointImport.from_file(sample("core", "Instalados", "EXAMPSTR")).orientation_format == \
        OrientationFormat.POLE_TREND_PLUNGE


def test_the_oriented_core_and_curved_boreholes_are_not_imported_and_said():
    """RF-14: the tutorial of oriented core (650 rows of alpha/beta) and the curved borehole (115)."""

    from ogr_coreblock.io import JointImport

    for stem, rows in (("Tutorial 11 Oriented Core and Mass Rock Classification", 650), ("Curved Borehole", 115)):
        folder = "Tutorials" if stem.startswith("Tutorial") else "Instalados"
        result = JointImport.from_file(sample("core", folder, stem))
        assert len(result.dip) == 0 and len(result.skipped) == rows, stem
        assert {issue.code for issue in result.skipped} == {Code.TRAVERSE_NOT_IMPORTED}
        assert "oriented_core" in result.not_imported


# ------------------------------------------------------------ change of 2026-12-24: version 7 and the results file


def sample_of(where: str, folder: str, stem: str, starts: bytes) -> Path:
    """As :func:`sample`, for a file that begins with ``starts``; the case of the name is ignored."""

    base = REFERENCES[where]
    if base.is_dir():
        for path in sorted(base.rglob("*")):
            if path.stem.lower() == stem.lower() and path.parent.name.startswith(folder) and path.is_file() \
                    and path.read_bytes()[:len(starts)] == starts:
                return path
    raise unittest.SkipTest(f"the sample {stem!r} is not under {base}")


def _results(stem: str):
    from ogr_coreblock.io import JointImport, JointSource

    result = JointImport.from_file(sample_of("slopes", "Resultados", stem, b"data.bson\0"))
    assert result.source == JointSource.RESULTS and result.skipped == () and result.notices == ()
    return result


def test_the_results_file_of_the_tutorial_of_importing_is_its_project_of_version_8():
    """RF-16: 114 poles without sets, exported by version 9.1, against the project of version 8 of the same
    tutorial, which is read by its own reader (its report is checked above)."""

    from ogr_coreblock.io import JointImport

    result = _results("Tutorial 2")
    project = JointImport.from_file(sample("slopes", "Tutorial 2 - Importing", "Tutorial 2"))
    assert len(result.dip) == 114 and result.sets == () and (result.set_id == 0).all() and result.version == "9.1"
    for name in ("dip", "dip_direction", "quantity", "terzaghi"):
        assert np.abs(getattr(result, name) - getattr(project, name)).max() <= 1e-12, name
    assert result.not_imported == ("other_files",)


#: the statistics without weights that version 9.2 wrote in the results file of the tutorial of multiple
#: joint sets: mean plane (radians) and Fisher K; the third set is a single pole, without K
RESULTS_SETS = {1: (0.984365698124801, 2.1912608758788803, 64.2826839069787),
                2: (0.8848819307611251, 4.463330496125099, 28.322414043363562),
                4: (1.2149236923132527, 3.028669850985761, 68.3107813791438),
                6: (1.2342968470103894, 0.6965609044709371, 88.65458884033768),
                7: (1.2534954687823276, 5.600587036724605, 29.832295416799667)}
RESULTS_K5 = 19.31202373940938


def test_the_results_file_of_the_tutorial_of_multiple_sets_and_its_statistics():
    """RF-16: 303 poles in seven sets, with the K and the means the file carries. The means agree to
    0.004° (they look rounded in the file). The fifth set is the next test."""

    result = _results("Tutorial 8")
    assert len(result.dip) == 303 and result.version == "9.2"
    assert [int(np.sum(result.set_id == k)) for k in range(8)] == [51, 24, 16, 1, 46, 60, 16, 89]
    assert [s.id for s in result.sets] == list(range(1, 8)) and all(s.name.endswith(str(s.id)) for s in result.sets)
    stats = result.set_statistics()
    for number, (dip, dip_direction, k) in RESULTS_SETS.items():
        i = number - 1
        assert abs(stats.k[i] / k - 1.0) <= 1e-12, (number, stats.k[i])
        assert abs(stats.dip[i] - math.degrees(dip)) <= 0.004, (number, stats.dip[i])
        assert abs(stats.dip_direction[i] - math.degrees(dip_direction)) <= 0.004, (number, stats.dip_direction[i])
    assert stats.count[2] == 1.0 and np.isnan(stats.k[2])
    assert result.not_imported == ("other_files", "set_statistics")


def test_the_fifth_set_differs_because_its_program_does_not_turn_a_pole():
    """The K of the file for the fifth set (19.31) is that of its poles summed in the lower hemisphere as
    they are; turned to the side of the main axis (RF-8, Woodcock 1977), as here, it is 52.22."""

    result = _results("Tutorial 8")
    mine = result.set_id == 5
    d, a = np.radians(result.dip[mine]), np.radians(result.dip_direction[mine])
    normals = np.stack([np.sin(d) * np.sin(a), np.sin(d) * np.cos(a), np.cos(d)], axis=-1)
    n = len(normals)
    assert abs((n - 1) / (n - np.linalg.norm(normals.sum(axis=0))) / RESULTS_K5 - 1.0) <= 1e-12
    assert abs(result.set_statistics().k[4] - 52.22) <= 0.005


def test_the_poles_and_weights_of_the_results_file_are_those_of_the_project_of_version_8():
    """RF-16, RF-17: the weights of the file, computed by version 9, are the Terzaghi weights that spec 011
    computes from the project of version 8 (Terzaghi 1965; planar traverse), except for the 189th pole,
    whose dip is 53° in one file and 54° in the other."""

    from ogr_coreblock.io import JointImport

    result = _results("Tutorial 8")
    project = JointImport.from_file(sample("slopes", "Tutorial 8 - Multiple", "Tutorial 8"))
    same = result.line != 189
    for name in ("dip", "dip_direction", "quantity", "terzaghi"):
        assert np.abs(getattr(result, name) - getattr(project, name))[same].max() <= 1e-12, name
    assert abs(result.dip[188] - 53.0) <= 1e-12 and abs(project.dip[188] - 54.0) <= 1e-12


#: the examples of version 7 and the rows that are left out of each (oriented core, clinorule, curved borehole)
VERSION_7 = {"EXAMPCAV": 0, "EXAMPFLD": 0, "EXAMPLE": 0, "EXAMPMIN": 0, "EXAMPPIT": 0, "EXAMPROS": 0, "EXAMPSTR": 0,
             "Joint Spacing": 0, "Curved Borehole": 115, "EXAMCLIN": 356, "EXAMPBHQ": 650}


def test_the_examples_of_version_7_are_those_of_version_8():
    """RF-1: the eleven examples of version 7.018 against the same ones installed by version 8.029: the
    same poles, and the same rows left out. In the example of joint spacing two rows have a set in the
    file of version 7 and none in the one of version 8: it is what each file says."""

    from ogr_coreblock.io import JointImport

    for stem, left_out in VERSION_7.items():
        old = JointImport.from_file(sample_of("slopes", "Version_7", stem, b"PK\x03\x04"))
        new = JointImport.from_file(sample_of("core", "Instalados", stem, b"PK\x03\x04"))
        assert old.version.startswith("7.") and new.version.startswith("8."), stem
        assert len(old.skipped) == len(new.skipped) == left_out and (len(old.dip) > 0) == (left_out == 0), stem
        assert [i.code for i in old.skipped] == [i.code for i in new.skipped], stem
        for name in ("dip", "dip_direction", "quantity", "terzaghi"):
            assert np.array_equal(getattr(old, name), getattr(new, name)), (stem, name)
        differ = np.flatnonzero(old.set_id != new.set_id)
        if stem == "Joint Spacing":
            assert list(differ + 1) == [269, 274]
            assert list(old.set_id[differ]) == [4, 1] and list(new.set_id[differ]) == [0, 0]
        else:
            assert len(differ) == 0, stem


def test_the_projects_of_version_9_are_still_refused():
    from ogr_coreblock.io import JointImport, JointImportError

    for stem in ("Tutorial 2", "Tutorial 8"):
        try:
            JointImport.from_file(sample_of("slopes", "Resultados", stem, b"\r\0\0\0"))
        except JointImportError as error:
            assert error.reason == "not_a_joint_file", stem
        else:
            raise AssertionError(stem)
