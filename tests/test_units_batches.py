# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012: the conversions in the public table and in batches (RF-17). That a batch gives, case by
case, what the cases give alone is checked for every public calculation by ``tests/test_package.py``."""

from __future__ import annotations

import importlib

import numpy as np

from ogr_coreblock.public import PUBLIC


def _calculations():
    """(name, function, example) of every public calculation of spec 012."""

    for entry in PUBLIC:
        if entry.kind == "calculation" and entry.name.startswith("ogr_coreblock.units."):
            module, _, attribute = entry.name.rpartition(".")
            yield attribute, getattr(importlib.import_module(module), attribute), entry.example


def test_the_calculations_of_the_spec_are_in_the_public_table():
    assert sorted(name for name, _, _ in _calculations()) == ["from_internal", "to_internal"]


def test_an_empty_batch_gives_an_empty_result():
    rng = np.random.default_rng(7)
    for name, function, example in _calculations():
        case = example(rng)
        result = function(*(np.empty((0, *np.shape(arg)), dtype=np.asarray(arg).dtype) for arg in case))
        assert result.shape == (0,), (name, result.shape)


def test_a_batch_mixes_quantities_systems_and_powers():
    from ogr_coreblock.units import from_internal, to_internal

    rng = np.random.default_rng(8)
    for _, _, example in _calculations():
        cases = [example(rng) for _ in range(50)]
        values, quantity, system, power = (np.array([case[i] for case in cases]) for i in range(4))
        together = to_internal(values, quantity, system, power)
        alone = np.array([float(to_internal(*case)) for case in cases])
        np.testing.assert_array_equal(together, alone)
        np.testing.assert_array_equal(from_internal(together, quantity, system, power),
                                      np.array([float(from_internal(t, *case[1:])) for t, case in
                                                zip(together, cases)]))
