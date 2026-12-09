#!/usr/bin/env python3
"""G1C Experiment C: can exploration remain local?

Arms (all oscillator dynamics with the K and a of the tuned global adaptive method N3; only the trigger differs):
  G    global objective-triggered (centralized supervision: reads the network's continuous energy)
  L    local frustration-triggered (node compares its phase with its neighbours'; no gathering)
  P    simple periodic (global clock, no feedback)
  RND  random node activations with the activation budget matched to L (no feedback)
  LN   local frustration-triggered phase-noise burst instead of non-reciprocal coupling (is the NR part needed?)
  NONE no exploration
Primary output: the final state (no best-so-far memory, so that a local scheme does not secretly rely on a global
evaluation); G's best-so-far is reported separately. Trigger parameters are tuned on tune instances (<= 3 settings).

    python g1c/scripts/run_c.py --out g1c/results
"""

from __future__ import annotations

import argparse
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, save_json, write_csv
from run_b import theta0

from core import dynamics as D
from core import methods as M
from core import problems as P

ARMS = ("G", "L", "P", "RND", "LN", "NONE")


def run_arm(arm, prm, inst, cfg, seed, R, perturb=0.0):
    th = theta0(inst, R)
    if perturb:
        th = th + perturb * np.random.default_rng(seed + 7).standard_normal(th.shape)
    return D.run(inst, th, M.spec(arm, prm), cfg, seed)


def row(arm, k, prm, inst, o, o2, cfg):
    C = o["counters"]
    R = len(o["fin_H"])
    T = o["T"]
    st = C.get("starts", 0.0)
    r = dict(arm=arm, setting=k, fam=inst.fam, n=inst.n, inst=inst.name,
             p_final=float(o["fin_ok"].mean()), p_ret=float(o["ok"].mean()), p_visit=float(o["hit"].mean()),
             lost=float(o["lost"].mean()), nonstationary=float((o["speed"] > cfg["dynamics"]["stationary"]).mean()),
             unlocked=float(o["unlocked"].mean()), on_frac=float(np.mean(o["on_frac"])),
             switches_per_node_100t=float(C["switches"] / R / (inst.n if arm in ("L", "RND", "LN") else 1) / T * 100),
             starts=st / R, enrich=(C.get("starts_misaligned", 0) / st) / max(C.get("base_misaligned", 0) / st, 1e-9) if st else np.nan,
             frac_starts_aligned=1 - C.get("starts_misaligned", 0) / st if st else np.nan,
             gap_final=float(np.mean(o["fin_H"] - inst.E_star)),
             monitor_values=C["monitor_values"] / R, local_monitor=C["local_monitor"] / R, obj_evals=C["obj_evals"] / R,
             interactions=C["interactions"] / R)
    if o2 is not None:
        same = np.all(o["fin_s"] * o["fin_s"][:, :1] == o2["fin_s"] * o2["fin_s"][:, :1], 1)
        r["init_sensitivity"] = float(1 - same.mean())
    return r


def job(args):
    arm, k, prm, split, fam, n, idxs, sens = args
    cfg = load()
    out = []
    R = cfg["protocol"]["runs"]
    for i in idxs:
        inst = P.make(cfg, split, fam, n, i)
        o = run_arm(arm, prm, inst, cfg, 2000 + i, R)
        o2 = run_arm(arm, prm, inst, cfg, 2000 + i, R, perturb=1e-6) if sens else None
        out.append(row(arm, k, prm, inst, o, o2, cfg))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1c/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    base = dict(K_max=sel["N3"]["prm"]["K_max"], a=sel["N3"]["prm"]["a"])
    tsplit = "test" if a.quick else "tune"
    nt = 2 if a.quick else cfg["protocol"]["tune_instances"]
    N0 = cfg["meta"]["base_size"]
    # ---- tune L, P, LN on final-state success
    chosen = {}
    with Pool(nproc()) as pool:
        for arm in ("L", "P"):
            g = M.c_grid(arm, base)
            res = [r for x in pool.map(job, [(arm, k, p, tsplit, f, N0, list(range(nt)), False) for k, p in enumerate(g) for f in P.FAMILIES]) for r in x]
            sc = [np.mean([r["p_final"] for r in res if r["setting"] == k]) for k in range(len(g))]
            chosen[arm] = dict(prm=g[int(np.argmax(sc))], scores=sc,
                               on_frac=float(np.mean([r["on_frac"] for r in res if r["setting"] == int(np.argmax(sc))])))
        base2 = dict(base, theta_on=chosen["L"]["prm"]["theta_on"])
        g = M.c_grid("LN", base2)
        res = [r for x in pool.map(job, [("LN", k, p, tsplit, f, N0, list(range(nt)), False) for k, p in enumerate(g) for f in P.FAMILIES]) for r in x]
        sc = [np.mean([r["p_final"] for r in res if r["setting"] == k]) for k in range(len(g))]
        chosen["LN"] = dict(prm=g[int(np.argmax(sc))], scores=sc)
        # ---- RND: match the activation budget of L (calibration of p, not tuning for quality)
        target = chosen["L"]["on_frac"]
        best = None
        for p_ in (0.0001, 0.0002, 0.0005, 0.001, 0.002, 0.005, 0.01, 0.02):
            prm = M.c_grid("RND", dict(base, p_random=p_))[0]
            res = [r for x in pool.map(job, [("RND", 0, prm, tsplit, f, N0, list(range(nt)), False) for f in P.FAMILIES]) for r in x]
            of = np.mean([r["on_frac"] for r in res])
            if best is None or abs(of - target) < best[0]:
                best = (abs(of - target), prm, of)
        chosen["RND"] = dict(prm=best[1], on_frac=best[2], target=target)
        chosen["G"] = dict(prm=M.c_grid("G", base)[0])
        chosen["NONE"] = dict(prm=M.c_grid("NONE", base)[0])
        save_json(f"{a.out}/C/selected.json", chosen)
        esplit = "test" if a.quick else "eval"
        ne = 3 if a.quick else cfg["protocol"]["eval_instances"]
        jobs = [(arm, 0, chosen[arm]["prm"], esplit, f, n, list(range(ne)), True) for n in (20, 16) for arm in ARMS for f in P.FAMILIES]
        ev = [r for x in pool.map(job, jobs, chunksize=1) for r in x]
    write_csv(f"{a.out}/C/eval.csv", ev)
    print({k: v["prm"] for k, v in chosen.items()})


if __name__ == "__main__":
    main()
