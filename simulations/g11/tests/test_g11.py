"""G1.1 tests: causal data access, residual propagation, matched observation access,
activation counts, boundedness and numerical convergence."""

import numpy as np
import pytest

from mech import exp_a, exp_b, exp_c, exp_d, exp_e
from mech.common import OpenLoopReservoir, Ridge, causal_features, network_variant, r2
from rce_sim.controllers import RCEController, build_controller
from rce_sim.scenarios import make_episode, stack
from rce_sim.simulate import simulate


# ---------------------------------------------------------------- causality
@pytest.mark.parametrize("kind", ["tdl", "rcb", "efb"])
def test_conventional_features_are_causal(kind):
    rng = np.random.default_rng(0)
    x = rng.normal(size=(2, 400, 2))
    f1 = causal_features(x, kind, 10, 1.0, 0.01)
    x2 = x.copy()
    x2[:, 200:] = rng.normal(size=(2, 200, 2))
    f2 = causal_features(x2, kind, 10, 1.0, 0.01)
    # features at k use samples <= k-1: unchanged up to and including k = 200
    np.testing.assert_array_equal(f1[:, :201], f2[:, :201])
    assert not np.allclose(f1[:, 202:], f2[:, 202:])


@pytest.mark.parametrize("mode", exp_a.RES_CONFIGS)
def test_reservoir_states_are_causal(cfg, net, tuned, mode):
    rng = np.random.default_rng(1)
    c = rng.normal(size=(2, 300, 2)) * 0.3
    z1, _ = exp_a.reservoir_states(net, c, cfg, 0.5, 0.4, mode, tuned["rce"])
    c2 = c.copy()
    c2[:, 150:] += 1.0
    z2, _ = exp_a.reservoir_states(net, c2, cfg, 0.5, 0.4, mode, tuned["rce"])
    np.testing.assert_array_equal(z1[:, :151], z2[:, :151])  # z(t_k) integrates inputs <= k-1
    assert not np.allclose(z1[:, 152:], z2[:, 152:])


def test_event_targets_only_use_visible_onsets(cfg):
    ds = exp_a.cue_dataset(cfg, "test", 2)
    tg = exp_a.targets(ds, cfg)
    Ts = cfg["time"]["Ts"]
    for b, ev in enumerate(ds["events"]):
        for tc in ev["cue1_times"]:
            k_on = int(np.ceil(tc / Ts - 1e-9))
            assert tg["elapsed"][b, k_on] != pytest.approx(ds["t"][k_on] - tc) or tg["ident"][b, k_on] != 1 \
                or tg["elapsed"][b, k_on] > 0.5  # onset not yet visible at k_on
            assert tg["ident"][b, k_on + 1] == 1 and tg["elapsed"][b, k_on + 1] == pytest.approx(ds["t"][k_on + 1] - tc)


@pytest.mark.parametrize("defn", exp_b.DEFINITIONS)
def test_residuals_are_causal(cfg, net, tuned, defn):
    rng = np.random.default_rng(2)
    s = rng.normal(size=(2, 300))
    o = rng.normal(size=(2, 300))
    _, r1a, r2a, _ = exp_b.run_cascade(net, s, o, cfg, defn, tuned["rce"], H=10, record=False)
    s2, o2 = s.copy(), o.copy()
    s2[:, 150:] += 3.0
    o2[:, 150:] -= 3.0
    _, r1b, r2b, _ = exp_b.run_cascade(net, s2, o2, cfg, defn, tuned["rce"], H=10, record=False)
    np.testing.assert_array_equal(r1a[:, :150], r1b[:, :150])
    np.testing.assert_array_equal(r2a[:, :150], r2b[:, :150])


