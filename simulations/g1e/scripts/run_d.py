"""Experiment D — the interaction discovery tax (sparse true interactions among K simultaneously active modes)."""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, nproc, save_json, write_csv  # noqa: E402
from core import models as M  # noqa: E402
from core import select as S  # noqa: E402
from core.signals import make_world, scene  # noqa: E402
from core.worlds import SPLIT, rng_for  # noqa: E402


def build_d(cfg, split, K, idx):
    D = cfg["D"]
    rng = rng_for(cfg, 4, SPLIT[split], K, idx)
    pairs = M.pair_idx(K)
    true = sorted(pairs[k] for k in rng.choice(len(pairs), D["n_true"], replace=False))
    G = np.zeros((K, K))
    for i, j in true:
        G[i, j] = G[j, i] = rng.choice([-1, 1]) * rng.uniform(0.5, 1.0)
    w = make_world(rng, cfg, K, rule="pair", G=G)
    dev = []
    for k in range(K):
        for r in range(cfg["dev"]["n_single"]):
            dev.append(scene(w, (k,), rng))
    act = tuple(range(K))
    fitd = [scene(w, act, rng) for _ in range(D["n_dev"])]
    vald = [scene(w, act, rng) for _ in range(D["n_val"])]
    trng = rng_for(cfg, 4, SPLIT[split], K, idx, 7)
    test = [scene(w, act, trng) for _ in range(D["n_test"])]
    singles_test = [scene(w, (k,), trng) for k in range(K)]
    return w, true, dev, fitd, vald, test, singles_test


def freq_est(dev, K):
    """Deployable carrier estimate: FFT peak of each component's single scenes."""
    f = np.zeros(K)
    for k in range(K):
        x = np.concatenate([s["x"][:, k] for s in dev if s["active"] == (k,)])
        X = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        fr = np.fft.rfftfreq(len(x))
        f[k] = fr[int(np.argmax(X[1:])) + 1]
    return f


def evaluate(cfg, split, K, idx, pols, prms):
    from core.worlds import public
    w, true, dev, fitd, vald, test, st = build_d(cfg, split, K, idx)
    pdev = [public(s) for s in dev]
    H, seen, sig2 = M.fit_modules(pdev, K, w.L)
    fh = freq_est(pdev, K)
    pf, pv = [public(s) for s in fitd], [public(s) for s in vald]
    yint = np.concatenate([s["yc"] - s["u"].sum(1) for s in test])
    rint = float(np.sqrt(np.mean(yint ** 2)))
    col = S.collisions(w.f, true, K)
    coll_true = float(np.mean([col[p] for p in true]))
    rows = []
    for pol in pols:
        for prm in prms[pol]:
            sel, L, pred = S.run_policy(pol, prm, H, pf, pv, K, cfg["D"]["B_max"], w.seed, true, fhat=fh, sig=np.sqrt(sig2))
            e = np.concatenate([pred(public(s, False)) - s["y"] for s in test])
            es = np.concatenate([pred(public(s, False)) - s["y"] for s in st])
            ys = np.concatenate([s["y"] for s in st])
            pairs_sel = [(a, b) for t, a, b in sel if t == "p"]
            tp = len(set(pairs_sel) & set(true))
            fd = len(pairs_sel) - tp + sum(1 for t, a, b in sel if t == "s")
            fdc = sum(1 for p in pairs_sel if p not in true and col[p])
            # redundancy: selected product features highly correlated with another selected one (development data)
            red = 0
            if len(pairs_sel) > 1:
                U = np.concatenate([M.uhat(H, s) for s in pf])
                F = np.column_stack([U[:, a] * U[:, b] for a, b in pairs_sel])
                Cm = np.corrcoef(F.T)
                np.fill_diagonal(Cm, 0)
                red = int(np.sum(np.max(np.abs(Cm), 1) > 0.9))
            rows.append(dict(K=K, world=idx, policy=pol, setting=prm, nrmse_int=float(np.sqrt(np.mean(e ** 2))) / rint,
                             single_nrmse=float(np.sqrt(np.mean(es ** 2) / np.var(ys))), tp=tp, fd=fd, fd_collision=fdc, miss=len(true) - tp,
                             redundant=red, n_sel=len(sel), coll_true=coll_true, n_cand=len(S.cand_names(K)), **{f"L_{k}": v for k, v in L.items()}))
    rows.append(dict(K=K, world=idx, policy="NOISE", setting="", nrmse_int=w.sy / rint, coll_true=coll_true))
    return rows


def _job(a):
    return evaluate(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1e/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    D = cfg["D"]
    tsplit, esplit = ("dev", "dev") if a.quick else ("tune", "eval")
    nt, ne = (2, 3) if a.quick else (D["tune_worlds"], D["eval_worlds"])
    tun = [p for p in S.POLICIES if len(S.SETTINGS[p]) > 1]
    jobs = [(cfg, tsplit, K, i, tun, S.SETTINGS) for K in (8, 16) for i in range(nt)]
    with Pool(nproc()) as p:
        trows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/D/tuning.csv", trows)
    sel = {}
    for pol in S.POLICIES:
        if len(S.SETTINGS[pol]) == 1:
            sel[pol] = S.SETTINGS[pol][0]
            continue
        sc = {s: np.median([r["nrmse_int"] for r in trows if r["policy"] == pol and r["setting"] == s]) for s in S.SETTINGS[pol]}
        sel[pol] = min(sc, key=sc.get)
    save_json(f"{a.out}/D/selected.json", sel)
    print("selected", sel)
    jobs = [(cfg, esplit, K, i, S.POLICIES, {p: [sel[p]] for p in S.POLICIES}) for K in D["K"] for i in range(ne)]
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/D/eval.csv", rows)
    for K in D["K"]:
        rr = [r for r in rows if r["K"] == K]
        print(K, {p: (round(float(np.median([r["nrmse_int"] for r in rr if r["policy"] == p])), 3),
                      round(float(np.mean([r.get("fd", 0) for r in rr if r["policy"] == p])), 1)) for p in S.POLICIES + ["NOISE"]})


if __name__ == "__main__":
    main()
