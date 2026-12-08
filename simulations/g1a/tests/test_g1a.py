"""G1A tests: reproducibility, causal data access, accounting consistency, gate probabilities,
event scoring, memory policies and recruitment feedback timing."""

import sys
from pathlib import Path

import numpy as np
import pytest

G1A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1A))

from core import arch_a, events, gates, memory, recruit  # noqa: E402
from core.env import batch, generate, load  # noqa: E402
from core.ledger import Ledger, total  # noqa: E402
from core.sig import ema, ema_trunc, hold  # noqa: E402
from core.stats import pooled_ci  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    c = load()
    c["time"]["duration"] = 300.0
    return c


@pytest.fixture(scope="module")
def dev(cfg):
    return batch(cfg, "switch_B", "test", range(3))


# ------------------------------------------------------------- environment
def test_reproducible_and_split_disjoint(cfg):
    a, b = generate(cfg, "base", "eval", 0), generate(cfg, "base", "eval", 0)
    np.testing.assert_array_equal(a["X"], b["X"])
    c = generate(cfg, "base", "dev", 0)
    assert not np.allclose(a["X"], c["X"])
    d = generate(cfg, "hi_noise", "eval", 0)
    assert not np.allclose(a["X"], d["X"])


def test_objective_schedule_and_consequential_flags(cfg):
    c = dict(cfg)
    c["time"] = dict(cfg["time"], duration=1200.0)
    e = generate(c, "switch_B", "test", 1)
    t = e["t"]
    assert not e["obj"][t < 600, 1].any() and e["obj"][t >= 600, 1].all() and e["obj"][:, 0].all()
    for ev in e["events"]:
        if ev["type"] == 1:
            assert ev["consequential"] == (ev["onset"] >= 600)


def test_event_signal_on_redundant_channels(cfg):
    e = generate(cfg, "base", "test", 2)
    Ts = cfg["time"]["Ts"]
    for ev in e["events"]:
        if ev["type"] == 0:
            k = int(round(ev["onset"] / Ts))
            seg = e["signal"][k:k + int(ev["dur"] / Ts)]
            assert seg[:, 0].max() > 0.5 * ev["amp"]
            if not e["drop"][k]:
                assert seg[:, 1].max() > 0.3 * ev["amp"] * ev["gain1"]


# ------------------------------------------------------------- signal primitives
def test_ema_runs_exact():
    from core.sig import ema_runs
    rng = np.random.default_rng(9)
    x = rng.normal(size=(300, 1))
    y = ema_runs(x, 1.0, 0.1, [50, 200], [20, 30], 10)
    a = np.exp(-0.1)
    for k in (55, 210):
        s = 40 if k < 100 else 190
        ref = sum((1 - a) * a ** (k - j) * x[j] for j in range(s, k + 1))
        np.testing.assert_allclose(y[k], ref, rtol=1e-10)
    assert y[100, 0] == 0.0


def test_ema_trunc_exact_and_hold():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(200, 2))
    starts = [0, 50, 120]
    y = ema_trunc(x, 1.0, 0.1, starts)
    a = np.exp(-0.1)
    for k in (60, 130, 199):
        s = max(s for s in starts if s <= k)
        ref = sum((1 - a) * a ** (k - j) * x[j] for j in range(s, k + 1))
        np.testing.assert_allclose(y[k], ref, rtol=1e-10)
    trig = rng.random(300) < 0.03
    h = hold(trig, 7)
    for k in range(300):
        assert h[k] == trig[max(0, k - 6):k + 1].any()


# ------------------------------------------------------------- causal access (all A architectures)
@pytest.mark.parametrize("name", list(arch_a.ARCHS))
def test_architecture_is_causal(cfg, dev, name):
    csd = arch_a.CSD(alpha=1.0).fit(dev)
    srb = arch_a.SRB(theta_r=0.5, theta_p=1.0, alpha=1.0).fit(dev)
    if name == "ETD":
        a = arch_a.ETD(ref=csd, theta_w=1.5, hold=3.0).fit(dev)
    elif name == "AHR":
        a = arch_a.AHR(ref=srb, theta0=0.75, hold=3.0).fit(dev)
    elif name == "TPD":
        a = arch_a.TPD(comb="min", m=5, tau=0.3, tau_s=10.0).fit(dev)
    else:
        a = arch_a.ARCHS[name](**arch_a.ARCHS[name].grid[0]).fit(dev)
    e = generate(cfg, "switch_B", "test", 7)
    S1, _ = a.run(e)
    e2 = dict(e, X=e["X"].copy())
    k0 = 1500
    e2["X"][k0:] += 3.0
    S2, _ = a.run(e2)
    np.testing.assert_array_equal(S1[:k0], S2[:k0])
    assert not np.array_equal(S1[k0 + 5:], S2[k0 + 5:])


