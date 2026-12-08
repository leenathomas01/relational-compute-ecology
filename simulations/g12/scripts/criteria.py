#!/usr/bin/env python3
"""Mechanical verdicts for the G1.2 preregistered criteria (PREREGISTRATION.md §2-§6).

Reads g12/results/{A,B,C,D} and writes g12/results/CRITERIA.md. Implements the rules as written;
interpretations needed where the preregistration was not fully explicit are marked [interp].

    python g12/scripts/criteria.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
from m12.metrics import fmt, hier_diff  # noqa: E402

R = G12 / "results"


def load(p):
    rows = list(csv.DictReader(open(p)))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
    return rows


def mat(rows, f, key, by=("realization", "seed")):
    sel = [r for r in rows if f(r)]
    a = sorted({str(r[by[0]]) for r in sel})
    b = sorted({r[by[1]] for r in sel})
    M = np.full((max(len(a), 1), max(len(b), 1)), np.nan)
    for r in sel:
        M[a.index(str(r[by[0]])), b.index(r[by[1]])] = r[key]
    return M


def tab(h, b):
    return "\n".join(["| " + " | ".join(h) + " |", "| " + " | ".join("---" for _ in h) + " |"] +
                     ["| " + " | ".join(str(x) for x in r) + " |" for r in b])


def rule(d, thr=0.10):
    """A-1 rule on a relative paired difference (a - b)/b: 'advantage' for a, 'b dominates', or none."""
    m, lo, hi = d
    if m <= -thr and hi < 0:
        return "advantage"
    if m >= thr and lo > 0:
        return "dominated"
    return "no detectable difference"


# ----------------------------------------------------------------------------- A
def crit_a(L, V):
    rows = load(R / "A" / "episodes.csv")
    best = json.load(open(R / "A" / "manifest.json"))["best_conventional_by_validation"]
    F = lambda rep, ln, st: (lambda r: r["rep"] == rep and r["learner"] == ln and r["stage"] == st)  # noqa: E731

    def rel(a, b, ln, key="pulse_err", st="3_cue"):
        return hier_diff(mat(rows, F(a, ln, st), key), mat(rows, F(b, ln, st), key), seed=21, relative=True)

    L.append(f"## Experiment A (best conventional bank by validation: **{best}**)\n")
    body, a1 = [], {}
    for r in ("nres", "lres"):
        for ln in ("S1_ridge", "S2_ridge"):
            d = rel(r, best, ln)
            fc = rel(r, best, ln, "false_cue", "3_cue_shuffled")
            rm = rel(r, best, ln, "rms", "1_stationary")
            v = rule(d)
            if v == "advantage" and not (fc[0] <= 0.10 and rm[0] <= 0.10):
                v = "advantage on pulse error offset by false-cue/RMS cost"
            a1[(r, ln)] = v
            body.append([r, ln, fmt(*d, pct=True), fmt(*fc, pct=True), fmt(*rm, pct=True), v])
    met = any(all(a1[(r, ln)] == "advantage" for ln in ("S1_ridge", "S2_ridge")) for r in ("nres", "lres"))
    V["A-1"] = "met" if met else "not met"
    L.append(f"**A-1 (independent representation utility vs {best}): {V['A-1'].upper()}**\n")
    L.append(tab(["reservoir", "readout", "pulse error (rel.)", "shuffled false-cue (rel.)", "stationary RMS (rel.)",
                  "verdict"], body) + "\n")
    V["A-1_detail"] = a1
    body = []
    for ln in ("S1_ridge", "S2_ridge"):
        d = rel("trb", "rcb", ln)
        body.append([ln, fmt(*d, pct=True), rule(d)])
    L.append("**A-2 (trb vs rcb, descriptive)**\n")
    L.append(tab(["readout", "trb vs rcb pulse error", "verdict (trb)"], body) + "\n")
    body, a3 = [], []
    for rep in ("tdl", "rcb", "efb", "trb", "lres", "nres"):
        d = hier_diff(mat(rows, F(rep, "S2_ridge", "3_cue"), "pulse_err"), mat(rows, F(rep, "S1_ridge", "3_cue"), "pulse_err"),
                      seed=22, relative=True)
        ok = d[0] <= 0.10
        a3.append(ok)
        body.append([rep, fmt(*d, pct=True), "met" if ok else "not met"])
    V["A-3"] = f"met for {sum(a3)}/6 representations"
    L.append(f"**A-3 (observable S2 supervision within 10 % of privileged S1, ridge): {V['A-3']}**\n")
    L.append(tab(["representation", "S2 vs S1 pulse error", "verdict"], body) + "\n")

    def ai(rep, ln):
        c = mat(rows, F(rep, ln, "3_cue"), "pulse_err")
        n = mat(rows, F(rep, ln, "3_no_cue"), "pulse_err")
        return float(np.nanmean(1 - c / n))
    online = ["S1_nlms", "S1_rls", "S1_nlms_cuegate", "S2_nlms", "S2_rls", "S2_nlms_cuegate", "S2_fx_open",
              "S2_fx_closed", "S2_fx_closed_cuegate"]
    body, a4 = [], {}
    for rep in ("rcb", "lres", "nres"):
        a4[rep] = False
        for ln in online:
            if not any(r["rep"] == rep and r["learner"] == ln for r in rows):
                continue
            d = rel(rep, rep, ln) if False else hier_diff(mat(rows, F(rep, ln, "3_cue"), "pulse_err"),
                                                         mat(rows, F(rep, "S2_ridge", "3_cue"), "pulse_err"), seed=23, relative=True)
            a = ai(rep, ln)
            ok = d[0] <= 0.20 and a >= 0.5
            a4[rep] |= ok
            body.append([rep, ln, fmt(*d, pct=True), f"{a:.2f}", "yes" if ok else "no"])
    V["A-4"] = "met for " + ", ".join(k for k, v in a4.items() if v) if any(a4.values()) else "not met"
    L.append(f"**A-4 (online learner within 20 % of S2 ridge and AI ≥ 0.5): {V['A-4']}** "
             "[interp: met for a representation if at least one validation-selected learner satisfies both]\n")
    L.append(tab(["representation", "learner", "pulse error vs S2 ridge", "AI", "satisfies"], body) + "\n")
    chain = [("historical", "G11_RCE_DIRECT", "G1.1 RCE (integrated, own error, gated fx-NLMS)"),
             ("nres", "S2_fx_closed", "separate FF branch, closed-loop error, fx (closed)"),
             ("nres", "S2_fx_open", "… fx (open-plant eligibility)"),
             ("nres", "S2_nlms", "observable target, NLMS"), ("nres", "S2_rls", "observable target, RLS"),
             ("nres", "S2_ridge", "observable target, ridge"), ("nres", "S1_ridge", "privileged target, ridge"),
             ("historical", "G11_RESERVOIR_FF_OFFLINE", "G1.1 offline reservoir FF (refit, fresh seeds)"),
             (best, "S2_ridge", f"best conventional ({best}), observable, ridge"),
             ("historical", "G11_RCB_FF_OFFLINE", "G1.1 offline RCB FF (refit, fresh seeds)"),
             ("historical", "G11_ADAPT", "G1.1 adaptive predictive controller")]
    body = [[desc, f"{ai(rep, ln):.2f}"] for rep, ln, desc in chain if any(r["rep"] == rep and r["learner"] == ln for r in rows)]
    L.append("**A-5 (decomposition of the G1.1 online/offline gap, descriptive; AI on fresh held-out seeds)**\n")
    L.append(tab(["arm", "anticipation index"], body) + "\n")
    L.append("ORACLE (privileged S1 command) has pulse error 0 with and without cues, so its AI is undefined.\n")


# ----------------------------------------------------------------------------- B
def crit_b(L, V):
    rows = load(R / "B" / "streams.csv")
    main = ["S2_nlms", "S2_rls", "S2_fx_closed"]
    L.append("## Experiment B\n")
    body, b1 = [], {}
    for rep in ("rcb", "nres"):
        b1[rep] = False
        for v in main:
            rs = [r for r in rows if r["condition"] == "base" and r["rep"] == rep and r["variant"] == v]
            fr = np.mean([np.isfinite(r["acq_events"]) for r in rs]) if rs else np.nan
            b1[rep] |= fr >= 0.75
            body.append([rep, v, f"{fr:.2f}"])
    V["B-1"] = "met" if all(b1.values()) else ("met for " + ", ".join(k for k, x in b1.items() if x) if any(b1.values()) else "not met")
    L.append(f"**B-1 (base: some learner acquires in ≥ 75 % of streams, per representation): {V['B-1'].upper()}**\n")
    L.append(tab(["rep", "learner", "fraction of streams acquiring"], body) + "\n")
    conds = list(dict.fromkeys(r["condition"] for r in rows))
    learned = {}
    for rep in ("rcb", "nres"):
        for v in main:
            for c in conds:
                rs = [r for r in rows if r["condition"] == c and r["rep"] == rep and r["variant"] == v]
                if rs:
                    learned[(rep, v, c)] = float(np.mean([r["learned"] for r in rs]))
    body = [[c] + [f"{learned.get((rep, v, c), np.nan):.2f}" for rep in ("rcb", "nres") for v in main] for c in conds]
    L.append("**B-2 (fraction of streams that learned, retention r ≤ 0.75)**\n")
    L.append(tab(["condition"] + [f"{rep} {v}" for rep in ("rcb", "nres") for v in main], body) + "\n")
    adv = [f"{c} ({v}): {'nres' if learned[('nres', v, c)] >= 0.75 else 'rcb'} only" for c in conds for v in main
           if ("rcb", v, c) in learned and ("nres", v, c) in learned
           and (learned[("rcb", v, c)] >= 0.75) != (learned[("nres", v, c)] >= 0.75)]
    V["B-2"] = "; ".join(adv) if adv else "no condition separates the representations"
    L.append(f"Conditions where exactly one representation reaches 75 %: {V['B-2']}\n")
    body, sens = [], []
    for rep in ("rcb", "nres"):
        ref = [r["retained_r"] for r in rows if r["condition"] == "base" and r["rep"] == rep and r["variant"] == "S2_fx_closed"]
        for v in ("S2_fx_closed_tau_x0.25", "S2_fx_closed_tau_x4", "S2_fx_closed_D-5", "S2_fx_closed_D+5"):
            x = [r["retained_r"] for r in rows if r["condition"] == "base" and r["rep"] == rep and r["variant"] == v]
            if not x:
                continue
            d = float(np.nanmean(x) - np.nanmean(ref))
            s = abs(d) > 0.10
            sens.append(s)
            body.append([rep, v, f"{np.nanmean(ref):.2f}", f"{np.nanmean(x):.2f}", f"{d:+.2f}", "sensitive" if s else "insensitive"])
    V["B-3"] = f"sensitive in {sum(sens)}/{len(sens)} mismatch variants"
    L.append(f"**B-3 (eligibility mismatch): {V['B-3']}**\n")
    L.append(tab(["rep", "variant", "matched retention r", "variant retention r", "Δ", "verdict"], body) + "\n")
    body = []
    for (rep, v) in sorted({(r["rep"], r["variant"]) for r in rows if r["condition"] == "misleading"}):
        rs = [r for r in rows if r["condition"] == "misleading" and r["rep"] == rep and r["variant"] == v]
        el = [r for r in rs if np.isfinite(r.get("unlearned", np.nan))]
        nl = sum(r["learned"] for r in rs)
        verdict = "not evaluable" if len(el) < 3 else f"{sum(r['unlearned'] for r in el) / len(el):.2f}"
        body.append([rep, v, f"{int(nl)}/{len(rs)}", len(el), verdict])
    L.append("**B-4 (unlearning after cues become misleading; only streams that learned and then acted falsely)**\n")
    L.append(tab(["rep", "learner", "learned before switch", "eligible", "fraction unlearned"], body) + "\n")
    body = []
    for (rep, v) in sorted({(r["rep"], r["variant"]) for r in rows if r["condition"] == "quiet_gap"}):
        rs = [r for r in rows if r["condition"] == "quiet_gap" and r["rep"] == rep and r["variant"] == v and r["learned"] == 1.0]
        if not rs:
            body.append([rep, v, 0, "–", "not evaluable"])
            continue
        d = float(np.nanmean([r["quiet_r_after"] - r["quiet_r_before"] for r in rs]))
        body.append([rep, v, len(rs), f"{d:+.2f}", "met" if d <= 0.10 else "not met"])
    L.append("**B-5 (retention across an 80 s quiet gap: r after − r before ≤ 0.10, learned streams)**\n")
    L.append(tab(["rep", "learner", "learned streams", "Δr", "verdict"], body) + "\n")


# ----------------------------------------------------------------------------- C
def crit_c(L, V):
    pr = load(R / "C" / "probes.csv")
    co = load(R / "C" / "contrasts.csv")
    au = load(R / "C" / "audit_max_abs_x.csv")
    T = ["pulse+0.04", "pulse+0.2"]
    L.append("## Experiment C\n")
    rep = [c for c in co if c["regime"] == "G1.1_code"]
    body = [[c["noise"]] + [fmt(c[f"d_{t}"], c[f"d_{t}_lo"], c[f"d_{t}_hi"], 2) for t in T] for c in rep]
    r02 = [c for c in rep if c["noise"] == 0.2]
    V["C-0"] = "met" if r02 and r02[0]["d_pulse+0.04_lo"] > 0 else "not met"
    L.append(f"**C-0 (replication of the G1.1 high-noise reservoir advantage, fresh seeds): {V['C-0'].upper()}**\n")
    L.append(tab(["σ", "G1.1 reservoir − G1.1 rcb, R² +0.04 s", "… +0.2 s"], body) + "\n")
    P = {(r["regime"], r["noise"], r["rep"]): r for r in pr}
    body, c1 = [], []
    for regime in ("tuned@0.05", "tuned@0.2"):
        for nz in (0.2, 0.5):
            if (regime, nz, "nres") not in P:
                continue
            for t in T:
                bestc = max(("trb", "refb", "sefb"), key=lambda k: P[(regime, nz, k)][f"r2_{t}"])
                bc, nr = P[(regime, nz, bestc)][f"r2_{t}"], P[(regime, nz, "nres")][f"r2_{t}"]
                lin = max(P[(regime, nz, k)][f"r2_{t}"] for k in ("tdl", "rcb", "efb"))
                ok = bc >= nr - 0.05
                if regime == "tuned@0.05":
                    c1.append(ok)
                body.append([regime, nz, t, f"{nr:.2f}", f"{bestc} {bc:.2f}", f"{lin:.2f}",
                             "reproduced by conventional nonlinear" if ok else "reservoir-specific"])
    V["C-1"] = ("reproduced by conventional nonlinear features" if c1 and all(c1) else
                "reservoir-specific in some cells" if c1 else "n/a")
    L.append(f"**C-1 (competent nonlinear conventional banks, primary regime tuned@0.05): {V['C-1'].upper()}**\n")
    L.append(tab(["regime", "σ", "target", "nres R²", "best nonlinear conventional", "best linear conventional", "verdict"], body) + "\n")
    body = []
    for c in co:
        if c["regime"] in ("G1.1_code",):
            continue
        cells = []
        for t in T:
            d, lo, hi = c[f"d_{t}"], c[f"d_{t}_lo"], c[f"d_{t}_hi"]
            contrib = c["factor"] != "capacity" and abs(d) >= 0.05 and (lo > 0 or hi < 0)
            cells.append(fmt(d, lo, hi, 2) + (" **contributes**" if contrib else ""))
        body.append([c["regime"], c["noise"], c["contrast"], c["factor"]] + cells)
    L.append("**C-2 (factor contrasts: contributes if |Δ| ≥ 0.05 R² and CI excludes 0; capacity rows are levels, not contrasts)**\n")
    L.append(tab(["regime", "σ", "contrast", "factor", "Δ +0.04 s", "Δ +0.2 s"], body) + "\n")
    body = [[a["config"], a["regime"], f"{a['logged_max_abs_x (final state)']:.3f}", f"{a['trajectory_max_abs_x']:.3f}",
             f"{a['q99_abs_x']:.3f}", f"{a['q999_abs_x']:.3f}"] for a in au]
    mx = max(a["trajectory_max_abs_x"] for a in au)
    V["C-3"] = f"G1.1 logged final-state values; trajectory maximum up to {mx:.2f}"
    L.append(f"**C-3 (audit of G1.1 max_abs_x): {V['C-3']}**\n")
    L.append(tab(["configuration", "regime", "logged (final state)", "trajectory max", "99th pct", "99.9th pct"], body) + "\n")


# ----------------------------------------------------------------------------- D
def crit_d(L, V):
    rows = load(R / "D" / "episodes.csv")
    cm = load(R / "D" / "communication.csv")
    F = lambda c, p: (lambda r: r["condition"] == c and r["policy"] == p)  # noqa: E731
    conds = list(dict.fromkeys(r["condition"] for r in rows))

    def comm(c, p, k):
        return float(np.nanmean([x[k] for x in cm if x["condition"] == c and x["policy"] == p]))

    def rel(c, a, b):
        return hier_diff(mat(rows, F(c, a), "pulse_err"), mat(rows, F(c, b), "pulse_err"), seed=31, relative=True)
    L.append("## Experiment D\n")
    body, d1 = [], []
    for c in conds:
        for p in ("threshold_sparse", "sod_sparse", "surprise_sparse"):
            d = rel(c, p, "continuous_sparse")
            cf = comm(c, p, "comm_event_frac")
            ok = d[2] < 0.10 and cf <= 0.3
            d1.append(ok)
            body.append([c, p, fmt(*d, pct=True), f"{cf:.3f}", "sufficient" if ok else "not sufficient"])
    V["D-1"] = f"sufficient in {sum(d1)}/{len(d1)} policy × condition cells"
    L.append(f"**D-1 (sparse policy within 10 % of continuous sparse coupling, ≤ 30 % communication): {V['D-1']}**\n")
    L.append(tab(["condition", "policy", "pulse error vs continuous_sparse", "comm-event fraction", "verdict"], body) + "\n")
    body, d2 = [], False
    for c in conds:
        if not c.startswith("weak"):
            continue
        d = rel(c, "surprise_sparse", "threshold_sparse")
        dm = comm(c, "threshold_sparse", "missed_weak_cue_frac") - comm(c, "surprise_sparse", "missed_weak_cue_frac")
        ok = (d[0] <= -0.10 and d[2] < 0) or dm >= 0.10
        d2 |= ok
        body.append([c, fmt(*d, pct=True), f"{dm:+.3f}", "justified" if ok else "not justified"])
    V["D-2"] = "justified" if d2 else "not justified"
    L.append(f"**D-2 (surprise predictor vs simple threshold detector): {V['D-2'].upper()}**\n")
    L.append(tab(["condition", "surprise vs threshold pulse error", "fewer missed weak cues", "verdict"], body) + "\n")
    body, d3 = [], []
    for c in conds:
        for a, b in (("threshold_sparse", "rcb_threshold"), ("sod_sparse", "rcb_sod"), ("continuous_direct", "rcb_continuous")):
            d = rel(c, a, b)
            v = rule(d)
            if (a, b) != ("continuous_direct", "rcb_continuous"):
                d3.append(v == "advantage")
            body.append([c, f"{a} vs {b}", fmt(*d, pct=True), {"advantage": "reservoir better", "dominated": "conventional better"}.get(v, v)])
    V["D-3"] = ("reservoir-specific benefit in some cells" if any(d3) else "no reservoir-specific benefit")
    L.append(f"**D-3 (reservoir coupling vs event-triggered conventional bank): {V['D-3'].upper()}**\n")
    L.append(tab(["condition", "comparison (reservoir vs conventional)", "relative pulse error", "verdict"], body) + "\n")


def main():
    L = ["# G1.2 criterion verdicts (computed mechanically by `scripts/criteria.py`)\n",
         "Rules exactly as in `PREREGISTRATION.md`; [interp] marks an interpretation of a rule that was "
         "not fully explicit. Relative differences are (a − b)/b with 95 % hierarchical paired bootstrap CIs.\n"]
    V = {}
    for name, f in (("A", crit_a), ("B", crit_b), ("C", crit_c), ("D", crit_d)):
        if (R / name).exists():
            f(L, V)
    a1_fail = V.get("A-1") == "not met"
    c1_conv = str(V.get("C-1", "")).startswith("reproduced")
    d3_none = V.get("D-3") == "no reservoir-specific benefit"
    rec = ("RECOMMEND THE SIMPLER ARCHITECTURE (fixed feedback + conventional feature bank + standard learner)"
           if a1_fail and c1_conv and d3_none else
           "no general recommendation by the rule; see the report for conditional effects")
    L.insert(2, f"**Recommendation rule (§6):** A-1 {V.get('A-1')}; C-1 {V.get('C-1')}; D-3 {V.get('D-3')} → **{rec}**\n")
    (R / "CRITERIA.md").write_text("\n".join(L))
    json.dump({k: v for k, v in V.items() if not k.endswith("_detail")}, open(R / "criteria.json", "w"), indent=2)
    print("\n".join(L[:3]))


if __name__ == "__main__":
    main()
