#!/usr/bin/env python3
"""EXPLORATORY (post hoc, not preregistered): is ADAPT's deficit on CF/X a discovery-speed (experience) limit?

ADAPT (selected setting) and CDIR are given 8, 16 or 32 unlabelled development episodes on the first 6 eval
deployments at N = 32; base-tuned thresholds; scored episodes as in B. Reports CF and X recall, macro recall,
operating tx per block and development-phase (setup) tx.

    python g1b/scripts/explore_adapt_burnin.py --out g1b/results/exploratory
"""

from __future__ import annotations

import argparse
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, write_csv

from core.cell import eval_cell


def job(args):
    name, prm, thr, n_dev, deps = args
    cfg = load()
    cfg["protocol"]["n_dev"] = n_dev
    rows = eval_cell(name, prm, thr, cfg, "eval", 32, deps, matched=False)
    out = dict(arch=name, n_dev=n_dev)
    for t in ("L", "CN", "CF", "P", "W", "X"):
        out[f"{t}_recall"] = sum(r[f"{t}_det"] for r in rows) / max(sum(r[f"{t}_n"] for r in rows), 1)
    out["macro"] = float(np.mean([out[f"{t}_recall"] for t in ("L", "CN", "CF", "P", "W", "X")]))
    out["tx_per_block"] = sum(r["tx"] for r in rows) / sum(r["T"] for r in rows)
    out["setup_tx_per_dev_block"] = np.mean([r["setup_tx_data"] + r["setup_tx_adapt"] for r in rows]) / (n_dev * cfg["protocol"]["T"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tune", default="g1b/results/tune")
    ap.add_argument("--out", default="g1b/results/exploratory")
    a = ap.parse_args()
    sel = load_json(f"{a.tune}/selected.json")
    thr = load_json(f"{a.tune}/thresholds.json")
    deps = list(range(6))
    jobs = [(n, sel[n]["prm"], thr[n]["32"], k, deps) for k in (32, 16, 8) for n in ("ADAPT", "CDIR")]
    with Pool(nproc()) as pool:
        res = pool.map(job, jobs, chunksize=1)
    write_csv(f"{a.out}/adapt_burnin.csv", res)
    for r in res:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    main()
