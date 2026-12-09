#!/usr/bin/env python3
"""G1C Experiment B: reciprocity versus exploration versus conventional optimization.

Tuning: <= 6 settings per method on `tune` instances (3 families x 6, n = 20), objective = mean probability that
the returned solution is an exact optimum. Evaluation: fresh `eval` instances (3 families x 20 per size,
n = 12, 16, 20), 64 matched initial conditions per instance, identical per-run budget in coupling interactions.

    python g1c/scripts/run_b.py --out g1c/results
"""

from __future__ import annotations

import argparse
import time
from multiprocessing import Pool

import numpy as np

from common import load, nproc, save_json, write_csv

from core import methods as M
from core import problems as P


def theta0(inst, R, salt=0):
    h = abs(hash((inst.name, salt))) % (2 ** 32)
    return np.random.default_rng(np.random.SeedSequence([20261213, h])).uniform(0, 2 * np.pi, (R, inst.n))


def inst_row(name, setting, prm, inst, o, cfg, B):
    C = o["counters"]
    R = len(o["ret_H"])
    p = float(o["ok"].mean())
    fh = o["first_hit"]
    row = dict(method=name, setting=setting, fam=inst.fam, n=inst.n, inst=inst.name, E_star=inst.E_star, budget=B,
               p=p, p_final=float(o["fin_ok"].mean()), tts99=M.tts99(p, B), tts_visit=M.tts_opt(o["first_hit"], B),
               p_visit=float(np.isfinite(fh).mean()), median_first_hit=float(np.nanmedian(fh)) if np.isfinite(fh).any() else np.nan,
               gap_mean=float(np.mean(o["ret_H"] - inst.E_star)), gap_rel=float(np.mean((o["ret_H"] - inst.E_star) / abs(inst.E_star))))
    for k in ("speed", "drift", "unlocked", "lost", "on_frac"):
        if k in o:
            v = np.asarray(o[k], float)
            row[k if k != "speed" else "nonstationary"] = float((v > cfg["dynamics"]["stationary"]).mean()) if k in ("speed", "drift") else float(v.mean())
    for k, v in C.items():
        row["c_" + k] = float(v) / R
    if "T" in o:
        row["sim_time"] = o["T"]
    return row


def job(args):
    name, setting, prm, split, fam, n, idxs = args
    cfg = load()
    rows = []
    for i in idxs:
        inst = P.make(cfg, split, fam, n, i)
        th = theta0(inst, cfg["protocol"]["runs"])
        o = M.run_method(name, prm, inst, th, cfg, seed=1000 + i)
        rows.append(inst_row(name, setting, prm, inst, o, cfg, M.budget(inst, cfg)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1c/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    t0 = time.time()
    names = list(M.OSC_B) + list(M.DISC_B)
    tsplit = "test" if a.quick else "tune"
    nt = 2 if a.quick else cfg["protocol"]["tune_instances"]
    N0 = cfg["meta"]["base_size"]
    jobs = [(m, k, p, tsplit, f, N0, list(range(nt))) for m in names for k, p in enumerate(M.grid(m)) for f in P.FAMILIES]
    with Pool(nproc()) as pool:
        res = [r for x in pool.map(job, jobs, chunksize=1) for r in x]
    write_csv(f"{a.out}/B/tuning.csv", res)
    sel = {}
    for m in names:
        best = None
        for k, p in enumerate(M.grid(m)):
            rs = [r for r in res if r["method"] == m and r["setting"] == k]
            sc = np.mean([r["p"] for r in rs])
            fh = np.nanmedian([r["median_first_hit"] for r in rs]) if any(np.isfinite(r["median_first_hit"]) for r in rs) else np.inf
            # highest mean success; ties (within 1e-9) broken by the smaller median time-to-target
            if best is None or sc > best[0] + 1e-9 or (abs(sc - best[0]) <= 1e-9 and fh < best[3]):
                best = (sc, k, p, fh)
        sel[m] = dict(setting=best[1], prm=best[2], tune_p=best[0], tune_median_first_hit=best[3])
    save_json(f"{a.out}/B/selected.json", sel)
    esplit = "test" if a.quick else "eval"
    ne = 3 if a.quick else cfg["protocol"]["eval_instances"]
    sizes = cfg["meta"]["exact_sizes"]
    jobs = [(m, sel[m]["setting"], sel[m]["prm"], esplit, f, n, list(range(ne))) for n in sizes[::-1] for m in names for f in P.FAMILIES]
    with Pool(nproc()) as pool:
        ev = [r for x in pool.map(job, jobs, chunksize=1) for r in x]
    write_csv(f"{a.out}/B/eval.csv", ev)
    print({m: (sel[m]["prm"], round(sel[m]["tune_p"], 3)) for m in names}, round(time.time() - t0))


if __name__ == "__main__":
    main()
