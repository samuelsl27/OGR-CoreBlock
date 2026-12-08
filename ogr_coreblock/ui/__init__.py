# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""OGR CoreBlock interface pieces shared by OGR SupraBlock and OGR InfraBlock.

Only with the ``[gui]`` extra (spec 001, RF-3): PySide6, OGR-GUI (``ogr_ui``),
VTK through pyvista and pyvistaqt, and matplotlib (the charts of the editors,
spec 016). The subpackage always ships with the package; without the extra,
importing it fails here and says how to install it, instead of failing later on
some Qt import deep inside. The core
(everything in ``ogr_coreblock`` but this) never imports it (AGENTS.md).
"""

import importlib.util as _util

_EXTRA = ("PySide6", "ogr_ui", "pyvista", "pyvistaqt", "matplotlib")
_missing = [_name for _name in _EXTRA if _util.find_spec(_name) is None]
if _missing:
    raise ImportError(
        "ogr_coreblock.ui needs the [gui] extra, which is not installed (missing: "
        + ", ".join(_missing)
        + '). Install it with: python -m pip install "ogr-coreblock[gui] @ '
        'git+https://github.com/samuelsl27/OGR-CoreBlock@vX.Y.Z"')
del _missing

# spec 014, RF-17: the Spanish of the pieces, registered once with OGR-GUI's tr(); it changes no
# translation of OGR-GUI (tests/test_ui_texts.py)
from ogr_ui.i18n import add_translations as _add_translations  # noqa: E402

from .i18n import ES as _ES  # noqa: E402

_add_translations("es", _ES)