def test_equal_sensor_access(cfg, dev):
    """Every architecture reads only the observed channels X and the observable objective schedule."""
    e = generate(cfg, "base", "test", 3)
    e2 = dict(e, signal=np.zeros_like(e["signal"]), events=[], scale=None, burst=None, drop=None)
    for name in ("CSD", "MLB", "TMB", "TPD"):
        a = arch_a.ARCHS[name](**({"comb": "min", "m": 5, "tau": 0.3} if name == "TPD" else arch_a.ARCHS[name].grid[0])).fit(dev)
        np.testing.assert_array_equal(a.run(e)[0], a.run(e2)[0])


# ------------------------------------------------------------- accounting
def test_accounting_consistency(cfg, dev):
    e = generate(cfg, "late_S", "test", 4)
    K = len(e["t"])
    csd = arch_a.CSD(alpha=1.0).fit(dev)
    _, L = csd.run(e)
    assert L["fe_adc"] == 4 * K and L["payload"] == 4 * K and L["ds_active_samples"] == K
    etd = arch_a.ETD(ref=csd, theta_w=1.5, hold=3.0).fit(dev)
    S, L = etd.run(e)
    aw, _ = etd.awake(e)
    nb = int(np.isfinite(S[:, 2]).sum() > 0) and int(((np.arange(K) + 1) % arch_a.SLOW_BLOCK == 0).sum())
    from core.sig import run_true
    wakes = len(run_true(aw)[0])
    assert L["ds_active_samples"] == aw.sum() + nb
    assert L["comm_events"] == wakes + aw.sum() + nb
    assert L["payload"] == wakes * 3 * arch_a.PRE_W + 3 * aw.sum() + nb
    assert np.isinf(S[~aw, 0]).all() and np.isfinite(S[aw, 0]).all()
    srb = arch_a.SRB(theta_r=0.5, theta_p=1.0, alpha=1.0).fit(dev)
    ahr = arch_a.AHR(ref=srb, theta0=0.75, hold=3.0).fit(dev)
    S, L = ahr.run(e)
    relS = e["obj"][:, 2]
    assert L["fe_adc"] == 3 * K + relS.sum()          # slow channel not sampled while S is irrelevant
    assert np.isinf(S[~relS, 2]).all()
    assert total([L, L])["fe_adc"] == 2 * L["fe_adc"]
    with pytest.raises(KeyError):
        Ledger(energy=1.0)


# ------------------------------------------------------------- events
def test_alarm_matching_and_duplicates(cfg):
    e = dict(cfg=cfg, events=[dict(type=0, onset=10.0, consequential=True, amp=3.0), dict(type=0, onset=50.0, consequential=True, amp=1.0)])
    al = np.array([95, 100, 300, 600])  # 9.5 s and 10 s (one event, a duplicate), 30 s (false), 60 s (late: false)
    m = events.match(al, e["events"], 0, 0.1, 6.0, 3.0, 2.0)
    assert m["tp"] == 1 and m["n_events"] == 2 and m["fa"] == 2 and m["weak_n"] == 1 and m["weak_tp"] == 0
    s = np.zeros(1000)
    s[[100, 105, 300]] = 1.0
    a = events.alarms(s, np.ones(1000, bool), 0.5, 10)
    np.testing.assert_array_equal(a, [100, 300])


def test_event_auc_perfect_and_froc_monotone(cfg):
    e = generate(cfg, "base", "test", 5)
    s = np.zeros(len(e["t"]))
    for ev in e["events"]:
        if ev["type"] == 0:
            k = int(ev["onset"] / 0.1)
            s[k:k + 5] = 10.0
    auc, n = events.event_auc([s], [e], 0, cfg["scoring"])
    if n:
        assert auc == 1.0
    curve = events.froc([s], [e], 0, cfg["scoring"], np.array([5.0, 20.0]))
    assert curve[1, 1] == 0.0 and curve[1, 2] == 0.0          # threshold above every score: no alarms
    if n:
        assert curve[0, 1] == 1.0 and curve[0, 2] == 0.0      # perfect score: full recall, no false alarms


# ------------------------------------------------------------- gates
def test_gate_formula_matches_simulation_iid():
    rng = np.random.default_rng(1)
    x = rng.standard_normal((300000, 2))
    for ratio, N in ((2.0, 10), (3.0, 30), (1.5, 1)):
        o, _ = gates.gate_fixed(x, ratio, N)
        an = gates.p_open_iid(ratio, [1.0, 1.0], N)
        se = np.sqrt(an * (1 - an) / 300000) * np.sqrt(N)  # conservative for autocorrelated indicator
        assert abs(o.mean() - an) < 5 * se + 1e-4


def test_g12_operating_point_saturates():
    assert gates.p_open_iid(0.3, [0.2, 0.2], 30) > 0.999


def test_markov_approx_reduces_to_iid_without_correlation():
    for N in (1, 10, 30):
        np.testing.assert_allclose(gates.p_open_markov(2.0, 1.0, 2, N, 0.0), gates.p_open_iid(2.0, [1.0, 1.0], N), rtol=1e-9)


def test_correlation_lowers_open_fraction():
    rng = np.random.default_rng(2)
    x = gates.ar1_noise(rng, 200000, 2, 10.0)
    o, _ = gates.gate_fixed(x, 2.5, 30)
    assert o.mean() < gates.p_open_iid(2.5, [1.0, 1.0], 30) - 0.1


