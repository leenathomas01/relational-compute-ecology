"""Experiment B — does the shadow earn its existence? (also produces the rows used by C, D-4 and F)."""
import argparse
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, save_json, write_csv  # noqa: E402
from core import decide as Dm  # noqa: E402
from core.analysis import MODELS  # noqa: E402

PRM_GRID = dict(react_lam=[1e-3, 1e-2, 1e-1], vc=[0.2, 0.5, 1.0])


def world_rows(cfg, kind, split, idx, prm, exp=2, overrides=None, tag=""):
    t0 = time.time()
    E, Edep, Rdev, Rev = Dm.make_world(cfg, kind, split, idx, exp, overrides)
    T = Dm.train(cfg, E, Rdev, prm)
    rng = Dm.rng_for(cfg, exp, Dm.SPLIT[split], 11, idx)
    dev = Dm.dev_scores(cfg, E, Rdev, T, rng)
    Wv = Dm.voc_fit(dev)
    th = Dm.thresholds(dev, Wv)
    rng_gt = Dm.rng_for(cfg, exp, Dm.SPLIT[split], 12, idx)
    rng_m = Dm.rng_for(cfg, exp, Dm.SPLIT[split], 13, idx)
    rng_r = Dm.rng_for(cfg, exp, Dm.SPLIT[split], 14, idx)
    rows = []
    for k in range(len(Rev["dec"])):
        r = Dm.snapshot(cfg, E, Edep, Rev, k, T, prm, rng_gt, rng_m)
        for m in MODELS:
            r[f"s_VOC_{m}"] = Dm.voc_score(Wv, m, r)
            for b in Dm.BUDGETS:
                r[f"act_{m}_FIXED_{b}"] = int(k % int(round(1 / b)) == 0)
                for p in ("EVENT", "UNC", "RESID"):
                    r[f"act_{m}_{p}_{b}"] = int(r[f"s_{p}"] >= th[(p, b, None)])
                r[f"act_{m}_VOC_{b}"] = int(r[f"s_VOC_{m}"] >= th[("VOC", b, m)])
                r[f"act_{m}_RAND_{b}"] = int(rng_r.random() < b)
            ELm, ELr = r[f"EL{r[f'ch_{m}_od']}"], r[f"EL{r['ch_REACT']}"]
            r[f"act_{m}_ORACLEACT_opt"] = int(ELm < ELr)
        r.update(kind=kind, world=idx, tag=tag)
        rows.append(r)
    ekf_step = {m: 4 * n ** 3 + 10 * n * (n + 1) for m, n in (("FULL", 4), ("ROM", 2))}
    winfo = dict(kind=kind, world=idx, tag=tag, Td=cfg["env"]["Td"], H=E.H, M=cfg["eval"]["M"], ops_FULL=T["full"].ops_fit, ops_ROM=T["rom"].ops_fit,
                 npar_FULL=T["full"].n_par, npar_ROM=T["rom"].n_par, ops_react=len(Rdev["dec"]) * 8 * 8 * 3,
                 ops_voc=float(len(dev) * np.mean([rows[0][f"ops_roll_{m}"] for m in MODELS])), ekf_step_FULL=ekf_step["FULL"], ekf_step_ROM=ekf_step["ROM"],
                 sec=round(time.time() - t0, 1), omega=E.omega, gamma=E.gamma, kappa=E.kappa)
    return rows, winfo


def tune_job(a):
    cfg, kind, idx, lam, vc = a
    E, Edep, Rdev, Rev = Dm.make_world(cfg, kind, "tune", idx)
    T = Dm.train(cfg, E, Rdev, dict(react_lam=lam, vc=vc))
    rng_gt = Dm.rng_for(cfg, 2, 1, 12, idx)
    reg_r, reg_a = [], []
    for k in range(0, len(Rev["dec"]), 2):
        t = int(Rev["dec"][k])
        g = Dm.ground_truth(Edep, Rev["S"][t], Rev["w"][t:], rng_gt, cfg["env"]["M_gt"])
        c = int(np.argmin(T["react"].predict(Rev["y"], t, E.dt)))
        reg_r.append(g["EL"][c] - g["EL"].min())
        if kind == "nl":
            reg_a.append(g["EL"][Dm.analytic_nl(Rev["y"], t, E.dt, vc)] - g["EL"].min())
    return dict(kind=kind, world=idx, react_lam=lam, vc=vc, reg_react=float(np.mean(reg_r)), reg_analytic=float(np.mean(reg_a)) if reg_a else float("nan"))


def _wjob(a):
    return world_rows(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1f/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    ev = cfg["eval"]
    if a.quick:
        cfg["eval"]["n_dec"] = 30
    tsplit = "dev" if a.quick else "tune"
    nt, ne = (2, 3) if a.quick else (ev["tune_worlds"], ev["eval_worlds"])
    jobs = [(cfg, kind, i, lam, vc) for kind in ("lin", "nl") for i in range(nt) for lam in PRM_GRID["react_lam"] for vc in (PRM_GRID["vc"] if kind == "nl" else [0.5])]
    with Pool(nproc()) as p:
        trows = p.map(tune_job, jobs)
    write_csv(f"{a.out}/B/tuning.csv", trows)
    prm = {}
    for kind in ("lin", "nl"):
        rr = [r for r in trows if r["kind"] == kind]
        lam = min(PRM_GRID["react_lam"], key=lambda l: np.median([r["reg_react"] for r in rr if r["react_lam"] == l]))
        vc = min(PRM_GRID["vc"], key=lambda v: np.median([r["reg_analytic"] for r in rr if r["vc"] == v])) if kind == "nl" else 0.5
        prm[kind] = dict(react_lam=lam, vc=vc)
    save_json(f"{a.out}/B/selected.json", prm)
    print("selected", prm)
    split = "dev" if a.quick else "eval"
    jobs = [(cfg, kind, split, i, prm[kind]) for kind in ("lin", "nl") for i in range(ne)]
    with Pool(nproc()) as p:
        res = p.map(_wjob, jobs)
    write_csv(f"{a.out}/B/rows.csv", [r for rr, _ in res for r in rr])
    write_csv(f"{a.out}/B/worlds.csv", [w for _, w in res])
    print("worlds done", sum(w["sec"] for _, w in res))


if __name__ == "__main__":
    main()
