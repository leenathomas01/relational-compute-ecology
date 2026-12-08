#!/usr/bin/env python3
"""Full G1 protocol: tune -> dev-train -> held-out evaluation -> report.

Usage (from simulations/):
    python scripts/run_experiment.py --config configs/default.toml --out results
    python scripts/run_experiment.py --config configs/smoke.toml --out /tmp/smoke   # fast check
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rce_sim import __version__  # noqa: E402
from rce_sim.config import config_hash, load_config  # noqa: E402
from rce_sim.experiment import arm_specs, default_tuned, eval_arm, tune_arm  # noqa: E402
from rce_sim.report import markdown_report, summarize, write_csv  # noqa: E402
from rce_sim.reservoir import Network  # noqa: E402

TRACE_STAGES = ("3_cue", "4_polarity", "7b_interaction")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="configs/default.toml")
    ap.add_argument("--out", default="results")
    ap.add_argument("--no-tune", action="store_true", help="skip tuning; use config defaults")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    net = Network(cfg)
    print(f"config {args.config} hash {config_hash(cfg)}; network {net.describe()}")

    tuning_rows = []
    if args.no_tune:
        tuned = default_tuned(cfg)
    else:
        tuned = {}
        for arm in ("pid", "static", "adaptive", "rce"):
            best, rows = tune_arm(cfg, arm, net)
            tuned[arm] = best
            tuning_rows += rows
        write_csv(out / "tuning.csv", tuning_rows)
    with open(out / "tuned_params.json", "w") as fh:
        json.dump(tuned, fh, indent=2, sort_keys=True)

    stages = cfg["splits"]["eval_stages"]
    ns = int(cfg["splits"]["eval_seeds_per_stage"])
    rows = []
    ablations = []
    trace_store = {}
    for name, kind, params in arm_specs(cfg, tuned):
        t0 = time.time()
        r, (rec, batch, _) = eval_arm(cfg, name, kind, params, net, stages, ns, keep_rec=True)
        rows += r
        if name not in ("PID", "STATIC", "ADAPT", "RCE"):
            ablations.append(name)
        for b, meta in enumerate(batch["meta"]):
            if meta["stage"] in TRACE_STAGES and meta["idx"] == 0 and name in ("PID", "STATIC", "ADAPT", "RCE"):
                key = f"{name}__{meta['stage']}"
                trace_store[key + "__y"] = rec["y"][b].astype(np.float32)
                trace_store[key + "__u"] = rec["u_a"][b].astype(np.float32)
                if "diag_ghat" in rec:
                    trace_store[key + "__ghat"] = rec["diag_ghat"][b].astype(np.float32)
                trace_store[f"exo__{meta['stage']}__d"] = batch["d"][b].astype(np.float32)
                trace_store[f"exo__{meta['stage']}__cue"] = batch["cue"][b].astype(np.float32)
                trace_store[f"exo__{meta['stage']}__g"] = batch["g"][b].astype(np.float32)
        nb = sum(1 for x in r if x["bounded"] < 1)
        print(f"  evaluated {name:24s} {len(r)} episodes in {time.time() - t0:.1f}s; unbounded {nb}")
    np.savez_compressed(out / "traces_seed0.npz", t=np.arange(int(round(cfg['time']['duration'] / cfg['time']['Ts'])))
                        * cfg["time"]["Ts"], **trace_store)
    write_csv(out / "episodes.csv", rows)
    write_csv(out / "summary.csv", summarize(rows))

    manifest = {
        "rce_sim_version": __version__,
        "config_file": str(args.config),
        "config_hash": config_hash(cfg),
        "config": cfg,
        "python": sys.version,
        "numpy": np.__version__,
        "platform": platform.platform(),
        "network": net.describe(),
        "tuned": not args.no_tune,
        "tuned_params": tuned,
        "eval_stages": stages,
        "eval_seeds_per_stage": ns,
        "eval_seed_scheme": "SeedSequence(base_seed, spawn_key=(split_id=3, idx in 0..n-1, component))",
        "tune_stages": cfg["splits"]["tune_stages"],
        "substeps": cfg["time"]["substeps"],
        "Ts": cfg["time"]["Ts"],
        "duration": cfg["time"]["duration"],
        "burn_in": cfg["time"]["burn_in"],
        "wall_time_s": round(time.time() - t_start, 1),
    }
    with open(out / "manifest.json", "w") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True, default=str)
    (out / "summary.md").write_text(markdown_report(rows, tuning_rows, stages, manifest, ablations))
    print(f"done in {time.time() - t_start:.1f}s -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
