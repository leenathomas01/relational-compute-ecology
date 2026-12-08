"""G1.2 tests: causal data access, label timing, matched access, supervision targets,
eligibility correctness, stream editing, coupling counts, boundedness and convergence."""

import numpy as np
import pytest

from m12.common import Standardizer, backbone_pid, cue_gate, episode
from m12.control import PIDFF, PIDFX
from m12.features import ALL, CONV, LeakyNet, default_hp, effective_rank, features
from m12.learn import online, ridge
from m12.metrics import episode_metrics, hier_diff
from m12.streams import add_targets, make_stream, stream_metrics
from rce_sim.scenarios import make_episode, stack
from rce_sim.simulate import simulate


# ------------------------------------------------------------ causal access
@pytest.mark.parametrize("kind", ALL)
def test_every_representation_is_causal(cfg, net, kind):
    rng = np.random.default_rng(0)
    c = rng.normal(size=(2, 300, 2)) * 0.3
    f1, _ = features(kind, c, default_hp(kind), cfg, net)
    c2 = c.copy()
    c2[:, 150:] += 1.0
    f2, _ = features(kind, c2, default_hp(kind), cfg, net)
    np.testing.assert_array_equal(f1[:, :151], f2[:, :151])  # features at k use cue samples <= k-1
    assert not np.allclose(f1[:, 152:], f2[:, 152:])
    assert f1.shape[2] == 60  # matched feature capacity


def test_online_learner_uses_labels_only_after_they_are_observable(cfg):
    rng = np.random.default_rng(1)
    K, F, D = 200, 5, 15
    Phi = rng.normal(size=(1, K, F))
    T = rng.normal(size=(1, K))
    V = np.ones((1, K), bool)
    _, p1 = online([Phi], [T], [V], D, "nlms", {"mu": 0.5}, record_pred=True)
    T2 = T.copy()
    T2[:, 100] += 10.0  # label of features j = 100 becomes observable at k = 116
    _, p2 = online([Phi], [T2], [V], D, "nlms", {"mu": 0.5}, record_pred=True)
    np.testing.assert_array_equal(p1[0][:, :117], p2[0][:, :117])  # prediction at 116 uses weights before update
    assert not np.allclose(p1[0][:, 117:], p2[0][:, 117:])


def test_rls_without_forgetting_converges_to_least_squares():
    rng = np.random.default_rng(2)
    K, F = 3000, 4
    Phi = rng.normal(size=(1, K, F))
    w_true = np.array([0.5, -1.0, 0.3, 0.2])
    T = Phi[0] @ w_true + 0.01 * rng.normal(size=K)
    V = np.ones((1, K), bool)
    w, _ = online([Phi], [T[None]], [V], 0, "rls", {"lam": 1.0, "P0": 100.0})
    np.testing.assert_allclose(w[0], w_true, atol=0.01)
    wr = ridge(np.concatenate([Phi, np.ones((1, K, 1))], -1), T[None], V, 0.0)
    np.testing.assert_allclose(wr[:F], w_true, atol=0.01)


def test_controllers_never_use_future_data(cfg, net):
    ep = episode(cfg, "3_cue", "test", 0)
    pid = backbone_pid()
    c = ep["cue"][None]
    Phi = Standardizer(features("rcb", c, default_hp("rcb"), cfg)[0])(features("rcb", c, default_hp("rcb"), cfg)[0])
    k0 = 300
    b1, b2 = stack([ep]), stack([ep])
    for key in ("d", "obs_noise", "ref"):
        b2[key][:, k0:] += 0.5
    c2 = c.copy()
    c2[:, k0:] += 2.0
    Phi2 = Standardizer(features("rcb", c, default_hp("rcb"), cfg)[0])(features("rcb", c2, default_hp("rcb"), cfg)[0])
    for mode in ("open", "closed"):
        r1 = simulate(PIDFX(1, cfg, pid, Phi, mode=mode, lp={"mu": 0.1}), b1, cfg, "eval")
        r2 = simulate(PIDFX(1, cfg, pid, Phi2, mode=mode, lp={"mu": 0.1}), b2, cfg, "eval")
        np.testing.assert_array_equal(r1["u_cmd"][:, :k0], r2["u_cmd"][:, :k0])
    ff = np.zeros((1, b1["d"].shape[1]))
    r1 = simulate(PIDFF(1, cfg, pid, ff), b1, cfg, "eval")
    r2 = simulate(PIDFF(1, cfg, pid, ff), b2, cfg, "eval")
    np.testing.assert_array_equal(r1["u_cmd"][:, :k0], r2["u_cmd"][:, :k0])


def test_matched_access_features_depend_only_on_cue(cfg, net):
    """Two episodes with identical cues but different disturbances/noise give identical features."""
    a = episode(cfg, "3_cue", "test", 0)
    b = episode(cfg, "1_stationary", "test", 0)
    for kind in ("rcb", "nres"):
        fa = features(kind, a["cue"][None], default_hp(kind), cfg, net)[0]
        fb = features(kind, a["cue"][None], default_hp(kind), cfg, net)[0]
        np.testing.assert_array_equal(fa, fb)
    assert not np.allclose(a["d"], b["d"])


