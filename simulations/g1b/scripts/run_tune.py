#!/usr/bin/env python3
"""G1B tuning: hyperparameters per architecture at the base size and alarm thresholds per size.

Only `tune` deployments are used (disjoint from `eval`). Rule (preregistered): for each setting, alarm
thresholds are set on the tune episodes at the false-alarm target; the setting with the highest macro
recall is found and the cheapest setting (transmissions per block) within 0.02 of it is selected.

    python g1b/scripts/run_tune.py --out g1b/results/tune
    python g1b/scripts/run_tune.py --quick --out /tmp/g1b_tune      # test split, debugging only
"""

from __future__ import annotations

import argparse
import time
from multiprocessing import Pool

from common import load, nproc, save_json, write_csv

from core import arch as A
from core import run as RN
from core.env import TYPES


def job(args):
    name, k, prm, split, N, deps = args
    cfg = load()
    t = time.time()
    recs = RN.collect(name, prm, cfg, split, N, deps)
    thr = RN.tune_thresholds(recs, cfg)
    rows = RN.evaluate(recs, thr, cfg)
    s = RN.summarize(rows, cfg)
    out = dict(arch=name, setting=k, N=N, prm=prm, macro=RN.macro(s), tx_per_block=RN.tx_per_block(rows),
               thr=thr, secs=time.time() - t)
    for ty in TYPES:
        out[f"{ty}_recall"] = s[ty]["recall"]
        out[f"{ty}_fa"] = s[ty]["fa"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1b/results/tune")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    split = "test" if a.quick else "tune"
    nd = 2 if a.quick else cfg["protocol"]["tune_deployments"]
    deps = list(range(nd))
    N0 = cfg["meta"]["base_size"]
    names = list(A.ARCHS) + list(A.REFS)
    jobs = [(n, k, p, split, N0, deps) for n in names for k, p in enumerate(A.settings(n, cfg))]
    with Pool(nproc()) as pool:
        res = pool.map(job, jobs, chunksize=1)
    write_csv(f"{a.out}/tuning.csv", res)
    sel = {}
    for n in names:
        rs = [r for r in res if r["arch"] == n]
        best = max(r["macro"] for r in rs)
        ok = [r for r in rs if r["macro"] >= best - 0.02]
        sel[n] = min(ok, key=lambda r: r["tx_per_block"])
    save_json(f"{a.out}/selected.json", {n: dict(setting=r["setting"], prm=r["prm"], macro=r["macro"],
                                                 tx_per_block=r["tx_per_block"]) for n, r in sel.items()})
    # thresholds per size for the selected settings
    jobs = [(n, sel[n]["setting"], sel[n]["prm"], split, N, deps) for n in names for N in cfg["meta"]["sizes"]]
    with Pool(nproc()) as pool:
        res2 = pool.map(job, jobs, chunksize=1)
    thr = {}
    for r in res2:
        thr.setdefault(r["arch"], {})[str(r["N"])] = r["thr"]
    save_json(f"{a.out}/thresholds.json", thr)
    write_csv(f"{a.out}/tune_by_size.csv", res2)
    for n in names:
        print(n, sel[n]["prm"], round(sel[n]["macro"], 3), round(sel[n]["tx_per_block"], 2))


if __name__ == "__main__":
    main()
