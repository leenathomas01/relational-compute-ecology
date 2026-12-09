"""G1D tests: discretization and ARX conversions, output-error identification, exact correspondence and time-rescaling
direction, dimensional consistency, causal access (recipient never reads hidden parameters), source disconnection,
negative transfer and reproducibility."""

import copy
import sys
from pathlib import Path

import numpy as np
import pytest

G1D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1D))
sys.path.insert(0, str(G1D / "scripts"))

from common import load  # noqa: E402

from core import arx as X  # noqa: E402
from core import dims  # noqa: E402
from core import pairs as PR  # noqa: E402
from core import systems as S  # noqa: E402
from core import transfer as TR  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    return load()


def test_zoh_arx_matches_simulation_exactly():
    r = np.random.default_rng(1)
    for kind, coord in (("mech", "velocity"), ("elec", "charge"), ("elec", "current"), ("mech", "spring_force")):
        sub = S.make(r, kind, 0.2, coord=coord, noise=0.0)
        u = S.bandlimited(r, 500, sub.dt, 2 * sub.omega0)
        _, yc, _ = S.simulate(sub, u, noise=False)
        th = X.cont_to_arx(sub.omega0, sub.zeta, *sub.c, sub.gain, sub.dt)
        pred = -th[0] * yc[1:-1] - th[1] * yc[:-2] + th[2] * u[1:-1] + th[3] * u[:-2]
        assert np.max(np.abs(pred - yc[2:])) <= 1e-9 * np.max(np.abs(yc))
        w, z = X.poles_to_cont(th[0], th[1])
        assert w == pytest.approx(sub.omega0 * sub.dt, rel=1e-9) and z == pytest.approx(sub.zeta, rel=1e-9)


def test_output_error_fit_recovers_model_without_noise():
    r = np.random.default_rng(2)
    sub = S.make(r, "mech", 0.15, coord="position", noise=0.0)
    u = S.bandlimited(r, 200, sub.dt, 2 * sub.omega0)
    _, yc, _ = S.simulate(sub, u, noise=False)
    true = X.cont_to_arx(sub.omega0, sub.zeta, *sub.c, sub.gain, sub.dt)
    th, res = X.oe_fit(yc, u, true[:2])
    assert np.allclose(th, true, rtol=1e-6, atol=1e-12 * np.abs(true).max())


def test_exact_correspondence_and_time_direction():
    import run_a
    r = np.random.default_rng(3)
    A, B = run_a.pair(r)
    n = 400
    w = run_a.interventions(n, "multisine")
    xi0 = np.array([0.4, -0.3])
    ZA = run_a.run_normalized(A, w, xi0, n)
    ZB = run_a.run_normalized(B, w, xi0, n)
    assert run_a.rel_err(run_a.analytic_T(A, B, ZA), ZB) < 1e-10
    alpha = A.omega0 / B.omega0
    dtA = run_a.DTAU / A.omega0
    xB = B.gain * B.u_ref
    zb0 = np.array([xi0[0] * xB, xi0[1] * xB * B.omega0])
    right = run_a.rel_err(run_a.analytic_T(A, B, ZA), run_a.drive(B, w, alpha * dtA, z0=zb0))
    wrong = run_a.rel_err(run_a.analytic_T(A, B, ZA), run_a.drive(B, w, dtA / alpha, z0=zb0))
    assert right < 1e-10 and wrong > 0.1


def test_dimensional_groups():
    assert all(dims.checks().values())