# ----------------------------------------------------------- supervision
def test_observable_target_matches_closed_loop_observer(cfg):
    """S2 label = what a nominal-model disturbance observer computes from y_obs and the applied command."""
    ep = episode(cfg, "3_cue", "test", 1)
    pid = backbone_pid()
    rec = simulate(PIDFF(1, cfg, pid, np.zeros((1, len(ep["d"])))), stack([ep]), cfg, "eval")
    a = np.exp(-cfg["time"]["Ts"] / cfg["plant"]["tau_p"])
    yo, ua = rec["y_obs"][0], rec["u_a"][0]
    z = (yo[1:] - a * yo[:-1]) / (1 - a)
    dhat_obs = z - cfg["plant"]["g_nominal"] * np.clip(ua[:-1], -1, 1)
    np.testing.assert_allclose(dhat_obs, ep["dhat"][:-1], atol=1e-5)


def test_ideal_target_cancels_pulse_exactly(cfg):
    ep = episode(cfg, "3_cue", "test", 2)
    st = episode(cfg, "1_stationary", "test", 2)
    pid = backbone_pid()
    K = len(ep["d"])
    rec = simulate(PIDFF(2, cfg, pid, np.stack([ep["t1"], np.zeros(K)])), stack([ep, st]), cfg, "eval")
    diff = np.abs((rec["ref"][0] - rec["y"][0]) - (rec["ref"][1] - rec["y"][1]))
    assert diff.max() < 1e-6


def test_closed_loop_eligibility_equals_brute_force_sensitivity(cfg):
    """E_f(k) of mode 'closed' equals the response of the real (noise-free) closed loop to feature f."""
    ep = episode(cfg, "1_stationary", "test", 3)
    K = len(ep["d"])
    rng = np.random.default_rng(3)
    Phi = rng.normal(size=(1, K, 3)) * 0.1
    pid = backbone_pid()
    ctrl = PIDFX(1, cfg, pid, Phi, mode="closed", lp={"mu": 0.0})
    b = stack([ep])
    b["d"][:] = 0.0
    b["obs_noise"][:] = 0.0
    E = []
    orig = ctrl.step

    def step(k, *a):
        E.append(ctrl.yf[0].copy())
        return orig(k, *a)
    ctrl.step = step
    simulate(ctrl, b, cfg, "eval")
    E = np.array(E)
    for f in range(3):
        r = simulate(PIDFF(1, cfg, pid, Phi[:, :, f]), b, cfg, "eval")
        np.testing.assert_allclose(E[:, f], r["y"][0], atol=1e-6)


# ------------------------------------------------------------- streams
def test_stream_editing(cfg):
    cond = {"duration": 30.0, "switch_t": 15.0, "dropout": 0.5}
    ep, st = make_stream(cfg, cond, "test", 4)
    assert all(o < 15.0 for o in ep["events"]["pulses1"])
    full, _ = make_stream(cfg, {"duration": 30.0}, "test", 4)
    assert len(ep["events"]["cue1_times"]) < len(full["events"]["cue1_times"])
    np.testing.assert_array_equal(st["obs_noise"], ep["obs_noise"])
    q, _ = make_stream(cfg, {"duration": 30.0, "quiet": (5.0, 20.0)}, "test", 4)
    assert not any(5.0 <= c < 20.0 for c in q["events"]["cue1_times"])
    t = q["t"]
    assert np.abs(q["cue"][(t >= 5.5) & (t < 19.5), 0]).max() < 0.4  # only cue noise in the quiet window


def test_stream_metrics_on_synthetic_events(cfg):
    t = np.arange(3000) * 0.01
    ev = {"pulses1": [5.0, 10.0, 15.0, 20.0, 25.0, 26.0], "cue1_times": [4.6, 9.6, 14.6, 19.6, 24.6, 25.6], "t_switch": None}
    e_base = np.zeros(3000)
    e_pid = np.zeros(3000)
    e_arm = np.zeros(3000)
    for o in ev["pulses1"]:
        e_pid[(t >= o) & (t < o + 0.1)] = 0.4
        e_arm[(t >= o) & (t < o + 0.1)] = 0.1
    m = stream_metrics(t, e_arm, e_pid, e_base, ev, cfg)
    assert m["acq_events"] == 0  # events preceding the first 5-event window with mean r <= 0.75
    assert abs(m["mean_pulse_err"] - 0.1) < 1e-9
    ev2 = {**ev, "pulses1": [float(x) for x in range(2, 29, 2)], "cue1_times": [x - 0.4 for x in range(2, 29, 2)]}
    e_pid, e_arm = np.zeros(3000), np.zeros(3000)
    for i, o in enumerate(ev2["pulses1"]):
        e_pid[(t >= o) & (t < o + 0.1)] = 0.4
        e_arm[(t >= o) & (t < o + 0.1)] = 0.4 if i < 3 else 0.04  # learns from the 4th event
    m = stream_metrics(t, e_arm, e_pid, e_base, ev2, cfg)
    # windows: [0..4] mean r = (3 + 0.2)/5 = 0.64 <= 0.75 -> acquired at window start 0
    assert m["acq_events"] == 0 and m["learned"] == 1.0
    for i, o in enumerate(ev2["pulses1"]):
        e_arm[(t >= o) & (t < o + 0.1)] = 0.4 if i < 5 else 0.04
    m = stream_metrics(t, e_arm, e_pid, e_base, ev2, cfg)
    assert m["acq_events"] == 2  # window [1..5] mean 0.82 > 0.75; window [2..6] mean 0.46


