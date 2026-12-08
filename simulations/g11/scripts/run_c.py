#!/usr/bin/env python3
"""Experiment C — boundary gain estimation. See PREREGISTRATION.md §C.

    python g11/scripts/run_c.py --out g11/results/C          (from simulations/)
    python g11/scripts/run_c.py --quick --out /tmp/c_quick
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mech.common import Network, boot_mean_ci, fmt_ci, g1_tuned, load, md_table, write_csv  # noqa: E402
from mech import exp_c  # noqa: E402
from rce_sim.controllers import build_controller  # noqa: E402
from rce_sim.experiment import dev_train  # noqa: E402
from rce_sim.metrics import episode_metrics  # noqa: E402
from rce_sim.scenarios import stack  # noqa: E402
from rce_sim.simulate import simulate  # noqa: E402

SCEN = ["known", "unknown_low", "unknown_high", "gain_up", "gain_down", "polarity", "delay"]


def controller_specs():
    t = g1_tuned()
    pid = dict(t["pid"])
    pidgs = {**pid, "dither": 0.03, "lam_g": 0.999, "gain_prior": 1.0, "g_min": 0.2, "g_max": 3.0}
    return [("PID_GS", "pidgs", pidgs), ("ADAPT", "adaptive", t["adaptive"]), ("RCE", "rce", t["rce"])]


def build(kind, B, cfg, p, net):
    return exp_c.PIDGS(B, cfg, p) if kind == "pidgs" else build_controller(kind, B, cfg, p, net)


def run_variants(cfg, ctrl, kind, p, eps, policies, dithers=None, lams=None):
    """Replicate a trained controller over (policy x episode) rows and simulate."""
    nv, ne = len(policies), len(eps)
    B = nv * ne
    rep = ctrl.take(np.zeros(B, dtype=int))
    batch = stack(eps * nv)
    pol = [policies[i // ne] for i in range(B)]
    dith = np.array([(0.0 if pol[i] == "ORACLE_ND" else (p["dither"] if dithers is None else dithers[i // ne]))
                     for i in range(B)])
    lam = np.full(B, p["lam_g"]) if lams is None else np.array([lams[i // ne] for i in range(B)])
    rep.dither = dith.copy()
    rep.bge = exp_c.PolicyEstimator.from_learned(rep.bge, cfg, pol, lam, np.full(B, p["gain_prior"]),
                                                 np.full(B, p["g_min"]), np.full(B, p["g_max"]), dith,
                                                 oracle_g=batch["g"])
    if kind == "rce":
        rep.gain_est_on = np.ones(B)
    rec = simulate(rep, batch, cfg, "eval")
    est = rep.bge
    H = {k: np.stack(getattr(est, "hist_" + k), 1) for k in ("ghat", "geff", "se")}
    return rec, batch, pol, dith, H


def rows_from(cfg, name, rec, batch, pol, dith, H, extra=None):
    Ts, burn = cfg["time"]["Ts"], cfg["time"]["burn_in"]
    t = batch["t"]
    out = []
    for b, meta in enumerate(batch["meta"]):
        mt = episode_metrics(rec, b, meta, cfg)
        em = exp_c.estimator_metrics(H["ghat"][b], H["geff"][b], H["se"][b], batch["g"][b], t,
                                     meta["events"]["t_switch"], burn)
        unom = rec["u_cmd"][b] - dith[b] * batch["prbs"][b]
        msk = t >= burn
        chatter = float(np.sqrt(np.mean(np.diff(unom[msk]) ** 2)))
        r = {"controller": name, "policy": pol[b], "scenario": _scen(meta), "seed": meta["idx"], "dither": dith[b],
             "rms": mt["rms"], "rms_post": mt["rms_post"], "peak": mt["peak"], "recovery_time": mt["recovery_time"],
             "recovered": mt["recovered"], "sat_frac": mt["sat_frac"], "effort_l1": mt["effort_l1"],
             "chatter": chatter, "bounded": mt["bounded"], **em}
        r.update(extra or {})
        out.append(r)
    return out


_SCEN_OF = {}


def _scen(meta):
    return _SCEN_OF[(meta["stage"], meta["idx"], meta.get("_g"))] if False else meta.get("scenario")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g11/results/C")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load()
    n = 20
    split = "eval"
    if args.quick:
        cfg["time"]["duration"] = 12.0
        cfg["disturbance"]["switch_window"] = [0.4, 0.5]
        cfg["splits"]["dev_rounds"] = 1
        n, split = 2, "test"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    net = Network(cfg)
    eps = exp_c.gain_scenarios(cfg, split, n)
    rows = []
    for name, kind, p in controller_specs():
        ctrl = build(kind, 1, cfg, p, net)
        dev_train(ctrl, cfg)
        rec, batch, pol, dith, H = run_variants(cfg, ctrl, kind, p, eps, list(exp_c.POLICIES))
        for b, m in enumerate(batch["meta"]):
            m["scenario"] = eps[b % len(eps)]["scenario"]
        rows += rows_from(cfg, name, rec, batch, pol, dith, H)
        print(f"  {name}: {len(pol)} episodes ({time.time() - t0:.0f}s)")
    write_csv(out / "episodes.csv", rows)

    # tuning-coverage sensitivity (labelled): PID_GS, dither x lambda_g, policies E0 and EFULL
    sens = []
    name, kind, p = controller_specs()[0]
    grid = [(d, l_) for d in (0.01, 0.02, 0.04, 0.08) for l_ in (0.995, 0.999, 0.9995)]
    if args.quick:
        grid = grid[:2]
    eps_s = [e for e in eps if e["scenario"] in ("known", "polarity")]
    for d, l_ in grid:
        pp = {**p, "dither": d, "lam_g": l_}
        ctrl = build(kind, 1, cfg, pp, net)
        dev_train(ctrl, cfg)
        rec, batch, pol, dith, H = run_variants(cfg, ctrl, kind, pp, eps_s, ["E0", "EFULL", "ORACLE"])
        for b, m in enumerate(batch["meta"]):
            m["scenario"] = eps_s[b % len(eps_s)]["scenario"]
        sens += rows_from(cfg, name, rec, batch, pol, dith, H, {"grid_dither": d, "grid_lam_g": l_})
    write_csv(out / "sensitivity_pidgs.csv", sens)
    print(f"  sensitivity done ({time.time() - t0:.0f}s)")
    (out / "summary.md").write_text(report(rows, sens))
    json.dump({"n_seeds": n, "split": split, "policies": exp_c.POLICIES, "const": exp_c.CONST,
               "scenarios": SCEN, "wall_s": round(time.time() - t0, 1)}, open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


def _grp(rows, *keys):
    g = defaultdict(list)
    for r in rows:
        g[tuple(r[k] for k in keys)].append(r)
    return g


def paired_diff(rows, ctrl, scen, a, b, metric):
    ra = {r["seed"]: r[metric] for r in rows if r["controller"] == ctrl and r["scenario"] == scen and r["policy"] == a}
    rb = {r["seed"]: r[metric] for r in rows if r["controller"] == ctrl and r["scenario"] == scen and r["policy"] == b}
    d = [ra[s] - rb[s] for s in ra if s in rb and np.isfinite(ra[s]) and np.isfinite(rb[s])]
    return boot_mean_ci(d, seed=3)


def report(rows, sens):
    L = ["# Experiment C — boundary gain estimation (results)\n",
         "Held-out split `eval` (new seeds), 20 seeds per scenario. Controllers use G1-tuned parameters "
         "(no re-tuning) and were development-trained with the G1 estimator (E0) before the policy was "
         "swapped in. ORACLE / ORACLE_ND are diagnostic bounds (privileged true gain), not competitors. "
         "Mean [bootstrap 95% CI].\n"]
    g = _grp(rows, "controller", "scenario", "policy")
    ctrls = sorted({r["controller"] for r in rows}, key=["PID_GS", "ADAPT", "RCE"].index)
    for metric, title in (("rms", "Tracking RMS"), ("sign_error_frac", "Fraction of samples with wrong normalization sign"),
                          ("chatter", "Chatter (RMS of nominal-command increments, n.u./sample)")):
        L.append(f"## {title}\n")
        for c in ctrls:
            body = []
            for s in SCEN:
                row = [s]
                for p in exp_c.POLICIES:
                    rs = g.get((c, s, p), [])
                    m, lo, hi = boot_mean_ci([r[metric] for r in rs], seed=1)
                    row.append(fmt_ci(m, lo, hi, 3))
                body.append(row)
            L.append(f"**{c}**\n")
            L.append(md_table(["scenario"] + list(exp_c.POLICIES), body) + "\n")
    L.append("## Recovery after polarity inversion\n")
    body = []
    for c in ctrls:
        for p in exp_c.POLICIES:
            rs = g.get((c, "polarity", p), [])
            rec = [r["recovered"] for r in rs]
            sr = [r["sign_recovery_s"] for r in rs]
            fin = [x for x in sr if np.isfinite(x)]
            body.append([c, p, f"{int(np.nansum(rec))}/{len(rs)}", f"{np.mean(fin):.2f}" if fin else "–",
                         f"{len(fin)}/{len(rs)}"])
    L.append(md_table(["controller", "policy", "tracking recovered", "mean sign-recovery time (s)",
                       "sign recovered"], body) + "\n")
    L.append("## Gain-estimate statistics (known gain, pre-switch window; PASSIVE = estimator not in the loop)\n")
    body = []
    for c in ctrls:
        for s in ("known", "unknown_low", "unknown_high"):
            for p in ("PASSIVE", "E0", "EFULL"):
                rs = g.get((c, s, p), [])
                body.append([c, s, p, f"{np.nanmean([r['ghat_bias_pre'] for r in rs]):+.3f}",
                             f"{np.nanmean([r['ghat_sd_pre'] for r in rs]):.3f}",
                             f"{np.nanmean([r['geff_ratio_sd_pre'] for r in rs]):.3f}",
                             f"{np.nanmean([r['se_mean_pre'] for r in rs]):.3f}"])
    L.append(md_table(["controller", "scenario", "policy", "ĝ bias", "ĝ sd (within episode)", "sd of |g_eff|/|g|",
                       "mean reported se"], body) + "\n")
    L.append("## Error decomposition on the known-gain scenario (paired differences in RMS)\n")
    L.append("dither-induced = ORACLE − ORACLE_ND; estimation-induced = E0 − ORACLE; policy effect = policy − E0.\n")
    body = []
    for c in ctrls:
        d1 = paired_diff(rows, c, "known", "ORACLE", "ORACLE_ND", "rms")
        d2 = paired_diff(rows, c, "known", "E0", "ORACLE", "rms")
        d3 = paired_diff(rows, c, "known", "EFULL", "E0", "rms")
        d4 = paired_diff(rows, c, "known", "PASSIVE", "ORACLE", "rms")
        body.append([c, fmt_ci(*d1, 4), fmt_ci(*d2, 4), fmt_ci(*d4, 4), fmt_ci(*d3, 4)])
    L.append(md_table(["controller", "dither-induced", "estimation-induced (E0)", "PASSIVE − ORACLE",
                       "EFULL − E0"], body) + "\n")
    if sens:
        L.append("## Tuning-coverage sensitivity (labelled): PID_GS, dither × forgetting\n")
        gs = _grp(sens, "grid_dither", "grid_lam_g", "scenario", "policy")
        body = []
        for (d, l_, s, p), rs in sorted(gs.items()):
            rec = int(np.nansum([r["recovered"] for r in rs]))
            body.append([d, l_, s, p, f"{np.mean([r['rms'] for r in rs]):.4f}", f"{rec}/{len(rs)}",
                         f"{np.mean([r['sign_error_frac'] for r in rs]):.3f}"])
        L.append(md_table(["dither", "λ_g", "scenario", "policy", "RMS", "recovered", "sign-error frac"], body) + "\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