# ------------------------------------------------------ residual propagation
def test_residual_definitions_reduce_to_formulas(cfg, net, tuned):
    rng = np.random.default_rng(3)
    s = rng.normal(size=(1, 200))
    o = rng.normal(size=(1, 200))
    H = 7
    p0 = dict(tuned["rce"], mu=0.0)  # frozen (zero) readouts expose the routing algebra
    _, r1, r2, _ = exp_b.run_cascade(net, s, o, cfg, "parallel", p0, H=H, record=False)
    np.testing.assert_array_equal(r1, s)
    np.testing.assert_array_equal(r2, s)
    _, r1, r2, _ = exp_b.run_cascade(net, s, o, cfg, "predictive", p0, H=H, record=False)
    np.testing.assert_allclose(r1, s)
    np.testing.assert_allclose(r2, s)
    _, r1, r2, _ = exp_b.run_cascade(net, s, o, cfg, "correction", p0, H=H, record=False)
    np.testing.assert_allclose(r1, o)
    _, r1, r2, _ = exp_b.run_cascade(net, s, o, cfg, "representation", p0, H=H, record=False)
    np.testing.assert_allclose(r1[:, 1:], s[:, :-1])
    np.testing.assert_allclose(r2[:, 1:], r1[:, :-1])
    _, r1, r2, _ = exp_b.run_cascade(net, s, o, cfg, "frequency", p0, H=H, record=False)
    a1, a2 = 1 - np.exp(-0.01 / 0.1), 1 - np.exp(-0.01 / 1.0)
    l1 = l2 = 0.0
    ref1, ref2 = [], []
    for x in s[0]:
        l1 += a1 * (x - l1)
        l2 += a2 * (x - l2)
        ref1.append(l1 - l2)
        ref2.append(l2)
    np.testing.assert_allclose(r1[0], ref1)
    np.testing.assert_allclose(r2[0], ref2)


def test_predictive_residual_removes_predictable_signal(cfg, net, tuned):
    """With learning, the one-step residual of a slow sinusoid shrinks (it is predictable)."""
    t = np.arange(3000) * 0.01
    s = np.sin(2 * np.pi * 0.3 * t)[None]
    p = dict(tuned["rce"], mu=20.0)
    _, r1, _, _ = exp_b.run_cascade(net, s, s, cfg, "predictive", p, record=False)
    assert r1[0, -500:].std() < 0.3 * s[0].std()


# ---------------------------------------------- matched / no-future access
class Recorder:
    def __init__(self, ctrl):
        self.c, self.args = ctrl, []
        self.B, self.kind = ctrl.B, ctrl.kind

    def __getattr__(self, n):
        return getattr(self.c, n)

    def step(self, k, y_obs, ref, cue, prbs, disc):
        self.args.append((ref.copy(), cue.copy(), prbs.copy(), np.asarray(disc).copy()))
        return self.c.step(k, y_obs, ref, cue, prbs, disc)


def _controllers(cfg, net, tuned):
    t = tuned
    yield "PID", build_controller("pid", 1, cfg, t["pid"])
    yield "ADAPT", build_controller("adaptive", 1, cfg, t["adaptive"])
    yield "RCE", build_controller("rce", 1, cfg, t["rce"], net)
    yield "PID_GS", exp_c.PIDGS(1, cfg, {**t["pid"], "dither": 0.03, "lam_g": 0.999, "gain_prior": 1.0, "g_min": 0.2,
                                          "g_max": 3.0})
    yield "RECRUIT", exp_e.RecruitRCE(1, cfg, t["rce"], net, 1, 1, 0)
    yield "ET_PID", exp_e.ETPID(1, cfg, {**t["pid"], "delta": 0.02, "T_max": 0.2})


def test_controllers_never_use_future_exogenous_data(cfg, net, tuned):
    ep = make_episode("4_polarity", cfg, "test", 0)
    b1 = stack([ep])
    b2 = stack([ep])
    k0 = 300
    for key in ("d", "obs_noise", "prbs", "g", "ref"):
        b2[key][:, k0:] = -b2[key][:, k0:] + 0.3
    b2["cue"][:, k0:] += 2.0
    for name, c in _controllers(cfg, net, tuned):
        r1 = simulate(c.take(np.zeros(1, dtype=int)), b1, cfg, "eval")
        r2 = simulate(c.take(np.zeros(1, dtype=int)), b2, cfg, "eval")
        np.testing.assert_array_equal(r1["u_cmd"][:, :k0], r2["u_cmd"][:, :k0], err_msg=name)
        assert not np.allclose(r1["u_cmd"][:, k0:], r2["u_cmd"][:, k0:])  # perturbation is visible


