"""G1B tests: reproducibility, split separation, no access to hidden structure, causality, delivery and
ledger accounting, event scoring, analytical bounds, adaptive link formation and the decision simulator."""

import sys
from pathlib import Path

import numpy as np
import pytest

G1B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1B))

from core import arch as A  # noqa: E402
from core import decide as Dm  # noqa: E402
from core import run as RN  # noqa: E402
from core.bounds import _sigma, event_dprime  # noqa: E402
from core.env import TYPES, Deployment, Episode, load  # noqa: E402
from core.metrics import match  # noqa: E402
from core.signals import Front, send_on_delta  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    c = load()
    c["protocol"]["T"] = 1200
    c["protocol"]["n_dev"] = 2
    return c


@pytest.fixture(scope="module")
def dep(cfg):
    return Deployment(cfg, "test", 16, 0)


def test_reproducible_and_split_disjoint(cfg, dep):
    a = Episode(dep, 3, cfg).z
    b = Episode(dep, 3, cfg).z
    assert np.array_equal(np.nan_to_num(a), np.nan_to_num(b))
    d2 = Deployment(cfg, "eval", 16, 0)
    c = Episode(d2, 3, cfg).z
    assert not np.allclose(np.nan_to_num(a), np.nan_to_num(c))


def test_hidden_structure_has_expected_shape(cfg):
    D = Deployment(cfg, "test", 32, 1)
    assert len(D.pairs) == 8
    for a, b in D.pairs:
        assert D.net.H[a, b] >= 3
    nodes = [k for k, m in D.groups] + [j for k, m in D.groups for j in m]
    assert len(nodes) == len(set(nodes))


class _Guard:
    """Deployment proxy whose hidden structure raises on access."""

    def __init__(self, D):
        self._D = D

    def __getattr__(self, k):
        if k in ("pairs", "groups", "ctx_of", "pairs_alt"):
            raise AssertionError(f"deployable architecture read hidden structure: {k}")
        return getattr(self._D, k)


@pytest.mark.parametrize("name", A.ARCHS)
def test_deployable_never_reads_hidden_structure(cfg, dep, name):
    dev = [Episode(dep, e, cfg) for e in range(2)]
    ep = Episode(dep, 5, cfg)
    G = _Guard(dep)
    prm = A.settings(name, cfg)[0]
    st, _ = A.prepare(name, prm, G, cfg, dev)
    ep.dep = G
    s, dec, dd, V, L = A.run_episode(name, prm, st, ep, cfg)
    assert set(s) == set(TYPES)


@pytest.mark.parametrize("name", ["CET", "FLN", "DMP", "ADAPT", "HIER"])
def test_scores_are_causal(cfg, dep, name):
    dev = [Episode(dep, e, cfg) for e in range(2)]
    prm = A.settings(name, cfg)[0]
    st, _ = A.prepare(name, prm, dep, cfg, dev)
    e1 = Episode(dep, 6, cfg)
    e2 = Episode(dep, 6, cfg)
    t_star = 700
    e2.z[:, t_star:] = np.where(np.isnan(e2.z[:, t_star:]), np.nan, e2.z[:, t_star:] + 5.0)
    s1 = A.run_episode(name, prm, st, e1, cfg)[0]
    s2 = A.run_episode(name, prm, st, e2, cfg)[0]
    for t in TYPES:
        assert np.allclose(s1[t][:, :t_star], s2[t][:, :t_star]), t


def test_transient_front_end_removes_level(cfg, dep):
    ep = Episode(dep, 2, cfg)
    ep.z = np.zeros_like(ep.z)
    ep.z[:, 100:] = 3.0
    f = Front(ep, 2.0, 0.15, cfg)
    assert f.exc[:, 100].all()
    assert not f.exc[:, 100 + cfg["detect"]["K"] + 1:].any()


def test_send_on_delta_bounds_error():
    m = np.cumsum(np.random.default_rng(0).normal(0, 0.05, (3, 500)), 1)
    held, send = send_on_delta(m, 0.15)
    assert np.nanmax(np.abs(held - m)) <= 0.15 + 1e-9
    assert send.mean() < 0.5


def test_ledger_counts_cet_and_fln(cfg, dep):
    dev = [Episode(dep, e, cfg) for e in range(2)]
    ep = Episode(dep, 7, cfg)
    f = Front(ep, 2.1, cfg["arch"]["delta"], cfg)
    n = f.exc.sum(1) + f.msend.sum(1) + f.Sch.sum(1)
    hs = dep.net.hops_to_sink()
    for name, expect in (("CET", float((n * hs).sum())), ("FLN", float(n.sum()))):
        prm = dict(theta_s=2.1)
        st, _ = A.prepare(name, prm, dep, cfg, dev)
        L = A.run_episode(name, prm, st, ep, cfg)[4]
        assert L["tx_data"] == pytest.approx(expect)


