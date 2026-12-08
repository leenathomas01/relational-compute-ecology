#!/usr/bin/env python3
"""Experiment D — make anticipation necessary. See PREREGISTRATION.md §D.

    python g11/scripts/run_d.py --out g11/results/D          (from simulations/)
    python g11/scripts/run_d.py --quick --out /tmp/d_quick
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mech.common import Network, boot_mean_ci, fmt_ci, load, md_table, network_variant, write_csv  # noqa: E402
from mech import exp_d  # noqa: E402
from rce_sim.experiment import eval_arm, tune_arm  # noqa: E402
from rce_sim.metrics import episode_metrics  # noqa: E402
from rce_sim.scenarios import make_episode, stack  # noqa: E402
from rce_sim.simulate import simulate  # noqa: E402

TUNED_ARMS = ["pid", "adaptive", "static_g1", "static_direct", "rce_g1", "rce_direct", "rce_min"]
DIRECT = {"static_direct", "rce_direct", "rce_min"}
NAMES = {"pid": "PID", "adaptive": "ADAPT", "static_g1": "STATIC_G1", "static_direct": "STATIC_DIRECT",
         "rce_g1": "RCE_G1", "rce_direct": "RCE_DIRECT", "rce_min": "RCE_MIN"}
D_ABLATIONS = ["rce_direct_no_cascade", "rce_direct_no_gain_estimator", "rce_direct_no_fatigue",
               "rce_direct_frozen_eval"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g11/results/D")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load("d_benchmark.toml")
    split = "eval"
    if args.quick:
        cfg["time"]["duration"] = 10.0
        cfg["splits"].update(dev_rounds=1, tune_seeds_per_stage=1, eval_seeds_per_stage=2)
        cfg["tuning"]["n_candidates"] = 2
        cfg["disturbance"]["switch_window"] = [0.45, 0.55]
        cfg["events"]["start"] = 1.0
        split = "test"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    net = Network(cfg)
    net_dir = network_variant(net, "direct_all")
    nets = {a: (net_dir if a in DIRECT else net) for a in TUNED_ARMS}
    timing = exp_d.timing_analysis(cfg)
    json.dump(timing, open(out / "timing.json", "w"), indent=2)
    print("timing:", timing)

    tuned, tuning_rows = {}, []
    for arm in TUNED_ARMS:
        best, rows = tune_arm(cfg, arm, nets[arm])
        tuned[arm] = best
        tuning_rows += [{**r, "budget": "equal"} for r in rows]
    cfg4 = copy.deepcopy(cfg)
    cfg4["tuning"]["n_candidates"] = 4 * int(cfg["tuning"]["n_candidates"])
    for arm in ("adaptive", "rce_direct"):
        best, rows = tune_arm(cfg4, arm, nets[arm])
        tuned[arm + "_x4"] = best
        tuning_rows += [{**r, "budget": "x4"} for r in rows]
    write_csv(out / "tuning.csv", tuning_rows)
    json.dump(tuned, open(out / "tuned_params.json", "w"), indent=2, sort_keys=True)
    print(f"tuning done ({time.time() - t0:.0f}s)")

    stages = cfg["splits"]["eval_stages"]
    ns = int(cfg["splits"]["eval_seeds_per_stage"])
    specs = [("OPEN", "pid", {"Kp": 0.0, "Ki": 0.0, "Kd": 0.0, "Tt": 1.0, "tau_d": 0.01}, net)]
    specs += [(NAMES[a], cfg["arms"][a]["kind"], tuned[a], nets[a]) for a in TUNED_ARMS]
    for ab in D_ABLATIONS:
        p = dict(tuned["rce_direct"])
        p.update({k: float(v) for k, v in cfg["ablations"][ab].items()})
        specs.append((ab.upper(), "rce", p, net_dir))
    specs += [("ADAPT_X4", "adaptive", tuned["adaptive_x4"], net), ("RCE_DIRECT_X4", "rce", tuned["rce_direct_x4"], net_dir)]
    rows = []
    for name, kind, p, nt in specs:
        r, (rec, batch, _) = eval_arm(cfg, name, kind, p, nt, stages, ns, split=split, keep_rec=True)
        rows += exp_d.pulse_excess((r, rec, batch), cfg)
        print(f"  {name} ({time.time() - t0:.0f}s)")
    # privileged oracle bound
    eps = [make_episode(st, cfg, split, i) for st in stages for i in range(ns)]
    dp = np.stack([exp_d.pulse_component(cfg, e["stage"], split, e["idx"]) for e in eps])
    orc = exp_d.OraclePID(len(eps), cfg, tuned["pid"], dp)
    batch = stack(eps)
    rec = simulate(orc, batch, cfg, "eval")
    orows = [{"arm": "ORACLE", "stage": e["stage"], "seed_idx": e["idx"], **episode_metrics(rec, b, batch["meta"][b], cfg)}
             for b, e in enumerate(eps)]
    rows += exp_d.pulse_excess((orows, rec, batch), cfg)
    write_csv(out / "episodes.csv", rows)
    (out / "summary.md").write_text(report(rows, timing, tuning_rows, stages))
    json.dump({"split": split, "n_seeds": ns, "stages": stages, "base_seed": cfg["meta"]["base_seed"],
               "wall_s": round(time.time() - t0, 1)}, open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


def _v(rows, arm, stage, m):
    rs = sorted([r for r in rows if r["arm"] == arm and r["stage"] == stage], key=lambda r: r["seed_idx"])
    return np.array([r[m] for r in rs], float)


def report(rows, timing, tuning_rows, stages):
    arms = list(dict.fromkeys(r["arm"] for r in rows))
    L = ["# Experiment D — make anticipation necessary (results)\n",
         "Held-out split `eval` (new seeds), 20 seeds per stage. ORACLE uses the true future pulse "
         "(privileged; a bound, not a competitor). OPEN = no control. Mean [bootstrap 95% CI].\n",
         "## Timing analysis\n", md_table(["quantity", "value"], [[k, v] for k, v in timing.items()]) + "\n"]
    for metric, title in (("pulse_excess", "Pulse-attributable peak error (primary)"), ("spike_peak", "Pulse peak error (includes background)"), ("rms", "Tracking RMS"),
                          ("cue_locked_err", "Cue-locked error"), ("cue_locked_err_post", "Cue-locked error after the cue became misleading (stage 6)")):
        L.append(f"## {title}\n")
        body = []
        for a in arms:
            row = [a]
            for st in stages:
                m, lo, hi = boot_mean_ci(_v(rows, a, st, metric), seed=2)
                row.append(fmt_ci(m, lo, hi, 3))
            body.append(row)
        L.append(md_table(["arm"] + stages, body) + "\n")
    L.append("## Preregistered validity checks (stage 3_cue)\n")
    op, pid, orc = (np.nanmean(_v(rows, a, "3_cue", "pulse_excess")) for a in ("OPEN", "PID", "ORACLE"))
    L.append(md_table(["check", "value", "criterion", "pass"],
                      [["PID / OPEN pulse-attributable peak", f"{pid / op:.3f}", "≥ 0.8 (feedback too late)", pid / op >= 0.8],
                       ["ORACLE / PID pulse-attributable peak", f"{orc / pid:.3f}", "≤ 0.2 (cue sufficient)", orc / pid <= 0.2]]) + "\n")
    L.append("## Anticipation index (paired over seeds)\n")
    L.append("AI = 1 − pulse-attributable peak(3_cue) / same(3_no_cue); shuffle effect = 1 − same(3_cue_shuffled) / "
             "same(3_no_cue). Preregistered: an arm anticipates if AI ≥ 0.25 with CI lower bound > 0 and shuffle "
             "effect ≤ 0.10.\n")
    body = []
    for a in arms:
        c, n_, s = (_v(rows, a, st, "pulse_excess") for st in ("3_cue", "3_no_cue", "3_cue_shuffled"))
        ai = boot_mean_ci(1 - c / n_, seed=4)
        sh = boot_mean_ci(1 - s / n_, seed=5)
        ok = ai[0] >= 0.25 and ai[1] > 0 and sh[0] <= 0.10
        body.append([a, fmt_ci(*ai, 3), fmt_ci(*sh, 3), "yes" if ok else "no"])
    L.append(md_table(["arm", "anticipation index", "shuffle effect", "anticipates"], body) + "\n")
    L.append("## Tuning\n")
    g = defaultdict(list)
    for r in tuning_rows:
        g[(r["arm"], r["budget"])].append(r)
    body = []
    for (a, b), rs in g.items():
        sel = [r for r in rs if r["selected"]][0]
        body.append([a, b, len(rs), f"{rs[0]['objective_geomean_rms']:.4f}", f"{sel['objective_geomean_rms']:.4f}"])
    L.append(md_table(["arm", "budget", "candidates", "default objective", "selected objective"], body) + "\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