def test_oracle_is_privileged_and_uses_future(cfg, tuned):
    ep = make_episode("3_cue", cfg, "test", 0)
    b = stack([ep])
    dp = exp_d.pulse_component(cfg, "3_cue", "test", 0)[None]
    o = exp_d.OraclePID(1, cfg, tuned["pid"], dp)
    assert o.privileged
    r1 = simulate(o, b, cfg, "eval")
    dp2 = dp.copy()
    dp2[:, 300:] += 1.0
    r2 = simulate(exp_d.OraclePID(1, cfg, tuned["pid"], dp2), b, cfg, "eval")
    D = cfg["plant"]["delay_samples"]
    assert not np.allclose(r1["u_cmd"][:, 300 - D: 300], r2["u_cmd"][:, 300 - D: 300])


def test_matched_observation_access(cfg, net, tuned):
    """Every arm receives the identical exogenous observation stream (reference, cues, dither, flags)."""
    ep = make_episode("3_cue", cfg, "test", 1)
    seen = {}
    for name, c in _controllers(cfg, net, tuned):
        rec = Recorder(c)
        simulate(rec, stack([ep]), cfg, "eval")
        seen[name] = rec.args
    ref = seen["PID"]
    for name, a in seen.items():
        assert len(a) == len(ref)
        for x, y in zip(a, ref):
            for u, v in zip(x, y):
                np.testing.assert_array_equal(u, v, err_msg=name)


# -------------------------------------------------------- activation counts
def test_recruit_disabled_equals_g1_rce(cfg, net, tuned):
    ep = make_episode("3_cue", cfg, "test", 2)
    b = stack([ep])
    g1 = RCEController(1, cfg, tuned["rce"], net)
    al = exp_e.RecruitRCE(1, cfg, tuned["rce"], net, recruit_on=0, cue_recruit=0)
    r1 = simulate(g1, b, cfg, "dev")
    r2 = simulate(al, b, cfg, "dev")
    np.testing.assert_allclose(r1["u_cmd"], r2["u_cmd"], atol=1e-12)
    np.testing.assert_allclose(g1.w, al.w, atol=1e-12)


def test_activation_counts(cfg, net, tuned):
    ep = make_episode("1_stationary", cfg, "test", 0)
    b = stack([ep])
    K = b["d"].shape[1]
    m = cfg["time"]["substeps"]
    nF, nM, nS = net.sizes
    al = exp_e.RecruitRCE(1, cfg, tuned["rce"], net, recruit_on=0)
    r = simulate(al, b, cfg, "eval")["stats"]
    assert r["unit_substeps"][0] == net.n * m * K and r["comm"][0] == 2 * K and r["unit_samples"][0] == net.n * K
    fo = exp_e.RecruitRCE(1, cfg, tuned["rce"], net, recruit_on=1, force_dormant=1)
    fo.x[:] = 0.3
    xM0 = fo.x[:, fo.M].copy()
    st = simulate(fo, b, cfg, "eval")["stats"]
    assert st["unit_substeps"][0] == nF * m * K and st["comm"][0] == 0 and st["unit_samples"][0] == nF * K
    assert np.all(fo.x[:, fo.M] == 0.0)  # reset at episode start, then frozen (never integrated)
    assert st["wakeM"][0] == 0 and st["wakeS"][0] == 0
    del xM0


def test_dormant_state_is_frozen_and_cue_wakes_medium(cfg, net, tuned):
    rc = exp_e.RecruitRCE(1, cfg, tuned["rce"], net, recruit_on=1, cue_recruit=1)
    rc.reset_episode()
    rc.set_phase("eval")
    rc.x[:] = 0.2
    z = np.zeros(1)
    rc.step(0, z, z, np.zeros((1, 2)), z, np.zeros(1, bool))
    assert not rc.actM[0] and not rc.actS[0]
    xm = rc.x[:, rc.M].copy()
    rc.advance(cfg["time"]["Ts"], 2)
    np.testing.assert_array_equal(rc.x[:, rc.M], xm)  # dormant: not integrated
    rc.step(1, z, z, np.array([[1.0, 0.0]]), z, np.zeros(1, bool))  # salient cue
    assert rc.actM[0] and not rc.actS[0]


