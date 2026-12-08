#!/usr/bin/env python3
"""G1B Experiment E: scaling and failure (one factor at a time from the base, N = base size).

Size scaling (N = 8 ... 64) is in B. Here every deployable architecture and the two full-information
references run under each condition with base-tuned settings and base-tuned thresholds (deployment shift is
part of the test; rows `thr=tune`) and with thresholds re-calibrated to the false-alarm target on the
condition's own held-out episodes (`thr=matched`). Environment / network conditions (topology, noise
correlation, common mode) also apply to the development episodes of the deployment; episode-level
conditions (failures, drift, partition, rarity, saturation, structure change) apply to scored episodes only.

    python g1b/scripts/run_e.py --tune g1b/results/tune --out g1b/results/E
"""

from __future__ import annotations

import argparse
import json
from multiprocessing import Pool

from common import load, load_json, nproc, write_csv

from core import arch as A
from core import run as RN
from core.cell import rows_from
from core.env import Deployment, Episode, with_overrides

CONDITIONS = {
    "base": ({}, None),
    "topo_grid": ({"graph": {"kind": "grid"}}, None),
    "topo_smallworld": ({"graph": {"kind": "smallworld"}}, None),
    "latency_1": ({"comm": {"latency": 1.0}}, None),
    "latency_2": ({"comm": {"latency": 2.0}}, None),
    "bandwidth": ({"comm": {"bandwidth": 12}}, None),
    "starvation": ({"comm": {"budget": 2}}, None),
    "noise_corr": ({"noise": {"c": 0.4}}, None),
    "common_mode": ({"noise": {"c": 0.3, "slow_common": True}}, {"common_steps": 3, "common_amp": 1.0}),
    "rare_events": ({}, {"rate_mult": 0.25}),
    "node_fail": ({}, {"node_fail": 0.1}),
    "link_fail": ({}, {"link_fail": 0.2}),
    "drift": ({}, {"drift_frac": 0.1, "drift_amp": 3.0}),
    "partition": ({}, {"partition": True}),
    "saturation": ({}, {"noise_after": 1.5}),
    "structure_change": ({}, {"structure_change": True}),
}
NAMES = list(A.ARCHS) + ["REF_L", "REF_S"]


def groups():
    g = {}
    for c, (ov, _) in CONDITIONS.items():
        g.setdefault(json.dumps(ov, sort_keys=True), []).append(c)
    return g


def job(args):
    name, prm, thr, ov_key, conds, split, N, deps = args
    cfg = with_overrides(load(), json.loads(ov_key))
    dev_ids, _ = RN.episode_ids(cfg)
    prepared = {}
    for d in deps:
        D = Deployment(cfg, split, N, d)
        prepared[d] = A.prepare(name, prm, D, cfg, [Episode(D, e, cfg) for e in dev_ids])
    rows = []
    for c in conds:
        recs = RN.collect(name, prm, cfg, split, N, deps, CONDITIONS[c][1], prepared=prepared)
        rows += rows_from(RN.evaluate(recs, thr, cfg), name, N, c, "tune")
        rows += rows_from(RN.evaluate(recs, RN.tune_thresholds(recs, cfg), cfg), name, N, c, "matched")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tune", default="g1b/results/tune")
    ap.add_argument("--out", default="g1b/results/E")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.tune}/selected.json")
    thr = load_json(f"{a.tune}/thresholds.json")
    split = "test" if a.quick else "eval"
    N = cfg["meta"]["base_size"]
    deps = list(range(2 if a.quick else cfg["protocol"]["eval_deployments_e"]))
    G = groups()
    if a.only:
        keep = set(a.only.split(","))
        G = {k: [c for c in v if c in keep] for k, v in G.items()}
        G = {k: v for k, v in G.items() if v}
    jobs = [(n, sel[n]["prm"], thr[n][str(N)], k, v, split, N, deps) for k, v in G.items() for n in NAMES]
    jobs.sort(key=lambda j: -(len(j[4]) * (3 if j[0] == "ADAPT" else 1)))
    with Pool(nproc()) as pool:
        res = pool.map(job, jobs, chunksize=1)
    write_csv(f"{a.out}/episodes.csv", [r for x in res for r in x])
    print("rows", sum(len(x) for x in res))


if __name__ == "__main__":
    main()
