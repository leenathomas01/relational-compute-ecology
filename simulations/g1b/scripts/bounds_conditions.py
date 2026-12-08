#!/usr/bin/env python3
"""A-1 repeated under the noise_corr and common_mode conditions of E (analytical bound only; added after the
held-out runs because run_ab.py computed bounds for the base noise model only — listed as a deviation).

    python g1b/scripts/bounds_conditions.py --out g1b/results/A/bounds_conditions.csv
"""

from __future__ import annotations

import argparse

import numpy as np

from common import load, write_csv

from core.bounds import event_bound
from core.env import Deployment, Episode, with_overrides

CONDS = {"base": {}, "noise_corr": {"noise": {"c": 0.4}}, "common_mode": {"noise": {"c": 0.3, "slow_common": True}}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1b/results/A/bounds_conditions.csv")
    a = ap.parse_args()
    out = []
    for c, ov in CONDS.items():
        cfg = with_overrides(load(), ov)
        vals = {}
        for d in range(cfg["protocol"]["eval_deployments_e"]):
            D = Deployment(cfg, "eval", 32, d)
            for e in (8, 9):
                for ev in Episode(D, e, cfg).events:
                    if ev["observed"]:
                        vals.setdefault(ev["type"], []).append(event_bound(ev, cfg, D.net.region)[1])
        for t, v in vals.items():
            out.append(dict(cond=c, type=t, n=len(v), p_bound=float(np.mean(v))))
            print(c, t, len(v), round(float(np.mean(v)), 3))
    write_csv(a.out, out)


if __name__ == "__main__":
    main()
