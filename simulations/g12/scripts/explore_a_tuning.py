#!/usr/bin/env python3
"""EXPLORATORY (not preregistered; written after seeing Experiment A results).

Is the reservoir deficit in A an artifact of the preregistered tuning objective? Every reservoir
candidate had a negative validation R^2 against the noisy observable S2 target, so selection among
candidates may have been close to random. Here nres and lres are re-tuned with the PRIVILEGED S1
objective (validation R^2 of the ideal command, dev/tune splits only) at the preregistered budget
(12 candidates, same candidate list) and at 3x budget (36 candidates), then evaluated exactly as
in A (S1 and S2 ridge readouts, fixed PID backbone, the same held-out seeds). trb and rcb are
re-tuned the same way for symmetry. This gives reservoirs an advantage no conventional arm had in A.

    python g12/scripts/explore_a_tuning.py --out g12/results/exploratory
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
from m12.common import Standardizer, backbone_pid, episode, load  # noqa: E402
from m12.features import networks, sample_hp  # noqa: E402
from m12.learn import r2, ridge  # noqa: E402
from m12.metrics import fmt, hier_boot  # noqa: E402
from m12.platform import eval_ff, feats_for  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g12/results/exploratory")
    args = ap.parse_args()
    cfg = load()
    g = cfg["g12"]
    nets = networks(cfg)
    dev = [episode(cfg, "3_cue", "dev", i) for i in range(g["n_dev"])]
    val = [episode(cfg, "3_cue", "tune", i) for i in range(g["n_val"])]
    stages = ["1_stationary", "3_cue", "3_no_cue"]
    evl = [episode(cfg, st, "eval", i) for st in stages for i in range(g["n_eval"])]
    T = {r: {k: np.stack([e[f"t{r}"] for e in s]) for k, s in (("dev", dev), ("val", val), ("eval", evl))} for r in (1, 2)}
    V = {k: np.stack([e["label_valid"] for e in s]) for k, s in (("dev", dev), ("val", val), ("eval", evl))}
    pid = backbone_pid()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    L = ["# EXPLORATORY — Experiment A with privileged (S1) representation tuning\n",
         "Representation hyperparameters selected by validation R² of the ideal command (S1) instead of the "
         "preregistered observable S2 objective; budgets 12 (preregistered candidate list) and 36. Held-out "
         "evaluation identical to A (same seeds; reservoirs over 5 realizations).\n",
         "| rep | budget | selected hyperparameters | val R² (S1) | readout | pulse error (3_cue) | AI |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    sel = {}
    for kind in ("rcb", "trb", "lres", "nres"):
        seeds = g["network_seeds"] if kind in ("lres", "nres") else [None]
        cands = sample_hp(kind, 36, cfg["meta"]["tuning_seed"] + 1200)  # first 12 = the A candidate list
        scores = []
        for hp in cands:
            sc = []
            for s in seeds:
                Fd = feats_for(kind, hp, dev, cfg, nets.get(s))
                Fv = feats_for(kind, hp, val, cfg, nets.get(s))
                st = Standardizer(Fd)
                Pd, Pv = st(Fd), st(Fv)
                sc.append(max(r2(T[1]["val"][V["val"]], (Pv @ ridge(Pd, T[1]["dev"], V["dev"], a))[V["val"]]) for a in g["alphas"]))
            scores.append(float(np.mean(sc)))
        for budget in (12, 36):
            i = int(np.argmax(scores[:budget]))
            sel[(kind, budget)] = (cands[i], scores[i])
        print(kind, "tuned", flush=True)
    ff_sets, meta = {}, {}
    for (kind, budget), (hp, sc) in sel.items():
        seeds = g["network_seeds"] if kind in ("lres", "nres") else [None]
        for s in seeds:
            F = {k: feats_for(kind, hp, e, cfg, nets.get(s)) for k, e in (("dev", dev), ("val", val), ("eval", evl))}
            st = Standardizer(F["dev"])
            P = {k: st(v) for k, v in F.items()}
            for r in (1, 2):
                a = max(g["alphas"], key=lambda a: r2(T[r]["val"][V["val"]], (P["val"] @ ridge(P["dev"], T[r]["dev"], V["dev"], a))[V["val"]]))
                w = ridge(P["dev"], T[r]["dev"], V["dev"], a)
                key = f"{kind}|{budget}|S{r}|{s}"
                ff_sets[key] = P["eval"] @ w
                meta[key] = (kind, budget, f"S{r}_ridge", s)
    rows = eval_ff(cfg, pid, evl, ff_sets)
    for (kind, budget), (hp, sc) in sel.items():
        for reg in ("S1_ridge", "S2_ridge"):
            def M(stage, kind=kind, budget=budget, reg=reg):
                ks = sorted({str(meta[r["key"]][3]) for r in rows if meta[r["key"]][:3] == (kind, budget, reg)})
                A = np.full((len(ks), g["n_eval"]), np.nan)
                for r in rows:
                    if meta[r["key"]][:3] == (kind, budget, reg) and r["stage"] == stage:
                        A[ks.index(str(meta[r["key"]][3])), int(r["seed"])] = r["pulse_err"]
                return A
            c, n = M("3_cue"), M("3_no_cue")
            hps = ", ".join(f"{k}={v:.3g}" for k, v in hp.items())
            L.append(f"| {kind} | {budget} | {hps} | {sc:.3f} | {reg} | {fmt(*hier_boot(c, seed=1))} | {fmt(*hier_boot(1 - c / n, seed=2), d=2)} |")
    (out / "A_privileged_tuning.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
