# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The sampling of the random variables (spec 010, RF-10–RF-14, RF-23).

A plan (:class:`Sampling`) lists the random variables, the method (Monte Carlo or Latin Hypercube),
the seed and the rank correlations; ``draw(n)`` gives n samples of every column. Each variable has
its own sequence of random numbers, derived from the seed and its name (RF-11), so adding, removing or
reordering the others does not change it.
"""

from __future__ import annotations

import hashlib
import math
import time
from dataclasses import dataclass, field
from enum import IntEnum
from numbers import Integral, Real

import numpy as np
from scipy.special import ndtri

from ..orientation.codes import Code
from .distributions import _Cases, _quantile
from .fisher import fisher_orientations, normalize_plane
from .results import SampleResult


class SamplingMethod(IntEnum):
    """How the probabilities of the samples are drawn (RF-10)."""

    MONTE_CARLO = 1
    #: one sample in each interval of probability 1/N of each variable (McKay et al. 1979)
    LATIN_HYPERCUBE = 2


#: The seed of the reference programs when it is fixed (RF-11)
DEFAULT_SEED = 10116
#: The correlation between cohesion and friction of the reference programs (RF-13)
DEFAULT_CORRELATION = -0.5


class SamplingError(ValueError):
    """A sampling plan that makes no sense (RF-23): ``reason`` (a key the interface translates) and
    ``name``, the variable or column it is about (None when it is about the plan)."""

    def __init__(self, reason: str, name: str | None = None):
        super().__init__(f"{reason}: {name}" if name is not None else reason)
        self.reason = reason
        self.name = name


@dataclass(frozen=True)
class RandomVariable:
    """A scalar random variable: its ``name`` (the name of its column), its ``kind``
    (:class:`~ogr_coreblock.statistics.Distribution`) and its four ``params`` (mean, deviation, relative
    minimum and maximum, in the units of the datum)."""

    name: str
    kind: int
    params: tuple

    def __post_init__(self):
        object.__setattr__(self, "params", tuple(float(p) for p in self.params))

    @property
    def columns(self) -> tuple[str, ...]:
        return (self.name,)


@dataclass(frozen=True)
class FisherVariable:
    """The orientation of a plane with a Fisher distribution (RF-8): its mean ``dip`` and
    ``dip_direction`` in degrees and its ``k`` (:func:`~ogr_coreblock.statistics.fisher_k` from a
    deviation). Two columns, «name.dip» and «name.dip_direction»."""

    name: str
    dip: float
    dip_direction: float
    k: float

    @property
    def columns(self) -> tuple[str, ...]:
        return (f"{self.name}.dip", f"{self.name}.dip_direction")


@dataclass(frozen=True)
class PlaneVariable:
    """The orientation of a plane with its dip and dip direction sampled apart (RF-9), each with its
    kind and four parameters in degrees, the result normalised to the ranges of spec 002. Two columns,
    «name.dip» and «name.dip_direction»."""

    name: str
    dip_kind: int
    dip_params: tuple
    dip_direction_kind: int
    dip_direction_params: tuple

    def __post_init__(self):
        object.__setattr__(self, "dip_params", tuple(float(p) for p in self.dip_params))
        object.__setattr__(self, "dip_direction_params", tuple(float(p) for p in self.dip_direction_params))

    @property
    def columns(self) -> tuple[str, ...]:
        return (f"{self.name}.dip", f"{self.name}.dip_direction")


@dataclass(frozen=True)
class Correlation:
    """The rank correlation ``coefficient`` in [−1, 1] between two scalar variables (RF-13): the
    ``second`` is reordered to it, the ``first`` does not change."""

    first: str
    second: str
    coefficient: float = DEFAULT_CORRELATION


_VARIABLES = (RandomVariable, FisherVariable, PlaneVariable)


@dataclass(frozen=True)
class Sampling:
    """A sampling plan (RF-10–RF-14, RF-23): the ``variables``, the ``method``, the ``seed`` (an
    integer ≥ 0, or None to take one from the clock at each draw, RF-12) and the ``correlations``.
    It is checked when it is made: :class:`SamplingError` says what makes no sense."""

    variables: tuple = ()
    method: int = SamplingMethod.LATIN_HYPERCUBE
    seed: int | None = DEFAULT_SEED
    correlations: tuple = field(default=())

    def __post_init__(self):
        object.__setattr__(self, "variables", tuple(self.variables))
        object.__setattr__(self, "correlations", tuple(self.correlations))
        names: set[str] = set()
        for variable in self.variables:
            if not isinstance(variable, _VARIABLES):
                raise SamplingError("variable_invalid")
            for column in (variable.name, *variable.columns):
                if column in names:
                    raise SamplingError("duplicate_name", column)
            names.update(variable.columns)
            names.add(variable.name)
        if not (isinstance(self.method, Integral) and int(self.method) in tuple(SamplingMethod)):
            raise SamplingError("method_unknown")
        object.__setattr__(self, "method", SamplingMethod(int(self.method)))
        seed = self.seed
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, Integral) or seed < 0):
            raise SamplingError("seed_invalid")
        scalars = {v.name for v in self.variables if isinstance(v, RandomVariable)}
        everything = {v.name for v in self.variables}
        correlated: set[str] = set()
        for correlation in self.correlations:
            for name in (correlation.first, correlation.second):
                if name not in everything:
                    raise SamplingError("unknown_variable", name)
                if name not in scalars:
                    raise SamplingError("not_scalar", name)
            for name in (correlation.first, correlation.second):
                if name in correlated:
                    raise SamplingError("correlated_twice", name)
                correlated.add(name)
            rho = correlation.coefficient
            if not (isinstance(rho, Real) and math.isfinite(rho) and -1.0 <= rho <= 1.0):
                raise SamplingError("coefficient_invalid", correlation.second)

    @property
    def names(self) -> tuple[str, ...]:
        """The names of the columns, in the order of the variables."""

        return tuple(column for variable in self.variables for column in variable.columns)

    def draw(self, n: int) -> SampleResult:
        """``n`` samples of every column (RF-14): an array (n, C) with the seed and the method used, and
        the code of each column (NaN in a column whose variable defines no distribution, RF-23)."""

        if isinstance(n, bool) or not isinstance(n, Integral) or n < 0:
            raise SamplingError("samples_invalid")
        n = int(n)
        seed = int(time.time_ns() % 2 ** 31) if self.seed is None else int(self.seed)
        columns: list[np.ndarray] = []
        codes: list[int] = []
        for variable in self.variables:
            values, code = _draw(variable, n, seed, self.method)
            columns.extend(values)
            codes.extend([code] * len(values))
        values = np.stack(columns, axis=1) if columns else np.empty((n, 0))
        names = self.names
        code = np.array(codes, dtype=np.int64)
        for correlation in self.correlations:
            first, second = names.index(correlation.first), names.index(correlation.second)
            if code[first] == Code.OK and code[second] == Code.OK:
                values[:, second] = _correlate(values[:, first], values[:, second], correlation.coefficient)
        return SampleResult(names, values, seed, self.method, code == Code.OK, code)


# ------------------------------------------------------------ random numbers (RF-10, RF-11)


def _generator(seed: int, name: str) -> np.random.PCG64:
    """The bit generator of the column ``name``: a seed sequence from the seed and the SHA-256 of the
    name, so that it does not depend on the other columns (RF-11)."""

    words = np.frombuffer(hashlib.sha256(name.encode("utf-8")).digest(), dtype="<u4")
    return np.random.PCG64(np.random.SeedSequence(seed, spawn_key=tuple(int(w) for w in words)))


def _uniform(generator: np.random.PCG64, n: int) -> np.ndarray:
    """n numbers in (0, 1) from the raw bits: ((r ≫ 11) + 1/2)·2⁻⁵³. Only the bit stream of the
    generator is used, not NumPy's conversions, whose sequence may change between versions."""

    raw = generator.random_raw(n) if n else np.empty(0, dtype=np.uint64)
    return ((np.asarray(raw, dtype=np.uint64) >> np.uint64(11)).astype(float) + 0.5) * 2.0 ** -53