def test_send_on_delta_and_window_counts():
    x = np.zeros((100, 1))
    x[10:, 0] = 1.0
    x[50:, 0] = 1.2
    sent_any, sent = gates.send_on_delta(x, 0.5)
    assert sent.sum() == 2 and sent[0, 0] and sent[10, 0]
    trig = np.zeros(100, bool)
    trig[[20, 22, 60]] = True
    tx, n = gates.event_window_tx(trig, 10)
    assert n == 2 and tx.sum() == 20


def test_normalized_gate_estimate_is_causal():
    rng = np.random.default_rng(3)
    x = rng.standard_normal((3000, 2))
    o1, _, s1 = gates.gate_normalized(x, 3.0, 10)
    x2 = x.copy()
    x2[2000:] *= 5
    o2, _, s2 = gates.gate_normalized(x2, 3.0, 10)
    np.testing.assert_array_equal(o1[:2000], o2[:2000])
    np.testing.assert_array_equal(s1[:2001], s2[:2001])


# ------------------------------------------------------------- memory
def test_memory_policies_respect_budget_and_causality():
    st = memory.generate(np.random.SeedSequence(11))
    T = len(st["obs"])
    items = memory.detect(st["obs"], 3.0)
    for name, iv in (("fifo", memory.store_fifo(items, 20, T)), ("reservoir", memory.store_reservoir(items, 20, T, np.random.default_rng(0))),
                     ("reinforced", memory.store_reinforced(items, 15, T, [e[0] for e in st["events"]])[0]),
                     ("protected", memory.store_protected(items, 20, 5, T))):
        occ = np.zeros(T + 1, int)
        for s, e in iv:
            if e > s:
                occ[s] += 1
                occ[e] -= 1
        assert np.cumsum(occ).max() <= (15 if name == "reinforced" else 20), name
    F = memory.item_features(items, memory.store_fifo(items, 20, T), T)
    obs2 = st["obs"].copy()
    obs2[10000:] += 5
    items2 = memory.detect(obs2, 3.0)
    F2 = memory.item_features(items2, memory.store_fifo(items2, 20, T), T)
    np.testing.assert_array_equal(F[:10000], F2[:10000])


def test_raw_buffer_features_bruteforce():
    rng = np.random.default_rng(4)
    obs = rng.standard_normal((400, memory.NT))
    F = memory.raw_buffer_features(obs, 100, th=0.5)
    nb = len(memory.BINS) - 1
    t, j, b = 250, 2, 4  # bin [70, 120) truncated at 100
    ref = max(obs[t - lag, j] for lag in range(70, 100))
    assert F[t, j * nb + b] == pytest.approx(max(ref - 0.5, 0.0))


def test_learners_use_labels_only_after_horizon():
    rng = np.random.default_rng(5)
    F = np.abs(rng.standard_normal((3000, 4)))
    y = (rng.random(3000) < 0.2).astype(float)
    y2 = y.copy()
    y2[2000:] = 1 - y2[2000:]
    for fn in (memory.assoc_online, memory.rls_online):
        p1, _ = fn(F, y)
        p2, _ = fn(F, y2)
        np.testing.assert_array_equal(p1[:2000 + memory.H + 1], p2[:2000 + memory.H + 1])  # label for s is used at s + H
        assert not np.array_equal(p1, p2)


# ------------------------------------------------------------- recruitment
def test_recruitment_feedback_is_delayed_and_cap_enforced():
    st = recruit.prep(recruit.generate(np.random.SeedSequence(12)))
    st2 = dict(st)
    st2["lc"] = st["lc"].copy()
    st2["ls"] = st["ls"].copy()
    i0 = 2000
    st2["lc"][i0:] = 0.0
    st2["ls"][i0:] = 10.0
    for pol, par in (("utility", 0.01), ("error", 0.2)):
        c1 = recruit.run(st, pol, par, seed=1)[0]
        c2 = recruit.run(st2, pol, par, seed=1)[0]
        np.testing.assert_array_equal(c1[:i0 + recruit.DELAY + 1], c2[:i0 + recruit.DELAY + 1])
    c = recruit.run(st, "always", 0.0)[0]
    a, b = recruit.PH["starved"]
    for k in range(a, b - recruit.CAP_WINDOW):
        assert c[k:k + recruit.CAP_WINDOW].sum() <= recruit.CAP_FRAC * recruit.CAP_WINDOW + 1e-9


def test_exploration_is_counted_as_calls():
    st = recruit.prep(recruit.generate(np.random.SeedSequence(13)))
    calls, dl, ex, ov = recruit.run(st, "utility", 10.0, eps=0.1, seed=3)
    assert ex.sum() > 0 and (calls[ex]).all()
    assert ov["book_ops"] >= 3 * len(calls) and ov["label_msgs"] > 0


def test_pooled_ci():
    m, lo, hi = pooled_ci([1, 2, 3], [2, 2, 4])
    assert m == pytest.approx(0.75) and lo <= m <= hi