def test_etpid_with_every_sample_trigger_equals_pid(cfg, tuned):
    ep = make_episode("1_stationary", cfg, "test", 0)
    b = stack([ep])
    p = dict(tuned["pid"], Kp=0.5, Ki=5.0)  # unsaturated
    r1 = simulate(build_controller("pid", 1, cfg, p), b, cfg, "eval")
    et = exp_e.ETPID(1, cfg, {**p, "delta": 1e9, "T_max": cfg["time"]["Ts"]})
    r2 = simulate(et, b, cfg, "eval")
    np.testing.assert_allclose(r1["u_cmd"], r2["u_cmd"], atol=1e-10)
    et2 = exp_e.ETPID(1, cfg, {**p, "delta": 1e9, "T_max": 0.2})
    r3 = simulate(et2, b, cfg, "eval")
    assert r3["stats"]["events"][0] == pytest.approx(b["d"].shape[1] / 20, abs=1)


# --------------------------------------------------- gain-policy estimator
def test_policy_estimator_e0_matches_g1_and_oracle_passive(cfg, tuned):
    from rce_sim.controllers import AdaptivePredictive
    ep = make_episode("4_polarity", cfg, "test", 0)
    b = stack([ep])
    p = tuned["adaptive"]
    a1 = AdaptivePredictive(1, cfg, p)
    r1 = simulate(a1, b, cfg, "eval")
    a2 = AdaptivePredictive(1, cfg, p)
    a2.bge = exp_c.PolicyEstimator.from_learned(a2.bge, cfg, ["E0"], np.full(1, p["lam_g"]), np.ones(1),
                                                np.full(1, p["g_min"]), np.full(1, p["g_max"]), np.full(1, p["dither"]))
    r2 = simulate(a2, b, cfg, "eval")
    np.testing.assert_allclose(r1["u_cmd"], r2["u_cmd"], atol=1e-12)
    a3 = AdaptivePredictive(2, cfg, p)
    b2 = stack([ep, ep])
    a3.bge = exp_c.PolicyEstimator.from_learned(a3.bge, cfg, ["ORACLE", "PASSIVE"], np.full(2, p["lam_g"]), np.ones(2),
                                                np.full(2, p["g_min"]), np.full(2, p["g_max"]), np.full(2, p["dither"]),
                                                oracle_g=b2["g"])
    simulate(a3, b2, cfg, "eval")
    ge = np.stack(a3.bge.hist_geff, 1)
    D = cfg["plant"]["delay_samples"]
    K = ge.shape[1]
    np.testing.assert_array_equal(ge[0], b2["g"][0][np.minimum(np.arange(K) + D, K - 1)])
    assert np.all(ge[1] == cfg["plant"]["g_nominal"])


def test_hysteretic_sign_requires_confidence(cfg):
    est = exp_c.PolicyEstimator(1, cfg, 1.0, np.array([0.999]), np.ones(1), np.array([0.2]), np.array([3.0]),
                                np.array([0.03]), ["EF"])
    est.ghat[:] = -0.05
    est.V[:] = 1.0  # large residual variance -> large standard error
    est.observe(0, np.zeros(1))
    g = est.g_eff()
    assert g[0] > 0 and g[0] >= exp_c.CONST["g_fb"] - 1e-12  # sign held, authority reduced (fallback)
    est.ghat[:] = -0.9
    est.V[:] = 1e-8
    est.observe(1, np.zeros(1))
    assert est.g_eff()[0] < 0  # confident contradiction flips the sign


# ------------------------------------------------------ design / timing
def test_d_timing_makes_feedback_too_late():
    from mech.common import load
    t = exp_d.timing_analysis(load("d_benchmark.toml"))
    assert t["pulse_over_before_feedback"] and t["peak_before_feedback"] and t["intervention_margin_s"] > 0.2


