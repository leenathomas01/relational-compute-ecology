#!/usr/bin/env python3
"""G1A Experiment D — recruit according to utility, not error.

Seven policies decide per item whether to recruit an expensive specialist. Each policy has one
parameter; for each resource price lambda (cost units of decision loss per specialist cost unit)
the parameter minimizing tune-split loss + lambda * specialist cost is fixed, then evaluated on
held-out streams. Frontiers (loss vs calls) are traced by full parameter sweeps.

    python g1a/scripts/run_d.py --out g1a/results/D
    python g1a/scripts/run_d.py --quick --out /tmp/g1a_D
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

G1A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1A))
from core.env import load  # noqa: E402
from core.recruit import C_SPEC, PH, generate, prep, run, summarize_run  # noqa: E402
from core.stats import fmt, mean_ci  # noqa: E402

SPLIT = {"tune": 2, "eval": 3, "test": 9}
GRIDS = {
    "never": [0.0],
    "always": [0.0],
    "fixed_hier": [0.02, 0.05, 0.09, 0.15, 0.3, 0.5],
    "error": [0.05, 0.1, 0.15, 0.2, 0.3, 0.5],
    "confidence": [0.25, 0.5, 1.0, 1.5, 2.0, 3.0],
    "budgeted": [0.02, 0.05, 0.1, 0.2, 0.3, 0.5],
    "utility": [0.005, 0.01, 0.02, 0.05, 0.1, 0.2],
    "oracle": [0.0, 0.01, 0.02, 0.05, 0.1, 0.2],
}
PRICES = [0.002, 0.01, 0.03, 0.1]   # decision-loss units per specialist cost unit


def seed(bs, split, idx):
    return np.random.SeedSequence(bs, spawn_key=(SPLIT[split], 88, idx))


def objective(rows, price):
    return np.mean([r["loss_per_item"] + price * C_SPEC * r["calls_per_item"] for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1a/results/D")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    bs = load()["meta"]["base_seed"]
    q = args.quick
    nt, ne = (2, 2) if q else (4, 16)
    tune = [prep(generate(seed(bs, "test" if q else "tune", i))) for i in range(nt)]
    evl = [prep(generate(seed(bs, "test" if q else "eval", 100 + i))) for i in range(ne)]
    sweep, chosen = [], {}
    tune_res = {}
    for pol, grid in GRIDS.items():
        for par in grid:
            rs = [summarize_run(s, *run(s, pol, par, seed=i)) for i, s in enumerate(tune)]
            tune_res[(pol, par)] = rs
        for price in PRICES:
            chosen[(pol, price)] = min(grid, key=lambda p: objective(tune_res[(pol, p)], price))
    rows = []
    phases = {"all": slice(None), **{k: slice(*v) for k, v in PH.items()}}
    done = {}
    for (pol, price), par in chosen.items():
        for i, s in enumerate(evl):
            key = (pol, par, i)
            if key not in done:
                done[key] = run(s, pol, par, seed=1000 + i)
            calls, dl, ex, ov = done[key]
            for ph, sl in phases.items():
                m = summarize_run(s, calls, dl, ex, ov if ph == "all" else dict(book_ops=np.nan, label_msgs=np.nan), sl)
                rows.append(dict(policy=pol, price=price, param=par, stream=i, phase=ph, **m))
    for pol, grid in GRIDS.items():  # frontier sweep on held-out streams (descriptive)
        for par in grid:
            for i, s in enumerate(evl):
                key = (pol, par, i)
                if key not in done:
                    done[key] = run(s, pol, par, seed=1000 + i)
                m = summarize_run(s, *done[key])
                sweep.append(dict(policy=pol, param=par, stream=i, **m))
    # no-starvation control for the starved phase (is the cap binding?) and exploration-free utility
    extra = []
    for i, s in enumerate(evl):
        for pol, par, kw, lab in (("utility", chosen[("utility", 0.01)], dict(eps=0.0), "utility_no_explore"),
                                  ("utility", chosen[("utility", 0.01)], dict(starve=False), "utility_no_cap"),
                                  ("confidence", chosen[("confidence", 0.01)], dict(starve=False), "confidence_no_cap")):
            m = summarize_run(s, *run(s, pol, par, seed=1000 + i, **kw))
            extra.append(dict(policy=lab, param=par, stream=i, **m))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for fn, rr in (("episodes.csv", rows), ("sweep.csv", sweep), ("extra.csv", extra)):
        with open(out / fn, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0]))
            w.writeheader()
            w.writerows(rr)
    json.dump(dict(chosen={f"{k[0]}|{k[1]}": v for k, v in chosen.items()}, prices=PRICES, grids=GRIDS, n_eval=ne, n_tune=nt,
                   wall_s=round(time.time() - t0, 1)), open(out / "manifest.json", "w"), indent=2)
    summarize(out, rows, sweep)
    print(f"done ({time.time() - t0:.0f}s)")


def summarize(out, rows, sweep):
    L = ["# G1A Experiment D — utility-sensitive recruitment\n",
         "Per item: decision loss (miss 10, false alarm 1) and specialist calls (cost 20 units, payload 50 values). "
         "Parameters chosen on tune streams per price λ (objective: loss + λ·20·calls). 95 % CIs over held-out streams. "
         "ORACLE uses counterfactual outcomes (diagnostic bound only).\n"]
    for price in PRICES:
        L.append(f"## λ = {price}\n")
        L.append("| policy | param | phase | loss/item | calls/item | objective | useful calls | harmful calls | misses | exploration/item |")
        L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for pol in GRIDS:
            for ph in ("all", "nominal", "mismatch", "degraded", "starved"):
                rr = [r for r in rows if r["policy"] == pol and r["price"] == price and r["phase"] == ph]
                lo, ca = mean_ci([r["loss_per_item"] for r in rr]), mean_ci([r["calls_per_item"] for r in rr])
                ob = mean_ci([r["loss_per_item"] + price * C_SPEC * r["calls_per_item"] for r in rr])
                L.append(f"| {pol} | {rr[0]['param']} | {ph} | {fmt(*lo, d=3)} | {fmt(*ca, d=3)} | {fmt(*ob, d=3)} | "
                         f"{np.mean([r['useful_calls'] for r in rr]):.2f} | {np.mean([r['harmful_calls'] for r in rr]):.2f} | "
                         f"{np.mean([r['missed'] for r in rr]):.1f} | {np.mean([r['explore_per_item'] for r in rr]):.3f} |")
        L.append("")
    L.append("## Frontier (held-out, every parameter)\n")
    L.append("| policy | param | loss/item | calls/item | bookkeeping ops/item | label messages/item |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for pol, grid in GRIDS.items():
        for par in grid:
            rr = [r for r in sweep if r["policy"] == pol and r["param"] == par]
            n = rr[0]["n"]
            L.append(f"| {pol} | {par} | {np.mean([r['loss_per_item'] for r in rr]):.3f} | {np.mean([r['calls_per_item'] for r in rr]):.3f} | "
                     f"{np.mean([r['book_ops'] for r in rr]) / n:.2f} | {np.mean([r['label_msgs'] for r in rr]) / n:.2f} |")
    (out / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
