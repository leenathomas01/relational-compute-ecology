#!/usr/bin/env python3
"""G1C Experiment D: reuse rather than repeated reconstruction.

Sequences of related problems (sk and torus, n = 20, exact optima for every problem): each new problem changes a
subset of constraints of the previous one.
  rho05 / rho20  flip the sign of 5 % / 20 % of the couplings
  gauge          misleading: flip every coupling between a random quarter of the nodes and the rest; the new
                 optimum is the old one with that quarter flipped, so the previous state is a strong wrong attractor
  unrelated      negative control: a fresh instance of the same family
The first problem of a sequence is solved cold with the full budget; each later problem gets a quarter budget.
Arms (oscillator arms use the tuned R0 / N3 parameters from B; every arm keeps its own per-run chain of states):
  cold        random initial phases, annealed schedule
  warm        previous final phases, annealed schedule from K = 0 (ordinary warm start)
  persist     previous final phases, K held at K_max (the physical state simply continues)
  select      changed couplings identified (|E| comparisons charged); phases of touched nodes re-randomized; annealed
  persist_nr  persist + adaptive non-reciprocal exploration (N3 parameters, best-so-far)
  sa_cold     simulated annealing, random start
  sa_warm     simulated annealing from the previous returned solution, lower starting temperature (tuned, 3 settings)

    python g1c/scripts/run_d.py --out g1c/results
"""

from __future__ import annotations

import argparse
import math
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, save_json, write_csv
from run_b import theta0

from core import discrete as X
from core import dynamics as D
from core import methods as M
from core import problems as P

CONDS = ("rho05", "rho20", "gauge", "unrelated")
FAMS = ("sk", "torus")
ARMS = ("cold", "warm", "persist", "select", "persist_nr", "sa_cold", "sa_warm")


def sequence(cfg, split, fam, cond, s, L, n=20):
    r = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(77, P.SPLIT[split], FAMS.index(fam), CONDS.index(cond), s)))
    base = P.make(cfg, split, fam, n, 500 + 50 * CONDS.index(cond) + s)
    seq = [base]
    for k in range(1, L):
        prev = seq[-1]
        if cond == "unrelated":
            J = P.raw_couplings(fam, n, r)
            A = P.antisym(J, r)
        else:
            J = prev.J_raw.copy()
            A = prev.A * prev.scale
            if cond.startswith("rho"):
                rho = int(cond[3:]) / 100
                iu = np.argwhere(np.triu(J, 1) != 0)
                pick = iu[r.choice(len(iu), max(1, math.ceil(rho * len(iu))), replace=False)]
                for i, j in pick:
                    J[i, j] *= -1
                    J[j, i] *= -1
            else:
                S = np.zeros(n, bool)
                S[r.choice(n, n // 4, replace=False)] = True
                m = S[:, None] ^ S[None, :]
                J = np.where(m, -J, J)
        inst = P.Instance(fam, n, J, A, f"{split}-{fam}-{cond}-{s}-{k}")
        P.exact(inst)
        seq.append(inst)
    return seq


def chain(arm, seq, sel, cfg, R, sa_warm_T0, seed):
    steps0 = cfg["dynamics"]["steps"]
    stepsD = steps0 // 4
    r0 = sel["R0"]["prm"]
    n3 = sel["N3"]["prm"]
    sa = sel["SA"]["prm"]
    rows = []
    theta = None
    s_prev = None
    for k, inst in enumerate(seq):
        ident = 0.0
        reset = 0.0
        if arm.startswith("sa"):
            if k == 0 or arm == "sa_cold":
                s0 = P.decode(theta0(inst, R, salt=k))
                o = X.sa(inst, s0, M.budget(inst, cfg, steps0 if k == 0 else stepsD), sa["T0"], sa["T1"], seed + k)
            else:
                o = X.sa(inst, s_prev, M.budget(inst, cfg, stepsD), sa_warm_T0, sa["T1"], seed + k)
            s_new = o["ret_s"]
        else:
            if k == 0:
                th = theta0(inst, R)
                o = D.run(inst, th, M.spec("R0", r0), cfg, seed, steps=steps0)
            else:
                if arm == "cold":
                    th, sp = theta0(inst, R, salt=k), M.spec("R0", r0)
                elif arm == "warm":
                    th, sp = theta, M.spec("R0", r0)
                elif arm == "persist":
                    th, sp = theta, M.spec("R0", dict(r0, anneal_frac=1e-9))
                elif arm == "persist_nr":
                    th, sp = theta, M.spec("N3", dict(n3, anneal_frac=1e-9))
                elif arm == "select":
                    changed = (seq[k].J_raw != seq[k - 1].J_raw)
                    touched = changed.any(1)
                    ident = float(inst.edges)
                    reset = float(touched.mean())
                    th = theta.copy()
                    th[:, touched] = np.random.default_rng(seed + k).uniform(0, 2 * np.pi, (R, int(touched.sum())))
                    sp = M.spec("R0", r0)
                o = D.run(inst, th, sp, cfg, seed + k, steps=stepsD)
            theta = o["theta"]
            s_new = o["ret_s"]
        if k > 0:
            fh = o["first_hit"]
            prev_ov = float(np.mean([P.overlap(s, inst.ground) for s in s_prev]))
            new_ov = float(np.mean([P.overlap(s, inst.ground) for s in s_new]))
            ham = float(np.mean(np.minimum((s_new != s_prev).sum(1), (s_new == s_prev).sum(1)) / inst.n))
            rows.append(dict(arm=arm, fam=inst.fam, step=k, p=float(o["ok"].mean()), p_visit=float(np.isfinite(fh).mean()),
                             median_first_hit=float(np.nanmedian(fh)) if np.isfinite(fh).any() else np.nan,
                             budget=M.budget(inst, cfg, stepsD), overlap_prev_to_new_opt=prev_ov, overlap_ret_to_new_opt=new_ov,
                             moved=ham, reset_frac=reset, ident_ops=ident,
                             gap=float(np.mean(o["ret_H"] - inst.E_star))))
        s_prev = s_new
    return rows


def job(args):
    split, fam, cond, s, sel, sa_T0, arms = args
    cfg = load()
    seq = sequence(cfg, split, fam, cond, s, cfg["protocol"]["d_length"])
    out = []
    for arm in arms:
        for r in chain(arm, seq, sel, cfg, cfg["protocol"]["runs"], sa_T0, 3000 + s):
            r.update(cond=cond, seq=s)
            out.append(r)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1c/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    nt, ne = (1, 2) if a.quick else (3, cfg["protocol"]["d_instances"])
    tsplit, esplit = ("test", "test") if a.quick else ("tune", "dseq")
    grid = (0.03, 0.1, 0.25)
    with Pool(nproc()) as pool:
        sc = []
        for T0 in grid:
            rr = [r for x in pool.map(job, [(tsplit, f, c, s, sel, T0, ("sa_warm",)) for f in FAMS for c in CONDS for s in range(nt)]) for r in x]
            sc.append(float(np.mean([r["p"] for r in rr])))
        T0 = grid[int(np.argmax(sc))]
        save_json(f"{a.out}/D/selected.json", dict(sa_warm_T0=T0, scores=sc))
        ev = [r for x in pool.map(job, [(esplit, f, c, s, sel, T0, ARMS) for f in FAMS for c in CONDS for s in range(ne)], chunksize=1) for r in x]
    write_csv(f"{a.out}/D/eval.csv", ev)
    print("sa_warm T0", T0, sc, len(ev))


if __name__ == "__main__":
    main()
