#!/usr/bin/env python3
"""Figures from a results directory (optional; requires matplotlib).

    python scripts/plot_results.py --results results
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np

ARMS = ["PID", "STATIC", "ADAPT", "RCE"]
# Validated categorical palette (fixed order); markers give a secondary encoding.
COLORS = {"PID": "#257de0", "STATIC": "#f47230", "ADAPT": "#00b894", "RCE": "#f2a600"}
MARKERS = {"PID": "o", "STATIC": "s", "ADAPT": "D", "RCE": "^"}
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def load_rows(path):
    with open(path) as fh:
        return list(csv.DictReader(fh))


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def rms_by_stage(rows, out, title):
    import matplotlib.pyplot as plt
    stages = list(dict.fromkeys(r["stage"] for r in rows))
    fig, ax = plt.subplots(figsize=(7.2, 0.42 * len(stages) + 1.4), dpi=150)
    offs = np.linspace(-0.27, 0.27, len(ARMS))
    for a, off in zip(ARMS, offs):
        for i, st in enumerate(stages):
            x = np.array([float(r["rms"]) for r in rows if r["arm"] == a and r["stage"] == st])
            y = len(stages) - 1 - i + off
            ax.scatter(x, np.full(len(x), y), s=6, color=COLORS[a], alpha=0.25, linewidths=0)
            ax.scatter([x.mean()], [y], s=34, color=COLORS[a], marker=MARKERS[a], edgecolors="white",
                       linewidths=1.0, label=a if i == 0 else None, zorder=3)
    ax.set_yticks(range(len(stages)))
    ax.set_yticklabels(stages[::-1])
    ax.set_xscale("log")
    ax.set_xlabel("true tracking-error RMS (n.u., log scale; lower is better)", color=INK, fontsize=8)
    ax.set_title(title, color=INK, fontsize=9, loc="left")
    style(ax)
    ax.legend(loc="lower right", fontsize=8, frameon=False, ncol=4, bbox_to_anchor=(1.0, 1.0))
    fig.text(0.01, 0.005, "Large marker = mean; small dots = individual held-out episodes. Digital toy model; not energy.",
             fontsize=6.5, color=INK2)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out)
    plt.close(fig)


def traces(npz, out):
    import matplotlib.pyplot as plt
    z = np.load(npz)
    t = z["t"]
    stages = [s for s in ("3_cue", "4_polarity") if f"RCE__{s}__y" in z]
    fig, axes = plt.subplots(len(ARMS), len(stages), figsize=(7.2, 6.0), dpi=150, sharex=True, squeeze=False)
    for j, st in enumerate(stages):
        ymax = max(np.abs(z[f"{a}__{st}__y"]).max() for a in ARMS)
        for i, a in enumerate(ARMS):
            ax = axes[i, j]
            ax.plot(t, -z[f"{a}__{st}__y"], color=COLORS[a], linewidth=1.0)
            g = z[f"exo__{st}__g"]
            if np.any(g != g[0]):
                ax.axvline(t[np.argmax(g != g[0])], color=INK2, linewidth=0.8, linestyle="--")
            ax.set_ylim(-1.05 * ymax, 1.05 * ymax)
            ax.text(0.01, 0.92, a, transform=ax.transAxes, fontsize=8, color=INK, va="top")
            style(ax)
            if i == 0:
                ax.set_title(f"{st} (held-out seed 0)", fontsize=9, color=INK, loc="left")
        axes[-1, j].set_xlabel("time (s)", fontsize=8, color=INK)
    fig.text(0.005, 0.5, "true tracking error y* − y (n.u.)", rotation=90, va="center", fontsize=8, color=INK)
    fig.text(0.01, 0.005, "Dashed line: actuator polarity inversion. Digital toy model.", fontsize=6.5, color=INK2)
    fig.tight_layout(rect=(0.02, 0.02, 1, 1))
    fig.savefig(out)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--title", default="Held-out evaluation, primary configuration")
    args = ap.parse_args(argv)
    try:
        import matplotlib
        matplotlib.use("Agg")
    except ImportError:
        print("matplotlib not installed; skipping figures")
        return 0
    res = Path(args.results)
    figs = res / "figures"
    figs.mkdir(exist_ok=True)
    rows = [r for r in load_rows(res / "episodes.csv") if r["arm"] in ARMS]
    rms_by_stage(rows, figs / "rms_by_stage.png", args.title)
    if (res / "traces_seed0.npz").exists():
        traces(res / "traces_seed0.npz", figs / "error_traces.png")
    print(f"figures written to {figs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
