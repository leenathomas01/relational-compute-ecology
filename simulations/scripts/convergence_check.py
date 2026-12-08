#!/usr/bin/env python3
"""Integration-step convergence check.

Exogenous inputs are zero-order-held on the sample grid, so the substep count
m only changes the RK4 integration of the plant / reservoir / fatigue / trace
ODEs inside each sample interval. For each arm we evaluate identical episodes
with m in {1, 2, 4, 8, 16} against a reference m = 32 and report trajectory
and metric differences plus the observed order log2(err_m / err_2m).

Closed-loop learning systems contain sample-time threshold decisions
(relevance gate hysteresis, saturation); a tiny integration difference can flip
a decision and then grow, so differences are reported both over a short
horizon (first 3 s) and over the full episode.

Part B re-runs the RCE development training with different m and compares the
learned readout weights.

Usage (from simulations/):
    python scripts/convergence_check.py --config configs/default.toml --tuned results/tuned_params.json --out results
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rce_sim.config import load_config  # noqa: E402
from rce_sim.controllers import build_controller  # noqa: E402
from rce_sim.experiment import default_tuned, dev_train  # noqa: E402
from rce_sim.metrics import episode_metrics  # noqa: E402
from rce_sim.report import md_table, write_csv  # noqa: E402
from rce_sim.reservoir import Network  # noqa: E402
from rce_sim.scenarios import make_episode, stack  # noqa: E402
from rce_sim.simulate import simulate  # noqa: E402

M_LIST = [1, 2, 4, 8, 16]
M_REF = 32
STAGES = ["1_stationary", "3_cue", "4_polarity"]
ARMS = [("PID", "pid", "pid"), ("STATIC", "rce", "static"), ("ADAPT", "adaptive", "adaptive"), ("RCE", "rce", "rce")]


def run(cfg, ctrl, batch, m):
    rep = ctrl.take(np.zeros(batch["d"].shape[0], dtype=int))
    return simulate(rep, batch, cfg, "eval", m=m)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.toml")
    ap.add_argument("--tuned", default="results/tuned_params.json")
    ap.add_argument("--out", default="results")
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--skip-dev", action="store_true")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    tuned = json.load(open(args.tuned)) if Path(args.tuned).exists() else default_tuned(cfg)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    net = Network(cfg)
    Ts = cfg["time"]["Ts"]
    k_short = int(round(3.0 / Ts))
    eps = [make_episode(st, cfg, "convergence", i) for st in STAGES for i in range(args.seeds)]
    batch = stack(eps)
    rows = []
    t0 = time.time()
    for name, kind, key in ARMS:
        ctrl = build_controller(kind, 1, cfg, tuned[key], net)
        dev_train(ctrl, cfg)  # trained once at the configured m
        ref = run(cfg, ctrl, batch, M_REF)
        ref_rms = np.array([episode_metrics(ref, b, batch["meta"][b], cfg)["rms"] for b in range(len(eps))])
        prev = None
        for m in M_LIST:
            rec = run(cfg, ctrl, batch, m)
            rms = np.array([episode_metrics(rec, b, batch["meta"][b], cfg)["rms"] for b in range(len(eps))])
            dy = np.abs(rec["y"] - ref["y"])
            du = np.abs(rec["u_cmd"] - ref["u_cmd"])
            r = {"arm": name, "m": m, "dt": Ts / m,
                 "max_dy_3s": float(dy[:, :k_short].max()), "max_du_3s": float(du[:, :k_short].max()),
                 "max_dy_full": float(dy.max()), "max_du_full": float(du.max()),
                 "max_drms": float(np.abs(rms - ref_rms).max()),
                 "max_rel_drms": float((np.abs(rms - ref_rms) / ref_rms).max())}
            if "diag_gate" in rec:
                r["gate_mismatch_frac"] = float(np.mean(rec["diag_gate"] != ref["diag_gate"]))
            if prev is not None and r["max_dy_3s"] > 0 and prev["max_dy_3s"] > 0:
                r["order_dy_3s"] = float(np.log2(prev["max_dy_3s"] / r["max_dy_3s"]))
            rows.append(r)
            prev = r
        print(f"  {name}: done ({time.time() - t0:.0f}s)")
    write_csv(out / "convergence.csv", rows)

    dev_rows = []
    if not args.skip_dev:
        ws = {}
        for m in (1, 2, 4, 8):
            c = build_controller("rce", 1, cfg, tuned["rce"], net)
            dev_train(c, cfg, m=m)
            ws[m] = c.w[0].copy()
            print(f"  RCE dev training m={m} done ({time.time() - t0:.0f}s)")
        for m in (1, 2, 4):
            dev_rows.append({"m": m, "rel_l2_diff_w_vs_m8": float(np.linalg.norm(ws[m] - ws[8]) / np.linalg.norm(ws[8])),
                             "l1_w": float(np.abs(ws[m]).sum())})
        dev_rows.append({"m": 8, "rel_l2_diff_w_vs_m8": 0.0, "l1_w": float(np.abs(ws[8]).sum())})
        write_csv(out / "convergence_dev_training.csv", dev_rows)

    L = ["# Integration-step convergence\n",
         f"Reference: RK4 with m = {M_REF} substeps per {Ts} s sample. Episodes: stages {', '.join(STAGES)} x "
         f"{args.seeds} seeds (split `convergence`). Controllers dev-trained once at the configured m = "
         f"{cfg['time']['substeps']}, then evaluated with each m. `order` = log2 of successive short-horizon "
         "errors (4 expected for RK4 until round-off).\n"]
    hdr = ["arm", "m", "max|dy| 0-3 s", "order", "max|du| 0-3 s", "max|dy| full", "max|du| full", "max|Δrms|",
           "gate mismatch"]
    body = [[r["arm"], r["m"], f"{r['max_dy_3s']:.2e}", f"{r.get('order_dy_3s', float('nan')):.2f}",
             f"{r['max_du_3s']:.2e}", f"{r['max_dy_full']:.2e}", f"{r['max_du_full']:.2e}",
             f"{r['max_drms']:.2e}", f"{r.get('gate_mismatch_frac', float('nan')):.4f}"] for r in rows]
    L.append(md_table(hdr, body))
    if dev_rows:
        L.append("\n## RCE development training vs substeps\n")
        L.append("Relative L2 difference of learned control-readout weights after the full development "
                 "curriculum, against m = 8.\n")
        L.append(md_table(["m", "rel. L2 diff of w", "L1 norm of w"],
                          [[r["m"], f"{r['rel_l2_diff_w_vs_m8']:.2e}", f"{r['l1_w']:.3f}"] for r in dev_rows]))
    (out / "convergence.md").write_text("\n".join(L) + "\n")
    print(f"done in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
