import numpy as np

from rce_sim.config import default_params, stack_params
from rce_sim.controllers import PID, AdaptivePredictive, GainEstimator, RCEController, _scale_to_budget, cue_basis
from rce_sim.experiment import dev_train, eval_arm
from rce_sim.metrics import episode_metrics
from rce_sim.reservoir import Network
from rce_sim.scenarios import make_episode, stack
from rce_sim.simulate import simulate


def _rms(cfg, ctrl, stage, idx=0, phase="eval"):
    ep = make_episode(stage, cfg, "test", idx)
    b = stack([ep] * ctrl.B)
    rec = simulate(ctrl, b, cfg, phase)
    return np.array([episode_metrics(rec, i, b["meta"][i], cfg)["rms"] for i in range(ctrl.B)]), rec


def test_network_structure(cfg, net):
    # block diagonal: no direct inter-reservoir coupling
    F, M, S = net.slices
    assert np.all(net.W[F, M] == 0) and np.all(net.W[M, S] == 0) and np.all(net.W[S, F] == 0)
    assert net.row_l1_max <= cfg["reservoir"]["row_budget"] + 1e-12
    # timescale ordering
    assert net.tau[F].max() < net.tau[M].min() and net.tau[M].max() < net.tau[S].min()
    # medium/slow receive no cue except through the bypass
    assert np.all(net.Bin[M, 1:3] == 0) and np.all(net.Bin[S, 1:3] == 0)
    assert np.count_nonzero(net.Bbp[F]) == 0 and np.count_nonzero(net.Bbp[M]) > 0


def test_reservoir_bounded_under_extreme_drive(cfg, net):
    p = default_params(cfg, "rce")
    c = RCEController(1, cfg, p, net)
    c.reset_episode()
    c.set_phase("eval")
    c.drive = np.full((1, net.n), 50.0)
    for _ in range(300):
        c.advance(cfg["time"]["Ts"], 1)
        assert np.abs(c.x).max() <= 1.0 + 1e-9
        assert c.fat.min() >= -1e-12 and c.fat.max() <= p["fat_max"] + 1e-9
    assert c.fat.max() > 0.1  # fatigue engaged by sustained drive
    c.drive[:] = 0.0
    fmax = c.fat.max()
    for _ in range(500):
        c.advance(cfg["time"]["Ts"], 1)
    assert c.fat.max() < 0.05 * fmax  # passive recovery


def test_budget_rescaling():
    v = np.array([[3.0, -4.0], [0.1, 0.1]])
    out = _scale_to_budget(v, np.array([2.0, 2.0]))
    assert np.abs(out[0]).sum() == 2.0 and np.allclose(out[1], v[1])


def test_cue_basis_partition_of_unity(cfg):
    Bc = cue_basis(cfg)
    np.testing.assert_allclose(Bc.sum(0), 1.0, atol=1e-12)


def test_pid_anti_windup(cfg):
    """With an unreachable setpoint the anti-windup integrator stays bounded."""
    ep = make_episode("1_stationary", cfg, "test", 0)
    b = stack([ep, ep])
    b["ref"][:] = 3.0  # outside actuator authority
    p = stack_params([dict(Kp=1.0, Ki=10.0, Kd=0.0, Tt=0.1, tau_d=0.01),
                      dict(Kp=1.0, Ki=10.0, Kd=0.0, Tt=1e12, tau_d=0.01)])  # second: effectively no anti-windup
    c = PID(2, cfg, p)
    simulate(c, b, cfg, "eval")
    assert abs(c.I[0]) < 5.0 and abs(c.I[1]) > 50.0


def test_pid_improves_on_open_loop(cfg):
    open_rms, _ = _rms(cfg, PID(1, cfg, dict(Kp=0, Ki=0, Kd=0, Tt=1, tau_d=0.01)), "1_stationary")
    pid_rms, _ = _rms(cfg, PID(1, cfg, default_params(cfg, "pid")), "1_stationary")
    assert pid_rms[0] < 0.6 * open_rms[0]


