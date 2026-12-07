# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, with the [gui] extra: the figures the units write are those of ``ogr_ui.numbers`` of
OGR-GUI, the one way of writing numbers of the suite (RF-14). The core cannot import ``ogr_ui``,
so it writes the same and this test compares them."""

from __future__ import annotations

import numpy as np

from ogr_ui.numbers import format_number, read_number


def test_the_figures_are_those_of_the_suite_for_every_number_of_decimals():
    from ogr_coreblock.units import Quantity, UnitSystem

    rng = np.random.default_rng(14)
    values = rng.uniform(-1.0, 1.0, 10 ** 4) * 10.0 ** rng.uniform(-1.0, 7.0, 10 ** 4)
    for decimals in range(9):
        for value in values:
            text = UnitSystem.METRIC_KPA.format(value, Quantity.DIMENSIONLESS, decimals)
            suite = format_number(value, decimals)
            if float(suite) == 0.0 and value != 0.0:  # a false zero: more decimals (RF-15)
                places = len(text.partition(".")[2])
                assert places > decimals and text == format_number(value, places), (value, decimals, text)
            else:
                assert text == suite, (value, decimals, text)


def test_what_is_written_reads_back():
    from ogr_coreblock.units import Quantity, UnitSystem

    for value in (0.0, -2.5, 1234.5678, 0.00981):
        number = UnitSystem.METRIC_MPA.format(value * 1000.0, Quantity.STRESS).split(" ")[0]
        assert read_number(number) == float(number)
