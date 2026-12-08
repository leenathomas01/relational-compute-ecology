#!/usr/bin/env python3
"""Experiment A — representation before control. See PREREGISTRATION.md §A.

    python g11/scripts/run_a.py --out g11/results/A           (from simulations/)
    python g11/scripts/run_a.py --quick --out /tmp/a_quick    (debug: test split only, tiny)
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mech.common import Network, fmt_ci, g1_tuned, load, md_table, write_csv  # noqa: E402
from mech import exp_a  # noqa: E402

NOISE_CONDITIONS = [(1.0, 0.0), (1.0, 0.05), (1.0, 0.2), (1.0, 0.5), (0.25, 0.05)]
N_CAND = 12


def deployed_g1_states(cfg_g11, splits_n, quick):
    """States of the G1 RCE controller exactly as deployed (G1 config, G1 tuned params, G1
    development training), recorded in closed loop on new-seed 7_train episodes."""
    from rce_sim.config import load_config
    from rce_sim.controllers import build_controller
    from rce_sim.experiment import dev_train
    from rce_sim.scenarios import make_episode, stack
    from rce_sim.simulate import simulate
    sim = Path(__file__).resolve().parents[2]
    g1cfg = load_config(sim / "configs" / "default.toml")
    if quick:
        g1cfg["splits"]["dev_rounds"] = 1
    net = Network(g1cfg)
    ctrl = build_controller("rce", 1, g1cfg, g1_tuned()["rce"], net)
    dev_train(ctrl, g1cfg)
    out = {}
    for key, (split, n) in splits_n.items():
        eps = [make_episode("7_train", cfg_g11, split, i) for i in range(n)]
        rep = ctrl.take(np.zeros(n, dtype=int))
        K = eps[0]["d"].shape[0]
        Z = np.zeros((n, K, net.n), np.float32)
        orig = rep.step

        def step(k, *a, _rep=rep, _Z=Z, _orig=orig):
            _Z[:, k] = (1 - _rep.fat) * _rep.x
            return _orig(k, *a)
        rep.step = step
        simulate(rep, stack(eps), cfg_g11, "eval")
        out[key] = Z
    return out


def summarize(name, regime, res, cfg, extra=None):
    g = cfg["g11"]
    nl = len(g["lags_s"])
    row = {"method": name, "regime": regime, "memory_capacity": res["memory_capacity"],
           "mc_lo": res["memory_capacity_ci"][0], "mc_hi": res["memory_capacity_ci"][1]}
    r2c = res["r2"][: 2 * nl].reshape(2, nl).mean(0)
    for j, l_ in enumerate(g["lags_s"]):
        row[f"r2_lag_{l_}"] = float(r2c[j])
    horizon = max([l_ for j, l_ in enumerate(g["lags_s"]) if r2c[j] >= 0.5], default=0.0)
    row["memory_horizon_s"] = horizon
    for j, h in enumerate(g["pred_horizons_s"]):
        row[f"pred_r2_{h}"] = float(res["r2"][2 * nl + j])
        row[f"pred_r2_{h}_lo"] = float(res["r2_lo"][2 * nl + j])
        row[f"pred_r2_{h}_hi"] = float(res["r2_hi"][2 * nl + j])
    for b, (a, lo, hi) in res["identity_acc"].items():
        row[f"id_acc_{b}"] = a
        row[f"id_acc_{b}_lo"] = lo
        row[f"id_acc_{b}_hi"] = hi
    row["timing_rmse_s"] = res["timing_rmse_s"]
    row["timing_rmse_lo"], row["timing_rmse_hi"] = res["timing_rmse_ci"]
    row["timing_chance_s"] = res["timing_rmse_chance_s"]
    row["val_objective"] = 0.5 * res["val_lag_r2_mean"] + 0.5 * res["val_pred_r2_mean"]
    row.update(extra or {})
    return row


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g11/results/A")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load()
    g = cfg["g11"]
    if args.quick:
        cfg["time"]["duration"] = 8.0
        g.update(n_train=4, n_val=3, n_test=4, lags_s=[0.01, 0.1, 0.3, 1.0], n_boot=50)
        splits = {"tr": ("test", 4), "va": ("test", 3), "te": ("test", 4)}
        n_cand, conds = 3, NOISE_CONDITIONS[:2]
    else:
        splits = {"tr": ("dev", g["n_train"]), "va": ("tune", g["n_val"]), "te": ("eval", g["n_test"])}
        n_cand, conds = N_CAND, NOISE_CONDITIONS
    if args.quick:  # quick mode: distinct indices inside the test split
        offs = {"tr": 0, "va": 100, "te": 200}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    net = Network(cfg)
    rce_p = g1_tuned()["rce"]
    nb = int(g["n_boot"])

    def datasets(amp, noise):
        d = {}
        for key, (split, n) in splits.items():
            if args.quick:
                ds = exp_a.cue_dataset(cfg, split, n + offs[key], noise, amp)
                ds = {k: (v[offs[key]:] if isinstance(v, np.ndarray) and v.ndim >= 2 else v) for k, v in ds.items()}
                ds["events"] = ds["events"][offs[key]:]
            else:
                ds = exp_a.cue_dataset(cfg, split, n, noise, amp)
            d[key] = ds
        return d, {k: exp_a.targets(v, cfg) for k, v in d.items()}

    # ---- tuning (validation objective only), equal budget per reservoir configuration
    ds, tg = datasets(1.0, 0.05)
    rng = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["tuning_seed"], spawn_key=(1101,)))
    cands = [(rce_p["in_scale"], rce_p["coupling"])] + [
        (float(np.exp(rng.uniform(np.log(0.3), np.log(3.0)))), float(rng.uniform(0.3, 1.0))) for _ in range(n_cand - 1)]
    tuning_rows, tuned = [], {}
    for mode in exp_a.RES_CONFIGS:
        best = (None, -np.inf)
        for ci, (ins, cp) in enumerate(cands):
            feats = {k: exp_a.reservoir_states(net, ds[k]["input"], cfg, ins, cp, mode, rce_p)[0]
                     for k in ("tr", "va")}
            feats["te"] = feats["va"]  # test unused during tuning
            tgv = {"tr": tg["tr"], "va": tg["va"], "te": tg["va"]}
            res = exp_a.probe(feats, tgv, cfg, n_boot=2)
            obj = 0.5 * res["val_lag_r2_mean"] + 0.5 * res["val_pred_r2_mean"]
            tuning_rows.append({"config": mode, "candidate": ci, "in_scale": ins, "coupling": cp, "val_objective": obj})
            if obj > best[1]:
                best = ((ins, cp), obj)
        tuned[mode] = best[0]
        print(f"  tuned {mode}: in_scale {best[0][0]:.3f} coupling {best[0][1]:.3f} obj {best[1]:.3f} "
              f"({time.time() - t0:.0f}s)")
    write_csv(out / "tuning.csv", tuning_rows)

    # ---- main comparison at G1 noise level
    rows = []
    for mode in exp_a.RES_CONFIGS:
        for regime, (ins, cp) in (("G1_params", (rce_p["in_scale"], rce_p["coupling"])), ("retuned", tuned[mode])):
            feats, extra = {}, {}
            for k in ("tr", "va", "te"):
                feats[k], info = exp_a.reservoir_states(net, ds[k]["input"], cfg, ins, cp, mode, rce_p)
                if k == "te":
                    extra = {"bypass_open_frac": float(info["bypass_open_frac"].mean()), "max_abs_x": info["max_abs_x"],
                             "in_scale": ins, "coupling": cp}
            rows.append(summarize(mode, regime, exp_a.probe(feats, tg, cfg, nb), cfg, extra))
        print(f"  evaluated {mode} ({time.time() - t0:.0f}s)")
    for kind in exp_a.CONV + ("raw",):
        feats = {k: exp_a.conventional_features(ds[k]["input"], kind, cfg) for k in ("tr", "va", "te")}
        rows.append(summarize(kind, "fixed", exp_a.probe(feats, tg, cfg, nb), cfg, {"n_features": feats["tr"].shape[2]}))
    dep = deployed_g1_states(cfg, splits, args.quick) if not args.quick else None
    if dep is not None:
        rows.append(summarize("G1_deployed_closed_loop", "G1_as_deployed", exp_a.probe(dep, tg, cfg, nb), cfg))
    write_csv(out / "main.csv", rows)
    print(f"  main done ({time.time() - t0:.0f}s)")

    # ---- noise / amplitude sensitivity (re-tuned reservoir parameters; probes refit per condition)
    sweep = []
    for amp, noise in conds:
        dsn, tgn = datasets(amp, noise)
        for mode in exp_a.RES_CONFIGS:
            ins, cp = tuned[mode]
            feats = {k: exp_a.reservoir_states(net, dsn[k]["input"], cfg, ins, cp, mode, rce_p)[0] for k in ("tr", "va", "te")}
            sweep.append(summarize(mode, "retuned", exp_a.probe(feats, tgn, cfg, max(nb // 4, 2)), cfg,
                                   {"cue_amp": amp, "cue_noise": noise}))
        for kind in exp_a.CONV + ("raw",):
            feats = {k: exp_a.conventional_features(dsn[k]["input"], kind, cfg) for k in ("tr", "va", "te")}
            sweep.append(summarize(kind, "fixed", exp_a.probe(feats, tgn, cfg, max(nb // 4, 2)), cfg,
                                   {"cue_amp": amp, "cue_noise": noise}))
        print(f"  sweep amp {amp} noise {noise} ({time.time() - t0:.0f}s)")
    write_csv(out / "noise_sweep.csv", sweep)
    (out / "summary.md").write_text(report(rows, sweep, tuning_rows, tuned, cfg))
    with open(out / "manifest.json", "w") as fh:
        json.dump({"splits": splits, "n_candidates": n_cand, "tuned": tuned, "noise_conditions": conds,
                   "base_seed": cfg["meta"]["base_seed"], "wall_s": round(time.time() - t0, 1)}, fh, indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


def report(rows, sweep, tuning_rows, tuned, cfg):
    g = cfg["g11"]
    L = ["# Experiment A — representation before control (results)\n",
         "Open-loop probes, held-out test episodes (split `eval`, new seeds). Values: pooled test R² "
         "(or accuracy / RMSE) with episode-bootstrap 95% CI. Cue noise σ = 0.05, amplitude 1 unless stated. "
         "Lag R² averages the two cue channels. Features at sample k use cue samples ≤ k−1.\n"]
    L.append("## Memory curve (test R² of the clean cue at each lag)\n")
    hdr = ["method", "regime"] + [f"{l_} s" for l_ in g["lags_s"]] + ["MC [CI]", "horizon (R²≥0.5)"]
    body = [[r["method"], r["regime"]] + [f"{r[f'r2_lag_{l_}']:.2f}" for l_ in g["lags_s"]]
            + [fmt_ci(r["memory_capacity"], r["mc_lo"], r["mc_hi"], 2), f"{r['memory_horizon_s']} s"] for r in rows]
    L.append(md_table(hdr, body) + "\n")
    L.append("## Prediction of the cue-triggered pulse disturbance, identity and timing\n")
    hs = g["pred_horizons_s"]
    hdr = ["method", "regime"] + [f"pulse R² +{h} s" for h in hs] + ["identity acc 0.3–0.6 s", "identity acc 1.0–1.5 s",
                                                                       "timing RMSE (chance)"]
    body = []
    for r in rows:
        body.append([r["method"], r["regime"]] + [fmt_ci(r[f"pred_r2_{h}"], r[f"pred_r2_{h}_lo"], r[f"pred_r2_{h}_hi"], 2)
                                                  for h in hs]
                    + [fmt_ci(r.get("id_acc_0.3-0.6", np.nan), r.get("id_acc_0.3-0.6_lo", np.nan), r.get("id_acc_0.3-0.6_hi", np.nan), 2),
                       fmt_ci(r.get("id_acc_1.0-1.5", np.nan), r.get("id_acc_1.0-1.5_lo", np.nan), r.get("id_acc_1.0-1.5_hi", np.nan), 2),
                       f"{r['timing_rmse_s']:.3f} ({r['timing_chance_s']:.3f})"])
    L.append(md_table(hdr, body) + "\n")
    L.append("## Noise and amplitude sensitivity (re-tuned reservoir parameters; probes refit per condition)\n")
    hdr = ["method", "amp", "σ", "MC", "pulse R² +0.2 s", "identity acc 0.3–0.6 s", "timing RMSE"]
    body = [[r["method"], r["cue_amp"], r["cue_noise"], f"{r['memory_capacity']:.3f}", f"{r['pred_r2_0.2']:.3f}",
             f"{r.get('id_acc_0.3-0.6', np.nan):.3f}", f"{r['timing_rmse_s']:.3f}"] for r in sweep]
    L.append(md_table(hdr, body) + "\n")
    L.append("## Tuning (validation objective; 12 candidates per reservoir configuration, candidate 0 = G1 parameters)\n")
    L.append(md_table(["configuration", "selected in_scale", "selected coupling"],
                      [[k, f"{v[0]:.3f}", f"{v[1]:.3f}"] for k, v in tuned.items()]) + "\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
