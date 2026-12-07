# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Test runner of OGR-CoreBlock: the runner of ``ogr_coreblock.testing``, pointed at this
repository (spec 001, RF-40).

The runner lives in the package (RF-32), so that OGR SupraBlock and OGR InfraBlock use the same
one; this file only says what this repository is. No pytest (AGENTS.md).

    python tests/_runner.py              # serial or parallel, as due
    python tests/_runner.py --serial     # one process, one test after another
    python tests/_runner.py --parallel   # parallel even if a serial run is due
    python tests/_runner.py -j 8         # parallel with 8 processes
"""

from __future__ import annotations

import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
_ROOT = _TESTS.parent
# This tree first, before any installed copy can answer for it: the suite measures the tree it
# is run from (plan 001, «Cambio del 2026-12-07»).
sys.path.insert(0, str(_ROOT))

from ogr_coreblock.testing import runner  # noqa: E402


#: what this repository says of itself (RF-33, RF-40): its records keep the name they had
CONFIG = {"own": ("ogr_coreblock",), "label": "ogr-coreblock"}


def main(argv: list[str] | None = None) -> int:
    return runner.cli(_TESTS, argv, **CONFIG)


if __name__ == "__main__":
    raise SystemExit(main())
