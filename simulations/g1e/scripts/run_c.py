"""Experiment C — does a composite capability persist after the teaching signal is removed?

Structural (B3-type) worlds with K = 9 components; component 8 is acquired separately, after disconnection.
Persistent learned parameters (STORE), fading physical-style traces (FADE), temporary state synchronization (SYNC)
and a fixed architectural prior (PRIOR) are kept apart. Interference and unlearning use explicit modular storage,
fine-tuning, replay and regularization of the same rank-one interaction model.
"""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, write_csv  # noqa: E402
from core import models as M  # noqa: E402
from core.signals import all_pairs, make_world, scene, tree_plus  # noqa: E402
from core.worlds import SPLIT, public, rng_for  # noqa: E402

K0 = 8          # components acquired before disconnection
KN = 9          # including the separately acquired component 8


def stats_from(scenes, H):
    gam, den = M.pair_stats([public(s) for s in scenes], H, KN)
    num = {e: gam[e] * den[e] for e in gam}
    return num, den


def cmp_from_stats(H, num, den, prior=None, rho=0.0):
    gam = {e: num[e] / den[e] for e in num if den[e] > 0}
    dm = np.mean([den[e] for e in gam]) if gam else 1.0
    wts = {e: den[e] / dm for e in gam}              # evidence weight of each edge (discounting acts here)
    v, s, _ = M.rank1(gam, KN, prior=prior, rho=rho, weights=wts)
    seen = np.zeros(KN, bool)
    for e in gam:
        seen[list(e)] = True
    if seen.any():
        v[~seen] = np.mean(v[seen])
    return M.CMPModel(H, v, s)


def nr(model_pred, scs):
    return M.nrmse_pool([model_pred(public(s, False)) for s in scs], [s["y"] for s in scs])


