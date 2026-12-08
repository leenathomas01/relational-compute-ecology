#!/usr/bin/env python3
"""G1B Experiments A and B: information map and coordination architectures at N = 8, 16, 32, 64.

Every deployable architecture and every labelled diagnostic reference is run on the same held-out
deployments with its tune-selected setting and tune-fixed thresholds (rows `thr=tune`), and additionally
with thresholds re-calibrated on the held-out episodes to the same false-alarm target (`thr=matched`,
reported as matched-false-alarm recall). Analytical bounds are computed per event (A/bounds.csv).

    python g1b/scripts/run_ab.py --tune g1b/results/tune --out g1b/results
    python g1b/scripts/run_ab.py --quick --tune /tmp/g1b_tune --out /tmp/g1b_res
"""

from __future__ import annotations

import argparse
from multiprocessing import Pool

from common import load, load_json, nproc, write_csv

from core import arch as A
from core.bounds import event_bound, x_precision_ceiling
from core.cell import eval_cell
from core.env import Deployment, Episode
from core.run import episode_ids


def job(args):
    name, prm, thr, split, N, deps = args
    cfg = load()
    return eval_cell(name, prm, thr, cfg, split, N, deps)


def bounds_job(args):
    split, N, deps = args
    cfg = load()
    _, sc = episode_ids(cfg)
    out = []
    for d in deps:
        D = Deployment(cfg, split, N, d)
        for e in sc:
            ep = Episode(D, e, cfg)
            for ev in ep.events:
                dp, p = event_bound(ev, cfg, D.net.region)
                out.append(dict(N=N, dep=d, ep=e, type=ev["type"], observed=int(ev["observed"]), dprime=dp, p_bound=p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tune", default="g1b/results/tune")
    ap.add_argument("--out", default="g1b/results")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--sizes", default=None)
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.tune}/selected.json")
    thr = load_json(f"{a.tune}/thresholds.json")
    split = "test" if a.quick else "eval"
    deps = list(range(2 if a.quick else cfg["protocol"]["eval_deployments"]))
    sizes = [int(x) for x in a.sizes.split(",")] if a.sizes else cfg["meta"]["sizes"]
    names = list(A.ARCHS) + list(A.REFS)
    jobs = [(n, sel[n]["prm"], thr[n][str(N)], split, N, deps) for N in sorted(sizes, reverse=True) for n in names]
    with Pool(nproc()) as pool:
        res = pool.map(job, jobs, chunksize=1)
        bres = pool.map(bounds_job, [(split, N, deps) for N in sizes])
    rows = [r for x in res for r in x]
    write_csv(f"{a.out}/B/episodes.csv", rows)
    b = [r for x in bres for r in x]
    write_csv(f"{a.out}/A/bounds.csv", b)
    write_csv(f"{a.out}/A/x_precision_ceiling.csv", [dict(x_precision_ceiling=x_precision_ceiling(cfg))])
    print("rows", len(rows), "bound events", len(b))


if __name__ == "__main__":
    main()
