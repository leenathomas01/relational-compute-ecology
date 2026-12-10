import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, os.path.join(HERE, ".."))

from common import load  # noqa: E402
from core import decide as Dm  # noqa: E402
from core.env import ACTIONS, action_seq, draw_env, ground_truth, loss, run, simulate  # noqa: E402
from core.models import LagModel, LossSpec, Shadow  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    return load()


@pytest.fixture(scope="module")
def lin(cfg):
    rng = np.random.default_rng(5)
    E = draw_env(rng, cfg, "lin")
    R = run(E, 3000, rng, warm=200)
    rom = LagModel(E.dt, False, False, E.sv).fit(R["y"], R["logged_u"])
    return E, R, rom


def test_counterfactual_consistency(lin):
    E, R, _ = lin
    for k in (3, 10, 20):
        t = R["dec"][k]
        g = ground_truth(E, R["S"][t], R["w"][t:], np.random.default_rng(k))
        fact = loss(E, R["S"][t: t + E.H + 1, 0][None], R["acts"][k])[0][0]
        assert fact == g["CF"][R["acts"][k]]


def test_zoh_matches_rk4():
    import run_a
    cfg = load()
    E = draw_env(np.random.default_rng(1), cfg, "lin")
    Ad, Bd = run_a.lin_matrices(E)
    x0 = np.array([0.3, -0.2, 0.1, 0.0])
    W = np.random.default_rng(2).normal(size=(1, 40))
    U = action_seq(E, 1)[None]
    s = simulate(E, x0[None], U, W, 64)[0, -1]
    x = x0.copy()
    for t in range(40):
        x = Ad @ x + Bd[:, 0] * U[0, t] + Bd[:, 1] * W[0, t]
    assert np.max(np.abs(x - s)) < 1e-9


def test_identification_recovers_linear_law(lin):
    E, R, rom = lin
    assert abs(-rom.th[1] - E.omega ** 2) / E.omega ** 2 < 0.1
    assert abs(rom.th[-2] + rom.th[-1] - E.kappa) / E.kappa < 0.1


def test_passive_data_carry_no_input_information(cfg):
    E = draw_env(np.random.default_rng(3), cfg, "lin")
    R = run(E, 2000, np.random.default_rng(4), policy="passive", warm=10 ** 9)
    assert np.sum(R["u"] ** 2) == 0.0


def test_shadow_map_equals_rom_and_time_compression_is_exact(lin):
    E, R, rom = lin
    t = int(R["dec"][30])
    x, P, _ = rom.ekf(R["y"], R["logged_u"], t, 400)
    seqs = [action_seq(E, a) for a in ACTIONS]
    LS = LossSpec(E)
    r0, _ = rom.rollout(x, P, seqs, R["u"][t - 1], 64, E.H, np.random.default_rng(0), LS)
    r1, _ = Shadow(rom, integrator="map").rollout(x, P, seqs, R["u"][t - 1], 64, E.H, np.random.default_rng(0), LS)
    assert np.max(np.abs(r0["EL"] - r1["EL"])) < 1e-12
    a, _ = Shadow(rom, alpha=1.0).rollout(x, P, seqs, R["u"][t - 1], 64, E.H, np.random.default_rng(0), LS)
    b, _ = Shadow(rom, alpha=1000.0).rollout(x, P, seqs, R["u"][t - 1], 64, E.H, np.random.default_rng(0), LS)
    assert np.max(np.abs(a["EL"] - b["EL"])) < 1e-9
    c, _ = Shadow(rom, alpha=1000.0, tau_p=1e-3).rollout(x, P, seqs, R["u"][t - 1], 64, E.H, np.random.default_rng(0), LS)
    assert np.max(np.abs(a["EL"] - c["EL"])) > 1e-3          # a fixed device time constant breaks the rescaling


def test_shadow_is_disconnected(lin):
    E, R, rom = lin
    sh = Shadow(rom)
    with pytest.raises(RuntimeError):
        sh.env.step
    assert not any(hasattr(LossSpec(E), k) for k in ("kappa", "omega", "gamma", "sw"))


def test_nonfinite_estimate_raises(lin):
    E, R, rom = lin
    y = R["y"].copy()
    y[500:520, 0] = np.nan
    with pytest.raises(ValueError):
        rom.ekf(y, R["logged_u"], 530, 40)


def test_safety_filter_is_independent_and_bounded():
    assert Dm.safety_filter(1, 1.2, 0.5, 1.5) == 0
    assert Dm.safety_filter(1, 1.2, -0.5, 1.5) == 1
    assert Dm.safety_filter(2, -1.2, -0.5, 1.5) == 0
    assert Dm.safety_filter(0, 1.4, 1.0, 1.5) == 0


def test_world_reproducible(cfg):
    a = Dm.make_world(cfg, "nl", "dev", 0)
    b = Dm.make_world(cfg, "nl", "dev", 0)
    assert np.array_equal(a[3]["y"], b[3]["y"]) and np.array_equal(a[2]["acts"], b[2]["acts"])


# ---------------------------------------------------------------- G1F audit: non-finite decision handling
def test_nonfinite_propagation_and_rollout_raise(cfg):
    rng = np.random.default_rng(9)
    E = draw_env(rng, cfg, "nl")
    R = run(E, 3000, rng, warm=200)
    rom = LagModel(E.dt, True, False, E.sv).fit(R["y"], R["logged_u"])
    with pytest.raises(ValueError):                       # infinite state
        rom.propagate(np.array([np.inf, 0.0]), np.eye(2), R["u"], 300, 305)
    with pytest.raises(ValueError):                       # divergent open-loop propagation of the cubic model
        rom.propagate(np.array([1e3, -1e3]), np.eye(2), R["u"], 300, 340)
    seqs = [action_seq(E, a) for a in ACTIONS]
    with np.errstate(all="ignore"), pytest.raises(ValueError):   # divergent rollouts
        rom.rollout(np.array([1e3, -1e3]), np.eye(2) * 1e-6, seqs, 0.0, 8, E.H, np.random.default_rng(0), LossSpec(E))
    with pytest.raises(ValueError):                       # NaN state
        rom.rollout(np.array([np.nan, 0.0]), np.eye(2) * 1e-6, seqs, 0.0, 8, E.H, np.random.default_rng(0), LossSpec(E))


def test_guarded_fallback_counts_failures():
    def bad():
        raise ValueError("non-finite")
    out, failed = Dm.guarded(bad)
    assert out is None and failed
    out, failed = Dm.guarded(lambda: 3)
    assert out == 3 and not failed


def test_run_d_periodic_falls_back_to_no_action(cfg, monkeypatch):
    import run_d
    from core import models as Mm
    calls = {"n": 0}
    orig = Mm.LagModel.propagate

    def boom(self, *a, **k):
        calls["n"] += 1
        raise ValueError("non-finite propagated state")
    monkeypatch.setattr(Mm.LagModel, "propagate", boom)
    c2 = dict(cfg, eval=dict(cfg["eval"], n_dec=13))
    rows = run_d.d1_world(c2, "lin", 0, dict(react_lam=0.1, vc=0.5), "dev", inits=["PERIODIC"], shadows=False)
    monkeypatch.setattr(Mm.LagModel, "propagate", orig)
    assert rows and all(r["failure"] == 1 for r in rows) and calls["n"] == len(rows)
    assert all(np.isfinite(r["regret"]) and r["regret"] >= 0 for r in rows)
