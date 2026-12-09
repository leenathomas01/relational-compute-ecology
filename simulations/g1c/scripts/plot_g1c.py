#!/usr/bin/env python3
"""G1C overview figure (written after the held-out runs). Reads results/E/scaling.csv, C/eval.csv, D/eval.csv."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import read_csv  # noqa: E402

COL = dict(R0="#4c72b0", R1="#64b5cd", R2="#8172b2", N1="#c44e52", N2="#dd8452", N3="#e17c05", SA="#55a868", LS="#2f7f3f")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="g1c/results")
    root = Path(ap.parse_args().root)
    Sc = read_csv(root / "E/scaling.csv")
    C = read_csv(root / "C/eval.csv")
    D = read_csv(root / "D/eval.csv")
    sizes = [12, 16, 20, 32, 48, 64]
    fig, ax = plt.subplots(2, 2, figsize=(12, 9))
    for m, c in COL.items():
        ax[0, 0].plot(sizes, [np.mean([r["p"] for r in Sc if r["n"] == n and r["method"] == m]) for n in sizes], "o-", color=c, label=m)
        ax[0, 1].plot(sizes, [np.median([r["tts_visit"] for r in Sc if r["n"] == n and r["method"] == m]) for n in sizes], "o-", color=c, label=m)
    ax[0, 0].axvline(20.5, color="#999", ls=":")
    ax[0, 0].text(21, 0.05, "best-known reference →", fontsize=8, color="#666")
    ax[0, 0].set(xlabel="n", ylabel="P(returned solution optimal)", title="B/E-3: success per run (same interaction budget)")
    ax[0, 1].set(xscale="log", yscale="log", xlabel="n", ylabel="visit-based TTS99* (coupling interactions)", title="B-3/E-3: time to solution")
    ax[0, 0].legend(fontsize=8, ncol=2)
    arms = ["NONE", "G", "L", "P", "RND", "LN"]
    v = [np.mean([r["p_final"] for r in C if r["arm"] == a and r["n"] == 20]) for a in arms]
    lo = [np.mean([r["lost"] for r in C if r["arm"] == a and r["n"] == 20]) for a in arms]
    x = np.arange(len(arms))
    ax[1, 0].bar(x - 0.2, v, 0.4, color="#4c72b0", label="P(final state optimal)")
    ax[1, 0].bar(x + 0.2, lo, 0.4, color="#c44e52", label="lost (optimum visited, then left)")
    ax[1, 0].set_xticks(x)
    ax[1, 0].set_xticklabels(arms)
    ax[1, 0].set(title="C: exploration triggers (n = 20, final state)")
    ax[1, 0].legend(fontsize=8)
    conds = ["rho05", "rho20", "gauge", "unrelated"]
    darms = ["cold", "warm", "persist", "select", "persist_nr", "sa_warm"]
    w = 0.13
    for k, a in enumerate(darms):
        ax[1, 1].bar(np.arange(4) + (k - 2.5) * w, [np.mean([r["p"] for r in D if r["cond"] == c and r["arm"] == a]) for c in conds], w, label=a)
    ax[1, 1].set_xticks(np.arange(4))
    ax[1, 1].set_xticklabels(conds)
    ax[1, 1].set(ylabel="P(optimal) after re-optimization (B/4)", title="D: reuse across related problems")
    ax[1, 1].legend(fontsize=7, ncol=3)
    fig.suptitle("G1C (digital simulation; modeled counts, no energy, no hardware time)", fontsize=11)
    fig.tight_layout()
    (root / "figures").mkdir(exist_ok=True)
    fig.savefig(root / "figures/g1c_overview.png", dpi=120)


if __name__ == "__main__":
    main()
