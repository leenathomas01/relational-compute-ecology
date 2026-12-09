"""Experiment E — composition depth, limits and economics.

Worlds of depth 1 (additive), 2 (+ rank-one pair rule) and 3 (+ shared triple rule), plus a wide depth-1 control with
as many target terms as a depth-3 triple (7). Held-out test combinations are triples never seen in development, each
containing at least one component that never appeared in a training triple.
"""
import argparse
import os
import sys
from itertools import combinations
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, write_csv  # noqa: E402
from core import models as M  # noqa: E402
from core.signals import make_world, scene, tree_plus  # noqa: E402
from core.worlds import SPLIT, public, rng_for  # noqa: E402

RULE = {1: "add", 2: "pair", 3: "triple"}
CELLS = [(1, "nominal"), (2, "nominal"), (3, "nominal"), (1, "few"), (2, "few"), (3, "few"), (2, "inherit"), (3, "inherit"), ("wide", "nominal")]
E_METHODS = ["ADD", "CMP_HARD", "CMP_REV", "DIRECT", "MNL", "LIB"]
TESTS = ["nominal", "noise", "calib", "timescale", "shift", "unfamiliar_rule", "familiar"]
RHO = 1e-3   # strength of the revisable prior toward inherited / stage-wise values (declared, not tuned)


def tri_feats(U):
    K = U.shape[1]
    return np.column_stack([U[:, i] * U[:, j] * U[:, k] for i, j, k in combinations(range(K), 3)])


def m_direct(dev, ctx, a):
    """Direct conventional training: every term up to degree 3 gets its own coefficient (ridge)."""
    H = ctx["H"]

    def F(s):
        U = M.uhat(H, s)
        return np.c_[U, M.poly_feats(U), tri_feats(U), np.ones(len(U))]
    X = np.concatenate([F(s) for s in dev])
    y = np.concatenate([s["y"] for s in dev])
    w = M.ridge(X, y, a)
    return M.Model("DIRECT", lambda s: F(s) @ w, dict(params=w.size, ops=M.lstsq_ops(len(y), w.size)))


def cmp_rev(dev, ctx, base):
    """Revisable composition: gains on inherited modules, pair attributes and triple coefficient refined jointly on all
    development data by Gauss–Newton with an L2 prior toward the stage-wise (inherited) values."""
    K = ctx["K"]
    th0 = np.r_[np.ones(K), base.v, base.mu]
    U = [M.uhat(ctx["H"], s) for s in dev]
    y = np.concatenate([s["y"] for s in dev])

    def f(th):
        mdl = M.CMPModel(ctx["H"], th[K:2 * K], base.s, th[-1], th[:K])
        out = []
        for u in U:
            Ug = u * mdl.g
            q = Ug @ mdl.v
            pair = 0.5 * (q ** 2 - (Ug ** 2) @ (mdl.v ** 2))
            W = Ug * mdl.v
            p1, p2, p3 = W.sum(1), (W ** 2).sum(1), (W ** 3).sum(1)
            out.append(Ug.sum(1) + mdl.s * pair + mdl.mu * (p1 ** 3 - 3 * p1 * p2 + 2 * p3) / 6)
        return np.concatenate(out)
    th = th0.copy()
    n = len(y)
    for _ in range(8):
        r = y - f(th)
        J = np.column_stack([(f(th + 1e-5 * e) - f(th - 1e-5 * e)) / 2e-5 for e in np.eye(len(th))])
        A = J.T @ J / n + RHO * np.eye(len(th))
        b = J.T @ r / n - RHO * (th - th0)
        th = th + np.linalg.solve(A, b)
    mdl = M.CMPModel(ctx["H"], th[K:2 * K], base.s, th[-1], th[:K])
    return M.Model("CMP_REV", mdl.predict, dict(params=len(th), ops=8 * (len(th) + 1) * n * K * 6))