def test_match_scoring(cfg, dep):
    ev = [dict(type="CF", t0=100, nodes=[0, 5], loc=0, amp=3.0, observed=True)]
    H = dep.net.H
    hit = [dict(type="CF", loc=5, t_obs=100, t_arr=101.0, t_loc=100.0, v=1.0)]
    late = [dict(type="CF", loc=5, t_obs=100, t_arr=100.0 + cfg["events"]["CF"]["deadline"] + 1, t_loc=100.0, v=1.0)]
    far = [j for j in range(16) if H[j, [0, 5]].min() > 1][0]
    wrong = [dict(type="CF", loc=far, t_obs=100, t_arr=101.0, t_loc=100.0, v=1.0)]
    assert match(hit, ev, H, cfg)[0][0]
    det, det_loc, _, truth, _ = match(late, ev, H, cfg)
    assert not det[0] and det_loc[0] and truth[0]
    det, _, _, truth, fa = match(wrong, ev, H, cfg)
    assert not det[0] and not truth[0] and fa["CF"] == 1


def test_partition_blocks_delivery(cfg, dep):
    ep = Episode(dep, 8, cfg, dict(partition=True))
    vis = A.Vis(ep, cfg)
    side = dep.net.pos[:, 0] > 0.5
    far = [j for j in range(16) if side[j] != side[dep.net.sink]]
    if not far:
        pytest.skip("all nodes on the sink side")
    j = far[0]
    t_mid = ep.T // 2
    assert not vis.R[vis.idx[t_mid], dep.net.sink, j]
    f = vis.arrival(np.full(16, j), np.zeros(16))
    assert f(0, t_mid) == float("inf")


def test_w_bound_closed_form(cfg, dep):
    e = dict(type="W", nodes=[0, 1, 2], amp=0.35, loc=0)
    c2 = dict(cfg)
    reg = np.zeros(16, int)
    d = event_dprime(e, c2, reg)
    # direct computation on a shortened window to check the closed form
    T = cfg["events"]["W"]["duration"]
    nodes = [n for n in e["nodes"] for _ in range(T)]
    times = [t for _ in e["nodes"] for t in range(T)]
    S = _sigma(nodes, times, reg, cfg["noise"]["c"], cfg["noise"]["rho"], 1.0)
    s = np.full(len(nodes), 0.35)
    assert d == pytest.approx(np.sqrt(s @ np.linalg.solve(S, s)), rel=1e-6)


def test_adapt_forms_true_long_range_link(cfg):
    c = dict(cfg)
    c = load()
    c["protocol"]["T"] = 3000
    D = Deployment(c, "test", 16, 3)
    st, _ = A.prepare("ADAPT", dict(theta_s=2.1, eps=0.3, h=5), D, c, [Episode(D, e, c) for e in range(6)])
    links, _ = st["adapt"].snapshot_links()
    true = set(D.pairs) | {(b, a) for a, b in D.pairs}
    assert sum(l in true for l in links) >= 1
    assert all(D.net.H[i, o] >= 2 for i, o in links)


def test_decision_classes_respond_to_their_action():
    dc = Dm.default_cfg()
    r = np.random.default_rng(0)
    out = {}
    for c in Dm.CLASSES:
        post = Dm.Posterior(Dm.generate(r, 6000, {c: 1.0}, dc))
        it = Dm.generate(r, 3000, {c: 1.0}, dc)
        out[c] = {a: Dm.run_policy("always_" + a if a != "none" else "none", it, post, 0.0, dc)["loss"].mean()
                  for a in Dm.ACTIONS}
    assert out["O"]["request"] < out["O"]["recruit"] - 0.3
    assert out["T"]["recruit"] < out["T"]["request"] - 0.2
    assert out["W"]["wait"] < out["W"]["recruit"] - 0.3
    assert out["E"]["escalate"] < out["E"]["recruit"] - 0.1
    assert max(out["N"].values()) - min(out["N"].values()) < 0.1


def test_threshold_tuning_meets_target(cfg, dep):
    recs = RN.collect("FLN", dict(theta_s=2.1), cfg, "test", 16, [0])
    thr = RN.tune_thresholds(recs, cfg)
    s = RN.summarize(RN.evaluate(recs, thr, cfg), cfg)
    for t in TYPES:
        assert s[t]["fa"] <= cfg["protocol"]["fa_target"] + 1e-9