def test_episode_metrics_pre_event_and_false_cue(cfg):
    t = np.arange(1000) * 0.01
    e = np.zeros(1000)
    e[(t >= 4.7) & (t < 4.8)] = 0.2  # early intervention before onset 5.0 (cue at 4.6)
    e[(t >= 5.0) & (t < 5.1)] = 0.3
    ev = {"pulses1": [5.0], "cue1_times": [4.6], "t_switch": None}
    m = episode_metrics(t, e, np.zeros(1000), np.zeros(1000), ev, cfg, "3_cue")
    assert m["pulse_err"] == pytest.approx(0.3) and m["pre_event_err"] == pytest.approx(0.2)


# -------------------------------------------------------- coupling (D)
def test_coupling_counts(cfg):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("run_d", Path(__file__).resolve().parents[1] / "scripts" / "run_d.py")
    rd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rd)
    K = 400
    cue = np.zeros((1, K, 2))
    cue[0, 100:105, 0] = 1.0  # one strong cue
    cue[0, 300:305, 0] = 0.2  # one weak cue (below threshold)
    tx, comm, ch = rd.transmit(cue, "threshold_sparse", 0.01)
    assert comm[0, 100] and comm[0, 133] and not comm[0, 134] and not comm[0, 300:305].any()
    assert comm.sum() == 34
    assert ch.sum() == 2 * comm.sum()
    tx, comm, ch = rd.transmit(cue, "sod_sparse", 0.01)
    assert comm[0, 0] and comm[0, 100] and comm[0, 105] and comm[0, 50] and not comm[0, 10]
    np.testing.assert_array_equal(tx[0, 101:105, 0], 1.0)  # receiver holds the last sent value
    tx, comm, ch = rd.transmit(cue, "continuous_sparse", 0.01)
    assert comm.all() and ch.sum() == 2 * K


# -------------------------------------------------- boundedness / convergence
@pytest.mark.parametrize("kind", ["leaky_tanh", "nres", "nres_fat"])
def test_nonlinear_states_bounded(cfg, net, kind):
    c = np.full((1, 300, 2), 50.0)
    nonlin = kind != "lres"
    ln = LeakyNet(net, 1, 1.0, 1.0, nonlin, kind != "leaky_tanh", kind == "nres_fat")
    for k in range(300):
        ln.set_input(c[:, k])
        ln.advance(0.01, 1)
    assert ln.max_abs_x <= 1 + 1e-9


def test_linear_reservoir_stable_for_tuning_range(net):
    from rce_sim.controllers import np as _np  # noqa
    for kappa in (0.3, 0.95):
        A = (-np.eye(net.n) + kappa * net.W) / net.tau[:, None]
        assert np.max(np.linalg.eigvals(A).real) < 0


def test_reservoir_feature_convergence(cfg, net):
    rng = np.random.default_rng(5)
    c = rng.normal(size=(1, 120, 2)) * 0.5
    out = {}
    for m in (1, 2, 4, 32):
        cf = {**cfg, "time": {**cfg["time"], "substeps": m}}
        out[m] = features("nres", c, default_hp("nres"), cf, net)[0].astype(float)
    e = [np.abs(out[m] - out[32]).max() for m in (1, 2, 4)]
    assert e[1] < e[0] and e[2] < e[1] and e[2] < 1e-5


def test_hier_diff_paired_identity():
    A = np.random.default_rng(6).normal(size=(3, 10))
    m, lo, hi = hier_diff(A, A, n_boot=200)
    assert m == 0.0


def test_effective_rank_bounds():
    rng = np.random.default_rng(7)
    X = rng.normal(size=(5000, 10))
    er = effective_rank(X)
    assert 8.5 < er["participation_ratio"] <= 10 and er["mean_abs_corr"] < 0.05
    er1 = effective_rank(np.repeat(X[:, :1], 10, axis=1) + 1e-6 * rng.normal(size=(5000, 10)))
    assert er1["participation_ratio"] < 1.1


def test_cue_gate_is_causal(cfg):
    c = np.zeros((1, 300, 2))
    c[0, 100, 0] = 1.0
    gte = cue_gate(c, cfg)
    assert not gte[0, 99] and gte[0, 100] and gte[0, 199] and not gte[0, 200]