def m_lib(dev, ctx, sel):
    """Shared model library: stored law forms, one selected by validation error (then refitted on all data)."""
    fit, val = M.split(dev)
    M.check_window(val)
    H, K = ctx["H"], ctx["K"]

    def forms(d):
        base = M.m_cmp(d, ctx, "raw")
        out = {"additive": M.m_add(d, ctx).predict}
        one = M.CMPModel(H, np.full(K, np.sqrt(abs(np.mean([base.s * base.v[i] * base.v[j] for i, j in combinations(range(K), 2)])) + 1e-12)), base.s)
        out["shared_pair"] = lambda s, m=one: (lambda a, p, t: a + m.s * p)(*m.parts(s))
        out["rank1_pair"] = lambda s, m=base: (lambda a, p, t: a + m.s * p)(*m.parts(s))
        out["rank1_pair_triple"] = base.predict
        out["per_pair"] = M.m_poly(d, ctx, sel["POLY"]).predict
        return out
    fv = forms(fit)
    sc = {k: M.nrmse_pool([p(s) for s in val], [s["y"] for s in val]) for k, p in fv.items()}
    if not all(np.isfinite(list(sc.values()))):
        raise ValueError("non-finite library validation error")
    best = min(sc, key=sc.get)
    n = sum(len(s["y"]) for s in dev)
    fit_ops = 2 * (M.m_cmp(dev, ctx).info["ops"] + M.m_poly(dev, ctx, sel["POLY"]).info["ops"]) + 5 * n * K * K
    law = dict(additive=0, shared_pair=1, rank1_pair=K, rank1_pair_triple=K + 1, per_pair=K * (K + 1) // 2 + K + 1)[best]
    return M.Model("LIB", forms(dev)[best], dict(params=law, law_params=law, library_forms=5, choice=best, ops=fit_ops))


def build_e(cfg, depth, cur, split, idx):
    rng = rng_for(cfg, 5, SPLIT[split], {1: 1, 2: 2, 3: 3, "wide": 4}[depth], {"nominal": 0, "few": 1, "inherit": 2}[cur], idx)
    K = cfg["E"]["K"]
    rule = RULE.get(depth, "add")
    w = make_world(rng, cfg, K, rule=rule, cmode="random", mu=float(rng.choice([-1, 1]) * rng.uniform(0.5, 1.0)))
    dv = cfg["dev"]
    ns = 2 if cur == "few" else dv["n_single"]
    dev = []
    for k in range(K):
        if cur == "inherit" and k == 0:
            continue                                         # component 0's relationship is inherited, not learned
        for r in range(ns):
            dev.append(dict(scene(w, (k,), rng), val=r == ns - 1))
    edges = tree_plus(rng, range(K), 3)
    for e in edges:
        for r in range(dv["n_pair"]):
            dev.append(dict(scene(w, e, rng), val=r == dv["n_pair"] - 1))
    tri_train = [t for t in combinations(range(5), 3)]
    tri_train = [tri_train[k] for k in rng.choice(len(tri_train), 4, replace=False)]
    for t in tri_train:
        for r in range(dv["n_pair"]):
            dev.append(dict(scene(w, t, rng), val=r == dv["n_pair"] - 1))
    held = [t for t in combinations(range(K), 3) if t not in tri_train and max(t) >= 5]
    trng = rng_for(cfg, 5, SPLIT[split], 99, idx)
    hs = [held[k] for k in trng.choice(len(held), 12, replace=False)]
    if cur == "inherit":
        hs = [t for t in held if 0 in t][:12]
    if depth == "wide":
        hs = [tuple(sorted(trng.choice(K, 7, replace=False))) for _ in range(12)]
    gains = [trng.uniform(0.85, 1.15, K) for _ in hs]
    tests = dict(nominal=[scene(w, t, trng) for t in hs],
                 noise=[scene(w, t, trng, sx=0.05) for t in hs],
                 calib=[scene(w, t, trng, gain=g) for t, g in zip(hs, gains)],
                 timescale=[scene(w, t, trng, fscale=0.8, env_speed=0.8) for t in hs],
                 shift=[scene(w, t, trng, amp=2.0) for t in hs],
                 unfamiliar_rule=[scene(w, t, trng, rule="sq") for t in hs] if depth != "wide" else [],
                 familiar=[scene(w, t, trng) for t in tri_train] if depth != "wide" else [])
    return w, dev, tests


def evaluate(cfg, depth, cur, split, idx, sel):
    w, dev, tests = build_e(cfg, depth, cur, split, idx)
    pdev = [public(s) for s in dev]
    H, seen, _ = M.fit_modules(pdev, w.K, w.L)
    if cur == "inherit":
        H[0] = 0.6 * w.h[0]                                  # an incorrect inherited relationship (gain error)
    ctx = dict(K=w.K, L=w.L, H=H, seed=w.seed)
    base = M.m_cmp(pdev, ctx, "raw")
    cinfo = M.m_cmp(pdev, ctx).info
    models = {"ADD": M.m_add(pdev, ctx), "CMP_HARD": M.Model("CMP_HARD", base.predict, dict(params=w.K + 1, ops=cinfo["ops"])),
              "CMP_REV": cmp_rev(pdev, ctx, base), "DIRECT": m_direct(pdev, ctx, sel["POLY"]),
              "MNL": M.m_mnl(pdev, ctx, sel["MNL"]), "LIB": m_lib(pdev, ctx, sel)}
    ncomp = sum(1 for s in dev if len(s["active"]) > 1)
    K = w.K
    law = dict(ADD=0, CMP_HARD=K + 1, CMP_REV=2 * K + 1, DIRECT=models["DIRECT"].info["params"] - K - 1,
               MNL=models["MNL"].info["params"], LIB=models["LIB"].info["law_params"])   # values that specify the interaction law
    models["CMP_REV"].info["ops"] += cinfo["ops"]
    rows = []
    for t, scs in tests.items():
        if not scs:
            continue
        rows.append(dict(depth=str(depth), cur=cur, world=idx, method="ORACLE", test=t,
                         nrmse=M.nrmse_pool([s["yc"] for s in scs], [s["y"] for s in scs])))
        for m, mdl in models.items():
            rows.append(dict(depth=str(depth), cur=cur, world=idx, method=m, test=t,
                             nrmse=M.nrmse_pool([mdl.predict(public(s, False)) for s in scs], [s["y"] for s in scs]),
                             params=mdl.info.get("params"), law_params=law[m], ops=mdl.info.get("ops"), choice=mdl.info.get("choice"), composite_scenes=ncomp))
    return rows


def _job(a):
    return evaluate(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1e/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    split, n = ("dev", 2) if a.quick else ("eval", cfg["E"]["eval_worlds"])
    jobs = [(cfg, d, c, split, i, sel) for d, c in CELLS for i in range(n)]
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/E/eval.csv", rows)
    for d, c in CELLS:
        for t in TESTS:
            rr = [r for r in rows if r["depth"] == str(d) and r["cur"] == c and r["test"] == t]
            if rr:
                print(d, c, t, {m: round(float(np.median([r["nrmse"] for r in rr if r["method"] == m])), 3) for m in ["ORACLE"] + E_METHODS})


if __name__ == "__main__":
    main()
