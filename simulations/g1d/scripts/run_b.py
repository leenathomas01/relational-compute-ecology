#!/usr/bin/env python3
"""G1D Experiment B: what must be transferred?

Tuning (tune pairs, shared condition, N_cal = 20, median NRMSE, <= 4 settings) for RAW, NORM, PHASE, CPT, FULLFT.
Evaluation on fresh pairs for both conditions and every calibration budget.

    python g1d/scripts/run_b.py --out g1d/results
"""

from __future__ import annotations

import argparse
from multiprocessing import Pool

import numpy as np

from common import load, nproc, save_json, write_csv

from core import arx as X
from core import pairs as PR
from core import transfer as TR


def pair_rows(args):
    split, cond, idx, methods, budgets = args
    cfg = load()
    A, B = PR.make_pair(cfg, split, cond, idx)
    rs = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(55, PR.SPLIT[split], PR.CONDS[cond], idx)))
    rep = TR.source_learn(A, rs, cfg["source"]["N_src"])
    cal, test, _ = PR.recipient_data(cfg, B, split, cond, idx, max(budgets))
    yt, ytc, ut = test
    rows = []
    for N in budgets:
        c = (cal[0][:N], cal[1][:N])
        for name, k, prm in methods:
            th, na, nb, L = TR.transfer(name, prm, rep, c, B.dt, rec_true=B, rng=np.random.default_rng(idx))
            e = X.nrmse(th, ytc, ytc, ut, cfg["task"]["h"], na=na, nb=nb)  # clean history: scores dynamics, not state estimation
            rows.append(dict(split=split, cond=cond, pair=idx, N=N, method=name, setting=k, nrmse=e,
                             src=A.kind, rec=B.kind, zeta_A=A.zeta, zeta_B=B.zeta, zeta_hat=rep["zeta"],
                             same_coord=PR.coord_type(A) == PR.coord_type(B), coordA=A.coord, coordB=B.coord,
                             ratio_w=float(B.omega0 / A.omega0), noise_B=B.noise, **{f"L_{k2}": v for k2, v in L.items()}))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1d/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    Np = cfg["task"]["N_primary"]
    tsplit, esplit = ("test", "test") if a.quick else ("tune", "eval")
    nt = 6 if a.quick else cfg["protocol"]["tune_pairs"]
    ne = 8 if a.quick else cfg["protocol"]["eval_pairs"]
    tuned = [m for m in TR.METHODS if len(TR.grid(m)) > 1]
    jobs = [(tsplit, "shared", i, [(m, k, p) for m in tuned for k, p in enumerate(TR.grid(m))], [Np]) for i in range(nt)]
    with Pool(nproc()) as pool:
        tr = [r for x in pool.map(pair_rows, jobs) for r in x]
    sel = {}
    for m in TR.METHODS:
        g = TR.grid(m)
        if len(g) == 1:
            sel[m] = dict(setting=0, prm=g[0])
            continue
        sc = [float(np.median([r["nrmse"] for r in tr if r["method"] == m and r["setting"] == k])) for k in range(len(g))]
        k = int(np.argmin(sc))
        sel[m] = dict(setting=k, prm=g[k], scores=sc)
    save_json(f"{a.out}/B/selected.json", sel)
    write_csv(f"{a.out}/B/tuning.csv", tr)
    meths = [(m, sel[m]["setting"], sel[m]["prm"]) for m in TR.METHODS]
    jobs = [(esplit, c, i, meths, cfg["task"]["N_cal"]) for c in ("shared", "mismatch") for i in range(ne)]
    with Pool(nproc()) as pool:
        ev = [r for x in pool.map(pair_rows, jobs, chunksize=1) for r in x]
    write_csv(f"{a.out}/B/eval.csv", ev)
    for m in TR.METHODS:
        v = [r["nrmse"] for r in ev if r["method"] == m and r["N"] == Np and r["cond"] == "shared"]
        w = [r["nrmse"] for r in ev if r["method"] == m and r["N"] == Np and r["cond"] == "mismatch"]
        print(f"{m:7s} shared {np.median(v):.3f} mismatch {np.median(w):.3f}", sel[m].get("prm"))


if __name__ == "__main__":
    main()