def test_gain_estimator_identifies_sign_open_loop(default_cfg):
    """Open loop, PRBS dither only, true gain -0.7 (30 s): the IV estimate converges near -0.7."""
    cfg = default_cfg
    ep = make_episode("1_stationary", cfg, "test", 0)
    b = stack([ep])
    b["g"][:] = -0.7
    K = b["d"].shape[1]
    ge = GainEstimator(1, cfg, 1.0, np.array([0.999]), np.array([0.2]), np.array([0.2]), np.array([3.0]),
                       np.array([0.1]))
    ge.reset_episode()
    ge.learn_mask = np.ones(1)
    D = cfg["plant"]["delay_samples"]
    y = 0.0
    U = np.zeros(K)
    Ts, tau = cfg["time"]["Ts"], cfg["plant"]["tau_p"]
    for k in range(K):
        ge.observe(k, np.array([y + b["obs_noise"][0, k]]))
        u = 0.1 * b["prbs"][0, k]
        U[k] = u
        ge.record(k, np.array([u]), np.array([u]))
        ua = U[k - D] if k >= D else 0.0
        drive = b["g"][0, k] * ua + b["d"][0, k]
        y = drive + (y - drive) * np.exp(-Ts / tau)
    assert abs(ge.ghat[0] + 0.7) < 0.2


def test_batch_equals_individual(cfg, net):
    """Batched simulation must give the same results as separate runs."""
    eps = [make_episode(s, cfg, "test", i) for s, i in (("1_stationary", 0), ("3_cue", 1), ("4_polarity", 2))]
    for kind, key in (("pid", "pid"), ("adaptive", "adaptive"), ("rce", "rce")):
        from rce_sim.controllers import build_controller
        p = default_params(cfg, key)
        cb = build_controller(kind, 3, cfg, p, net)
        rb = simulate(cb, stack(eps), cfg, "dev")
        for i, ep in enumerate(eps):
            ci = build_controller(kind, 1, cfg, p, net)
            ri = simulate(ci, stack([ep]), cfg, "dev")
            np.testing.assert_allclose(rb["y"][i], ri["y"][0], rtol=0, atol=1e-11)
            np.testing.assert_allclose(rb["u_cmd"][i], ri["u_cmd"][0], rtol=0, atol=1e-11)


def test_take_replicates_learned_state(cfg, net):
    c = RCEController(1, cfg, default_params(cfg, "rce"), net)
    c.w[:] = np.linspace(-0.01, 0.01, c.nphi)
    r = c.take(np.zeros(4, dtype=int))
    assert r.B == 4 and r.bge.B == 4 and r.w.shape == (4, c.nphi)
    np.testing.assert_array_equal(r.w[3], c.w[0])
    r.w[0, 0] = 99.0
    assert c.w[0, 0] != 99.0  # deep copy


def test_full_determinism(cfg, net):
    rows1, _ = eval_arm(cfg, "RCE", "rce", default_params(cfg, "rce"), net, ["3_cue"], 2)
    rows2, _ = eval_arm(cfg, "RCE", "rce", default_params(cfg, "rce"), net, ["3_cue"], 2)
    assert [r["rms"] for r in rows1] == [r["rms"] for r in rows2]