def _probabilities(seed: int, name: str, n: int, dimensions: int, method: SamplingMethod) -> np.ndarray:
    """(n, dimensions) probabilities in (0, 1) for the column or variable ``name``. Latin Hypercube
    (McKay et al. 1979): u = (π + v)/n, π a random permutation of 0…n − 1 and v uniform, in each
    dimension; Monte Carlo: u uniform."""

    generator = _generator(seed, name)
    out = np.empty((n, dimensions))
    for j in range(dimensions):
        if method == SamplingMethod.LATIN_HYPERCUBE:
            stratum = np.argsort(generator.random_raw(n) if n else np.empty(0, dtype=np.uint64), kind="stable")
            out[:, j] = (stratum + _uniform(generator, n)) / max(n, 1)
        else:
            out[:, j] = _uniform(generator, n)
    return out


def _scalar(kind, params, n, seed, name, method) -> tuple[np.ndarray, int]:
    """n samples of one distribution, and its code."""

    cases = _Cases(kind, params)
    if not cases.codes.valid[0]:
        return np.full(n, np.nan), int(cases.codes.code[0])
    if cases.fixed[0]:
        return np.full(n, cases.mean[0]), int(Code.OK)
    u = _probabilities(seed, name, n, 1, method)[:, 0]
    return _quantile(cases, u[np.newaxis, :])[0], int(Code.OK)


