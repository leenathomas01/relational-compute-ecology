import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, os.path.join(HERE, ".."))

from common import load  # noqa: E402
from core import models as M  # noqa: E402
from core import select as S  # noqa: E402
from core.signals import all_pairs, bipartite_graph, make_world, scene, target, tree_plus  # noqa: E402
from core.worlds import build, public  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    return load()


def test_scene_alignment_and_targets(cfg):
    r = np.random.default_rng(0)
    w = make_world(r, cfg, 4, rule="triple", cmode="random", mu=0.7)
    s = scene(w, (0, 1, 3), r)
    assert s["x"].shape[0] - s["y"].shape[0] == w.L - 1
    u = s["u"]
    G = w.gamma()
    ref = u[:, 0] + u[:, 1] + u[:, 3] + G[0, 1] * u[:, 0] * u[:, 1] + G[0, 3] * u[:, 0] * u[:, 3] + G[1, 3] * u[:, 1] * u[:, 3] \
        + 0.7 * w.c[0] * w.c[1] * w.c[3] * u[:, 0] * u[:, 1] * u[:, 3]
    assert np.max(np.abs(target(w, u, (0, 1, 3)) - ref)) < 1e-12
    assert np.max(np.abs(target(w, u, (0, 1, 3), "add") - u[:, [0, 1, 3]].sum(1))) < 1e-12


def test_product_spectrum_exact():
    N, t = 1024, np.arange(1024)
    X = np.fft.rfft(np.cos(2 * np.pi * 100 * t / N + 0.3) * np.cos(2 * np.pi * 37 * t / N - 0.5)) / N
    assert abs(X[137] - 0.25 * np.exp(-0.2j)) < 1e-12 and abs(X[63] - 0.25 * np.exp(0.8j)) < 1e-12


def test_public_views_hide_ground_truth(cfg):
    w, edges, dev, test, groups = build(cfg, "B3", "dev", 0)
    p = public(dev[0])
    assert set(p) == {"x", "y", "L", "val", "active"}
    q = public(test["heldout"][0], keep_active=False)
    assert "active" not in q and "u" not in q and "yc" not in q and "s" not in q


def test_cmp_recovers_rank_one_rule_on_unseen_pairs(cfg):
    c2 = dict(cfg, signal=dict(cfg["signal"], sx=0.0, sy=0.0))
    w, edges, dev, test, groups = build(c2, "B3", "dev", 1)
    pdev = [public(s) for s in dev]
    H, seen, _ = M.fit_modules(pdev, w.K, w.L)
    m = M.m_cmp(pdev, dict(K=w.K, L=w.L, H=H, seed=w.seed))
    assert all(m.info["ident"][p] for p in groups["heldout"])
    e = M.nrmse_pool([m.predict(public(s, False)) for s in test["heldout"]], [s["y"] for s in test["heldout"]])
    assert e < 1e-3


def test_identifiability_graph_condition():
    r = np.random.default_rng(3)
    E = tree_plus(r, range(8), 3)
    idf = M.identifiable_pairs(8, E)
    assert all(idf.values())
    B = bipartite_graph(r, [0, 1, 2, 3], [4, 5, 6, 7], 10)
    idf = M.identifiable_pairs(8, B)
    assert not any(idf[p] for p in all_pairs(8) if (p[0] < 4) == (p[1] < 4))
    assert all(idf[p] for p in all_pairs(8) if (p[0] < 4) != (p[1] < 4))
    assert not any(M.identifiable_pairs(8, []).values())


def test_rank1_restarts_escape_wrong_sign_pattern():
    r = np.random.default_rng(0)
    E = tree_plus(r, range(8), 3)
    c = r.choice([-1, 1], 8) * r.uniform(0.5, 1.5, 8)
    gam = {e: 0.7 * c[e[0]] * c[e[1]] for e in E}
    v, s, loss = M.rank1(gam, 8)
    assert loss < 1e-8


def test_validation_window_must_be_long_enough():
    with pytest.raises(ValueError):
        M.check_window([dict(y=np.zeros(20))])
    assert M.check_window([dict(y=np.zeros(200))]) == 200


def test_global_mixer_generalizes_a_shared_rule(cfg):
    w, edges, dev, test, groups = build(cfg, "B2", "dev", 0)
    pdev = [public(s) for s in dev]
    H, seen, _ = M.fit_modules(pdev, w.K, w.L)
    m = M.m_pmix(pdev, dict(K=w.K, L=w.L, H=H, seed=w.seed), 0.1)
    e = M.nrmse_pool([m.predict(public(s, False)) for s in test["disjoint"]], [s["y"] for s in test["disjoint"]])
    assert m.info["mixers"] >= 1 and e < 0.15


def test_per_pair_features_cannot_reach_unseen_pairs(cfg):
    w, edges, dev, test, groups = build(cfg, "B2", "dev", 0)
    pdev = [public(s) for s in dev]
    H, seen, _ = M.fit_modules(pdev, w.K, w.L)
    ctx = dict(K=w.K, L=w.L, H=H, seed=w.seed)
    e_sps = M.nrmse_pool([M.m_sps(pdev, ctx, 0.01).predict(public(s, False)) for s in test["disjoint"]], [s["y"] for s in test["disjoint"]])
    e_add = M.nrmse_pool([M.m_add(pdev, ctx).predict(public(s, False)) for s in test["disjoint"]], [s["y"] for s in test["disjoint"]])
    assert abs(e_sps - e_add) < 0.02


def test_selection_oracle_and_sparse_find_true_pairs(cfg):
    import run_d
    w, true, dev, fitd, vald, test, st = run_d.build_d(cfg, "dev", 8, 0)
    pdev = [public(s) for s in dev]
    H, seen, sig2 = M.fit_modules(pdev, 8, w.L)
    pf, pv = [public(s) for s in fitd], [public(s) for s in vald]
    sel, L, _ = S.run_policy("ORACLE", None, H, pf, pv, 8, 8, w.seed, true)
    assert sorted((a, b) for _, a, b in sel) == sorted(true)
    sel, L, _ = S.run_policy("SPARSE", 0.01, H, pf, pv, 8, 8, w.seed, true)
    assert set(true) <= {(a, b) for t, a, b in sel if t == "p"} and L["generated"] == len(S.cand_names(8))


def test_reproducible_worlds(cfg):
    a = build(cfg, "B3", "dev", 2)
    b = build(cfg, "B3", "dev", 2)
    assert np.array_equal(a[2][5]["x"], b[2][5]["x"]) and a[1] == b[1]