def test_rce_learning_rule_reduces_constant_offset(cfg, net):
    """Filtered-x three-factor rule: the bias weight learns to cancel a constant disturbance."""
    p = default_params(cfg, "rce")
    p.update(dict(gain_est_on=0, dither=0.0, cascade_on=0))
    c = RCEController(1, cfg, p, net)
    ep = make_episode("1_stationary", cfg, "test", 0)
    b = stack([ep])
    b["d"][:] = 0.3
    b["obs_noise"][:] = 0.0
    rec = simulate(c, b, cfg, "dev")
    e = rec["ref"][0] - rec["y"][0]
    K = len(e)
    assert np.abs(e[-K // 4:]).mean() < 0.25 * np.abs(e[: K // 8]).mean()
    assert c.n_updates[0] > 0


def test_rce_frozen_does_not_change_weights(cfg, net):
    p = default_params(cfg, "rce")
    p["learn_eval"] = 0.0
    c = RCEController(1, cfg, p, net)
    c.w[:] = 0.001
    w0 = c.w.copy()
    v0 = c.vF.copy()
    g0 = c.bge.ghat.copy()
    _rms(cfg, c, "4_polarity")
    np.testing.assert_array_equal(c.w, w0)
    np.testing.assert_array_equal(c.vF, v0)
    np.testing.assert_array_equal(c.bge.ghat, g0)


def test_gate_hysteresis(cfg, net):
    p = default_params(cfg, "rce")
    c = RCEController(1, cfg, p, net)
    c.reset_episode()
    c.set_phase("dev")
    on, off = p["th_on"], p["th_on"] * p["th_off_ratio"]
    z = np.zeros(1)
    states = []
    for k, eps in enumerate([0.0] * 5 + [on * 3] * 80 + [(on + off) / 2] * 80 + [0.0] * 80):
        c.step(k, np.array([-eps]), z, np.zeros((1, 2)), z, np.zeros(1, bool))
        states.append(bool(c.gate[0]))
    assert states[4] is False and states[84] is True
    assert states[160] is True  # between thresholds: stays on (hysteresis)
    assert states[-1] is False


def test_disconnect_removes_medium_outputs(cfg, net):
    c = RCEController(1, cfg, default_params(cfg, "rce"), net)
    c.reset_episode()
    c.set_phase("eval")
    c.x[:] = 0.5
    c.vM[:] = 0.3
    z = np.zeros(1)
    c.step(0, z, z, np.zeros((1, 2)), z, np.ones(1, bool))
    # rho2 == rho1 when M is disconnected
    assert c.rho_last[0, 2] == c.rho_last[0, 1]


def test_adaptive_recovers_sign_after_polarity_inversion(default_cfg):
    cfg = default_cfg
    p = default_params(cfg, "adaptive")
    c = AdaptivePredictive(1, cfg, p)
    dev_train(c, {**cfg, "splits": {**cfg["splits"], "dev_rounds": 1}})
    _, rec = _rms(cfg, c, "4_polarity")
    assert rec["diag_ghat"][0, -1] < 0  # estimated polarity has flipped by episode end


def test_multi_forgetting_rls_reduces_to_scalar_rls():
    """The ADAPT update function equals textbook scalar-forgetting RLS when all factors are equal,
    and with unequal factors only the forgotten block's covariance is inflated."""
    from rce_sim.controllers import mf_rls_update
    rng = np.random.default_rng(0)
    n, lam = 7, 0.99
    A = rng.normal(size=(n, n))
    P0 = A @ A.T + np.eye(n)
    th0 = rng.normal(size=n)
    psi = rng.normal(size=n)
    y = 0.3
    th, P = mf_rls_update(th0[None], P0[None], psi[None], np.array([y]), np.full((1, n), lam), np.ones(1), 1e9)
    K = P0 @ psi / (lam + psi @ P0 @ psi)
    th_ref = th0 + K * (y - th0 @ psi)
    P_ref = (P0 - np.outer(K, psi @ P0)) / lam
    np.testing.assert_allclose(th[0], th_ref, rtol=1e-12)
    np.testing.assert_allclose(P[0], P_ref, rtol=1e-10, atol=1e-12)
    # no update where L == 0
    th2, P2 = mf_rls_update(th0[None], P0[None], psi[None], np.array([y]), np.full((1, n), lam), np.zeros(1), 1e9)
    np.testing.assert_array_equal(th2[0], th0)
    np.testing.assert_array_equal(P2[0], P0)
    # lam = 1 on a block with zero regressor: that block's covariance is unchanged
    lv = np.full((1, n), lam)
    lv[0, :3] = 1.0
    psi_b = psi.copy()
    psi_b[:3] = 0.0
    P0d = np.diag(np.diag(P0))
    _, P3 = mf_rls_update(th0[None], P0d[None], psi_b[None], np.array([y]), lv, np.ones(1), 1e9)
    np.testing.assert_allclose(np.diag(P3[0])[:3], np.diag(P0d)[:3])