# ----------------------------------------------- boundedness / convergence
@pytest.mark.parametrize("access", ["fast_only", "direct_all"])
def test_open_loop_reservoir_bounded(cfg, net, tuned, access):
    nv = network_variant(net, access)
    r = OpenLoopReservoir(nv, 2, 1.0, tuned["rce"]["fat_alpha"])
    r.drive = np.full((2, nv.n), 40.0)
    for _ in range(200):
        r.advance(0.01, 1)
        assert np.abs(r.x).max() <= 1 + 1e-9 and r.fat.min() >= -1e-12 and r.fat.max() <= 0.5 + 1e-9


def test_network_variant_does_not_mutate(net):
    before = net.Bin.copy()
    nv = network_variant(net, "direct_all")
    np.testing.assert_array_equal(net.Bin, before)
    assert np.count_nonzero(nv.Bin[net.slices[1], 1]) == net.sizes[1]


def test_open_loop_convergence_order(cfg, net, tuned):
    rng = np.random.default_rng(4)
    c = rng.normal(size=(1, 100, 2)) * 0.5
    cf = dict(cfg)
    outs = {}
    for m in (1, 2, 4, 8, 32):
        cf = {**cfg, "time": {**cfg["time"], "substeps": m}}
        outs[m] = exp_a.reservoir_states(net, c, cf, 0.5, 0.4, "direct_all", tuned["rce"])[0].astype(float)
    errs = [np.abs(outs[m] - outs[32]).max() for m in (1, 2, 4, 8)]
    orders = np.log2(np.array(errs[:-1]) / np.array(errs[1:]))
    assert errs[-1] < 1e-6 and np.median(orders) > 2.5


def test_recruit_closed_loop_convergence(cfg, net, tuned):
    ep = make_episode("3_cue", cfg, "test", 3)
    b = stack([ep])
    ys = {}
    for m in (2, 4, 16):
        cf = {**cfg, "time": {**cfg["time"], "substeps": m}}
        rc = exp_e.RecruitRCE(1, cf, tuned["rce"], net, 1, 1, 0)
        ys[m] = simulate(rc, b, cf, "eval", m=m)["y"][:, :150]
    assert np.abs(ys[4] - ys[16]).max() < np.abs(ys[2] - ys[16]).max() + 1e-15
    assert np.abs(ys[4] - ys[16]).max() < 1e-5


def test_ridge_recovers_linear_map():
    rng = np.random.default_rng(5)
    X = rng.normal(size=(2000, 5))
    W = rng.normal(size=(5, 2))
    Y = X @ W + 0.3
    assert np.all(r2(Y, Ridge(1e-8).fit(X, Y).predict(X)) > 0.9999)


def test_exploratory_feedforward_features_are_causal(cfg, net, tuned):
    """FeatureFFPID (post-hoc diagnostic) only sees past cues: future cue changes cannot affect u[:k0]."""
    ep = make_episode("3_cue", cfg, "test", 4)
    k0 = 250
    for proto in (exp_d.RCBFeatures(cfg["time"]["Ts"]),
                  exp_d.ReservoirFeatures(network_variant(net, "direct_all"), cfg, 0.5, 0.5, tuned["rce"])):
        n_f = proto.features().shape[1]
        rng = np.random.default_rng(6)
        readout = (rng.normal(size=n_f), np.zeros(n_f), np.ones(n_f), 0.0)
        outs = []
        for shift in (0.0, 2.0):
            b = stack([ep])
            b["cue"][:, k0:] += shift
            c = exp_d.FeatureFFPID(1, cfg, tuned["pid"], readout, proto.clone(1))
            outs.append(simulate(c, b, cfg, "eval")["u_cmd"])
        np.testing.assert_array_equal(outs[0][:, :k0 + 1], outs[1][:, :k0 + 1])  # cue at k0 enters features at k0+1
        assert not np.allclose(outs[0][:, k0 + 2:], outs[1][:, k0 + 2:])