def _draw(variable, n: int, seed: int, method: SamplingMethod) -> tuple[list[np.ndarray], int]:
    """The columns of ``variable`` and their code."""

    if isinstance(variable, RandomVariable):
        values, code = _scalar(variable.kind, variable.params, n, seed, variable.name, method)
        return [values], code
    if isinstance(variable, FisherVariable):
        u = _probabilities(seed, variable.name, n, 2, method)
        result = fisher_orientations(variable.dip, variable.dip_direction, variable.k, u)
        return [result.dip[0], result.dip_direction[0]], int(result.code[0])
    dip_name, dd_name = variable.columns
    dip, code = _scalar(variable.dip_kind, variable.dip_params, n, seed, dip_name, method)
    dd, dd_code = _scalar(variable.dip_direction_kind, variable.dip_direction_params, n, seed, dd_name, method)
    code = code or dd_code
    if code:
        return [np.full(n, np.nan)] * 2, code
    plane = normalize_plane(dip, dd)
    return [plane.dip, plane.dip_direction], int(Code.OK)


# ------------------------------------------------------------ the rank correlation (RF-13)


def _ranks(values: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(values, kind="stable"), kind="stable")


def _correlate(first: np.ndarray, second: np.ndarray, rho: float) -> np.ndarray:
    """``second`` reordered so that its rank correlation with ``first`` is about ``rho`` (Iman and
    Conover 1982), without changing any of its values.

    The van der Waerden scores Φ⁻¹(rank/(n + 1)) of both columns; those of the second are made
    orthogonal to those of the first (the Cholesky factor of Iman and Conover, in 2 × 2) and scaled to
    the same length; the target t = ρ·s₁ + √(1 − ρ²)·s₂⊥ has a score correlation of exactly ρ with
    the first, and the second column takes the ranks of t. With fewer than three samples, ρ = 0 or a
    column of one value, nothing changes."""

    n = len(first)
    if n < 3 or rho == 0.0 or np.ptp(first) == 0.0 or np.ptp(second) == 0.0:
        return second
    s1 = ndtri((_ranks(first) + 1.0) / (n + 1.0))
    s2 = ndtri((_ranks(second) + 1.0) / (n + 1.0))
    across = s2 - (s2 @ s1) / (s1 @ s1) * s1
    size = np.linalg.norm(across)
    across = across * (np.linalg.norm(s1) / size) if size > 1e-12 * np.linalg.norm(s1) else np.zeros(n)
    target = rho * s1 + math.sqrt(max(0.0, 1.0 - rho * rho)) * across
    return np.sort(second)[_ranks(target)]
