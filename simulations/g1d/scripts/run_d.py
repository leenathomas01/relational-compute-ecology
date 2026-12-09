#!/usr/bin/env python3
"""G1D Experiment D: transfer economics beyond the ledgers recorded in B.

(1) Precision: transmitted values quantized to b in {4, 8, 16} bits (uniform over declared field ranges) for LDO,
    CPT (= compressed full ARX model), FULLFT and TOT (the 32-bit floats of B are the reference).
(2) Shared model library (LIB-K): the recipient stores K normalized models (zeta on a uniform grid in [0.02, 0.6]),
    receives nothing, and selects by calibration fit; K in {4, 8, 16, 32}.
Amortization and frontiers are computed in criteria.py from these rows and from B's ledgers.

    python g1d/scripts/run_d.py --out g1d/results
"""

from __future__ import annotations

import argparse
import copy
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, write_csv

from core import arx as X
from core import pairs as PR
from core import transfer as TR

RANGES = dict(zeta=(0.0, 1.0), theta=(-2.5, 2.5), template=(-1.0, 1.0), logw=(-2.0, 8.0))


def q(x, lo, hi, b):
    levels = 2 ** b - 1
    return lo + np.round((np.clip(x, lo, hi) - lo) / (hi - lo) * levels) / levels * (hi - lo)


def quantized(rep, b):
    r = dict(rep)
    r["zeta"] = float(q(rep["zeta"], *RANGES["zeta"], b))
    ys, us = rep["raw"]
    th_std = X.standardize(rep["theta"], np.std(ys), np.std(us))
    r["theta"] = X.unstandardize(q(th_std, *RANGES["theta"], b), np.std(ys), np.std(us))
    r["template"] = q(rep["template"], *RANGES["template"], b)
    r["omega0"] = float(10 ** q(np.log10(rep["omega0"]), *RANGES["logw"], b))
    return r


def lib_fit(y, u, K):
    best = (np.inf, None)
    for z in np.linspace(0.02, 0.6, K):
        res, th, w = TR._search_w(y, u, z)
        if res < best[0]:
            best = (res, th)
    return best[1]


def job(args):
    split, cond, idx, sel, budgets = args
    cfg = load()
    A, B = PR.make_pair(cfg, split, cond, idx)
    rs = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(55, PR.SPLIT[split], PR.CONDS[cond], idx)))
    rep = TR.source_learn(A, rs, cfg["source"]["N_src"])
    cal, test, _ = PR.recipient_data(cfg, B, split, cond, idx, max(cfg["task"]["N_cal"]))  # same draws as B
    _, ytc, ut = test
    h = cfg["task"]["h"]
    rows = []
    for N in budgets:
        c = (cal[0][:N], cal[1][:N])
        for b in (4, 8, 16):
            rq = quantized(rep, b)
            for m in ("LDO", "CPT", "FULLFT", "TOT"):
                th, na, nb, L = TR.transfer(m, sel[m]["prm"], rq, c, B.dt)
                rows.append(dict(cond=cond, pair=idx, N=N, method=f"{m}@{b}b", bits=b, base=m, tx_values=L["tx_values"],
                                 tx_bits=L["tx_values"] * b, nrmse=X.nrmse(th, ytc, ytc, ut, h, na=na, nb=nb)))
        for K in (4, 8, 16, 32):
            th = lib_fit(*c, K)
            rows.append(dict(cond=cond, pair=idx, N=N, method=f"LIB{K}", bits=32, base="LIB", tx_values=0, tx_bits=0,
                             storage=K, nrmse=X.nrmse(th, ytc, ytc, ut, h)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1d/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    split = "test" if a.quick else "eval"
    n = 4 if a.quick else 30
    jobs = [(split, c, i, sel, (12, 20, 40)) for c in ("shared", "mismatch") for i in range(n)]
    with Pool(nproc()) as pool:
        rows = [r for x in pool.map(job, jobs, chunksize=1) for r in x]
    write_csv(f"{a.out}/D/eval.csv", rows)
    for m in sorted(set(r["method"] for r in rows)):
        print(m, np.round(np.median([r["nrmse"] for r in rows if r["method"] == m and r["N"] == 20 and r["cond"] == "shared"]), 3))


if __name__ == "__main__":
    main()
