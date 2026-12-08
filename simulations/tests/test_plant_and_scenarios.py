import numpy as np
import pytest

from rce_sim.config import load_config, sample_candidates
from rce_sim.controllers import PID
from rce_sim.plant import advance_plant, exact_plant, rk4
from rce_sim.scenarios import STAGES, make_episode, raised_cosine, stack
from rce_sim.simulate import simulate


def test_rk4_matches_exact_and_is_fourth_order():
    y0, drive, tau, Ts = np.array([0.3, -0.7]), np.array([1.0, 0.2]), 0.1, 0.01
    ex = exact_plant(y0, drive, tau, Ts)
    errs = [np.abs(advance_plant(y0, drive, tau, Ts, m) - ex).max() for m in (1, 2, 4, 8)]
    assert errs[-1] < 1e-10
    orders = np.log2(np.array(errs[:-1]) / np.array(errs[1:]))
    assert np.all(orders > 3.8)


def test_rk4_tuple_state():
    (a, b) = rk4(lambda s: (-s[0], -2 * s[1]), (np.array(1.0), np.array(1.0)), 0.1, 10)
    assert abs(a - np.exp(-0.1)) < 1e-9 and abs(b - np.exp(-0.2)) < 1e-9


def _pid(cfg, B, **kw):
    p = dict(Kp=0.0, Ki=0.0, Kd=0.0, Tt=1.0, tau_d=0.01)
    p.update(kw)
    return PID(B, cfg, p)


class Const:
    """Open-loop test controller emitting a fixed command sequence."""
    kind = "test"

    def __init__(self, B, seq):
        self.B, self.seq = B, seq

    def reset_episode(self):
        pass

    def set_phase(self, p):
        pass

    def step(self, k, *a):
        return self.seq[:, k], self.seq[:, k]

    def advance(self, *a):
        pass

    def diag(self):
        return {}

    def episode_stats(self):
        z = np.zeros(self.B)
        return {k: z for k in ("n_updates", "n_samples", "ops_emulation", "ops_readout_adapt", "state_activity",
                               "max_abs_state", "max_fatigue", "max_w_l1_ratio")}


def test_delay_saturation_and_polarity(cfg):
    ep = make_episode("1_stationary", cfg, "test", 0)
    b = stack([ep])
    K = b["d"].shape[1]
    b["d"][:] = 0.0
    b["obs_noise"][:] = 0.0
    seq = np.zeros((1, K))
    seq[0, 10] = 5.0  # beyond saturation
    rec = simulate(Const(1, seq), b, cfg, "eval")
    D = cfg["plant"]["delay_samples"]
    assert np.all(rec["u_a"][0, : 10 + D] == 0) and rec["u_a"][0, 10 + D] == 5.0
    # plant clips the applied command: response bounded by u_max * |g|
    assert rec["y"][0].max() <= cfg["plant"]["u_max"] + 1e-12
    assert rec["y"][0, 10 + D] == 0.0 and rec["y"][0, 11 + D] > 0
    b["g"][:] = -1.0
    rec2 = simulate(Const(1, seq), b, cfg, "eval")
    np.testing.assert_allclose(rec2["y"], -rec["y"], atol=1e-14)


def test_episode_reproducible_and_splits_disjoint(cfg):
    a = make_episode("3_cue", cfg, "eval", 3)
    b = make_episode("3_cue", cfg, "eval", 3)
    for k in ("d", "cue", "obs_noise", "prbs"):
        np.testing.assert_array_equal(a[k], b[k])
    c = make_episode("3_cue", cfg, "tune", 3)
    assert not np.allclose(a["d"], c["d"])
    assert not np.allclose(a["obs_noise"], c["obs_noise"])


