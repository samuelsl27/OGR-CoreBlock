# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The text of a number box selected on entering, unless a key was typed first (spec 016, B8 and the
change of 2026-12-15).

A box selects its text a moment after it takes the focus, so that it wins over the cursor a click
places. A cell of a table opened by a key gets the focus and that key at once, before the moment
comes: selecting then would select what was typed, and the next key would replace it («70» would
leave «0»). :class:`EntrySelection` selects only if no key reached the box or its line since it took
the focus.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QTimer


class EntrySelection(QObject):
    """Selects the text of ``box`` (a ``QAbstractSpinBox``) after it takes the focus, unless a key
    reaches it first. The box calls :meth:`entered` from its ``focusInEvent``."""

    def __init__(self, box) -> None:
        super().__init__(box)
        self._box = box
        self._pending = False
        box.installEventFilter(self)
        box.lineEdit().installEventFilter(self)  # a cell opened by a key gives the key to the line

    def entered(self) -> None:
        self._pending = True
        # after Qt has placed the cursor of the click; tied to this object, a child of the box, so a box
        # closed before the timer fires is not touched
        QTimer.singleShot(0, self, self._select)

    def _select(self) -> None:
        if self._pending:
            self._pending = False
            self._box.selectAll()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        if event.type() == QEvent.KeyPress and event.text():
            self._pending = False  # something was typed: it stays as typed
        return False
