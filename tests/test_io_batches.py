# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011: empty imports and the performance of reading and of the statistics (RF-15, «Rendimiento»).
The calculations of the spec in batches (empty batch, an invalid case) are checked with those of
``ogr_coreblock.statistics`` in ``tests/test_statistics_batches.py``."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import numpy as np

#: the tests that measure time: the runner runs them at the end, on their own (spec 001, RF-29)
TIMED = ("test_ten_thousand_poles_read_with_the_statistics_of_their_sets_in_less_than_a_second",
         "test_ten_thousand_poles_of_a_results_file_in_less_than_a_second")


def test_the_calculations_of_the_spec_are_in_the_public_table():
    from ogr_coreblock.public import PUBLIC

    names = {entry.name: entry.kind for entry in PUBLIC}
    assert names["ogr_coreblock.statistics.set_statistics"] == "calculation"
    assert names["ogr_coreblock.statistics.terzaghi_weights"] == "calculation"
    assert names["ogr_coreblock.io.JointImport"] == "type"


def test_an_import_without_poles_or_sets_gives_empty_arrays():
    from ogr_coreblock.io import JointImport

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "empty.csv"
        path.write_text("dip;dip direction\n\n", encoding="utf-8")
        result = JointImport.from_csv(path)
    for name in ("dip", "dip_direction", "quantity", "terzaghi", "set_id", "line"):
        assert getattr(result, name).shape == (0,), name
    stats = result.set_statistics()
    assert stats.dip.shape == (0,) and stats.variability.shape == (0, 4)
    unique, removed = result.without_duplicates()
    assert removed == 0 and unique.dip.shape == (0,)
    assert result.summary().poles == 0


def test_ten_thousand_poles_read_with_the_statistics_of_their_sets_in_less_than_a_second():
    """«Rendimiento»: a data text of 10⁴ rows in five sets on two traverses, read, and the statistics of
    its sets with and without weights, in less than 1 s (the best of three)."""

    from ogr_coreblock.io import JointImport
    from test_io_stereonet import data_text

    rng = np.random.default_rng(1110)
    n = 10_000
    rows = [[f"{rng.uniform(0, 90):.1f}", f"{rng.uniform(0, 360):.1f}", "1", ("L", "P")[i % 2], str(1 + i % 5)]
            for i in range(n)]
    traverses = ({"ID": "L", "Type": "0", "Orientation": "0", "Coord1": "30", "Coord2": "10"},
                 {"ID": "P", "Type": "1", "Orientation": "0", "Coord1": "60", "Coord2": "200"})
    text = data_text(rows, columns=("Dip", "Dip Direction", "Quantity", "Traverse", "Set"), traverses=traverses)
    best = np.inf
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "big.txt"
        path.write_text(text, encoding="utf-8")
        for _ in range(3):
            start = time.perf_counter()
            result = JointImport.from_file(path)
            result.set_statistics()
            result.set_statistics(weighted=True)
            best = min(best, time.perf_counter() - start)
    assert len(result.dip) == n and len(result.sets) == 5
    assert best < 1.0, best


def test_ten_thousand_poles_of_a_results_file_in_less_than_a_second():
    """The same limit for a results file (change of 2026-12-24)."""

    from ogr_coreblock.io import JointImport
    from test_io_results import data, pole, results

    rng = np.random.default_rng(1110)
    n = 10_000
    names = tuple(f"S{i}" for i in range(5))
    content = results(data([pole(rng.uniform(0, 90), rng.uniform(0, 360), names[i % 5], rng.uniform(1, 4))
                            for i in range(n)], sets=names))
    best = np.inf
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "big"
        path.write_bytes(content)
        for _ in range(3):
            start = time.perf_counter()
            result = JointImport.from_file(path)
            result.set_statistics()
            result.set_statistics(weighted=True)
            best = min(best, time.perf_counter() - start)
    assert len(result.dip) == n and len(result.sets) == 5
    assert best < 1.0, best
