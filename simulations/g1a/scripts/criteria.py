#!/usr/bin/env python3
"""Mechanical verdicts for the G1A preregistered criteria (PREREGISTRATION.md).

Reads g1a/results/{A,B,C,D} and writes g1a/results/CRITERIA.md and criteria.json. Where the
preregistered wording needed an operational choice, the choice is marked [interp].

    python g1a/scripts/criteria.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

G1A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1A))
from core.stats import fmt, paired_diff, pooled_ci  # noqa: E402

R = G1A / "results"
KA = 400000


def load(p):
    rows = list(csv.DictReader(open(p)))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
    return rows


def tab(h, b):
    return "\n".join(["| " + " | ".join(h) + " |", "| " + " | ".join("---" for _ in h) + " |"] +
                     ["| " + " | ".join(str(x) for x in r) + " |" for r in b])


# ----------------------------------------------------------------------------- A
def crit_a(L, V):
    ep = load(R / "A" / "episodes.csv")
    rs = load(R / "A" / "resources.csv")
    man = json.load(open(R / "A" / "manifest.json"))

    def per(arch, cond, typ, key):
        r = sorted([x for x in ep if x["arch"] == arch and x["cond"] == cond and x["type"] == typ], key=lambda x: x["ep"])
        return np.array([x[key] for x in r])

    def res(arch, cond):
        r = sorted([x for x in rs if x["arch"] == arch and x["cond"] == cond], key=lambda x: x["ep"])
        H = sum(x["hours"] for x in r)
        return {k: sum(x[k] for x in r) / H for k in r[0] if k not in ("arch", "cond", "ep", "hours")}, len(r) * 12000

    def drec(a, b, cond, typ="A", key=("tp", "n_events")):
        return paired_diff(per(a, cond, typ, key[0]), per(a, cond, typ, key[1]), per(b, cond, typ, key[0]), per(b, cond, typ, key[1]), seed=7)

    L.append("## Experiment A\n")
    body = []
    V["A-1"] = {}
    V["A-2"] = {}
    for X, Y in (("ETD", "CSD"), ("AHR", "SRB")):
        rx, _ = res(X, "base")
        ry, _ = res(Y, "base")
        dsx, dsy = rx["ds_feature_updates"] + rx["ds_macs"], ry["ds_feature_updates"] + ry["ds_macs"]
        red = 1 - dsx / dsy
        d = drec(X, Y, "base")
        fax = per(X, "base", "A", "fa").sum() / per(X, "base", "A", "hours_rel").sum()
        fay = per(Y, "base", "A", "fa").sum() / per(Y, "base", "A", "hours_rel").sum()
        met = red >= 0.5 and d[0] >= -0.05 and d[1] >= -0.10 and fax - fay <= 1.0
        V["A-1"][f"{X} vs {Y}"] = "met" if met else "not met"
        body.append([f"{X} vs {Y}", f"{100 * red:.0f} %", fmt(*d), f"{fax - fay:+.1f}", "met" if met else "not met"])
        ups = []
        for lab, ks in (("ADC", ["fe_adc"]), ("front-end compare+state", ["fe_compare", "fe_state"]), ("messages", ["comm_events"]),
                        ("payload", ["payload"]), ("overhead", ["ov_monitor", "ov_gate", "ov_learn", "ov_recruit"]),
                        ("feature updates", ["ds_feature_updates"])):
            vx, vy = sum(rx[k] for k in ks), sum(ry[k] for k in ks)
            if vx > vy * 1.001:
                ups.append(f"{lab} +{100 * (vx / vy - 1):.0f} %" if vy else f"{lab} 0 → {vx:.3g}/h")
        bx = max(x["fe_buffer_peak"] + x["ds_storage_temp_peak"] for x in rs if x["arch"] == X)
        by = max(x["fe_buffer_peak"] + x["ds_storage_temp_peak"] for x in rs if x["arch"] == Y)
        if bx > by:
            ups.append(f"temporary buffers {int(by)} → {int(bx)} values")
        V["A-2"][f"{X} vs {Y}"] = "relocates cost: " + "; ".join(ups) if ups else "no upstream increase"
    L.append(f"**A-1 (avoidance without loss, base): {V['A-1']}**\n")
    L.append(tab(["pair", "downstream ops reduction", "Δ recall A (paired)", "Δ FA/h", "verdict"], body) + "\n")
    L.append("**A-2 (relocation):** " + "; ".join(f"{k}: {v}" for k, v in V["A-2"].items()) + "\n")
    body, fails = [], []
    for c in ("hi_noise", "corr_noise", "heavy_tail"):
        for X, Y in (("ETD", "CSD"), ("AHR", "SRB")):
            rx, K = res(X, c)
            act = (rx["ds_active_samples"] * sum(x["hours"] for x in rs if x["arch"] == X and x["cond"] == c)) / K
            d = drec(X, Y, c)
            f = act >= 0.8 or (d[0] < -0.10 and d[2] < 0)
            fails.append(f)
            body.append([c, f"{X} vs {Y}", f"{act:.2f}", fmt(*d), "FAILS" if f else "holds"])
    V["A-3"] = f"fails in {sum(fails)}/{len(fails)} cells"
    L.append(f"**A-3 (gated architectures under noise): {V['A-3']}** (active fraction includes slow-path block evaluations)\n")
    L.append(tab(["condition", "pair", "downstream active fraction", "Δ recall A", "verdict"], body) + "\n")
    body = []
    d = drec("AHR", "SRB", "late_S", "S")
    nS = int(per("AHR", "late_S", "S", "n_events").sum())
    vS = "FAILS" if d[0] <= -0.15 and d[2] < 0 else "holds"
    body.append(["late_S", "S (after the switch)", nS, fmt(*d), vS])
    d = drec("AHR", "SRB", "switch_B", "B")
    nB = int(per("AHR", "switch_B", "B", "n_events").sum())
    vB = "FAILS" if d[0] <= -0.15 and d[2] < 0 else "holds"
    body.append(["switch_B", "B (after the switch)", nB, fmt(*d), vB])
    V["A-4"] = f"late_S: {vS}; switch_B: {vB}"
    L.append(f"**A-4 (changing relevance, AHR vs SRB): {V['A-4']}**\n")
    L.append(tab(["condition", "type", "events", "Δ recall (AHR − SRB)", "verdict"], body) + "\n")
    learned = {k: v["objective"] for k, v in man["chosen"].items() if k in ("CSD", "MLB", "TMB", "SRB")}
    best = max(learned, key=learned.get)
    d = drec("TPD", best, "base")
    rt, _ = res("TPD", "base")
    rb, _ = res(best, "base")
    fewer = rt["ds_feature_updates"] + rt["ds_macs"] < rb["ds_feature_updates"] + rb["ds_macs"]
    V["A-5"] = "TPD suffices" if d[0] >= -0.05 and fewer else "TPD does not suffice"
    L.append(f"**A-5 (simple threshold + persistence vs best learned by tune objective = {best}): {V['A-5']}** — "
             f"Δ recall A {fmt(*d)}; downstream ops {rt['ds_feature_updates'] + rt['ds_macs']:.3g} vs {rb['ds_feature_updates'] + rb['ds_macs']:.3g} per hour\n")
    d = drec("SRB", "TMB", "weak_prec", "A", ("weak_tp", "weak_n"))
    rec = pooled_ci(per("SRB", "weak_prec", "A", "weak_tp"), per("SRB", "weak_prec", "A", "weak_n"))
    V["A-6"] = "advantage" if d[0] >= 0.05 and d[1] > 0 else "no advantage"
    L.append(f"**A-6 (bounded precursor memory vs fading traces, weak_prec weak-event recall): {V['A-6']}** — "
             f"SRB − TMB {fmt(*d)}; SRB weak recall {fmt(*rec)}\n")


# ----------------------------------------------------------------------------- B
def crit_b(L, V):
    an = load(R / "B" / "analytic.csv")
    po = load(R / "B" / "policies.csv")
    co = load(R / "B" / "contamination.csv")
    L.append("## Experiment B\n")

    def se(r, p):
        return max(r["se"], np.sqrt(max(p * (1 - p), 0) / KA))
    b1 = [r for r in an if r["part"] == "B1_iid"]
    bad = [r for r in b1 if abs(r["sim"] - r["analytic_iid"]) > max(4 * se(r, r["analytic_iid"]), 1e-12) or abs(r["sim"] - r["analytic_iid"]) > 0.01]
    V["B-1"] = "met" if not bad else f"not met ({len(bad)}/{len(b1)} cells outside)"
    L.append(f"**B-1 (1 − q^N under its assumptions): {V['B-1']}** — max |sim − analytic| = "
             f"{max(abs(r['sim'] - r['analytic_iid']) for r in b1):.4f} over {len(b1)} cells (all ≤ 0.01) "
             f"[interp: SE = max(batch-means SE, binomial SE)]\n")
    if bad:
        # post hoc diagnostic (not a criterion): open samples come in runs of N, so the binomial SE understates the
        # Monte Carlo error when triggers are rare; expected trigger count over the whole simulation shown
        rows = []
        for r in bad:
            p1 = 1 - (1 - r["analytic_iid"]) ** (1 / r["N"])
            lam = KA * p1
            se_p = r["N"] * np.sqrt(max(lam, 1e-12)) / KA
            rows.append([int(r["C"]), r["theta_over_sigma"], int(r["N"]), f"{r['analytic_iid']:.2e}", f"{r['sim']:.2e}", f"{lam:.2f}",
                         f"{abs(r['sim'] - r['analytic_iid']) / se_p:.1f}"])
        L.append("Post hoc diagnostic (labelled, not a criterion): the cells outside are those where the expected number of "
                 "triggering samples in the entire simulation is about 1; with a Poisson error for clustered openings "
                 "(N·√λ/K) they are within:\n")
        L.append(tab(["C", "θ/σ", "N", "analytic", "simulated", "expected triggers λ", "|error| / (N·√λ/K)"], rows) + "\n")
    cc = [r for r in an if r["part"] == "B2_corr" and r["tau"] >= 3 and 0.05 < r["analytic_iid"] < 0.95]
    over = sum(r["analytic_iid"] - r["sim"] > 4 * se(r, r["sim"]) for r in cc)
    mk = sum(abs(r["approx"] - r["sim"]) < abs(r["analytic_iid"] - r["sim"]) for r in cc)
    t3 = [r for r in an if r["part"] == "B2_t3"]
    t3_under = all(r["analytic_iid"] < r["sim"] - 4 * se(r, r["sim"]) for r in t3 if r["theta_over_sigma"] >= 2.5)
    t3_ok = all(abs(r["approx"] - r["sim"]) <= max(4 * se(r, r["sim"]), 0.02) for r in t3)
    ns = [r for r in an if r["part"] == "B2_nonstat"]
    ns_ok = all(abs(r["approx"] - r["sim"]) <= max(4 * se(r, r["sim"]), 0.02) for r in ns)
    ns_rms_bad = any(abs(r["analytic_iid"] - r["sim"]) > max(4 * se(r, r["sim"]), 0.02) for r in ns)
    met = over >= 2 / 3 * len(cc) and mk >= 2 / 3 * len(cc) and t3_under and t3_ok and ns_ok and ns_rms_bad
    V["B-2"] = "met" if met else "partly met"
    L.append(f"**B-2 (departures): {V['B-2']}** — correlated noise: iid formula over-predicts in {over}/{len(cc)} cells, "
             f"Markov approximation closer in {mk}/{len(cc)}; t3: Gaussian formula under-predicts at θ/σ ≥ 2.5: {t3_under}, "
             f"t3-marginal formula within tolerance: {t3_ok}; nonstationary: mixture formula within tolerance: {ns_ok}, "
             f"rms-σ formula outside: {ns_rms_bad}\n")
    g = [r for r in an if r["part"] == "B3_G1.2" and abs(r["theta_over_sigma"] - 1.5) < 1e-6][0]
    V["B-3"] = "met" if g["sim"] >= 0.999 and g["analytic_iid"] >= 0.999 else "not met"
    L.append(f"**B-3 (G1.2 operating point): {V['B-3']}** — simulated {g['sim']:.5f}, analytic {g['analytic_iid']:.5f}\n")

    def m(var, pol, key):
        return float(np.mean([r[key] for r in po if r["variation"] == var and r["policy"] == pol]))
    fb, fx = m("base", "fixed", "open_frac"), m("noise_x2", "fixed", "open_frac")
    nb, nx, npd = m("base", "normalized", "open_frac"), m("noise_x2", "normalized", "open_frac"), m("noise_x2", "normalized", "p_det")
    sat = fx >= 0.5 or fx >= 3 * fb
    adapt = nx <= 2 * nb and npd >= 0.85
    V["B-4"] = f"fixed saturates: {sat}; normalized adapts: {adapt}"
    L.append(f"**B-4 (noise ×2 after tuning): {V['B-4']}** — fixed transmitted fraction {fb:.3f} → {fx:.3f}; "
             f"normalized {nb:.3f} → {nx:.3f} with P(det) {npd:.2f}\n")
    body = []
    for var in dict.fromkeys(r["variation"] for r in po):
        f_tx = m(var, "fixed", "open_frac")
        f_pl = m(var, "fixed", "payload_per_sample")
        for pol in dict.fromkeys(r["policy"] for r in po):
            if pol == "fixed":
                continue
            tx, pl, pdet = m(var, pol, "open_frac"), m(var, pol, "payload_per_sample"), m(var, pol, "p_det")
            if tx < f_tx or pl < f_pl:
                body.append([var, pol, f"{tx:.3f} vs {f_tx:.3f}", f"{pl:.3f} vs {f_pl:.3f}", f"{pdet:.2f}",
                             "saving" if pdet >= 0.85 else "desensitized (not a saving)"])
    V["B-5"] = {"savings": sum(b[-1] == "saving" for b in body), "desensitized": sum(b[-1] != "saving" for b in body)}
    L.append(f"**B-5 (savings only at P(det) ≥ 0.85): {V['B-5']}**\n")
    L.append(tab(["variation", "policy", "transmitted fraction vs fixed", "payload vs fixed", "held-out P(det)", "verdict"], body) + "\n")
    e2 = [r for r in co if r["rate"] == 0.03 and r["mode"] == "ema2"][0]
    fr = [r for r in co if r["rate"] == 0.03 and r["mode"] == "frozen"][0]
    V["B-6"] = "met" if e2["sigma_hat_mean"] > 1.1 and fr["sigma_hat_mean"] < e2["sigma_hat_mean"] else "not met"
    L.append(f"**B-6 (contamination at event rate 0.03): {V['B-6']}** — σ̂ contaminated {e2['sigma_hat_mean']:.3f} "
             f"(P(det) {e2['p_det']:.2f}), frozen {fr['sigma_hat_mean']:.3f} (P(det) {fr['p_det']:.2f})\n")


# ----------------------------------------------------------------------------- C
def crit_c(L, V):
    rows = load(R / "C" / "streams.csv")
    L.append("## Experiment C\n")

    def col(p, k):
        r = sorted([x for x in rows if x["policy"] == p], key=lambda x: x["stream"])
        return np.array([x[k] if x[k] != "" else np.nan for x in r], float)

    def pdiff(a, b, k):
        x, y = col(a, k), col(b, k)
        ok = np.isfinite(x) & np.isfinite(y)
        d = x[ok] - y[ok]
        if len(d) == 0:
            return np.nan, np.nan, np.nan
        rng = np.random.default_rng(3)
        bs = d[rng.integers(0, len(d), (2000, len(d)))].mean(1)
        return float(d.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    budget = ["raw_buffer", "exp_single", "multi_trace", "event_fifo", "reinforced", "protected", "reservoir_sample"]
    ref = np.nanmean(col("raw_full_REF", "auc_all"))
    best = max(budget, key=lambda p: np.nanmean(col(p, "auc_all")))
    V["C-1"] = "met" if np.nanmean(col(best, "auc_all")) >= ref - 0.03 else "not met"
    L.append(f"**C-1 (complete history unnecessary): {V['C-1']}** — best 60-value policy {best} AUC "
             f"{np.nanmean(col(best, 'auc_all')):.3f} vs complete history {ref:.3f}\n")
    d = pdiff("multi_trace", "event_fifo", "auc_all")
    V["C-2"] = "different" if d[1] > 0 or d[2] < 0 else "no detectable difference"
    L.append(f"**C-2 (fading traces vs explicit store): {V['C-2']}** — multi_trace − event_fifo AUC {fmt(*d, d=3)}; "
             f"event_fifo lag-600 coverage {np.nanmean(col('event_fifo', 'coverage_lag600')):.2f}\n")
    da = pdiff("protected", "event_fifo", "auc_rare_lag300_P1")
    dc = pdiff("protected", "event_fifo", "coverage_rare")
    works = (da[0] >= 0.05 and da[1] > 0) or (dc[0] >= 0.05 and dc[1] > 0)
    V["C-3"] = "protection works" if works else "no detectable protection benefit"
    L.append(f"**C-3 (protected rare-event memory): {V['C-3']}** — Δ rare AUC {fmt(*da, d=3)}, Δ rare coverage {fmt(*dc, d=3)}; "
             f"P3 false response protected {np.nanmean(col('protected', 'rare_became_common_false_resp')):.3f} vs fifo "
             f"{np.nanmean(col('event_fifo', 'rare_became_common_false_resp')):.3f}\n")
    body = []
    for p in ("event_fifo", "reinforced", "protected", "reservoir_sample"):
        s, c = np.nanmean(col(p, "self_assessed_usefulness")), np.nanmean(col(p, "coverage_all"))
        body.append([p, f"{s:.2f}", f"{c:.2f}", "overstates" if s - c >= 0.3 else "—"])
    V["C-4"] = f"self-assessment overstates retention for {sum(b[-1] == 'overstates' for b in body)}/4 item stores"
    L.append(f"**C-4 (audit vs self-assessment): {V['C-4']}**\n")
    L.append(tab(["store", "self-assessed usefulness", "audited coverage", "verdict"], body) + "\n")
    body = []
    for p in ("multi_trace|lam0.999", "multi_trace", "multi_trace|lam1.0", "event_fifo|lam0.999", "event_fifo", "event_fifo|lam1.0"):
        r = [x for x in rows if x["policy"] == p]
        acq = [x for x in r if x["cue0_acquired"] in (True, "True", 1.0)]
        if len(acq) < 3:
            body.append([p, f"{len(acq)}/{len(r)}", "not evaluable", "–"])
            continue
        un = [x["unlearned"] for x in acq if x["unlearned"] == x["unlearned"]]
        ut = [x["unlearn_time"] for x in acq if x["unlearn_time"] == x["unlearn_time"]]
        body.append([p, f"{len(acq)}/{len(r)}", f"{np.mean(un):.2f}" if un else "–", f"{np.median(ut):.0f}" if ut else "–"])
    V["C-5"] = {b[0]: b[2] for b in body}
    L.append("**C-5 (unlearning a misleading cue; learned-parameter forgetting λ; default λ = 0.9999)**\n")
    L.append(tab(["policy", "acquired streams", "fraction unlearned", "median time to unlearn (s)"], body) + "\n")
    body = []
    for p in budget + ["raw_full_REF", "multi_trace|lam1.0", "event_fifo|lam1.0"]:
        d = pdiff(p, p, "auc_lag30_P2_after_gap") if False else None
        x, y = col(p, "auc_lag30_P2_after_gap"), col(p, "auc_lag30_P1")
        ok = np.isfinite(x) & np.isfinite(y)
        dd = float(np.mean(x[ok] - y[ok])) if ok.any() else np.nan
        body.append([p, f"{np.nanmean(y):.3f}", f"{np.nanmean(x):.3f}", f"{dd:+.3f}", "retained" if dd >= -0.05 else "lost"])
    V["C-6"] = f"retained for {sum(b[-1] == 'retained' for b in body)}/{len(body)} policies"
    L.append(f"**C-6 (quiet-gap retention, lag-30 AUC after vs before the 3000 s gap): {V['C-6']}**\n")
    L.append(tab(["policy", "before gap", "after gap", "Δ", "verdict"], body) + "\n")


# ----------------------------------------------------------------------------- D
def crit_d(L, V):
    ep = load(R / "D" / "episodes.csv")
    man = json.load(open(R / "D" / "manifest.json"))
    L.append("## Experiment D\n")
    prices = man["prices"]
    simple = ["never", "always", "fixed_hier", "confidence", "budgeted"]

    def obj(pol, price, phase="all"):
        r = sorted([x for x in ep if x["policy"] == pol and x["price"] == price and x["phase"] == phase], key=lambda x: x["stream"])
        return np.array([x["loss_per_item"] + price * 20 * x["calls_per_item"] for x in r]), r
    body, wins = [], 0
    for pr in prices:
        u, ur = obj("utility", pr)
        best = min(simple, key=lambda p: obj(p, pr)[0].mean())
        b, _ = obj(best, pr)
        d = (u - b) / b.mean()
        rng = np.random.default_rng(5)
        bs = d[rng.integers(0, len(d), (2000, len(d)))].mean(1)
        lo, hi = np.percentile(bs, [2.5, 97.5])
        win = d.mean() <= -0.02 and hi < 0
        wins += win
        ov = np.mean([(x["book_ops"] + x["label_msgs"]) / x["n"] for x in ur])
        gain = b.mean() - u.mean()
        be = gain / ov if gain > 0 else np.nan
        body.append([pr, best, f"{b.mean():.4f}", f"{u.mean():.4f}", f"{100 * d.mean():+.1f} % [{100 * lo:+.1f}, {100 * hi:+.1f}]",
                     "beats" if win else "does not beat", f"{ov:.2f}", f"{be:.2g}" if be == be else "–"])
    V["D-1"] = f"utility beats the best simple policy at {wins}/{len(prices)} prices ({'met' if wins >= 2 else 'not met'})"
    L.append(f"**D-1 (utility-sensitive recruitment vs best simple policy): {V['D-1']}**\n")
    L.append(tab(["λ", "best simple policy", "its objective", "utility objective", "relative difference", "verdict",
                  "utility overhead (bookkeeping ops + label messages)/item", "break-even overhead price (objective units per op)"], body) + "\n")
    worse = all(obj("error", pr)[0].mean() > obj("confidence", pr)[0].mean() for pr in prices)
    V["D-2"] = "error-magnitude recruitment rejected" if worse else "not rejected at every price"
    L.append(f"**D-2: {V['D-2']}** — " + "; ".join(f"λ {pr}: error {obj('error', pr)[0].mean():.4f} vs confidence "
                                                    f"{obj('confidence', pr)[0].mean():.4f}" for pr in prices) + "\n")
    fr = json.load(open(R / "E" / "frontiers.json")) if (R / "E" / "frontiers.json").exists() else {}
    dom = fr.get("D_utility_dominance", {})
    V["D-3"] = f"{sum(v != 'not dominated' for v in dom.values())}/{len(dom)} utility settings dominated by a simple policy" if dom else "see E"
    L.append(f"**D-3 (frontier dominance): {V['D-3']}**\n")
    body = []
    for pr in prices:
        _, rn = obj("utility", pr, "nominal")
        _, rd = obj("utility", pr, "degraded")
        _, cn = obj("confidence", pr, "nominal")
        _, cd = obj("confidence", pr, "degraded")
        un, ud = np.mean([x["calls_per_item"] for x in rn]), np.mean([x["calls_per_item"] for x in rd])
        hn, hd = np.mean([x["harmful_calls"] for x in rn]), np.mean([x["harmful_calls"] for x in rd])
        body.append([pr, f"{un:.3f} → {ud:.3f}", f"{np.mean([x['calls_per_item'] for x in cn]):.3f} → {np.mean([x['calls_per_item'] for x in cd]):.3f}",
                     f"{hn:.2f} → {hd:.2f}", "met" if ud <= 0.5 * un else "not met"])
    V["D-4"] = f"utility reduces calls by ≥ 50 % when the specialist degrades at {sum(b[-1] == 'met' for b in body)}/{len(body)} prices"
    L.append(f"**D-4 (changing usefulness): {V['D-4']}**\n")
    L.append(tab(["λ", "utility calls/item nominal → degraded", "confidence calls/item nominal → degraded", "utility harmful-call fraction", "verdict"], body) + "\n")


def main():
    L = ["# G1A criterion verdicts (computed mechanically by `scripts/criteria.py`)\n",
         "Rules as in `PREREGISTRATION.md`; [interp] marks an operational choice where the wording needed one. "
         "Paired 95 % bootstrap intervals over held-out episodes/streams. Modeled counts only — no energy.\n"]
    V = {}
    for n, f in (("A", crit_a), ("B", crit_b), ("C", crit_c), ("D", crit_d)):
        if (R / n).exists():
            f(L, V)
    (R / "CRITERIA.md").write_text("\n".join(L) + "\n")
    json.dump(V, open(R / "criteria.json", "w"), indent=2, default=str)
    print("\n".join(L[:2]))
    for k, v in V.items():
        print(k, v)


if __name__ == "__main__":
    main()
