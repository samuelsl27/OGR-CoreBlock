# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010: the sampling plan of ``ogr_coreblock.statistics`` (RF-10–RF-14, RF-23). The statistical
checks of the samples are in ``test_statistics_validation``."""

from __future__ import annotations

import numpy as np

from ogr_coreblock.orientation import Code

NONE, NORMAL, UNIFORM, TRIANGULAR, BETA, EXPONENTIAL, LOGNORMAL, GAMMA = range(1, 9)
NAN = float("nan")


def _phi(name="phi"):
    from ogr_coreblock.statistics import RandomVariable

    return RandomVariable(name, NORMAL, (35.0, 5.0, 20.0, 35.0))


def _cohesion(name="c"):
    from ogr_coreblock.statistics import RandomVariable

    return RandomVariable(name, LOGNORMAL, (10.0, 4.0, 10.0, 30.0))


# ------------------------------------------------------------ T6: the plan and its errors (RF-23)


def test_the_defaults_are_those_of_the_reference_programs():
    """Latin Hypercube, seed 10116 and a correlation of −0.5 (RF-10, RF-11, RF-13)."""

    from ogr_coreblock.statistics import DEFAULT_CORRELATION, DEFAULT_SEED, Correlation, Sampling, SamplingMethod

    assert DEFAULT_SEED == 10116 and DEFAULT_CORRELATION == -0.5
    assert [m.name for m in SamplingMethod] == ["MONTE_CARLO", "LATIN_HYPERCUBE"]
    assert [int(m) for m in SamplingMethod] == [1, 2]
    plan = Sampling([_phi()])
    assert plan.method == SamplingMethod.LATIN_HYPERCUBE and plan.seed == DEFAULT_SEED
    assert Correlation("c", "phi").coefficient == -0.5


def test_a_plan_that_makes_no_sense_is_refused_with_its_reason_and_name():
    from ogr_coreblock.statistics import Correlation, FisherVariable, Sampling, SamplingError

    fisher = FisherVariable("J1", 60.0, 120.0, 20.0)
    bad = [
        (dict(variables=[_phi(), _phi()]), "duplicate_name", "phi"),
        (dict(variables=[fisher, _phi("J1.dip")]), "duplicate_name", "J1.dip"),
        (dict(variables=[_phi(), "phi"]), "variable_invalid", None),
        (dict(variables=[_phi()], correlations=[Correlation("c", "phi")]), "unknown_variable", "c"),
        (dict(variables=[_phi(), fisher], correlations=[Correlation("J1", "phi")]), "not_scalar", "J1"),
        (dict(variables=[_phi(), _cohesion(), _phi("x")],
              correlations=[Correlation("c", "phi"), Correlation("x", "phi")]), "correlated_twice", "phi"),
        (dict(variables=[_phi(), _cohesion()], correlations=[Correlation("c", "c")]), "correlated_twice", "c"),
        (dict(variables=[_phi(), _cohesion()], correlations=[Correlation("c", "phi", 1.5)]), "coefficient_invalid", "phi"),
        (dict(variables=[_phi(), _cohesion()], correlations=[Correlation("c", "phi", NAN)]), "coefficient_invalid", "phi"),
        (dict(variables=[_phi()], seed=-1), "seed_invalid", None),
        (dict(variables=[_phi()], seed=2.5), "seed_invalid", None),
        (dict(variables=[_phi()], method=3), "method_unknown", None),
    ]
    for kwargs, reason, name in bad:
        try:
            Sampling(**kwargs)
        except SamplingError as error:
            assert isinstance(error, ValueError)
            assert (error.reason, error.name) == (reason, name), (kwargs, error.reason, error.name)
        else:
            raise AssertionError(f"accepted: {kwargs}")
    try:
        Sampling([_phi()]).draw(-1)
    except SamplingError as error:
        assert error.reason == "samples_invalid"
    else:
        raise AssertionError("a negative number of samples was accepted")


def test_the_plan_cannot_be_changed():
    from ogr_coreblock.statistics import Sampling

    plan = Sampling([_phi()])
    try:
        plan.seed = 3
    except AttributeError:
        pass
    else:
        raise AssertionError("the plan can be changed")
    assert isinstance(plan.variables, tuple)


# ------------------------------------------------------------ T6: the samples (RF-10, RF-11, RF-12, RF-14)


def test_the_columns_are_named_and_an_orientation_has_two():
    from ogr_coreblock.statistics import FisherVariable, PlaneVariable, Sampling

    plan = Sampling([_phi(), FisherVariable("J1", 60.0, 120.0, 20.0),
                     PlaneVariable("J2", NORMAL, (70.0, 5.0, 15.0, 15.0), UNIFORM, (350.0, NAN, 20.0, 20.0)), _cohesion()])
    result = plan.draw(50)
    assert result.names == ("phi", "J1.dip", "J1.dip_direction", "J2.dip", "J2.dip_direction", "c")
    assert result.values.shape == (50, 6) and result.valid.all()
    assert np.array_equal(result.column("c"), result.values[:, 5])
    try:
        result.column("nothing")
    except KeyError:
        pass
    else:
        raise AssertionError("an unknown column was given")
    # RF-9: the plane is normalised, and its dip direction crosses 0°/360°
    dip, dd = result.column("J2.dip"), result.column("J2.dip_direction")
    assert np.all((dip >= 0.0) & (dip <= 90.0)) and np.all((dd >= 0.0) & (dd < 360.0))
    assert (dd < 10.0).any() and (dd > 350.0).any()


def test_latin_hypercube_has_one_sample_per_stratum_and_monte_carlo_does_not():
    """McKay et al. (1979): with N samples, exactly one in each interval of probability 1/N of each
    variable; also in both probabilities of a Fisher variable (RF-10)."""

    from ogr_coreblock.statistics import FisherVariable, Sampling, SamplingMethod, distribution_density

    n = 500
    variables = [_phi(), FisherVariable("J1", 30.0, 120.0, 20.0)]
    lhs = Sampling(variables).draw(n)
    mc = Sampling(variables, method=SamplingMethod.MONTE_CARLO).draw(n)
    assert lhs.method == SamplingMethod.LATIN_HYPERCUBE and mc.method == SamplingMethod.MONTE_CARLO
    for result, stratified in ((lhs, True), (mc, False)):
        u = distribution_density(NORMAL, (35.0, 5.0, 20.0, 35.0), result.column("phi")).cdf[0]
        strata = np.floor(u * n).astype(int)
        assert (sorted(strata) == list(range(n))) == stratified
    # the Fisher strata: the angle with the mean through its distribution function (Fisher 1953)
    from ogr_coreblock.orientation import plane_normal

    normals = plane_normal(lhs.column("J1.dip"), lhs.column("J1.dip_direction")).vector
    cos = normals @ plane_normal(30.0, 120.0).vector[0]
    u1 = (1.0 - np.exp(-20.0 * (1.0 - cos))) / (1.0 - np.exp(-40.0))
    assert sorted(np.floor(u1 * n).astype(int)) == list(range(n))


def test_the_same_seed_gives_the_same_samples_and_another_seed_others():
    from ogr_coreblock.statistics import Sampling, SamplingMethod

    for method in SamplingMethod:
        a = Sampling([_phi(), _cohesion()], method=method).draw(100)
        b = Sampling([_phi(), _cohesion()], method=method).draw(100)
        c = Sampling([_phi(), _cohesion()], method=method, seed=7).draw(100)
        assert np.array_equal(a.values, b.values) and a.seed == b.seed == 10116
        assert not np.any(a.values == c.values) and c.seed == 7


def test_a_variable_does_not_change_with_the_others_or_their_order():
    """RF-11: its own sequence comes from the seed and its name."""

    from ogr_coreblock.statistics import FisherVariable, Sampling

    alone = Sampling([_phi()]).draw(200).column("phi")
    others = Sampling([_cohesion(), FisherVariable("J1", 30.0, 120.0, 20.0), _phi(), _cohesion("c2")]).draw(200)
    assert np.array_equal(others.column("phi"), alone)
    renamed = Sampling([_phi("phi2")]).draw(200).column("phi2")
    assert not np.array_equal(renamed, alone)


def test_a_variable_seed_is_taken_from_the_clock_and_given_back_to_repeat_it():
    from ogr_coreblock.statistics import Sampling

    first = Sampling([_phi()], seed=None).draw(100)
    assert isinstance(first.seed, int) and first.seed >= 0
    again = Sampling([_phi()], seed=first.seed).draw(100)
    assert np.array_equal(first.values, again.values)


def test_a_variable_that_defines_no_distribution_has_its_code_and_nan():
    from ogr_coreblock.statistics import FisherVariable, PlaneVariable, RandomVariable, Sampling

    plan = Sampling([_phi(), RandomVariable("bad", BETA, (1.0, 1.0, 1.0, 1.0)), FisherVariable("J1", 30.0, 120.0, 0.0),
                     PlaneVariable("J2", NORMAL, (70.0, -5.0, 15.0, 15.0), UNIFORM, (350.0, NAN, 20.0, 20.0))])
    result = plan.draw(20)
    assert list(result.code) == [Code.OK, Code.BETA_MOMENTS_INVALID, Code.FISHER_DISPERSION_INVALID,
                                 Code.FISHER_DISPERSION_INVALID, Code.STANDARD_DEVIATION_INVALID,
                                 Code.STANDARD_DEVIATION_INVALID]
    assert np.isfinite(result.values[:, 0]).all() and np.isnan(result.values[:, 1:]).all()


def test_fixed_values_no_samples_one_sample_and_no_variable():
    from ogr_coreblock.statistics import RandomVariable, Sampling

    fixed = Sampling([RandomVariable("w", NORMAL, (3.0, 1.0, 0.0, 0.0)), RandomVariable("x", NONE, (7.0, NAN, NAN, NAN))])
    assert np.array_equal(fixed.draw(4).values, [[3.0, 7.0]] * 4)
    assert Sampling([_phi()]).draw(0).values.shape == (0, 1)
    one = Sampling([_phi()]).draw(1).values
    assert one.shape == (1, 1) and 15.0 <= one[0, 0] <= 70.0
    empty = Sampling([]).draw(5)
    assert empty.values.shape == (5, 0) and empty.names == ()


# ------------------------------------------------------------ T7: the rank correlation (RF-13)


def _spearman(a, b):
    from scipy import stats

    return stats.spearmanr(a, b).statistic


def test_the_correlation_is_imposed_on_the_ranks_without_changing_any_value():
    """Iman and Conover (1982): with N = 1000 and ρ = −0.5 the rank correlation is −0.5 ± 0.05; each
    column has the same values as without the correlation, so its marginal and its strata are kept; the
    first variable does not move."""

    from ogr_coreblock.statistics import Correlation, Sampling, SamplingMethod

    for method in SamplingMethod:
        free = Sampling([_cohesion(), _phi()], method=method).draw(1000)
        tied = Sampling([_cohesion(), _phi()], method=method, correlations=[Correlation("c", "phi")]).draw(1000)
        assert abs(_spearman(tied.column("c"), tied.column("phi")) + 0.5) <= 0.05, method
        assert abs(_spearman(free.column("c"), free.column("phi"))) <= 0.1
        assert np.array_equal(tied.column("c"), free.column("c"))
        assert np.array_equal(np.sort(tied.column("phi")), np.sort(free.column("phi")))
        assert not np.array_equal(tied.column("phi"), free.column("phi"))


def test_a_correlation_of_one_gives_the_same_ranks_and_of_minus_one_the_opposite():
    from ogr_coreblock.statistics import Correlation, Sampling

    for rho, sign in ((1.0, 1), (-1.0, -1)):
        result = Sampling([_cohesion(), _phi()], correlations=[Correlation("c", "phi", rho)]).draw(300)
        ranks_c = np.argsort(np.argsort(result.column("c")))
        ranks_phi = np.argsort(np.argsort(sign * result.column("phi")))
        assert np.array_equal(ranks_c, ranks_phi), rho


def test_the_correlation_moves_with_its_coefficient():
    """Rule 7: −0.8 gives a stronger correlation than −0.2."""

    from ogr_coreblock.statistics import Correlation, Sampling

    def rank(rho):
        result = Sampling([_cohesion(), _phi()], correlations=[Correlation("c", "phi", rho)]).draw(1000)
        return _spearman(result.column("c"), result.column("phi"))

    strong, weak = rank(-0.8), rank(-0.2)
    assert abs(strong + 0.8) <= 0.05 and abs(weak + 0.2) <= 0.05


def test_too_few_samples_no_correlation_or_a_fixed_variable_change_nothing():
    from ogr_coreblock.statistics import Correlation, RandomVariable, Sampling

    fixed = RandomVariable("w", NORMAL, (3.0, 1.0, 0.0, 0.0))
    for variables, correlation, n in (([_cohesion(), _phi()], Correlation("c", "phi"), 2),
                                      ([_cohesion(), _phi()], Correlation("c", "phi", 0.0), 100),
                                      ([fixed, _phi()], Correlation("w", "phi"), 100),
                                      ([_phi(), fixed], Correlation("phi", "w"), 100)):
        free = Sampling(variables).draw(n)
        tied = Sampling(variables, correlations=[correlation]).draw(n)
        assert np.array_equal(free.values, tied.values), (correlation, n)