def test_unit_change_invariance(cfg):
    import run_a
    r = np.random.default_rng(4)
    B = S.make_mech(r, 0.2)
    n = 300
    w = run_a.interventions(n, "chirp")
    Bm = copy.copy(B)
    m_g, k_g = B.phys["m"] * 1e3, B.phys["k"] * 1e-3
    Bm.omega0 = np.sqrt(k_g / m_g)
    Bm.zeta = B.phys["c"] / (2 * np.sqrt(m_g * k_g))
    Bm.gain = 1e3 / k_g
    Bm.u_ref = B.u_ref * 1e3
    xi0 = np.array([0.2, 0.1])
    Z1, Z2 = run_a.run_normalized(B, w, xi0, n), run_a.run_normalized(Bm, w, xi0, n)
    n1 = np.c_[Z1[:, 0] / (B.gain * B.u_ref), Z1[:, 1] / (B.gain * B.u_ref * B.omega0)]
    n2 = np.c_[Z2[:, 0] / (Bm.gain * Bm.u_ref), Z2[:, 1] / (Bm.gain * Bm.u_ref * Bm.omega0)]
    assert np.abs(n1 - n2).max() < 1e-9


class _Guard:
    def __getattr__(self, k):
        raise AssertionError(f"recipient read a hidden parameter: {k}")


@pytest.mark.parametrize("m", [m for m in TR.METHODS if m != "ORACLE"])
def test_recipient_never_reads_its_true_parameters(cfg, m):
    A, B = PR.make_pair(cfg, "test", "shared", 0)
    rep = TR.source_learn(A, np.random.default_rng(0), 1500)
    cal, _, _ = PR.recipient_data(cfg, B, "test", "shared", 0, 40)
    th, na, nb, L = TR.transfer(m, TR.grid(m)[0], rep, (cal[0][:20], cal[1][:20]), B.dt, rec_true=_Guard(),
                                rng=np.random.default_rng(0))
    assert np.all(np.isfinite(th))


def test_disconnection_guard_raises():
    import run_c
    g = run_c.Gone()
    with pytest.raises(AssertionError):
        g["theta"]
    with pytest.raises(AssertionError):
        g.zeta


def test_relational_transfer_helps_when_shared_and_hurts_when_mismatched():
    r = np.random.default_rng(5)
    z = 0.2
    A = S.make_elec(r, z, noise=0.01)
    rep = TR.source_learn(A, r, 3000)
    out = {}
    for zB in (z, 0.45):
        B = S.make_mech(r, zB, noise=0.0)
        u = S.bandlimited(r, 300, B.dt, 2 * B.omega0)
        _, yc, _ = S.simulate(B, u, noise=False)
        ut = S.bandlimited(r, 1500, B.dt, 2 * B.omega0)
        _, yt, _ = S.simulate(B, ut, noise=False)
        th, *_ = TR.transfer("LDO", {}, rep, (yc, u), B.dt)
        out[zB] = X.nrmse(th, yt, yt, ut, 10)
    assert out[z] < 0.05 and out[0.45] > 0.1


def test_reproducible(cfg):
    A1, B1 = PR.make_pair(cfg, "eval", "shared", 3)
    A2, B2 = PR.make_pair(cfg, "eval", "shared", 3)
    assert A1.omega0 == A2.omega0 and B1.coord == B2.coord
    A3, _ = PR.make_pair(cfg, "tune", "shared", 3)
    assert A3.omega0 != A1.omega0


def test_rej_validation_is_finite_and_rejects_a_wrong_model(cfg):
    """Erratum test (REJ): the preregistered 5-step validation on the 25 % block was empty (NaN) at N_cal = 20."""
    import run_e as E
    A, B, cal, _ = E.scenario_data(cfg, "E6_mismatch", "test", 0)
    y, u = cal
    k = int(0.75 * len(y))
    th, *_ = TR.transfer("SYSID", {}, None, (y[:k], u[:k]), B.dt)
    assert np.isnan(E.val_err_superseded(th, y[k - 2:], u[k - 2:]))      # documents the bug
    e_ok = E.val_err(th, y[k - 2:], u[k - 2:])
    bad = np.r_[-0.5, 0.2, th[2:]]                                         # far from the true poles
    assert np.isfinite(e_ok) and E.val_err(bad, y[k - 2:], u[k - 2:]) > 1.5 * e_ok
