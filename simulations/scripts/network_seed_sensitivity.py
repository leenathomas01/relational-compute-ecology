#!/usr/bin/env python3
"""Sensitivity of the reservoir arms to the random network realization.

The primary run uses one network draw (network_seed = 7, fixed before any run).
This script re-evaluates RCE and STATIC with their already-tuned parameters
(no re-tuning) on other network draws, using the same held-out split.

Usage (from simulations/):
    python scripts/network_seed_sensitivity.py --tuned results/tuned_params.json --out results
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
from rce_sim.experiment import eval_arm  # noqa: E402
from rce_sim.metrics import bootstrap_ci  # noqa: E402
from rce_sim.report import md_table, write_csv  # noqa: E402
from rce_sim.reservoir import Network  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/default.toml")
    ap.add_argument("--tuned", default="results/tuned_params.json")
    ap.add_argument("--out", default="results")
    ap.add_argument("--network-seeds", default="7,101,202,303")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    tuned = json.load(open(args.tuned))
    stages = cfg["splits"]["eval_stages"]
    ns = int(cfg["splits"]["eval_seeds_per_stage"])
    rows = []
    t0 = time.time()
    for s in [int(x) for x in args.network_seeds.split(",")]:
        net = Network(cfg, seed=s)
        for name, key in (("RCE", "rce"), ("STATIC", "static")):
            r, _ = eval_arm(cfg, name, "rce", tuned[key], net, stages, ns)
            for x in r:
                x["network_seed"] = s
            rows += r
            print(f"  network {s} {name} done ({time.time() - t0:.0f}s)")
    write_csv(Path(args.out) / "network_seed_sensitivity.csv", rows)
    seeds = sorted({r["network_seed"] for r in rows})
    L = ["# Network-realization sensitivity (RCE and STATIC, tuned on network 7, not re-tuned)\n",
         f"Mean true-error RMS [bootstrap 95% CI] over {ns} held-out seeds per stage.\n"]
    for name in ("RCE", "STATIC"):
        body = []
        for st in stages:
            row = [st]
            for s in seeds:
                x = np.array([r["rms"] for r in rows if r["arm"] == name and r["stage"] == st and r["network_seed"] == s])
                lo, hi = bootstrap_ci(x, seed=17)
                row.append(f"{x.mean():.3f} [{lo:.3f}, {hi:.3f}]")
            body.append(row)
        L.append(f"## {name}\n")
        L.append(md_table(["stage"] + [f"net {s}" for s in seeds], body) + "\n")
    (Path(args.out) / "network_seed_sensitivity.md").write_text("\n".join(L))
    print(f"done in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
