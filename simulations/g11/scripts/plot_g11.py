#!/usr/bin/env python3
"""Diagnostic figure for the G1.1 report (optional; requires matplotlib).

    python g11/scripts/plot_g11.py --results g11/results
"""
import argparse
import csv
from pathlib import Path

import numpy as np

COL = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # validated categorical order
MRK = ["o", "s", "D", "^"]
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="g11/results")
    R = Path(ap.parse_args().results)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = list(csv.DictReader(open(R / "A" / "main.csv")))
    lags = [float(k.split("_")[-1]) for k in rows[0] if k.startswith("r2_lag_")]
    series = [("G1_deployed_closed_loop", "G1_as_deployed", "G1 RCE as deployed (closed loop)"),
              ("fast_only", "G1_params", "cue → fast reservoir only (G1 access)"),
              ("direct_all", "retuned", "cue → all reservoirs"),
              ("rcb", "fixed", "raised-cosine delay bank (60 features)")]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=150, gridspec_kw={"width_ratios": [1.1, 1]})
    for i, (m, rg, lab) in enumerate(series):
        r = [x for x in rows if x["method"] == m and x["regime"] == rg][0]
        a1.plot(lags, [float(r[f"r2_lag_{l_}"]) for l_ in lags], color=COL[i], marker=MRK[i], markersize=4,
                linewidth=2, label=lab)
    a1.set_xscale("log")
    a1.set_ylim(-0.05, 1.0)
    a1.set_xlabel("lag (s, log scale)", fontsize=8, color=INK)
    a1.set_ylabel("held-out R² of the past cue", fontsize=8, color=INK)
    a1.set_title("A · Cue memory in the states (open loop unless stated)", fontsize=9, color=INK, loc="left")
    a1.legend(fontsize=7, frameon=False, loc="upper right")
    style(a1)
    D = list(csv.DictReader(open(R / "D" / "episodes.csv")))
    X = list(csv.DictReader(open(R / "D" / "exploratory_offline_readout.csv")))
    arms = [("ADAPT", D, False), ("STATIC_DIRECT", D, False), ("RCE_G1", D, False), ("RCE_DIRECT", D, False),
            ("RCE_MIN", D, False), ("RESERVOIR_FF_OFFLINE", X, True), ("RCB_FF_OFFLINE", X, True)]
    vals, los, his = [], [], []
    rng = np.random.default_rng(4)
    for a, src, _ in arms:
        def v(st):
            rs = sorted([r for r in src if r["arm"] == a and r["stage"] == st], key=lambda r: int(r["seed_idx"]))
            return np.array([float(r["pulse_excess"]) for r in rs])
        ai = 1 - v("3_cue") / v("3_no_cue")
        bs = ai[rng.integers(0, len(ai), (2000, len(ai)))].mean(1)
        vals.append(ai.mean())
        los.append(ai.mean() - np.quantile(bs, 0.025))
        his.append(np.quantile(bs, 0.975) - ai.mean())
    y = np.arange(len(arms))[::-1]
    for yi, (a, _, ex), v_, lo, hi in zip(y, arms, vals, los, his):
        a2.barh(yi, v_, height=0.6, color="white" if ex else COL[0], edgecolor=COL[0], hatch="///" if ex else None,
                linewidth=1.2)
        a2.errorbar(v_, yi, xerr=[[lo], [hi]], color=INK, capsize=2, linewidth=1)
        a2.text(v_ + hi + 0.02, yi, f"{v_:.2f}", va="center", fontsize=7, color=INK)
    a2.axvline(0.25, color=INK2, linestyle="--", linewidth=0.8)
    a2.set_yticks(y)
    a2.set_yticklabels([a.replace("_FF_OFFLINE", " + offline readout*") for a, _, _ in arms], fontsize=7)
    a2.set_xlim(0, 1)
    a2.set_xlabel("anticipation index (1 − pulse error with cue / without cue)", fontsize=8, color=INK)
    a2.set_title("D · Use of a valid cue when feedback is too late", fontsize=9, color=INK, loc="left")
    style(a2)
    fig.text(0.01, 0.01, "* post-hoc exploratory diagnostic (hatched), not preregistered. Dashed line: preregistered "
             "threshold 0.25. Error bars: bootstrap 95% CI over 20 held-out seeds. Digital toy model.", fontsize=6.5,
             color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    (R / "figures").mkdir(exist_ok=True)
    fig.savefig(R / "figures" / "diagnosis.png")


if __name__ == "__main__":
    main()
