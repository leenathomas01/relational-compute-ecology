#!/usr/bin/env python3
"""Experiment C — what makes representations noise-robust? See PREREGISTRATION.md §C.

Open-loop probes on the G1.1 experiment-A task (two-channel cues, G1.1 base configuration) with
FRESH seeds; 5 reservoir realizations. Also audits the G1.1 ``max_abs_x`` diagnostic.

    python g12/scripts/run_c.py --out g12/results/C
    python g12/scripts/run_c.py --quick --out /tmp/g12c
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
SIM = G12.parent
sys.path.insert(0, str(G12))
sys.path.insert(0, str(SIM / "g11"))
from m12.features import ALL, LeakyNet, effective_rank, features, sample_hp  # noqa: E402
from m12.metrics import fmt  # noqa: E402
from rce_sim.config import load_config  # noqa: E402
from rce_sim.reservoir import Network  # noqa: E402
from mech import exp_a as g11a  # noqa: E402  (G1.1 code, unchanged)
from mech.common import Ridge, r2, network_variant  # noqa: E402

REPS = ["tdl", "rcb", "efb", "trb", "refb", "sefb", "leaky_lin", "leaky_lin_1tau", "leaky_tanh", "lres", "nres", "nres_fat"]
RESKINDS = {"leaky_lin", "leaky_lin_1tau", "leaky_tanh", "lres", "nres", "nres_fat"}
NOISES = [0.05, 0.2, 0.5]
NET_SEEDS = [7, 101, 202, 303, 404]
TARGETS = ["pulse+0.04", "pulse+0.2"]


def cfg_c(quick=False):
    c = load_config(SIM / "g11" / "configs" / "base.toml")
    c["meta"]["base_seed"] = 20261210
    if quick:
        c["time"]["duration"] = 8.0
    return c


def data(cfg, noise, sp, quick):
    n = {"tr": 3, "va": 2, "te": 3} if quick else {"tr": 20, "va": 10, "te": 20}
    out = {}
    for k, split in sp.items():
        ds = g11a.cue_dataset(cfg, split, n[k], noise, 1.0)
        tg = g11a.targets(ds, cfg)
        out[k] = (ds, tg)
    return out


def probe_stats(F, D, cfg):
    """Ridge per target (alpha by validation); returns per-test-episode sufficient statistics."""
    v = D["tr"][1]["valid"]
    Xtr = F["tr"][:, v].reshape(-1, F["tr"].shape[2])
    Xva = F["va"][:, v].reshape(-1, F["va"].shape[2])
    Ytr = D["tr"][1]["pred"][:, v].reshape(-1, 2)
    Yva = D["va"][1]["pred"][:, v].reshape(-1, 2)
    alphas = [1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0]
    models = [Ridge(a).fit(Xtr, Ytr) for a in alphas]
    sc = np.stack([r2(Yva, m.predict(Xva)) for m in models])
    best = np.nan_to_num(sc, nan=-np.inf).argmax(0)
    Yte = D["te"][1]["pred"][:, v]
    B, n, _ = Yte.shape
    P = np.stack([m.predict(F["te"][:, v].reshape(-1, F["te"].shape[2])) for m in models])
    Ph = P[best, :, np.arange(2)].T.reshape(B, n, 2)
    return {"sse": ((Yte - Ph) ** 2).sum(1), "sy": Yte.sum(1), "syy": (Yte**2).sum(1), "n": n,
            "val": float(np.nanmean(sc.max(0)))}


def pooled(st_list, ep_idx):
    """Pooled R^2 per target averaged over realizations (list of stats dicts) for episode indices."""
    out = []
    for st in st_list:
        N = st["n"] * len(ep_idx)
        sst = st["syy"][ep_idx].sum(0) - st["sy"][ep_idx].sum(0) ** 2 / N
        out.append(1 - st["sse"][ep_idx].sum(0) / sst)
    return np.mean(out, 0)


def hboot(st_list, n_boot=1000, seed=0, other=None):
    """Hierarchical bootstrap (realizations x test episodes); with ``other`` returns the paired difference."""
    rng = np.random.default_rng(seed)
    B = st_list[0]["sse"].shape[0]
    allidx = np.arange(B)
    est = pooled(st_list, allidx) - (pooled(other, allidx) if other else 0)
    bs = []
    for _ in range(n_boot):
        r = rng.integers(0, len(st_list), len(st_list))
        e = rng.integers(0, B, B)
        a = pooled([st_list[i] for i in r], e)
        if other:
            ro = rng.integers(0, len(other), len(other))
            a = a - pooled([other[i] for i in ro], e)
        bs.append(a)
    bs = np.array(bs)
    return est, np.quantile(bs, 0.025, 0), np.quantile(bs, 0.975, 0)


def rep_feats(kind, hp, ds, cfg, net, instrument=False):
    c = ds["input"]
    if kind in RESKINDS:
        return features(kind, c, hp, cfg, net, instrument=instrument)
    return features(kind, c, hp, cfg)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g12/results/C")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    t0 = time.time()
    cfg = cfg_c(args.quick)
    sp = {"tr": "test", "va": "test", "te": "test"} if args.quick else {"tr": "dev", "va": "tune", "te": "eval"}
    seeds = NET_SEEDS[:2] if args.quick else NET_SEEDS
    nets = {s: Network(cfg, seed=s) for s in seeds}
    n_cand = 2 if args.quick else 12
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    noises = NOISES[:2] if args.quick else NOISES
    Dn = {nz: data(cfg, nz, sp, args.quick) for nz in noises}
    if args.quick:  # distinct episodes inside the test split
        pass

    # ---------- tuning: equal budget per representation, at sigma = 0.05 (G1.1 protocol); sensitivity at 0.2
    hp_sel, tune_rows = {"tuned@0.05": {}, "tuned@0.2": {}}, []
    for regime, nz in (("tuned@0.05", 0.05), ("tuned@0.2", 0.2)):
        if nz not in Dn:
            continue
        D = Dn[nz]
        for kind in REPS:
            cands = sample_hp(kind, n_cand, 31337)
            scores = []
            for ci, hp in enumerate(cands):
                vals = []
                for s in (seeds if kind in RESKINDS else [None]):
                    F = {k: rep_feats(kind, hp, D[k][0], cfg, nets.get(s))[0] for k in ("tr", "va")}
                    F["te"] = F["va"]
                    vals.append(probe_stats(F, {"tr": D["tr"], "va": D["va"], "te": D["va"]}, cfg)["val"])
                scores.append(float(np.mean(vals)))
                tune_rows.append({"regime": regime, "rep": kind, "candidate": ci, **hp, "val_r2": scores[-1]})
            hp_sel[regime][kind] = cands[int(np.argmax(scores))]
        print(f"  tuning {regime} done ({time.time() - t0:.0f}s)")
    json.dump(hp_sel, open(out / "hyperparameters.json", "w"), indent=2)

    # ---------- evaluation across noise levels; instrumentation on the test set
    stats, rows, inst_rows = {}, [], []
    for regime, H in hp_sel.items():
        if not H:
            continue
        for nz in noises:
            if regime == "tuned@0.2" and nz != 0.2:
                continue
            D = Dn[nz]
            for kind in REPS:
                sts = []
                for s in (seeds if kind in RESKINDS else [None]):
                    F = {}
                    for k in ("tr", "va", "te"):
                        F[k], diag = rep_feats(kind, H[kind], D[k][0], cfg, nets.get(s), instrument=(k == "te"))
                    sts.append(probe_stats(F, D, cfg))
                    if regime == "tuned@0.05":
                        v = D["te"][1]["valid"]
                        er = effective_rank(F["te"][:, v][:, ::5].reshape(-1, F["te"].shape[2]))
                        inst_rows.append({"rep": kind, "noise": nz, "realization": s, **diag, **er})
                stats[(regime, nz, kind)] = sts
            print(f"  eval {regime} sigma={nz} ({time.time() - t0:.0f}s)")
    # ---------- replication arms with the G1.1 code and the G1.1-retuned parameters (direct_all)
    g11_tuned = json.load(open(SIM / "g11" / "results" / "A" / "manifest.json"))["tuned"]
    rce_p = json.load(open(SIM / "results" / "tuned_params.json"))["rce"]
    for nz in noises:
        D = Dn[nz]
        sts = []
        for s in seeds:
            F = {k: g11a.reservoir_states(nets[s], D[k][0]["input"], cfg, *g11_tuned["direct_all"], "direct_all", rce_p)[0]
                 for k in ("tr", "va", "te")}
            sts.append(probe_stats(F, D, cfg))
        stats[("G1.1_code", nz, "g11_direct_all")] = sts
        F = {k: g11a.conventional_features(D[k][0]["input"], "rcb", cfg) for k in ("tr", "va", "te")}
        stats[("G1.1_code", nz, "g11_rcb")] = [probe_stats(F, D, cfg)]
    # ---------- capacity sweep at sigma = 0.2 (rcb and nres; tuned@0.05 hyperparameters)
    cap = {}
    if 0.2 in Dn:
        D = Dn[0.2]
        for nf, units in ((20, [7, 7, 6]), (60, [20, 20, 20]), (120, [40, 40, 40])):
            F = {k: features("rcb", D[k][0]["input"], hp_sel["tuned@0.05"]["rcb"], cfg)[0] if nf == 60 else
                 __import__("m12.features", fromlist=["conventional"]).conventional("rcb", D[k][0]["input"],
                                                                                    hp_sel["tuned@0.05"]["rcb"],
                                                                                    cfg["time"]["Ts"], nf // 2)
                 for k in ("tr", "va", "te")}
            cap[("rcb", nf)] = [probe_stats(F, D, cfg)]
            c2 = copy.deepcopy(cfg)
            c2["reservoir"]["n_units"] = units
            sts = []
            for s in seeds:
                nt = Network(c2, seed=s)
                F = {k: features("nres", D[k][0]["input"], hp_sel["tuned@0.05"]["nres"], c2, nt)[0] for k in ("tr", "va", "te")}
                sts.append(probe_stats(F, D, cfg))
            cap[("nres", nf)] = sts
        print(f"  capacity sweep ({time.time() - t0:.0f}s)")
    audit = audit_max_abs_x(args.quick)
    for (regime, nz, kind), sts in stats.items():
        est, lo, hi = hboot(sts, seed=3)
        rows.append({"regime": regime, "noise": nz, "rep": kind, **{f"r2_{t}": float(e) for t, e in zip(TARGETS, est)},
                     **{f"r2_{t}_lo": float(e) for t, e in zip(TARGETS, lo)}, **{f"r2_{t}_hi": float(e) for t, e in zip(TARGETS, hi)}})
    write(out / "probes.csv", rows)
    write(out / "instrumentation.csv", inst_rows)
    write(out / "tuning.csv", tune_rows)
    write(out / "audit_max_abs_x.csv", audit)
    contrasts = mechanism_contrasts(stats, cap)
    write(out / "contrasts.csv", contrasts)
    (out / "summary.md").write_text(report(rows, inst_rows, contrasts, cap, audit))
    json.dump({"splits": sp, "noises": noises, "network_seeds": seeds, "n_candidates": n_cand,
               "base_seed": cfg["meta"]["base_seed"], "wall_s": round(time.time() - t0, 1)}, open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


CONTRASTS = [  # (name, factor, a, b): a - b
    ("leaky_tanh − leaky_lin", "nonlinearity (no recurrence)", "leaky_tanh", "leaky_lin"),
    ("nres − lres", "nonlinearity (with recurrence)", "nres", "lres"),
    ("sefb − efb", "nonlinearity after filtering (conventional)", "sefb", "efb"),
    ("trb − rcb", "threshold before filtering (conventional)", "trb", "rcb"),
    ("refb − efb", "rectification before filtering (conventional)", "refb", "efb"),
    ("lres − leaky_lin", "recurrence (linear)", "lres", "leaky_lin"),
    ("nres − leaky_tanh", "recurrence (nonlinear)", "nres", "leaky_tanh"),
    ("leaky_lin − leaky_lin_1tau", "temporal diversity", "leaky_lin", "leaky_lin_1tau"),
    ("rcb − tdl", "smoothing (bump vs single-tap delay features)", "rcb", "tdl"),
    ("nres_fat − nres", "fatigue", "nres_fat", "nres"),
    ("nres − rcb", "reservoir vs linear conventional", "nres", "rcb"),
    ("nres − trb", "reservoir vs thresholded conventional", "nres", "trb"),
]


def mechanism_contrasts(stats, cap):
    out = []
    for regime in ("tuned@0.05", "tuned@0.2"):
        for nz in NOISES:
            for name, factor, a, b in CONTRASTS:
                if (regime, nz, a) not in stats or (regime, nz, b) not in stats:
                    continue
                est, lo, hi = hboot(stats[(regime, nz, a)], seed=9, other=stats[(regime, nz, b)])
                out.append({"regime": regime, "noise": nz, "contrast": name, "factor": factor,
                            **{f"d_{t}": float(e) for t, e in zip(TARGETS, est)},
                            **{f"d_{t}_lo": float(e) for t, e in zip(TARGETS, lo)},
                            **{f"d_{t}_hi": float(e) for t, e in zip(TARGETS, hi)}})
    for nz in (0.05, 0.2, 0.5):
        if ("G1.1_code", nz, "g11_direct_all") in stats:
            est, lo, hi = hboot(stats[("G1.1_code", nz, "g11_direct_all")], seed=9, other=stats[("G1.1_code", nz, "g11_rcb")])
            out.append({"regime": "G1.1_code", "noise": nz, "contrast": "G1.1 reservoir − G1.1 rcb (replication)",
                        "factor": "replication", **{f"d_{t}": float(e) for t, e in zip(TARGETS, est)},
                        **{f"d_{t}_lo": float(e) for t, e in zip(TARGETS, lo)}, **{f"d_{t}_hi": float(e) for t, e in zip(TARGETS, hi)}})
    for (kind, nf), sts in cap.items():
        est, lo, hi = hboot(sts, seed=9)
        out.append({"regime": "capacity@0.2", "noise": 0.2, "contrast": f"{kind} with {nf} features", "factor": "capacity",
                    **{f"d_{t}": float(e) for t, e in zip(TARGETS, est)}, **{f"d_{t}_lo": float(e) for t, e in zip(TARGETS, lo)},
                    **{f"d_{t}_hi": float(e) for t, e in zip(TARGETS, hi)}})
    return out


def audit_max_abs_x(quick):
    """Recompute the G1.1 experiment-A reservoir runs (G1.1 config, seeds, tuned parameters, held-out
    test split) and compare the logged final-state |x| maximum with the maximum over the complete
    trajectory and the high quantiles of |x|."""
    cfg = load_config(SIM / "g11" / "configs" / "base.toml")
    if quick:
        cfg["time"]["duration"] = 8.0
    net = Network(cfg)
    man = json.load(open(SIM / "g11" / "results" / "A" / "manifest.json"))
    rce_p = json.load(open(SIM / "results" / "tuned_params.json"))["rce"]
    logged = {(r["method"], r["regime"]): float(r["max_abs_x"]) for r in csv.DictReader(open(SIM / "g11" / "results" / "A" / "main.csv"))
              if r.get("max_abs_x")}
    ds = g11a.cue_dataset(cfg, "eval", 3 if quick else 20, 0.05, 1.0)
    rows = []
    for mode in g11a.RES_CONFIGS:
        for regime, (ins, cp) in (("G1_params", (rce_p["in_scale"], rce_p["coupling"])), ("retuned", man["tuned"][mode])):
            mx, q = trajectory_x(net, ds["input"], cfg, ins, cp, mode, rce_p)
            rows.append({"source": "G1.1 A", "config": mode, "regime": regime,
                         "logged_max_abs_x (final state)": logged.get((mode, regime), np.nan),
                         "trajectory_max_abs_x": mx, "q99_abs_x": q[0], "q999_abs_x": q[1]})
    return rows


def trajectory_x(net, cue_in, cfg, ins, cp, mode, rce_p):
    """Same integration as g11 exp_a.reservoir_states, tracking |x| over every sample."""
    from mech.common import OpenLoopReservoir
    from rce_sim.reservoir import CH_C1, CH_C2
    Ts, m = cfg["time"]["Ts"], int(cfg["time"]["substeps"])
    B, K, _ = cue_in.shape
    nt = network_variant(net, "direct_all") if mode == "direct_all" else net
    Bc, Bbp = nt.Bin[:, [CH_C1, CH_C2]].T, nt.Bbp[:, [CH_C1, CH_C2]].T
    res = OpenLoopReservoir(nt, B, cp, rce_p["fat_alpha"], rce_p["fat_theta"], rce_p["fat_max"], rce_p["fat_trec"],
                            rce_p["fatigue_on"])
    F = nt.slices[0]
    V = np.zeros((B, F.stop - F.start + 1, 2))
    hold = np.zeros(B)
    absx = []
    for k in range(K):
        z = res.z()
        c = cue_in[:, k]
        bp = np.zeros(B)
        if mode == "fixed_bypass":
            bp[:] = 1.0
        elif mode == "adaptive_bypass":
            h = np.concatenate([z[:, F], np.ones((B, 1))], 1)
            err = c - np.einsum("bi,bic->bc", h, V)
            V += (rce_p["mu"] * Ts / (0.1 + (h**2).sum(1)))[:, None, None] * h[:, :, None] * err[:, None, :]
            hold = np.where(np.abs(err).sum(1) > 0.3, 0.3, np.maximum(hold - Ts, 0.0))
            bp = (hold > 0).astype(float)
        res.drive = ins * (c @ Bc + bp[:, None] * (c @ Bbp)) + nt.bias
        res.advance(Ts, m)
        absx.append(np.abs(res.x).max(1))
    A = np.stack(absx, 1)
    return float(A.max()), (float(np.quantile(A, 0.99)), float(np.quantile(A, 0.999)))


def write(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def report(rows, inst_rows, contrasts, cap, audit):
    def tab(h, b):
        return "\n".join(["| " + " | ".join(h) + " |", "| " + " | ".join("---" for _ in h) + " |"] +
                         ["| " + " | ".join(str(x) for x in r) + " |" for r in b])
    L = ["# G1.2 Experiment C — noise-robustness mechanism (results)\n",
         "Open-loop probes, G1.1 experiment-A task with fresh seeds; held-out R² of the cue-triggered pulse "
         "0.04 s and 0.2 s ahead; reservoir-type representations averaged over 5 realizations; hierarchical "
         "bootstrap 95% CI (realizations × test episodes).\n"]
    body = [[r["regime"], r["noise"], r["rep"]] + [fmt(r[f"r2_{t}"], r[f"r2_{t}_lo"], r[f"r2_{t}_hi"], 2) for t in TARGETS]
            for r in sorted(rows, key=lambda r: (r["regime"], r["noise"], r["rep"]))]
    L.append(tab(["regime", "cue noise σ", "representation", "R² pulse +0.04 s", "R² pulse +0.2 s"], body) + "\n")
    L.append("## Factor contrasts (difference in R², a − b)\n")
    body = [[c["regime"], c["noise"], c["contrast"], c["factor"]] + [fmt(c[f"d_{t}"], c[f"d_{t}_lo"], c[f"d_{t}_hi"], 2) for t in TARGETS]
            for c in contrasts]
    L.append(tab(["regime", "σ", "contrast", "factor", "Δ +0.04 s", "Δ +0.2 s"], body) + "\n")
    L.append("## Instrumentation over complete test trajectories (tuned@0.05; mean over realizations)\n")
    agg = {}
    for r in inst_rows:
        agg.setdefault((r["rep"], r["noise"]), []).append(r)
    keys = ["traj_max_abs_x", "mean_abs_x", "mean_abs_preact", "frac_preact_gt1", "mean_local_derivative",
            "saturation_frac", "participation_ratio", "entropy_rank", "mean_abs_corr"]
    body = []
    for (rep, nz), rs in sorted(agg.items()):
        body.append([rep, nz] + [f"{np.nanmean([float(x.get(k, np.nan)) for x in rs]):.3f}" for k in keys])
    L.append(tab(["rep", "σ"] + keys, body) + "\n")
    L.append("## Audit of the G1.1 `max_abs_x` diagnostic\n")
    L.append("G1.1 `exp_a.reservoir_states` returned `np.abs(res.x).max()` after the last step, i.e. the final "
             "state, not the trajectory maximum. Recomputed on the same G1.1 configuration, seeds, parameters and "
             "held-out split:\n")
    body = [[a["config"], a["regime"], f"{a['logged_max_abs_x (final state)']:.3f}", f"{a['trajectory_max_abs_x']:.3f}",
             f"{a['q99_abs_x']:.3f}", f"{a['q999_abs_x']:.3f}"] for a in audit]
    L.append(tab(["configuration", "regime", "logged (final state)", "trajectory max", "99th pct of per-sample max", "99.9th pct"], body) + "\n")
    return "\n".join(L)


if __name__ == "__main__":
    main()
