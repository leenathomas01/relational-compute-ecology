"""G1C tests: encoding / exact enumeration, analytic configurations, gradient property, non-reciprocal properties,
controller accounting, discrete baselines and reproducibility."""

import sys
from pathlib import Path

import numpy as np
import pytest

G1C = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1C))
sys.path.insert(0, str(G1C / "scripts"))

from common import load  # noqa: E402

from core import analytic as an  # noqa: E402
from core import discrete as X  # noqa: E402
from core import dynamics as D  # noqa: E402
from core import methods as M  # noqa: E402
from core import problems as P  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    return load()


def test_exact_matches_independent_brute_force(cfg):
    for fam in P.FAMILIES_ALL:
        inst = P.make(cfg, "test", fam, 12, 3)
        e, gs = an.brute_force(inst.J_raw)
        assert inst.E_star == pytest.approx(e)
        assert 2 * len(inst.ground) == len(gs)


def test_known_maxcut_values():
    assert -an.brute_force(an.complete(3))[0] + 0 == 1        # triangle: H min = -1 -> cut 2 of 3
    for n in (5, 6, 7):
        W = an.ring(n)
        inst = P.Instance("ring", n, W, np.zeros_like(W))
        P.exact(inst)
        assert inst.cut(inst.ground[0]) == (n if n % 2 == 0 else n - 1)
    W = an.complete(6)
    inst = P.Instance("k6", 6, W, np.zeros_like(W))
    P.exact(inst)
    assert inst.cut(inst.ground[0]) == 9                          # floor(n^2 / 4)


def test_relaxation_is_a_lower_bound_and_binary_points_match(cfg):
    inst = P.make(cfg, "test", "sk", 12, 0)
    s = inst.ground[0]
    th = np.where(s > 0, 0.0, np.pi)
    assert P.continuous_energy(th, inst.J, 0.0) * inst.scale == pytest.approx(inst.E_star)
    r = np.random.default_rng(0)
    o = D.run(inst, r.uniform(0, 2 * np.pi, (16, 12)), D.Spec("xy", K_max=0.0), cfg, 0)
    Hr = np.array([P.round_xy(t, inst)[1] for t in o["theta"]])
    assert (Hr >= inst.E_star - 1e-9).all()


def test_analytic_small_systems():
    import run_a
    assert run_a.two_element()["passed"]
    assert run_a.triangle()["passed"]
    assert run_a.rings()["passed"]


def test_jacobian_and_gradient_identity(cfg):
    inst = P.make(cfg, "test", "torus", 12, 0)
    th = np.random.default_rng(1).uniform(0, 2 * np.pi, 12)
    for W in (inst.J, inst.J + 2 * inst.A):
        assert np.abs(an.jacobian(th, W, 0.3) - an.num_jacobian(th, W, 0.3)).max() < 1e-6
    a, b = an.descent_rates(th, inst.J, 0.3)
    assert a == pytest.approx(b, rel=1e-5)
    M_ = an.jacobian(th, inst.J + 2 * inst.A, 0.3)
    assert np.abs(M_ - M_.T).max() > 1e-3


def test_binary_states_are_equilibria_for_any_coupling(cfg):
    inst = P.make(cfg, "test", "sk", 12, 0)
    s = np.random.default_rng(2).choice([-1, 1], 12)
    th = np.where(s > 0, 0.0, np.pi)
    for a in (0, 1, 8):
        assert np.abs(an.field(th, inst.J + a * inst.A, 0.5)).max() < 1e-12


def test_reciprocal_noise_free_descends(cfg):
    inst = P.make(cfg, "test", "sk", 16, 0)
    o = D.run(inst, np.random.default_rng(3).uniform(0, 2 * np.pi, (16, 16)), D.Spec("R0", K_max=0.5), cfg, 0)
    assert o["counters"]["descent_viol"] == 0


def test_global_trigger_is_charged_and_local_is_not_gathered(cfg):
    inst = P.make(cfg, "test", "sk", 12, 0)
    th = np.random.default_rng(4).uniform(0, 2 * np.pi, (8, 12))
    g = D.run(inst, th, D.Spec("g", K_max=0.06, mode="adaptive", a=3.0), cfg, 0)
    loc = D.run(inst, th, D.Spec("l", K_max=0.06, mode="local", a=3.0, theta_on=0.5), cfg, 0)
    checks = cfg["dynamics"]["steps"] // cfg["dynamics"]["check_every"]
    assert g["counters"]["monitor_values"] / 8 == pytest.approx(checks * 12)  # totals over the 8 runs
    assert loc["counters"]["monitor_values"] == 0 and loc["counters"]["local_monitor"] > 0


def test_exploration_off_at_end_and_bounded(cfg):
    inst = P.make(cfg, "test", "reg3", 12, 0)
    th = np.random.default_rng(5).uniform(0, 2 * np.pi, (8, 12))
    o = D.run(inst, th, D.Spec("g", K_max=0.06, mode="adaptive", a=3.0, best_so_far=True), cfg, 0, record=True)
    T = o["T"]
    late = [a for t, _, _, a in o["trace"] if t >= T * (1 - cfg["explore"]["end_relax"]) + 12]  # ramp-down takes <= 10
    assert all(np.all(np.asarray(a) == 0) for a in late)
    assert max(np.max(np.asarray(a)) for _, _, _, a in o["trace"]) <= 3.0 + 1e-12
    assert (o["on_frac"] <= cfg["explore"]["cap"] + 0.02).all()


