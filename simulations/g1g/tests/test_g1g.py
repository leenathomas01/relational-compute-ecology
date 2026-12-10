import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, os.path.join(HERE, ".."))

from common import load  # noqa: E402
from core import borrow as Bw  # noqa: E402
from core import structures as St  # noqa: E402
from core import tasks as Tk  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    return load()


def test_ladder_exact_and_linear(cfg):
    import run_a
    S = St.make_ladder(np.random.default_rng(0), cfg)
    u = np.random.default_rng(1).normal(size=120)
    assert np.max(np.abs(S.run(u, np.zeros(120))["y_u"] - run_a.rk4_ladder(S, u))) < 1e-8
    u2 = np.random.default_rng(2).normal(size=120)
    z = np.zeros(120)
    assert np.max(np.abs(S.run(u + u2, z)["y_u"] - S.run(u, z)["y_u"] - S.run(u2, z)["y_u"])) < 1e-12


def test_unloaded_ladder_is_a_half_integrator(cfg):
    S = St.make_ladder(None, cfg, nominal=True)
    hu, _ = S.impulse()
    g = Tk.gl_weights(600)
    for n in (50, 100, 300):
        assert abs(hu[n, 0] / g[n] - 1) < 0.05


def test_loading_changes_the_transformation(cfg):
    S = St.make_ladder(None, cfg, nominal=True)
    h0 = S.impulse()[0][:, 0].copy()
    S.g_s = 0.2
    S._cache.clear()
    h1 = S.impulse()[0][:, 0]
    assert np.linalg.norm(h1 - h0) / np.linalg.norm(h0) > 0.1


def test_delay_alignment(cfg):
    r = np.random.default_rng(3)
    L = St.make_line(r, cfg)
    L.traffic_sd = L.noise = 0.0
    x = Tk.task_input("DELAY", r, 6000)
    D, _ = Bw.align_delay(x, L.run(x, r)["y"], cfg, 300, 420)
    assert abs(D - L.D) <= 1


class Sealed:
    """Exposes only the physics and the primary-function measurement; any read of a hidden parameter raises."""
    ALLOWED = {"run", "impairment", "band", "amb_tau", "amb_sd"}

    def __init__(self, S):
        object.__setattr__(self, "_S", S)

    def __getattr__(self, k):
        if k in Sealed.ALLOWED:
            return getattr(object.__getattribute__(self, "_S"), k)
        raise AttributeError(f"method read hidden structure parameter {k}")


@pytest.mark.parametrize("task", ["DELAY", "FRAC", "BAND"])
def test_methods_never_read_hidden_parameters(cfg, task):
    r = np.random.default_rng(4)
    S = Sealed(Bw.make(task, r, cfg))
    s = Bw.drive_scale(task, cfg)
    dec, _ = Bw.calibrate(task, S, s, cfg, r, 1024)
    x = Tk.task_input(task, r, 3000)
    yhat, led, _ = Bw.use(task, S, dec, s, x, cfg, r)
    assert np.all(np.isfinite(yhat)) and led["ext_act"] == 1.0 and led["impairment"] > 0


def test_nonfinite_and_short_windows_raise(cfg):
    with pytest.raises(ValueError):
        Bw.nrmse(np.array([np.nan, 1.0]), np.array([0.0, 1.0]))
    S = Bw.make("DELAY", np.random.default_rng(5), cfg)
    with pytest.raises(ValueError):
        Bw.calibrate("DELAY", S, 0.1, cfg, np.random.default_rng(6), 100)


def test_offload_latency_is_charged(cfg):
    x = Tk.task_input("BAND", np.random.default_rng(7), 4000)
    y, led = Bw.offload("BAND", x, cfg, np.random.default_rng(8))
    yr, ledr = Bw.offload("BAND", x, cfg, np.random.default_rng(8), relaxed=True)
    t = Tk.target("BAND", x, cfg)
    assert led["latency"] == cfg["offload"]["latency"] and ledr["latency"] == 0
    assert Bw.nrmse(y[500:], t[500:]) > 5 * Bw.nrmse(yr[500:], t[500:])


def test_release_takes_time(cfg):
    assert St.make_ladder(None, cfg, nominal=True).settle_time() > 1000
    assert St.make_res(None, cfg, nominal=True).settle_time() > 100


def test_reproducible(cfg):
    import run_b
    a = run_b.world(cfg, "DELAY", "dev", 0)
    b = run_b.world(cfg, "DELAY", "dev", 0)
    assert [r["nrmse"] for r in a] == [r["nrmse"] for r in b]
