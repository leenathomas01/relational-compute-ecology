"""Tests of the H01 statistics module. Synthetic, simulated numbers only — not H01 results."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from h01 import stats  # noqa: E402


def test_verdicts_mutually_exclusive_and_exhaustive():
    grid = np.exp(np.linspace(math.log(0.3), math.log(3.0), 120))
    seen = set()
    for i, lo in enumerate(grid):
        for hi in grid[i:]:
            v = stats.energy_verdict(lo, hi)["verdict"]
            assert v in stats.VERDICTS
            seen.add(v)
            # recompute each rule independently: exactly one must hold
            rules = [hi < 0.8, lo > 1.25, (lo > 0.8 and hi < 1.25)]
            assert sum(rules) <= 1
            assert (v == "inconclusive") == (sum(rules) == 0)
    assert seen == set(stats.VERDICTS)


def test_previous_overlap_cases_now_resolve_uniquely():
    # [1.05, 1.20] used to be both "no practical difference" and "C increases": now equivalent + note
    v = stats.energy_verdict(1.05, 1.20)
    assert v["verdict"] == "practically_equivalent" and v["note"]
    assert stats.energy_verdict(0.70, 0.85)["verdict"] == "inconclusive"
    assert stats.energy_verdict(0.55, 0.75)["verdict"] == "C_practically_lower"


def test_sample_size_targets_the_boundary_not_zero():
    sd = 0.15
    n_margin = stats.n_for_margin(sd, r_true=0.65)
    # naive "detect a 20 % difference from 1" calculation (the original template's intent)
    from scipy.stats import norm
    n_naive = math.ceil(((norm.ppf(0.975) + norm.ppf(0.8)) * sd / abs(math.log(0.8))) ** 2)
    assert n_margin > n_naive
    assert stats.n_for_margin(sd, r_true=0.80) is None       # boundary cannot be cleared
    assert stats.n_for_margin(sd, r_true=0.75) > stats.n_for_margin(sd, r_true=0.60)


@pytest.mark.parametrize("r_true", [0.6, 0.7])
def test_margin_power_achieved_by_simulation(r_true):
    sd = 0.2
    n = stats.n_for_margin(sd, r_true=r_true)
    rng = np.random.default_rng(1)
    hits = 0
    for _ in range(4000):
        x = rng.normal(math.log(r_true), sd, n)
        _, (lo, hi), _ = stats.log_ratio_ci(np.exp(x))
        hits += stats.energy_verdict(lo, hi)["verdict"] == "C_practically_lower"
    assert 0.77 <= hits / 4000 <= 0.90


def test_equivalence_power_achieved_by_simulation():
    sd = 0.15
    n = stats.n_for_equivalence(sd, r_true=1.0)
    rng = np.random.default_rng(2)
    ok = sum(stats.energy_verdict(*stats.log_ratio_ci(np.exp(rng.normal(0, sd, n)))[1])["verdict"]
             == "practically_equivalent" for _ in range(3000))
    assert 0.77 <= ok / 3000 <= 0.90


def test_clustered_proportion_widens_with_between_schedule_variation():
    n = [20] * 10
    homogeneous = stats.clustered_proportion([18] * 10, n)
    clustered = stats.clustered_proportion([20, 20, 20, 20, 20, 16, 16, 16, 16, 16], n)
    assert homogeneous["deff"] == pytest.approx(1.0)
    assert clustered["deff"] > 1.5
    w_h = homogeneous["ci"][1] - homogeneous["ci"][0]
    w_c = clustered["ci"][1] - clustered["ci"][0]
    assert w_c > w_h


def test_clustered_coverage_beats_independent_wilson_under_clustering():
    rng = np.random.default_rng(3)
    p_true, cover_cl, cover_ind = 0.9, 0, 0
    from h01.score import wilson
    for _ in range(1500):
        pg = np.clip(rng.normal(p_true, 0.07, 10), 0, 1)     # schedule-level heterogeneity
        k = rng.binomial(25, pg)
        r = stats.clustered_proportion(k, [25] * 10)
        cover_cl += r["ci"][0] <= p_true <= r["ci"][1]
        lo, hi = wilson(k.sum(), 250)
        cover_ind += lo <= p_true <= hi
    assert cover_cl / 1500 > cover_ind / 1500
    assert cover_cl / 1500 > 0.88


def test_paired_difference_and_rates():
    d = stats.paired_cluster_difference([19, 20, 18, 20], [18, 20, 19, 17], [20] * 4)
    assert d["diff"] == pytest.approx(3 / 80) and d["ci"][0] < d["diff"] < d["ci"][1]
    r = stats.clustered_rate([0, 0, 1, 0], [1, 1, 1, 1])
    assert r["rate"] == 0.25 and r["ci"][0] == 0.0 and r["ci"][1] > 1.0