def test_matched_stage_variants(cfg):
    """Stage variants with the same seed share base disturbance and noise (paired controls)."""
    s1 = make_episode("1_stationary", cfg, "eval", 1)
    cue = make_episode("3_cue", cfg, "eval", 1)
    noc = make_episode("3_no_cue", cfg, "eval", 1)
    shu = make_episode("3_cue_shuffled", cfg, "eval", 1)
    np.testing.assert_array_equal(cue["d"], noc["d"])
    np.testing.assert_array_equal(cue["d"], shu["d"])
    np.testing.assert_array_equal(s1["obs_noise"], cue["obs_noise"])
    assert len(cue["events"]["pulses1"]) > 0
    # no_cue has no cue pulses (noise only); shuffled has the same number of pulses
    assert len(noc["events"]["cue1_times"]) == 0
    assert len(shu["events"]["cue1_times"]) == len(cue["events"]["cue1_times"])
    # in 3_cue every pulse onset follows its cue by exactly the configured lead
    lead = cfg["events"]["cue_lead"]
    np.testing.assert_allclose(np.array(cue["events"]["pulses1"]) - np.array(cue["events"]["cue1_times"]), lead)


def test_stage7_joint_events_only_in_eval(cfg):
    for i in range(5):
        tr = make_episode("7_train", cfg, "dev", i)
        assert "joint" not in tr["events"]["types"]
    joint = sum(make_episode("7b_interaction", cfg, "eval", i)["events"]["types"].count("joint") for i in range(5))
    assert joint > 0
    a = make_episode("7a_additive", cfg, "eval", 0)
    b = make_episode("7b_interaction", cfg, "eval", 0)
    diff = b["d"] - a["d"]
    # interaction term is non-negative and only present where joint events occur
    assert diff.min() >= -1e-12
    if "joint" in a["events"]["types"]:
        assert diff.max() > 0


def test_misleading_cue_has_no_pulses_after_switch(default_cfg):
    cfg = default_cfg
    ep = make_episode("6_misleading_cue", cfg, "eval", 0)
    tsw = ep["events"]["t_switch"]
    assert all(p < tsw for p in ep["events"]["pulses1"])
    assert any(c + cfg["events"]["cue_lead"] >= tsw for c in ep["events"]["cue1_times"])


def test_actuator_schedules(cfg):
    for st, key in (("4_polarity", "g"), ("4_gain_up", "g"), ("4_delay", "D")):
        ep = make_episode(st, cfg, "eval", 0)
        k = int(np.searchsorted(ep["t"], ep["events"]["t_switch"]))
        assert ep[key][k - 1] != ep[key][k]
    ep = make_episode("4_polarity", cfg, "eval", 0)
    assert ep["g"][0] == 1.0 and ep["g"][-1] == -1.0


def test_raised_cosine_shape():
    t = np.arange(0, 1, 0.001)
    s = raised_cosine(t, 0.2, 0.3)
    assert s.max() == pytest.approx(1.0, abs=1e-5) and s[t < 0.2].max() == 0 and s[t >= 0.5].max() == 0


def test_all_stages_generate(cfg):
    for st in STAGES:
        ep = make_episode(st, cfg, "test", 0)
        assert np.all(np.isfinite(ep["d"])) and ep["cue"].shape[1] == 2


def test_candidates_deterministic_and_in_range(default_cfg):
    a = sample_candidates(default_cfg, "rce", 6, 11)
    b = sample_candidates(default_cfg, "rce", 6, 11)
    assert a == b
    for c in a:
        for k, v in default_cfg["arms"]["rce"]["params"].items():
            if isinstance(v, list):
                assert v[1] - 1e-12 <= c[k] <= v[2] + 1e-12


def test_inherit_merges(cfg, default_cfg):
    assert cfg["time"]["duration"] == 8.0
    assert cfg["plant"] == default_cfg["plant"]


def test_config_validation_rejects_overlapping_bands(tmp_path):
    p = tmp_path / "bad.toml"
    src = (load_config.__globals__["Path"](__file__).resolve().parents[1] / "configs" / "default.toml").read_text()
    p.write_text(src.replace("[[0.02, 0.05], [0.1, 0.3], [0.6, 2.0]]", "[[0.02, 0.5], [0.1, 0.3], [0.6, 2.0]]"))
    with pytest.raises(AssertionError):
        load_config(p)
