#!/usr/bin/env python3
"""Diagnostic figure for the G1.2 report (requires matplotlib).

    python g12/scripts/plot_g12.py
"""
import csv
import sys
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
R = G12 / "results"
COL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]  # validated categorical order
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def load(p):
    return list(csv.DictReader(open(p)))


def style(ax, title):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title(title, fontsize=9.5, color=INK, loc="left")


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 2, figsize=(11, 8), dpi=150)

    # (a) A: anticipation index by representation, S2 ridge and S2 RLS
    rows = load(R / "A" / "episodes.csv")

    def ai(rep, ln):
        c = {(r["realization"], r["seed"]): float(r["pulse_err"]) for r in rows if r["rep"] == rep and r["learner"] == ln and r["stage"] == "3_cue"}
        n = {(r["realization"], r["seed"]): float(r["pulse_err"]) for r in rows if r["rep"] == rep and r["learner"] == ln and r["stage"] == "3_no_cue"}
        return float(np.mean([1 - c[k] / n[k] for k in c])) if c else np.nan
    ax = axs[0, 0]
    reps = ["tdl", "rcb", "efb", "trb", "lres", "nres"]
    x = np.arange(len(reps))
    for j, (ln, lab) in enumerate((("S2_ridge", "offline ridge, observable target"), ("S2_rls", "online RLS, observable target"))):
        y = [ai(r, ln) for r in reps]
        ax.plot(x + (j - 0.5) * 0.18, y, MRK[j], color=COL[j], ms=7, linestyle="none", label=lab)
    g = ai("historical", "G11_RCE_DIRECT")
    ax.axhline(g, color=INK2, linestyle=":", linewidth=1)
    ax.text(5.4, g + 0.02, "G1.1 online RCE", fontsize=7.5, color=INK2, ha="right")
    ax.set_xticks(x, ["delay line", "raised-cos.", "exp. filters", "thresholded\nraised-cos.", "linear\nreservoir", "nonlinear\nreservoir"])
    ax.set_ylim(0, 1)
    ax.set_ylabel("anticipation index (1 = pulse fully pre-empted)", fontsize=8, color=INK)
    ax.legend(fontsize=7.5, frameon=False, loc="lower left")
    style(ax, "A  Matched comparison: conventional banks lead, learning gap closes")

    # (b) C: noise robustness
    ax = axs[0, 1]
    pr = [r for r in load(R / "C" / "probes.csv") if r["regime"] == "tuned@0.05"]
    series = [("rcb", "raised-cosine (linear)"), ("trb", "thresholded raised-cosine"), ("lres", "linear reservoir"),
              ("nres", "nonlinear reservoir"), ("leaky_tanh", "tanh leaky units, no recurrence")]
    for i, (k, lab) in enumerate(series):
        pts = sorted((float(r["noise"]), float(r["r2_pulse+0.04"])) for r in pr if r["rep"] == k)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], "-", marker=MRK[i % 4], color=COL[i], lw=2, ms=6, label=lab)
    ax.set_xscale("log")
    ax.set_xticks([0.05, 0.2, 0.5], ["0.05", "0.2", "0.5"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("cue noise σ", fontsize=8, color=INK)
    ax.set_ylabel("held-out R², pulse 0.04 s ahead", fontsize=8, color=INK)
    ax.set_ylim(0, 1)
    ax.legend(fontsize=7.5, frameon=False, loc="lower left")
    style(ax, "C  Noise robustness comes from input nonlinearity, not recurrence")

    # (c) B: retention by condition, RLS
    ax = axs[1, 0]
    st = load(R / "B" / "streams.csv")
    conds = ["base", "delay_0.25", "delay_0.8", "delay_1.5", "sparse_6s", "sparse_15s", "amp_variable", "noisy_cue",
             "incomplete_cue", "misleading", "quiet_gap"]
    x = np.arange(len(conds))
    for j, (rep, lab) in enumerate((("rcb", "raised-cosine + RLS"), ("nres", "nonlinear reservoir + RLS"))):
        y = [np.nanmean([float(r["retained_r"]) for r in st if r["condition"] == c and r["rep"] == rep and r["variant"] == "S2_rls"]) for c in conds]
        ax.plot(x + (j - 0.5) * 0.2, y, MRK[j], color=COL[j], ms=7, linestyle="none", label=lab)
    ax.axhline(0.75, color=INK2, linestyle=":", linewidth=1)
    ax.text(-0.4, 0.77, "learned if below", fontsize=7.5, color=INK2, ha="left")
    ax.set_xticks(x, [c.replace("_", " ") for c in conds], rotation=40, ha="right")
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("retained relative pulse error r (1 = no anticipation)", fontsize=8, color=INK)
    ax.legend(fontsize=7.5, frameon=False, loc="upper right")
    style(ax, "B  Learning from scratch on 240 s streams (lower is better)")

    # (d) D: pulse error vs communication
    ax = axs[1, 1]
    ep = load(R / "D" / "episodes.csv")
    cm = load(R / "D" / "communication.csv")
    cond = "unit_cue_s0.05"
    pols = {"continuous_direct": ("continuous, all units", (6, 5)), "continuous_sparse": ("continuous, sparse units", (6, -11)),
            "threshold_sparse": ("threshold ≈ surprise gate", (8, 4)), "sod_sparse": ("send-on-delta", (8, -3)),
            "surprise_sparse": ("", (0, 0)), "rcb_continuous": ("continuous", (6, 3)),
            "rcb_threshold": ("threshold", (6, 3)), "rcb_sod": ("send-on-delta", (6, 3))}
    for p, (lab, off) in pols.items():
        y = np.mean([float(r["pulse_err"]) for r in ep if r["condition"] == cond and r["policy"] == p])
        xx = np.mean([float(r["comm_event_frac"]) for r in cm if r["condition"] == cond and r["policy"] == p])
        j = 1 if p.startswith("rcb") else 0
        ax.plot(xx, y, MRK[j + 2], color=COL[j], ms=8, linestyle="none")
        ax.annotate(lab, (xx, y), textcoords="offset points", xytext=off, fontsize=7.5, color=INK)
    ax.plot([], [], MRK[2], color=COL[0], label="reservoir, coupling policy")
    ax.plot([], [], MRK[3], color=COL[1], label="raised-cosine bank fed by the same stream")
    ax.set_xscale("log")
    ax.set_xlim(0.01, 4)
    ax.set_ylim(0, 0.14)
    ax.set_xlabel("communication-event fraction (modeled messages, not energy)", fontsize=8, color=INK)
    ax.set_ylabel("pulse error (n.u.)", fontsize=8, color=INK)
    ax.legend(fontsize=7.5, frameon=False, loc="lower left")
    style(ax, "D  Selective coupling, unit cues, σ = 0.05")
    fig.tight_layout()
    (R / "figures").mkdir(exist_ok=True)
    fig.savefig(R / "figures" / "g12_diagnosis.png")
    print("saved")


MRK = ["o", "s", "D", "^"]

if __name__ == "__main__":
    main()
