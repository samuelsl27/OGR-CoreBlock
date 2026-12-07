# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The Spanish of the interface pieces of OGR CoreBlock (rule 2 of AGENTS.md).

English is the reference: a key is its own English text, shown through ``tr()`` of OGR-GUI.
``ogr_coreblock.ui`` registers this table with ``ogr_ui.i18n.add_translations`` when it is imported,
so a program that uses a piece gets its Spanish with nothing to do. This folder holds dictionaries,
not interface: the census of ``ogr_ui.testing.texts`` skips it.
"""

from .es import ES

__all__ = ["ES"]
