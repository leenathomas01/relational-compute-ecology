#!/usr/bin/env python3
"""G1C Experiment E: sensitivity to non-idealities and size scaling (resource accounting is tabulated from B).

Sensitivity (n = 20, exact optima; families sk, torus and gauss = Gaussian SK, where coupling precision matters):
precision (bits), constant phase noise, natural-frequency mismatch, independent coupling mismatch (which breaks
reciprocity unintentionally), frequency drift, and bounded strengths (ceilings on the SHIL strength K and on the
exploration strength a). Settings and thresholds are those tuned in B/C on ideal dynamics (no re-tuning). SA is
run on the quantized couplings and evaluated on the true ones (precision only; the other non-idealities are analog).
Scaling: all B methods at n = 12 ... 64. Beyond n = 20 success is measured against a labelled best-known value
(the minimum of a 10x-budget SA reference and every method's result on that instance).

    python g1c/scripts/run_e.py --out g1c/results
"""

from __future__ import annotations

import argparse
import copy
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, write_csv
from run_b import inst_row, theta0

from core import discrete as X
from core import dynamics as D
from core import methods as M
from core import problems as P

CONDS = {"base": {}, "bits3": dict(bits=3), "bits4": dict(bits=4), "bits6": dict(bits=6),
         "noise0.02": dict(noise_sd=0.02), "noise0.05": dict(noise_sd=0.05), "noise0.1": dict(noise_sd=0.1), "noise0.2": dict(noise_sd=0.2),
         "omega0.01": dict(omega_sd=0.01), "omega0.03": dict(omega_sd=0.03), "omega0.1": dict(omega_sd=0.1),
         "mismatch0.05": dict(coupling_mismatch=0.05), "mismatch0.1": dict(coupling_mismatch=0.1),
         "mismatch0.2": dict(coupling_mismatch=0.2), "mismatch0.4": dict(coupling_mismatch=0.4),
         "drift0.003": dict(drift_sd=0.003), "drift0.01": dict(drift_sd=0.01), "drift0.03": dict(drift_sd=0.03),
         "ceilK0.03": dict(ceil_K=0.03), "ceil_a0.5": dict(ceil_a=0.5)}
SENS_METHODS = ("R0", "R2", "N3", "L", "SA")
SENS_FAMS = ("sk", "torus", "gauss")


def quantized(inst, bits):
    q = copy.copy(inst)
    m = np.abs(inst.J_raw).max()
    lv = 2 ** (bits - 1) - 1
    q.J_raw = np.round(inst.J_raw / m * lv) / lv * m
    return q


def sens_job(args):
    meth, prm, cond, fam, idxs = args
    cfg = load()
    c = dict(CONDS[cond])
    out = []
    for i in idxs:
        inst = P.make(cfg, "eval", fam, 20, i)
        th = theta0(inst, cfg["protocol"]["runs"])
        if meth == "SA":
            if cond != "base" and "bits" not in c:
                continue
            I2 = quantized(inst, c["bits"]) if "bits" in c else inst
            o = X.sa(I2, P.decode(th), M.budget(inst, cfg), prm["T0"], prm["T1"], 4000 + i)
            H = inst.H(o["ret_s"])
            ok = np.abs(H - inst.E_star) < 1e-9
            out.append(dict(method=meth, cond=cond, fam=fam, inst=i, p=float(ok.mean()), p_final=np.nan,
                            nonstationary=np.nan, unlocked=np.nan))
            continue
        p2 = dict(prm)
        if "ceil_K" in c:
            p2["K_max"] = min(p2["K_max"], c.pop("ceil_K"))
        if "ceil_a" in c:
            p2["a"] = min(p2.get("a", 0.0), c.pop("ceil_a"))
        phys = D.Physics(**c)
        o = D.run(inst, th, M.spec(meth, p2), cfg, 4000 + i, phys=phys)
        out.append(dict(method=meth, cond=cond, fam=fam, inst=i, p=float(o["ok"].mean()), p_final=float(o["fin_ok"].mean()),
                        nonstationary=float((o["speed"] > cfg["dynamics"]["stationary"]).mean()),
                        unlocked=float(o["unlocked"].mean()), drift=float((o["drift"] > cfg["dynamics"]["stationary"]).mean())))
        c = dict(CONDS[cond])
    return out


def scale_job(args):
    fam, n, i, sel = args
    cfg = load()
    inst = P.make(cfg, "eval" if n <= 20 else "scale", fam, n, i, solve=n <= 20)
    th = theta0(inst, cfg["protocol"]["runs"])
    ref_note = "exact"
    if inst.E_star is None:
        ref = X.sa(inst, P.decode(th), 10 * M.budget(inst, cfg), sel["SA"]["prm"]["T0"], sel["SA"]["prm"]["T1"], 9000 + i)
        inst.E_star = float(ref["ret_H"].min())
        inst.best_known = True
        ref_note = "best-known"
    outs = {}
    for m in list(M.OSC_B) + list(M.DISC_B):
        outs[m] = M.run_method(m, sel[m]["prm"], inst, th, cfg, seed=5000 + i)
    if inst.best_known:  # the reference is the best value seen by anyone (labelled best-known)
        inst.E_star = min(inst.E_star, min(float(o["ret_H"].min()) for o in outs.values()))
        for o in outs.values():
            o["ok"] = np.abs(o["ret_H"] - inst.E_star) < 1e-9
            o["fin_ok"] = np.abs(o["fin_H"] - inst.E_star) < 1e-9
    rows = []
    for m, o in outs.items():
        r = inst_row(m, sel[m]["setting"], sel[m]["prm"], inst, o, cfg, M.budget(inst, cfg))
        r["reference"] = ref_note
        rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1c/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    csel = load_json(f"{a.out}/C/selected.json")
    prm = {m: sel[m]["prm"] for m in ("R0", "R2", "N3", "SA")}
    prm["L"] = csel["L"]["prm"]
    ni = 2 if a.quick else 8
    jobs = [(m, prm[m], c, f, list(range(ni))) for c in CONDS for m in SENS_METHODS for f in SENS_FAMS]
    sizes = [12, 16, 20, 32, 48, 64]
    nsc = 2 if a.quick else 8
    sjobs = [(f, n, i, sel) for n in sizes[::-1] for f in P.FAMILIES for i in range(nsc)]
    with Pool(nproc()) as pool:
        sens = [r for x in pool.map(sens_job, jobs, chunksize=1) for r in x]
        sc = [r for x in pool.map(scale_job, sjobs, chunksize=1) for r in x]
    write_csv(f"{a.out}/E/sensitivity.csv", sens)
    write_csv(f"{a.out}/E/scaling.csv", sc)
    print(len(sens), len(sc))


if __name__ == "__main__":
    main()