def test_discrete_baselines_find_optimum_and_count(cfg):
    inst = P.make(cfg, "test", "sk", 16, 1)
    s0 = P.decode(np.random.default_rng(6).uniform(0, 2 * np.pi, (8, 16)))
    o = X.sa(inst, s0, 200000, 0.5, 0.02, 1)
    assert o["ok"].mean() == 1.0
    assert np.allclose(inst.H(o["ret_s"]), o["ret_H"])
    o = X.local_search(inst, s0, 200000, True, 1)
    assert np.allclose(inst.H(o["ret_s"]), o["ret_H"])


def test_reproducible(cfg):
    inst = P.make(cfg, "test", "torus", 16, 2)
    th = np.random.default_rng(7).uniform(0, 2 * np.pi, (4, 16))
    a = D.run(inst, th, M.spec("N3", dict(K_max=0.06, mode="adaptive", a=3.0, best_so_far=True)), cfg, 9)
    b = D.run(inst, th, M.spec("N3", dict(K_max=0.06, mode="adaptive", a=3.0, best_so_far=True)), cfg, 9)
    assert np.array_equal(a["theta"], b["theta"])
    assert P.make(cfg, "tune", "sk", 12, 0).E_star != P.make(cfg, "eval", "sk", 12, 0).E_star or \
        not np.array_equal(P.make(cfg, "tune", "sk", 12, 0).J_raw, P.make(cfg, "eval", "sk", 12, 0).J_raw)


def test_tts():
    assert M.tts99(1.0, 10) == 10
    assert M.tts99(0.0, 10) == float("inf")
    assert M.tts99(0.5, 10) == pytest.approx(10 * np.log(0.01) / np.log(0.5))


# ---------------------------------------------------------------- erratum: rotation-aware rounding (2026-12-09)
def _canon(s):
    s = np.asarray(s)
    return tuple(s if s[0] > 0 else -s)


def _partitions_by_intervals(theta):
    """Independent enumeration: one alpha strictly inside every arc between sorted sign-change angles,
    computed from the boundaries theta_i - pi/2 and theta_i + pi/2 on the full circle (no mod-pi shortcut)."""
    bnd = np.sort(np.mod(np.r_[theta - np.pi / 2, theta + np.pi / 2], 2 * np.pi))
    nxt = np.r_[bnd[1:], bnd[0] + 2 * np.pi]
    out = set()
    for a, b in zip(bnd, nxt):
        if b - a > 1e-12:
            out.add(_canon(np.where(np.cos(theta - (a + b) / 2) >= 0, 1, -1)))
    return out


class _Pseudo:
    def __init__(self, n, rng):
        J = np.triu(rng.choice([-1.0, 1.0], (n, n)), 1)
        self.J_raw = J + J.T
        self.n, self.edges = n, n * (n - 1) // 2

    def H(self, s):
        return 0.5 * s @ self.J_raw @ s


ADVERSARIAL = [np.array([0.0, 0.1, 0.2]), np.array([1.0, 1.05, 1.1, 1.2, 1.3]), np.array([0.3, 0.3 + np.pi, 0.9, 2.0]),
               np.array([0.0, np.pi / 2, np.pi, 3 * np.pi / 2]), np.array([0.2, 0.2, 0.2 + 1e-7, 2.5]),
               np.full(6, 0.7), np.array([0.0, 1e-9, np.pi - 1e-9, np.pi])]


def test_round_xy_covers_every_partition():
    r = np.random.default_rng(11)
    cases = ADVERSARIAL + [r.uniform(0, 2 * np.pi, n) for n in (5, 8, 12) for _ in range(20)] + \
        [r.normal(1.0, 0.05, n) for n in (6, 10) for _ in range(10)]
    for theta in cases:
        inst = _Pseudo(len(theta), r)
        want = _partitions_by_intervals(theta)
        best_true = min(inst.H(np.array(p, float)) for p in want)
        _, e, _ = P.round_xy(theta, inst)
        assert e == pytest.approx(best_true)
        assert len(want) <= len(theta)                  # at most n distinct partitions up to global flip


def test_superseded_rounding_can_miss_partitions():
    theta = np.array([1.0, 1.05, 1.1, 1.2, 1.3])
    inst = _Pseudo(5, np.random.default_rng(0))
    inst.J_raw = np.ones((5, 5)) - np.eye(5)           # antiferromagnetic: any split beats "all equal"
    best_true = min(inst.H(np.array(p, float)) for p in _partitions_by_intervals(theta))
    assert P.round_xy(theta, inst)[1] == pytest.approx(best_true)
    assert P.round_xy_superseded(theta, inst)[1] > best_true + 1e-9
