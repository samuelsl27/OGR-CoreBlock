# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The public interface of OGR CoreBlock, declared in one place (spec 001, RF-7).

What OGR SupraBlock and OGR InfraBlock may use is what this table lists;
anything else may change without notice. A change to an entry follows the
versioning rule of AGENTS.md («Un núcleo y dos programas», rule 5).

Every calculation works in batches (AGENTS.md, rule 3): it takes arrays of N
cases and returns arrays whose first dimension is N, so one block and ten
thousand samples are the same call. Its entry carries an example of ONE case
(a function of a ``numpy.random.Generator`` that returns its positional
arguments); ``tests/test_package.py`` stacks examples into batches and
checks the batch gives, case by case, what the cases give one at a time.

Each spec that adds a public name adds its entry here, in the same task.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

#: calculation: a function over batches; type: a class or a data structure; constant: a value
KINDS = ("calculation", "type", "constant")


@dataclass(frozen=True)
class Entry:
    """One public name: its full dotted path, its kind and, for a calculation, one case."""

    name: str
    kind: str
    example: Callable[[Any], tuple] | None = None


#: The public interface. Empty in spec 001: the first entries come with spec 002.
PUBLIC: tuple[Entry, ...] = ()
