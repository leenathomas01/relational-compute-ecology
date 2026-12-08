#!/usr/bin/env python3
"""Experiment E — computational recruitment. See PREREGISTRATION.md §E.

    python g11/scripts/run_e.py --out g11/results/E          (from simulations/)
    python g11/scripts/run_e.py --quick --out /tmp/e_quick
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
from mech import exp_d, exp_e  # noqa: E402
from rce_sim.controllers import build_controller  # noqa: E402
from rce_sim.experiment import dev_train  # noqa: E402
from rce_sim.metrics import episode_metrics  # noqa: E402
from rce_sim.scenarios import make_episode, stack  # noqa: E402
from rce_sim.simulate import simulate  # noqa: E402

ARMS = ["PID", "ET_PID", "RCE_ALWAYS", "RCE_RECRUIT", "RCE_RECRUIT_RESID", "RCE_F_ONLY"]


def make_arm(name, cfg, net):
    t = g1_tuned()
    if name == "PID":
        return build_controller("pid", 1, cfg, t["pid"])
    if name == "ET_PID":
        return exp_e.ETPID(1, cfg, {**t["pid"], "delta": 0.02, "T_max": 0.2})
    flags = {"RCE_ALWAYS": (0, 0, 0), "RCE_RECRUIT": (1, 1, 0), "RCE_RECRUIT_RESID": (1, 0, 0),
             "RCE_F_ONLY": (1, 0, 1)}[name]
    return exp_e.RecruitRCE(1, cfg, t["rce"], net, *flags)


def evaluate(name, ctrl, cfg, stage, label, split, ns, net):
    eps = [make_episode(stage, cfg, split, i) for i in range(ns)]
    rep = ctrl.take(np.zeros(ns, dtype=int))
    batch = stack(eps)
    rec = simulate(rep, batch, cfg, "eval")
    Ts, burn = cfg["time"]["Ts"], cfg["time"]["burn_in"]
    t = batch["t"]
    K = len(t)
    act = np.stack(rep.hist_act, 1) if hasattr(rep, "hist_act") and rep.hist_act else None  # (B,K,2)
    st = rec["stats"]
    rows = []
    for b, ep in enumerate(eps):
        mt = episode_metrics(rec, b, batch["meta"][b], cfg)
        r = {"arm": name, "stage": label, "seed": ep["idx"], "rms": mt["rms"], "rms_pre": mt["rms_pre"],
             "rms_post": mt["rms_post"], "recovery_time": mt["recovery_time"], "spike_peak": mt["spike_peak"],
             "effort_l1": mt["effort_l1"], "adapt_frac": mt["adapt_frac"], "bounded": mt["bounded"]}
        e = np.abs(batch["ref"][b] - rec["y"][b])
        ons = [o for o in ep["events"]["pulses1"] if o >= burn]
        if ons:
            dp = exp_d.pulse_component(cfg, stage, split, ep["idx"])
            missed = []
            for o in ons:
                w = (t >= o) & (t < o + 0.5)
                A = dp[(t >= o) & (t < o + cfg["events"]["spike_width"])].max()
                missed.append(e[w].max() > 0.5 * A)
            r["missed_frac"] = float(np.mean(missed))
            r["n_pulses"] = len(ons)
        if act is not None:
            n = net.n
            nF, nM, nS = net.sizes
            r["active_node_frac"] = float(st["unit_samples"][b] / (n * K))
            r["M_active_frac"] = float(act[b, :, 0].mean())
            r["S_active_frac"] = float(act[b, :, 1].mean())
            r["unit_substeps_per_s"] = float(st["unit_substeps"][b] / (K * Ts))
            r["comm_per_s"] = float(st["comm"][b] / (K * Ts))
            r["wakes_M_per_min"] = float(st["wakeM"][b] / (K * Ts / 60))
            r["wakes_S_per_min"] = float(st["wakeS"][b] / (K * Ts / 60))
            cues = [c for c in ep["events"]["cue1_times"] if c >= burn]
            lat, ready = [], []
            for c in cues:
                kc = int(np.ceil(c / Ts - 1e-9))
                if kc < K and act[b, kc, 0] == 0:
                    later = np.nonzero(act[b, kc:, 0] > 0)[0]
                    lat.append(later[0] * Ts if len(later) else np.nan)
            for o in ons:
                ko = min(int(np.ceil(o / Ts - 1e-9)), K - 1)
                ready.append(act[b, ko, 0] > 0)
            r["latency_from_dormant_s"] = float(np.nanmean(lat)) if lat else float("nan")
            r["M_ready_at_pulse_frac"] = float(np.mean(ready)) if ready else float("nan")
            tsw = ep["events"]["t_switch"]
            if tsw is not None:
                pre = (t >= burn) & (t < tsw)
                post = t >= tsw
                r["S_active_pre"] = float(act[b, pre, 1].mean())
                r["S_active_post"] = float(act[b, post, 1].mean())
        if "events" in st:
            r["update_frac"] = float(st["events"][b] / K)
        rows.append(r)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g11/results/E")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load()
    cfg_rare = load("e_rare.toml")
    split, ns = "eval", 20
    if args.quick:
        for c in (cfg, cfg_rare):
            c["time"]["duration"] = 12.0
            c["splits"]["dev_rounds"] = 1
        split, ns = "test", 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    net = Network(cfg)
    rows = []
    for name in ARMS:
        ctrl = make_arm(name, cfg, net)
        dev_train(ctrl, cfg)
        for stage, label, c in (("1_stationary", "1_stationary", cfg), ("3_cue", "3_cue", cfg),
                                ("3_cue", "3_cue_rare", cfg_rare), ("5_disconnect", "5_disconnect", cfg)):
            rows += evaluate(name, ctrl, c, stage, label, split, ns, net)
        print(f"  {name} ({time.time() - t0:.0f}s)")
    write_csv(out / "episodes.csv", rows)
    (out / "summary.md").write_text(report(rows))
    json.dump({"split": split, "n_seeds": ns, "recruit_constants": exp_e.RECRUIT, "et_pid": {"delta": 0.02, "T_max": 0.2},
               "wall_s": round(time.time() - t0, 1)}, open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


def report(rows):
    g = defaultdict(list)
    for r in rows:
        g[(r["arm"], r["stage"])].append(r)
    stages = list(dict.fromkeys(r["stage"] for r in rows))
    L = ["# Experiment E — computational recruitment (results)\n",
         "Held-out split `eval` (new seeds), 20 seeds per stage. G1-tuned parameters, no re-tuning; recruitment "
         "constants fixed a priori. Activity quantities are counts in the model, **not energy**. Mean [bootstrap 95% CI].\n"]
    metrics = [("rms", "Tracking RMS"), ("spike_peak", "Pulse peak error"), ("missed_frac", "Fraction of pulses 'missed' (peak error > 0.5 × pulse amplitude)"),
               ("active_node_frac", "Active-node time fraction"), ("M_active_frac", "Medium region active fraction"),
               ("S_active_frac", "Slow region active fraction"), ("unit_substeps_per_s", "Integrated unit-substeps per simulated second"),
               ("comm_per_s", "Inter-region residual messages per second"), ("wakes_M_per_min", "Medium-region recruitments per minute"),
               ("latency_from_dormant_s", "Recruitment latency of M after a cue that found it dormant (s)"),
               ("M_ready_at_pulse_frac", "Fraction of pulses at whose onset M was active"), ("update_frac", "Event-triggered PID: fraction of samples with an update"),
               ("adapt_frac", "Learning-update gate open fraction")]
    for m, title in metrics:
        body = []
        for a in ARMS:
            row = [a]
            any_ = False
            for s in stages:
                vals = [r.get(m, np.nan) for r in g.get((a, s), [])]
                mm, lo, hi = boot_mean_ci(vals, seed=7)
                any_ |= np.isfinite(mm)
                row.append(fmt_ci(mm, lo, hi, 3))
            if any_:
                body.append(row)
        if body:
            L.append(f"## {title}\n")
            L.append(md_table(["arm"] + stages, body) + "\n")
    L.append("## Paired RMS differences vs RCE_ALWAYS (relative to RCE_ALWAYS mean)\n")
    body = []
    for a in ("RCE_RECRUIT", "RCE_RECRUIT_RESID", "RCE_F_ONLY"):
        row = [a]
        for s in stages:
            x = {r["seed"]: r["rms"] for r in g[(a, s)]}
            y = {r["seed"]: r["rms"] for r in g[("RCE_ALWAYS", s)]}
            d = [x[k] - y[k] for k in x if k in y]
            m, lo, hi = boot_mean_ci(d, seed=9)
            base = np.mean(list(y.values()))
            row.append(f"{m / base:+.1%} [{lo / base:+.1%}, {hi / base:+.1%}]")
        body.append(row)
    L.append(md_table(["arm"] + stages, body) + "\n")
    L.append("## Reorganization after removal of the medium region (stage 5_disconnect)\n")
    body = []
    for a in ("RCE_ALWAYS", "RCE_RECRUIT", "RCE_RECRUIT_RESID"):
        rs = g[(a, "5_disconnect")]
        body.append([a, f"{np.nanmean([r['rms_pre'] for r in rs]):.4f}", f"{np.nanmean([r['rms_post'] for r in rs]):.4f}",
                     f"{np.nanmean([r.get('S_active_pre', np.nan) for r in rs]):.3f}",
                     f"{np.nanmean([r.get('S_active_post', np.nan) for r in rs]):.3f}"])
    L.append(md_table(["arm", "RMS before removal", "RMS after removal", "S active before", "S active after"], body) + "\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
