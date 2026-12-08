#!/usr/bin/env python3
"""G1B overview figure (matplotlib). Reads results/B, E, D; writes results/figures/g1b_overview.png."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import load, read_csv  # noqa: E402

from core.env import TYPES  # noqa: E402

ARCH = ("CC", "CET", "FLN", "DMP", "HIER", "CDIR", "ADAPT")
COL = dict(CC="#4c72b0", CET="#55a868", FLN="#c44e52", DMP="#8172b2", HIER="#ccb974", CDIR="#64b5cd", ADAPT="#e17c05",
           REF_L="#333333", REF_S="#777777")


def macro(rows, types):
    return np.mean([sum(r[f"{t}_det"] for r in rows) / max(sum(r[f"{t}_n"] for r in rows), 1) for t in types])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="g1b/results")
    a = ap.parse_args()
    root = Path(a.root)
    cfg = load()
    B = read_csv(root / "B/episodes.csv")
    sel = lambda rows, **k: [r for r in rows if all(r[x] == v for x, v in k.items())]  # noqa: E731
    ref = sel(B, arch="REF_S", N=32, cond="base", thr="tune")
    types = [t for t in TYPES if sum(r[f"{t}_n"] for r in ref) >= cfg["protocol"]["min_events"]]
    fig, ax = plt.subplots(2, 2, figsize=(12, 9))
    # (a) frontier at N = 32
    x = ax[0, 0]
    for n in ARCH:
        rs = sel(B, arch=n, N=32, cond="base", thr="tune")
        tx = sum(r["tx"] for r in rs) / sum(r["T"] for r in rs)
        x.scatter(tx, macro(rs, types), color=COL[n], s=60, zorder=3)
        x.annotate(n, (tx, macro(rs, types)), textcoords="offset points", xytext=(5, 4), fontsize=9)
    for n in ("REF_L", "REF_S"):
        x.axhline(macro(sel(B, arch=n, N=32, cond="base", thr="tune"), types), color=COL[n], ls="--", lw=1)
        x.text(0.02, macro(sel(B, arch=n, N=32, cond="base", thr="tune"), types) + 0.003, n, fontsize=8, color=COL[n],
               transform=x.get_yaxis_transform())
    x.set_xscale("log")
    x.set_xlabel("transmissions per block (all purposes, modeled)")
    x.set_ylabel("macro recall (tune thresholds)")
    x.set_title("A/B: quality vs communication, N = 32")
    # (b) scaling
    x = ax[0, 1]
    for n in ARCH:
        xs, ys = [], []
        for N in cfg["meta"]["sizes"]:
            rs = sel(B, arch=n, N=N, cond="base", thr="tune")
            rN = sel(B, arch="REF_S", N=N, cond="base", thr="tune")
            tN = [t for t in TYPES if sum(r[f"{t}_n"] for r in rN) >= cfg["protocol"]["min_events"]]
            det = sum(r[f"{t}_det"] for r in rs for t in tN)
            xs.append(N)
            ys.append(sum(r["tx"] for r in rs) / max(det, 1))
        x.plot(xs, ys, "o-", color=COL[n], label=n)
    x.set_xscale("log", base=2)
    x.set_yscale("log")
    x.set_xlabel("nodes N")
    x.set_ylabel("transmissions per correct detection")
    x.set_title("E-1: scaling")
    x.legend(fontsize=8)
    # (c) per type at N = 32
    x = ax[1, 0]
    names = list(ARCH) + ["REF_L"]
    w = 0.8 / len(names)
    for k, n in enumerate(names):
        rs = sel(B, arch=n, N=32, cond="base", thr="tune")
        v = [sum(r[f"{t}_det"] for r in rs) / max(sum(r[f"{t}_n"] for r in rs), 1) for t in TYPES]
        x.bar(np.arange(len(TYPES)) + k * w, v, w, color=COL[n], label=n)
    x.set_xticks(np.arange(len(TYPES)) + 0.4 - w / 2)
    x.set_xticklabels(TYPES)
    x.set_ylabel("recall (observed events)")
    x.set_title("B: recall by event type, N = 32")
    x.legend(fontsize=7, ncol=4)
    # (d) conditions
    x = ax[1, 1]
    if (root / "E/episodes.csv").exists():
        E = read_csv(root / "E/episodes.csv")
        conds = list(dict.fromkeys(r["cond"] for r in E))
        for k, n in enumerate(("CC", "CET", "FLN", "CDIR", "ADAPT")):
            v = [macro(sel(E, arch=n, cond=c, thr="matched"), types) for c in conds]
            x.plot(v, np.arange(len(conds)) + (k - 2) * 0.12, "o", color=COL[n], label=n, ms=5)
        x.set_yticks(np.arange(len(conds)))
        x.set_yticklabels(conds, fontsize=8)
        x.set_xlabel("matched-false-alarm macro recall")
        x.set_title("E-2: conditions (N = 32)")
        x.legend(fontsize=7)
    fig.suptitle("G1B (digital simulation; modeled counts, no energy)", fontsize=11)
    fig.tight_layout()
    (root / "figures").mkdir(exist_ok=True, parents=True)
    fig.savefig(root / "figures/g1b_overview.png", dpi=120)
    print("saved")


if __name__ == "__main__":
    main()
