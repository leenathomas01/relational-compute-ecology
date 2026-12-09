"""Experiment C — when should a model be activated? (C1 uses Experiment B's rows; this script adds C2 and C3.)

C2: degraded sensor at deployment (noise 0.05 instead of 0.005; identification used commissioning data): does a
targeted additional observation (wait 5 samples, observe, then decide) beat more simulation (256 rollouts)?
C3: twice the disturbance: decisions are dominated by irreducible randomness.
"""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, write_csv  # noqa: E402
from core import decide as Dm  # noqa: E402
from core.env import ACTIONS, action_seq, ground_truth, step  # noqa: E402
from run_b import world_rows  # noqa: E402

WAIT = 5


def c2_world(cfg, idx, prm, split):
    E, Edep, Rdev, Rev = Dm.make_world(cfg, "nl", split, idx, exp=3, overrides=dict(deploy_env=dict(sv=0.05)))
    T = Dm.train(cfg, E, Rdev, prm)
    rom, LS = T["rom"], T["LS"]
    rng_gt, rng_m, rng_o = (Dm.rng_for(cfg, 3, Dm.SPLIT[split], j, idx) for j in (12, 13, 15))
    rows = []
    for k in range(len(Rev["dec"])):
        t = int(Rev["dec"][k])
        y, u = Rev["y"], Rev["logged_u"]
        extra = {f"w{a}": action_seq(E, a, delay=WAIT) for a in ACTIONS}
        g = ground_truth(Edep, Rev["S"][t], Rev["w"][t:], rng_gt, cfg["env"]["M_gt"], extra)
        EL = dict(zip(g["names"], g["EL"]))
        best = min(EL.values())
        row = dict(world=idx, k=k, **{f"EL_{n}": v for n, v in EL.items()})
        seqs = [action_seq(E, a) for a in ACTIONS]
        x, Pc, ops_e = rom.ekf(y, u, t, cfg["eval"]["W_od"])
        for nm, M in (("BASE", 32), ("MORE", 256)):
            r, ops = rom.rollout(x, Pc, seqs, u[t - 1], M, E.H, np.random.default_rng(rng_m.integers(2**31)), LS)
            c = int(np.argmin(r["EL"]))
            row[f"reg_{nm}"] = EL[c] - best
            row[f"ops_{nm}"] = ops + ops_e
            if nm == "BASE":
                srt = np.sort(r["EL"])
                gap, se = srt[1] - srt[0], r["se"][np.argsort(r["EL"])[1]]
        # targeted observation: wait WAIT samples under no action (real disturbances, fresh sensor noise), re-estimate
        S = Rev["S"][t].copy()
        yw = [y[: t + 1]]
        for j in range(WAIT):
            S = step(Edep, S[None], np.array([0.0]), np.array([Rev["w"][t + j]]))[0]
            yw.append((S[[0, 2]] + rng_o.normal(0, Edep.sv, 2))[None])
        y2 = np.vstack(yw)
        u2 = np.r_[u[: t], np.zeros(WAIT + 1)]
        x2, P2, ops_e2 = rom.ekf(y2, u2, t + WAIT, cfg["eval"]["W_od"])
        H2 = E.H - WAIT
        r2, ops2 = rom.rollout(x2, P2, [action_seq(E, a, H=H2) for a in ACTIONS], 0.0, 32, H2, np.random.default_rng(rng_m.integers(2**31)), LS)
        c2 = int(np.argmin(r2["EL"]))
        row["reg_OBSERVE"] = EL[f"w{c2}"] - best
        row["ops_OBSERVE"] = ops2 + ops_e2 + row["ops_BASE"]
        # value-of-information deferral: wait only when the two best actions are not separated by 2 standard errors
        defer = gap < 2 * se
        row["reg_VOI"] = row["reg_OBSERVE"] if defer else row["reg_BASE"]
        row["defer_VOI"] = int(defer)
        row["reg_REACT"] = EL[int(np.argmin(T["react"].predict(y, t, E.dt)))] - best
        row["reg_BEST_IMMEDIATE"] = min(EL[a] for a in ACTIONS) - best
        rows.append(row)
    return rows


def _c2(a):
    return c2_world(*a)


def _c3(a):
    cfg, idx, prm, split = a
    return world_rows(cfg, "nl", split, idx, prm, exp=4, overrides=dict(env=dict(sw=2 * cfg["nl"]["sw"])), tag="C3")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1f/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    prm = load_json(f"{a.out}/B/selected.json")["nl"]
    split, n = ("dev", 2) if a.quick else ("eval", 15)
    if a.quick:
        cfg["eval"]["n_dec"] = 30
    with Pool(nproc()) as p:
        c2 = [r for rr in p.map(_c2, [(cfg, i, prm, split) for i in range(n)]) for r in rr]
        c3 = p.map(_c3, [(cfg, i, prm, split) for i in range(n)])
    write_csv(f"{a.out}/C/c2.csv", c2)
    write_csv(f"{a.out}/C/c3_rows.csv", [r for rr, _ in c3 for r in rr])
    write_csv(f"{a.out}/C/c3_worlds.csv", [w for _, w in c3])
    for k in ("BASE", "MORE", "OBSERVE", "VOI", "REACT", "BEST_IMMEDIATE"):
        print(k, round(float(np.mean([r[f"reg_{k}"] for r in c2])), 4))


if __name__ == "__main__":
    main()
