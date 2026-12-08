#!/usr/bin/env python3
"""Overview figure for the G1A report (requires matplotlib).

    python g1a/scripts/plot_g1a.py
"""
import csv
import sys
from pathlib import Path

import numpy as np

G1A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1A))
R = G1A / "results"
COL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#7b61ff", "#5c6670"]
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
MRK = ["o", "s", "D", "^", "v", "P", "X"]


def load(p):
    rows = list(csv.DictReader(open(p)))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
    return rows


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
    fig, axs = plt.subplots(2, 2, figsize=(11, 8.2), dpi=150)

    # A: recall vs downstream ops (base and hi_noise)
    ax = axs[0, 0]
    res, auc = load(R / "A" / "resources.csv"), load(R / "A" / "auc.csv")
    archs = list(dict.fromkeys(r["arch"] for r in res))
    for cond, filled in (("base", True), ("hi_noise", False)):
        for i, a in enumerate(archs):
            rr = [r for r in res if r["arch"] == a and r["cond"] == cond]
            H = sum(r["hours"] for r in rr)
            ds = sum(r["ds_feature_updates"] + r["ds_macs"] for r in rr) / H
            q = [x for x in auc if x["arch"] == a and x["cond"] == cond and x["type"] == "A"][0]["recall_at_matched_fa"]
            ax.plot(ds, q, MRK[i], color=COL[i], ms=8, mfc=COL[i] if filled else "white", mew=1.8, linestyle="none",
                    label=a if filled else None)
    ax.set_xscale("log")
    ax.set_xlabel("downstream ops per hour (feature updates + MACs; modeled counts)", fontsize=8, color=INK)
    ax.set_ylabel("recall of A events at 4 false alarms/h (held-out)", fontsize=8, color=INK)
    ax.set_ylim(0, 0.8)
    ax.legend(fontsize=7.5, frameon=False, ncol=4, loc="upper left")
    ax.text(0.99, 0.02, "filled: base   open: noise ×2", transform=ax.transAxes, ha="right", fontsize=7.5, color=INK2)
    style(ax, "A  Detection quality vs downstream processing")

    # B: analytic vs simulated open fraction
    ax = axs[0, 1]
    an = load(R / "B" / "analytic.csv")
    iid = [r for r in an if r["part"] == "B1_iid"]
    ax.plot([0, 1], [0, 1], color=INK2, lw=1, linestyle=":")
    ax.plot([r["analytic_iid"] for r in iid], [r["sim"] for r in iid], "o", color=COL[0], ms=5, label="independent Gaussian (B1)")
    for j, tau in enumerate((3.0, 10.0, 30.0)):
        rr = [r for r in an if r["part"] == "B2_corr" and r["tau"] == tau]
        ax.plot([r["analytic_iid"] for r in rr], [r["sim"] for r in rr], MRK[j + 1], color=COL[j + 1], ms=6, label=f"AR(1), τ = {tau:g} samples")
    rr = [r for r in an if r["part"] == "B2_t3"]
    ax.plot([r["analytic_iid"] for r in rr], [r["sim"] for r in rr], MRK[4], color=COL[4], ms=6, label="t3 noise (Gaussian formula)")
    ax.set_xlabel("predicted P(open) = 1 − q^N", fontsize=8, color=INK)
    ax.set_ylabel("simulated open fraction", fontsize=8, color=INK)
    ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    style(ax, "B  Gate saturation: theory holds under its assumptions")

    # C: AUC vs memory values
    ax = axs[1, 0]
    st = load(R / "C" / "streams.csv")
    base = ["raw_buffer", "exp_single", "multi_trace", "event_fifo", "reinforced", "protected", "reservoir_sample", "raw_full_REF"]
    lab = {"raw_buffer": "raw buffer", "exp_single": "single trace", "multi_trace": "multi-timescale traces", "event_fifo": "event store (FIFO)",
           "reinforced": "reinforced store", "protected": "protected store", "reservoir_sample": "reservoir sampling", "raw_full_REF": "complete history"}
    offs = {"event_fifo": (6, 4), "protected": (6, -10), "raw_full_REF": (-10, 8), "multi_trace": (6, 4), "exp_single": (6, -4),
            "raw_buffer": (-8, -12), "reinforced": (6, -4), "reservoir_sample": (6, 4)}
    for i, p in enumerate(base):
        rr = [r for r in st if r["policy"] == p]
        m = rr[0]["memory_values"]
        a = np.nanmean([r["auc_all"] for r in rr])
        ax.plot(m, a, MRK[i % 7], color=COL[i % 7], ms=8, linestyle="none")
        ax.annotate(lab[p], (m, a), textcoords="offset points", xytext=offs[p], fontsize=7.5, color=INK,
                    ha="right" if p in ("raw_full_REF", "raw_buffer") else "left")
    ax.set_xscale("log")
    ax.set_xlim(3, 60000)
    ax.set_xlabel("stored values (memory state; learned parameters excluded)", fontsize=8, color=INK)
    ax.set_ylabel("event AUC of the risk model (held-out)", fontsize=8, color=INK)
    ax.set_ylim(0.5, 0.72)
    style(ax, "C  Bounded memory matches the complete history")

    # D: loss vs calls frontier
    ax = axs[1, 1]
    sw = load(R / "D" / "sweep.csv")
    pols = ["never", "always", "fixed_hier", "error", "confidence", "budgeted", "utility"]
    for i, p in enumerate(pols):
        pars = sorted({r["param"] for r in sw if r["policy"] == p})
        xs = [np.mean([r["calls_per_item"] for r in sw if r["policy"] == p and r["param"] == q]) for q in pars]
        ys = [np.mean([r["loss_per_item"] for r in sw if r["policy"] == p and r["param"] == q]) for q in pars]
        o = np.argsort(xs)
        ax.plot(np.array(xs)[o], np.array(ys)[o], "-", marker=MRK[i], color=COL[i], lw=1.5, ms=6, label=p.replace("_", " "))
    rr = [r for r in sw if r["policy"] == "oracle" and r["param"] == 0.0]
    ax.plot(np.mean([r["calls_per_item"] for r in rr]), np.mean([r["loss_per_item"] for r in rr]), "*", color=INK, ms=11, label="oracle (counterfactual)")
    ax.set_xlabel("specialist calls per item", fontsize=8, color=INK)
    ax.set_ylabel("decision loss per item (miss 10, false alarm 1)", fontsize=8, color=INK)
    ax.legend(fontsize=7.5, frameon=False, ncol=2, loc="lower right")
    style(ax, "D  Recruitment frontier: loss vs calls")
    fig.tight_layout()
    (R / "figures").mkdir(exist_ok=True)
    fig.savefig(R / "figures" / "g1a_overview.png")
    print("saved")


if __name__ == "__main__":
    main()