def evaluate(cfg, split, idx, sel):
    C = cfg["C"]
    floor = cfg["task"]["floor"]
    rng = rng_for(cfg, 3, SPLIT[split], idx)
    w = make_world(rng, cfg, KN, rule="pair", cmode="random")
    dv = cfg["dev"]
    singles = [dict(scene(w, (k,), rng), val=r == dv["n_single"] - 1) for k in range(K0) for r in range(dv["n_single"])]
    edges = tree_plus(rng, range(K0), 3)
    pairs = [dict(scene(w, e, rng), val=r == dv["n_pair"] - 1) for e in edges for r in range(dv["n_pair"])]
    dev = singles + pairs
    trng = rng_for(cfg, 3, SPLIT[split], idx, 7)
    held = [p for p in all_pairs(K0) if p not in edges]

    def T(ps, n=2, **kw):
        return [scene(w, p, trng, **kw) for p in ps for _ in range(n)]
    tests = dict(familiar=T(edges, 1), heldout=T(held, 1), single=T([(k,) for k in range(K0)], 1),
                 amp2=T(held, 1, amp=2.0), freq110=T(held, 1, fscale=1.1), env_fast4=T(held, 1, env_speed=4.0),
                 time_stretch=T(held, 1, fscale=0.8, env_speed=0.8))
    pdev = [public(s) for s in dev]
    H8, _, _ = M.fit_modules(pdev, K0, w.L)
    H = np.zeros((KN, w.L))
    H[:K0] = H8
    ctx = dict(K=KN, L=w.L, H=H, seed=w.seed)
    rows = []

    def add(arm, test, val, **kw):
        rows.append(dict(world=idx, arm=arm, test=test, nrmse=val, **kw))
    # ---- acquisition
    cmp = M.m_cmp(pdev, ctx)
    poly = M.m_poly(pdev, ctx, sel["POLY"])
    pmix = M.m_pmix(pdev, dict(ctx, K=KN), sel["PMIX"])
    addm = M.m_add(pdev, ctx)
    acq = dict(component=nr(addm.predict, tests["single"]))
    for nm, mdl in (("CMP", cmp), ("POLY", poly), ("PMIX", pmix)):
        acq[nm] = nr(mdl.predict, tests["familiar"])
    for k, v in acq.items():
        add("acquisition", k, v, acq_ok=bool(v <= floor))
    Q = C["Q"]
    # ---- after disconnection: persistent stores, fading traces, synchronization, fixed prior
    cm = M.m_cmp(pdev, ctx, "raw")

    def cmp_scaled(fac):
        return lambda s: (lambda a, p, t: a + fac * cm.s * p)(*cm.parts(s))
    arms = {"STORE_CMP": (cmp.predict, acq["CMP"]), "STORE_POLY": (poly.predict, acq["POLY"]), "STORE_PMIX": (pmix.predict, acq["PMIX"])}
    for tau in C["fade_tau"]:
        fac = float(np.exp(-Q / tau))
        arms[f"FADE_CMP_{tau}"] = (cmp_scaled(fac), acq["CMP"])
        if pmix.info.get("mixers", 0):
            def pf(s, fac=fac):
                base = addm.predict(s)
                return base + fac * (pmix.predict(s) - base)
            arms[f"FADE_PMIX_{tau}"] = (pf, acq["PMIX"])
    arms["PRIOR"] = (lambda s: (lambda a, p, t: a + 0.5 * p)(*M.CMPModel(H, np.ones(KN), 1.0).parts(s)), np.nan)
    arms["ADD"] = (addm.predict, np.nan)
    for arm, (pred, a0) in arms.items():
        for tname, scs in tests.items():
            add(arm, tname, nr(pred, scs), acq_ok=bool(a0 <= floor) if a0 == a0 else None)
    # temporary synchronization: residual of the live teacher, one step late; nothing persists after removal
    for tname in ("familiar", "heldout"):
        e_c, e_d = [], []
        for s in tests[tname]:
            base = addm.predict(public(s, False))
            r = s["y"] - base
            e_c.append(base[1:] + r[:-1] - s["y"][1:])
            e_d.append(base - s["y"])
        yy = np.concatenate([s["y"] for s in tests[tname]])
        add("SYNC_connected", tname, float(np.sqrt(np.mean(np.concatenate(e_c) ** 2) / np.var(yy))))
        add("SYNC_disconnected", tname, float(np.sqrt(np.mean(np.concatenate(e_d) ** 2) / np.var(yy))))
    # ---- reuse with a separately acquired component (8): singles only, then one supervised pair scene
    s8 = [public(dict(scene(w, (8,), rng), val=False)) for _ in range(dv["n_single"])]
    H9, _, _ = M.fit_modules(s8, KN, w.L)
    H[8] = H9[8]
    j0 = int(rng.integers(0, K0))
    one = [scene(w, (j0, 8), rng)]
    reuse_ps = [(j, 8) for j in range(K0) if j != j0]
    rt = T(reuse_ps, 1)
    num, den = stats_from(pairs, H)
    c0 = cmp_from_stats(H, num, den)
    add("CMP", "reuse0", nr(c0.predict, rt))
    n1, d1 = stats_from(pairs + one, H)
    add("CMP", "reuse1", nr(cmp_from_stats(H, n1, d1).predict, rt))
    poly9 = M.m_poly(pdev + [public(dict(s, val=False)) for s in s8] + [public(dict(one[0], val=False))], dict(ctx, H=H), sel["POLY"])
    add("POLY", "reuse1", nr(poly9.predict, rt))
    add("ADD", "reuse", nr(lambda s: M.uhat(H, s).sum(1), rt))
    # ---- interference: a second context with a different rule on the same components
    wB = make_world(rng, cfg, KN, rule="pair", cmode="random")
    wB.f, wB.h, wB.lam = w.f, w.h, w.lam
    wB.c = w.c.copy()
    wB.c[:4] *= -1                                        # context B: the rule changes sign for half the components
    eB = tree_plus(rng, range(K0), 3)
    pB = [scene(wB, e, rng) for e in eB for _ in range(dv["n_pair"])]
    heldA = held
    heldB = [p for p in all_pairs(K0) if p not in eB]
    tA, tB = T(heldA, 1), [scene(wB, p, trng) for p in heldB]
    vA = cmp_from_stats(H, num, den)
    add("SEQ_before", "ctxA", nr(vA.predict, tA))
    nB, dB = stats_from(pB, H)
    gB = {e: nB[e] / dB[e] for e in nB}
    strategies = {}
    strategies["FT"] = cmp_from_stats(H, nB, dB, prior=vA.v, rho=0.0)
    strategies["REG"] = cmp_from_stats(H, nB, dB, prior=vA.v, rho=1.0)   # L2 toward context-A values, one neighbour-equivalent
    nR, dR = dict(nB), dict(dB)
    for e in num:
        nR[e] = nR.get(e, 0.0) + num[e]
        dR[e] = dR.get(e, 0.0) + den[e]
    strategies["REPLAY"] = cmp_from_stats(H, nR, dR)
    for nm, mdl in strategies.items():
        add(f"SEQ_{nm}", "ctxA", nr(mdl.predict, tA))
        add(f"SEQ_{nm}", "ctxB", nr(mdl.predict, tB))
    add("SEQ_MOD", "ctxA", nr(vA.predict, tA), storage=2 * KN)
    add("SEQ_MOD", "ctxB", nr(cmp_from_stats(H, nB, dB).predict, tB), storage=2 * KN)
    # ---- unlearning: the interaction reverses sign; supervision resumes one familiar-pair scene at a time
    wR = make_world(rng, cfg, KN, rule="pair", cmode="random")
    wR.f, wR.h, wR.c, wR.lam = w.f, w.h, w.c, -w.lam
    stream = [scene(wR, edges[int(rng.integers(len(edges)))], rng) for _ in range(8)]
    tR = [scene(wR, p, trng) for p in held]
    for n in (0, 1, 2, 4, 8):
        nn, dn = stats_from(stream[:n], H) if n else ({}, {})
        # HARD: old and new evidence pooled with equal weight (the inherited interaction acts as a fixed constraint)
        nh, dh = dict(num), dict(den)
        for e in nn:
            nh[e] = nh.get(e, 0.0) + nn[e]
            dh[e] = dh.get(e, 0.0) + dn[e]
        add("UNL_HARD", f"n{n}", nr(cmp_from_stats(H, nh, dh).predict, tR))
        # REVISE: inherited evidence kept as a revisable prior, discounted to 10 % once new evidence arrives
        nv_, dv_ = ({e: 0.1 * num[e] for e in num}, {e: 0.1 * den[e] for e in den}) if n else (dict(num), dict(den))
        for e in nn:
            nv_[e] = nv_.get(e, 0.0) + nn[e]
            dv_[e] = dv_.get(e, 0.0) + dn[e]
        add("UNL_REVISE", f"n{n}", nr(cmp_from_stats(H, nv_, dv_).predict, tR))
        # FT: new evidence replaces old for the edges it touches
        nf, df = dict(num), dict(den)
        nf.update(nn)
        df.update(dn)
        add("UNL_FT", f"n{n}", nr(cmp_from_stats(H, nf, df).predict, tR))
        # RESET: a residual check on the new scenes (old model worse than the additive model) discards the inherited
        # interaction evidence entirely; otherwise behave like HARD
        alarm = n > 0 and nr(vA.predict, stream[:n]) > nr(lambda q: M.uhat(H, q).sum(1), stream[:n])
        mdl = cmp_from_stats(H, nn, dn) if alarm else cmp_from_stats(H, nh, dh)
        add("UNL_RESET", f"n{n}", nr(mdl.predict, tR), alarm=bool(alarm))
    add("UNL_ORACLE_RULE", "n0", M.nrmse_pool([s["yc"] for s in tR], [s["y"] for s in tR]))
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
    split, n = ("dev", 3) if a.quick else ("eval", cfg["C"]["eval_worlds"])
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, [(cfg, split, i, sel) for i in range(n)]) for r in rr]
    write_csv(f"{a.out}/C/eval.csv", rows)
    arms = list(dict.fromkeys(r["arm"] for r in rows))
    for arm in arms:
        tt = list(dict.fromkeys(r["test"] for r in rows if r["arm"] == arm))
        print(arm, {t: round(float(np.median([r["nrmse"] for r in rows if r["arm"] == arm and r["test"] == t])), 3) for t in tt})


if __name__ == "__main__":
    main()
