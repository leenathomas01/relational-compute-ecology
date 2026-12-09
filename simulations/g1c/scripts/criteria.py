#!/usr/bin/env python3
"""G1C mechanical verdicts (rules as preregistered; [interp] marks operational choices).

    python g1c/scripts/criteria.py --root g1c/results
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from common import load_json, read_csv, save_json

NB = 2000


def ci_mean(x, seed=0):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return (np.nan, np.nan, np.nan)
    b = x[np.random.default_rng(seed).integers(0, len(x), (NB, len(x)))].mean(1)
    return (float(x.mean()), *np.percentile(b, [2.5, 97.5]).tolist())


def paired(rows, key_a, key_b, field, by=("inst",), filt=None):
    """Paired difference A - B over matching keys."""
    A = {tuple(r[k] for k in by): r[field] for r in rows if r[key_a[0]] == key_a[1] and (filt is None or filt(r))}
    B = {tuple(r[k] for k in by): r[field] for r in rows if r[key_b[0]] == key_b[1] and (filt is None or filt(r))}
    ks = sorted(set(A) & set(B))
    return ci_mean([A[k] - B[k] for k in ks]), len(ks)


def fmt(t, d=3):
    m, lo, hi = t
    return "–" if m != m else f"{m:+.{d}f} [{lo:+.{d}f}, {hi:+.{d}f}]"


def fm(t, d=3):
    m, lo, hi = t
    return "–" if m != m else f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


def table(head, rows):
    s = "| " + " | ".join(head) + " |\n| " + " | ".join("---" for _ in head) + " |\n"
    return s + "".join("| " + " | ".join(str(x) for x in r) + " |\n" for r in rows)


def med(x):
    x = np.asarray(x, float)
    return float(np.median(x)) if len(x) else np.nan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="g1c/results")
    a = ap.parse_args()
    root = Path(a.root)
    V, md = {}, ["# G1C criterion verdicts (computed by `scripts/criteria.py`)\n",
                 "Rules as in `PREREGISTRATION.md`. 95 % bootstrap intervals over instances (paired where methods share "
                 "instances). Modeled counts only — no energy, no hardware time.\n"]
    # ------------------------------------------------------------------ A
    ch = load_json(root / "A/checks.json")
    md.append("## A — correctness\n")
    rows = [[k, ch[k]["passed"]] for k in ("two_element", "triangle", "rings", "dissipation", "convergence")]
    V["A-1..A-5"] = {k: ch[k]["passed"] for k in ("two_element", "triangle", "rings", "dissipation", "convergence")}
    md.append(table(["check", "passed"], rows))
    t = ch["triangle"]
    md.append(f"\nTriangle: XY minimum {t['analytic_xy_min']}, Ising minimum {t['ising_min']} ({t['n_ground']} ground states), "
              f"relaxation gap {t['relaxation_gap']:.2f}; binary state at K = 0 eigenvalues {np.round(t['eig_binary_K0'], 6).tolist()}; "
              f"SHIL threshold {t['shil_threshold']:.3f}.\n")
    md.append("\nRings: " + "; ".join(f"n={r['n']}: Ising {r['ising_min']:.0f}, XY {r['xy_min']:.3f}, gap {r['gap']:.3f}, "
                                      f"starts reaching XY min {r['frac_runs_to_xy_min']:.2f}" for r in ch["rings"]["rings"]) + "\n")
    d = ch["dissipation"]
    md.append(f"\nDissipation: gradient identity rel. error {d['grad_identity_max_rel_err']:.1e}; max energy change along RK4 "
              f"{d['max_energy_increase_rk4']:.1e}; phase-sum drift symmetric {d['phase_sum_drift_symmetric']:.1e}, "
              f"non-reciprocal (a = 1) {d['phase_sum_drift_nonreciprocal']:.2f}; Jacobian asymmetry {d['jacobian_asymmetry_nonreciprocal']:.3f}.\n")
    c = ch["convergence"]
    md.append(f"\nA-5 convergence: pooled p at dt 0.1 = {c['pooled_p_dt01']:.3f}, dt 0.025 = {c['pooled_p_dt0025']:.3f}; "
              f"same decoded final state in {np.mean([r['agree_01_0025'] for r in c['rows']]):.2f} of runs.\n")
    nm = ch["nonreciprocal_motion"]
    md.append("\nFixed non-reciprocal coupling at K = 0 (n = 12): " + "; ".join(
        f"{r['fam']} a={r['a']}: nonstationary {r['frac_nonstationary']:.2f}, descent violations {r['descent_violation_rate']:.2f}" for r in nm) + "\n")
    rel = read_csv(root / "A/relaxation.csv")
    tab = []
    for fam in ("sk", "reg3", "torus"):
        for n in (12, 16, 20):
            rs = [r for r in rel if r["fam"] == fam and r["n"] == n]
            tab.append([fam, n, f"{np.mean([r['gap_observed'] for r in rs]):.2f}", all(r["rounding_never_below"] for r in rs),
                        f"{np.mean([r['p_round_opt'] for r in rs]):.2f}", f"{np.mean([r['p_shil_opt'] for r in rs]):.2f}",
                        f"{np.nanmean([r['rho_E0_H_xy'] for r in rs]):.2f}", f"{np.nanmean([r['misordered_pairs_shil'] for r in rs]):.2f}"])
    V["A-6"] = dict(rounding_never_below=all(r["rounding_never_below"] for r in rel),
                    misordered_pairs_mean=float(np.nanmean([r["misordered_pairs_shil"] for r in rel])))
    md.append("\n**A-6 relaxation and decoding** (eval instances, 32 runs each)\n\n")
    md.append(table(["family", "n", "observed XY gap (E* − min E₀)", "rounding never below E*", "p(rounded XY optimal)",
                     "p(SHIL decoded optimal)", "Spearman ρ(E₀, H)", "misordered pairs (SHIL)"], tab))
    des = read_csv(root / "A/nr_destabilization.csv")
    tab = []
    V["A-7"] = {}
    for K in (0.5, 1.0, 2.0):
        for av in (0.5, 1, 2, 4, 8):
            rs = [r for r in des if r["K"] == K and r["a"] == av and r["stable_symmetric"]]
            o = [r["destabilized"] for r in rs if r["optimal"]]
            no = [r["destabilized"] for r in rs if not r["optimal"]]
            tab.append([K, av, len(rs), f"{np.mean(o):.2f}" if o else "–", f"{np.mean(no):.2f}" if no else "–"])
            V["A-7"][f"K{K}_a{av}"] = dict(optimal=float(np.mean(o)) if o else None, nonoptimal=float(np.mean(no)) if no else None)
    md.append("\n**A-7** fraction of stable binary end states destabilized by W = S + aA (optimal vs non-optimal states)\n\n")
    md.append(table(["K", "a", "stable states", "optimal destabilized", "non-optimal destabilized"], tab))
    # ------------------------------------------------------------------ B
    B = read_csv(root / "B/eval.csv")
    sel = load_json(root / "B/selected.json")
    meths = ["R0", "R1", "R2", "N1", "N2", "N3", "SA", "LS"]
    md.append("\n## B — reciprocity versus exploration (held-out)\n")
    md.append("Selected settings: " + "; ".join(f"{m} {sel[m]['prm']}" for m in meths) + "\n\n")
    tab = []
    for n in (12, 16, 20):
        for m in meths:
            rs = [r for r in B if r["method"] == m and r["n"] == n]
            tab.append([n, m, fm(ci_mean([r["p"] for r in rs])), f"{np.mean([r['p_final'] for r in rs]):.3f}",
                        f"{med([r['tts99'] for r in rs]):.3g} / {med([r['tts_visit'] for r in rs]):.3g}", f"{np.nanmedian([r['median_first_hit'] for r in rs]):.3g}",
                        f"{np.mean([r['gap_rel'] for r in rs]):.4f}", f"{np.mean([r.get('lost', np.nan) for r in rs]):.3f}",
                        f"{np.mean([r.get('nonstationary', np.nan) for r in rs]):.2f}", f"{np.mean([r.get('unlocked', np.nan) for r in rs]):.2f}",
                        f"{np.mean([1.0 if r['p'] == 0 else 0.0 for r in rs]):.2f}"])
    md.append(table(["n", "method", "p (returned, exact optimum)", "p final state", "median TTS99 at budget / visit-based (interactions)",
                     "median time-to-target", "mean relative gap", "lost", "nonstationary", "unlocked", "instances never solved"], tab))
    b20 = [r for r in B if r["n"] == 20]
    viol = {m: sum(r["c_descent_viol"] for r in B if r["method"] == m) for m in ("R0", "R1")}
    V["B-1"] = dict(met=bool(all(v == 0 for v in viol.values())), violations=viol)
    pooled = {m: np.mean([r["p"] for r in b20 if r["method"] == m]) for m in ("R0", "R1", "R2")}
    best_r = max(pooled, key=pooled.get)
    d2, k = paired(b20, ("method", "N3"), ("method", best_r), "p")
    V["B-2"] = dict(best_reciprocal=best_r, delta=d2, met=bool(d2[0] >= 0.05 and d2[1] > 0))
    tts = {m: med([r["tts_visit"] for r in b20 if r["method"] == m]) for m in meths}
    tts_b = {m: med([r["tts99"] for r in b20 if r["method"] == m]) for m in meths}
    V["B-3"] = dict(tts_visit_n20=tts, tts99_at_budget_n20=tts_b, ratio_N3_SA=tts["N3"] / tts["SA"], ratio_N3_LS=tts["N3"] / tts["LS"],
                    competitive=bool(tts["N3"] <= tts["SA"] or tts["N3"] <= tts["LS"]))
    b4 = {}
    for m in ("N1", "N2", "N3"):
        rs = [r for r in b20 if r["method"] == m]
        b4[m] = dict(p_ret=float(np.mean([r["p"] for r in rs])), p_final=float(np.mean([r["p_final"] for r in rs])),
                     lost=float(np.mean([r["lost"] for r in rs])), nonstationary=float(np.mean([r["nonstationary"] for r in rs])),
                     descent_viol_rate=float(sum(r["c_descent_viol"] for r in rs) / max(sum(r["c_descent_checks"] for r in rs), 1)),
                     final_improves=bool(np.mean([r["p_final"] for r in rs]) >= pooled[best_r] - 0.02))
    V["B-4"] = b4
    d5, _ = paired(b20, ("method", "N1"), ("method", "R0"), "p")
    V["B-5"] = dict(delta_N1_R0=d5)
    md.append(f"\n**B-1** descent violations R0/R1: {viol} → {'met' if V['B-1']['met'] else 'not met'}\n")
    md.append(f"\n**B-2** N3 − best reciprocal ({best_r}) at n = 20: {fmt(d2)} over {k} instances → **{'met' if V['B-2']['met'] else 'not met'}**\n")
    md.append(f"\n**B-3** median visit-based TTS99 (best restart length) at n = 20: " + ", ".join(f"{m} {tts[m]:.3g}" for m in meths) +
              "; at the fixed budget: " + ", ".join(f"{m} {tts_b[m]:.3g}" for m in meths) +
              f"; N3/SA = {V['B-3']['ratio_N3_SA']:.1f}, N3/LS = {V['B-3']['ratio_N3_LS']:.1f} → competitive: **{V['B-3']['competitive']}**\n")
    md.append("\n**B-4** " + "; ".join(f"{m}: returned {v['p_ret']:.3f}, final {v['p_final']:.3f}, lost {v['lost']:.3f}, nonstationary "
                                      f"{v['nonstationary']:.2f}, E-increase rate {v['descent_viol_rate']:.2f}, final ≥ best reciprocal − 0.02: {v['final_improves']}"
                                      for m, v in b4.items()) + "\n")
    md.append(f"\n**B-5** N1 − R0 at n = 20: {fmt(d5)}\n")
    # resource table (E-1)
    md.append("\n## E-1 — resources per run at n = 20 (means; modeled counts, separate categories)\n\n")
    cols = [("sim_time", "sim time"), ("c_steps", "steps"), ("c_interactions", "coupling interactions"), ("c_obj_evals", "objective evals"),
            ("c_monitor_values", "global monitoring values"), ("c_local_monitor", "local monitoring"), ("c_decode_ops", "decode ops"),
            ("c_switches", "switches"), ("c_adapt_ops", "adaptation ops"), ("c_init_reset", "init/reset"), ("c_readout", "readout")]
    tab = []
    for m in meths:
        rs = [r for r in b20 if r["method"] == m]
        vals = []
        for cn, _ in cols:
            if cn == "c_steps":  # [deviation] the steps counter was not multiplied by the batch size; steps = T / dt
                vals.append(f"{np.nanmean([r['sim_time'] for r in rs]) / 0.1:.0f}" if m not in ("SA", "LS") else "nan")
            else:
                vals.append(f"{np.nanmean([r.get(cn, np.nan) for r in rs]):.3g}")
        tab.append([m] + vals)
    md.append(table(["method"] + [c[1] for c in cols], tab))
    md.append("\nDiscrete methods: interactions are the budget (they run to the same budget); their first-visit counts are the "
              "time-to-target column in B.\n")
    # ------------------------------------------------------------------ C
    C = read_csv(root / "C/eval.csv")
    csel = load_json(root / "C/selected.json")
    arms = ["G", "L", "P", "RND", "LN", "NONE"]
    md.append("\n## C — can exploration remain local?\n")
    md.append("Selected: " + "; ".join(f"{k} {v['prm']}" for k, v in csel.items()) +
              f"; RND activation fraction {csel['RND'].get('on_frac', float('nan')):.4f} vs L target {csel['RND'].get('target', float('nan')):.4f}\n\n")
    tab = []
    for n in (20, 16):
        for arm in arms:
            rs = [r for r in C if r["arm"] == arm and r["n"] == n]
            tab.append([n, arm, fm(ci_mean([r["p_final"] for r in rs])), f"{np.mean([r['p_ret'] for r in rs]):.3f}",
                        f"{np.mean([r['lost'] for r in rs]):.3f}", f"{np.mean([r['on_frac'] for r in rs]):.4f}",
                        f"{np.mean([r['switches_per_node_100t'] for r in rs]):.2f}", f"{np.nanmean([r['enrich'] for r in rs]):.2f}",
                        f"{np.nanmean([r['frac_starts_aligned'] for r in rs]):.2f}", f"{np.mean([r['nonstationary'] for r in rs]):.2f}",
                        f"{np.mean([r['unlocked'] for r in rs]):.2f}", f"{np.mean([r['init_sensitivity'] for r in rs]):.3f}",
                        f"{np.mean([r['monitor_values'] for r in rs]):.0f} / {np.mean([r['local_monitor'] for r in rs]):.0f}"])
    md.append(table(["n", "arm", "p final state", "p returned", "lost", "ON fraction", "switches /node/100t", "enrichment",
                     "starts on aligned nodes", "nonstationary", "unlocked", "init sensitivity", "global / local monitoring per run"], tab))
    c20 = [r for r in C if r["n"] == 20]
    pf = {arm: float(np.mean([r["p_final"] for r in c20 if r["arm"] == arm])) for arm in arms}
    d_lr, _ = paired(c20, ("arm", "L"), ("arm", "RND"), "p_final", by=("inst",))
    d_ln, _ = paired(c20, ("arm", "L"), ("arm", "NONE"), "p_final", by=("inst",))
    d_lg, _ = paired(c20, ("arm", "L"), ("arm", "G"), "p_final", by=("inst",))
    d_lln, _ = paired(c20, ("arm", "L"), ("arm", "LN"), "p_final", by=("inst",))
    enr = float(np.nanmean([r["enrich"] for r in c20 if r["arm"] == "L"]))
    lost = {arm: float(np.mean([r["lost"] for r in c20 if r["arm"] == arm])) for arm in arms}
    V["C-1"] = dict(met=bool(pf["L"] >= pf["G"] - 0.02), L=pf["L"], G=pf["G"], delta=d_lg)
    V["C-2"] = dict(met=bool(d_lr[0] >= 0.05 and d_lr[1] > 0 and d_ln[0] >= 0.05 and d_ln[1] > 0), L_minus_RND=d_lr, L_minus_NONE=d_ln)
    V["C-3"] = dict(met=bool(enr >= 1.5), enrichment=enr)
    V["C-4"] = {arm: dict(lost=lost[arm], harms=bool(lost[arm] - lost["NONE"] >= 0.05)) for arm in ("L", "P", "G")}
    V["C-5"] = dict(L_minus_LN=d_lln)
    md.append(f"\n**C-1** L {pf['L']:.3f} vs G {pf['G']:.3f} (Δ {fmt(d_lg)}) → {'met' if V['C-1']['met'] else 'not met'}\n")
    md.append(f"\n**C-2** L − RND {fmt(d_lr)}; L − NONE {fmt(d_ln)} → **{'met' if V['C-2']['met'] else 'not met'}**\n")
    md.append(f"\n**C-3** enrichment {enr:.2f} → {'met' if V['C-3']['met'] else 'not met'}\n")
    md.append("\n**C-4** lost rate vs NONE (" + f"{lost['NONE']:.3f}" + "): " + "; ".join(f"{k} {v['lost']:.3f} harms={v['harms']}" for k, v in V["C-4"].items()) + "\n")
    md.append(f"\n**C-5** L − LN (non-reciprocity vs noise burst, same trigger): {fmt(d_lln)}\n")
    # ------------------------------------------------------------------ D
    Dr = read_csv(root / "D/eval.csv")
    dsel = load_json(root / "D/selected.json")
    md.append("\n## D — reuse rather than repeated reconstruction\n")
    md.append(f"sa_warm starting temperature {dsel['sa_warm_T0']} (tune scores {dsel['scores']}).\n\n")
    darms = ["cold", "warm", "persist", "select", "persist_nr", "sa_cold", "sa_warm"]
    tab = []
    for cond in ("rho05", "rho20", "gauge", "unrelated"):
        for arm in darms:
            rs = [r for r in Dr if r["cond"] == cond and r["arm"] == arm]
            tab.append([cond, arm, fm(ci_mean([r["p"] for r in rs])), f"{np.nanmedian([r['median_first_hit'] for r in rs]):.3g}",
                        f"{np.mean([r['overlap_prev_to_new_opt'] for r in rs]):.2f}", f"{np.mean([r['overlap_ret_to_new_opt'] for r in rs]):.2f}",
                        f"{np.mean([r['moved'] for r in rs]):.2f}", f"{np.mean([r['reset_frac'] for r in rs]):.2f}",
                        f"{np.mean([r['ident_ops'] for r in rs]):.0f}"])
    md.append(table(["condition", "arm", "p (exact optimum)", "median time-to-target", "overlap previous → new optimum",
                     "overlap returned → new optimum", "fraction of spins moved", "nodes reset", "identification ops"], tab))
    key = lambda r: (r["fam"], r["cond"], r["seq"], r["step"])  # noqa: E731

    def dpair(x, y, cond):
        A_ = {key(r): r["p"] for r in Dr if r["arm"] == x and r["cond"] == cond}
        B_ = {key(r): r["p"] for r in Dr if r["arm"] == y and r["cond"] == cond}
        ks = sorted(set(A_) & set(B_))
        return ci_mean([A_[k] - B_[k] for k in ks])
    dd = {cond: dict(persist_warm=dpair("persist", "warm", cond), warm_cold=dpair("warm", "cold", cond),
                     select_warm=dpair("select", "warm", cond), persist_cold=dpair("persist", "cold", cond),
                     sawarm_sacold=dpair("sa_warm", "sa_cold", cond))
          for cond in ("rho05", "rho20", "gauge", "unrelated")}
    V["D-1"] = dict(met=bool(any(dd[c]["persist_warm"][0] >= 0.05 and dd[c]["persist_warm"][1] > 0 for c in ("rho05", "rho20"))),
                    detail={c: dd[c]["persist_warm"] for c in dd})
    ctrl = dd["unrelated"]["warm_cold"][0]
    V["D-2"] = {c: dict(warm_minus_cold=dd[c]["warm_cold"], reuse_benefit=bool(dd[c]["warm_cold"][0] >= 0.05 and dd[c]["warm_cold"][1] > 0
                                                                              and ctrl < dd[c]["warm_cold"][0] - 0.05)) for c in dd}
    V["D-4"] = {c: dd[c]["select_warm"] for c in dd}
    V["D-5"] = dict(gauge_warm_minus_cold=dd["gauge"]["warm_cold"], gauge_persist_minus_cold=dd["gauge"]["persist_cold"])
    md.append("\n" + table(["condition", "persist − warm", "warm − cold", "select − warm", "persist − cold", "sa_warm − sa_cold"],
                           [[c, fmt(v["persist_warm"]), fmt(v["warm_cold"]), fmt(v["select_warm"]), fmt(v["persist_cold"]), fmt(v["sawarm_sacold"])]
                            for c, v in dd.items()]))
    best_osc = max(("warm", "persist", "select", "persist_nr"), key=lambda x: np.mean([r["p"] for r in Dr if r["arm"] == x and r["cond"] in ("rho05", "rho20")]))
    V["D-3"] = dict(best_oscillator_reuse=best_osc,
                    p=float(np.mean([r["p"] for r in Dr if r["arm"] == best_osc and r["cond"] in ("rho05", "rho20")])),
                    p_sa_warm=float(np.mean([r["p"] for r in Dr if r["arm"] == "sa_warm" and r["cond"] in ("rho05", "rho20")])),
                    ttt=float(np.nanmedian([r["median_first_hit"] for r in Dr if r["arm"] == best_osc and r["cond"] in ("rho05", "rho20")])),
                    ttt_sa_warm=float(np.nanmedian([r["median_first_hit"] for r in Dr if r["arm"] == "sa_warm" and r["cond"] in ("rho05", "rho20")])))
    md.append(f"\n**D-1 (persist beyond warm): {'met' if V['D-1']['met'] else 'not met'}**; D-2 reuse benefit by condition: "
              f"{ {c: v['reuse_benefit'] for c, v in V['D-2'].items()} }; D-3 best oscillator reuse arm {best_osc}: p {V['D-3']['p']:.3f}, "
              f"median time-to-target {V['D-3']['ttt']:.3g} vs sa_warm p {V['D-3']['p_sa_warm']:.3f}, {V['D-3']['ttt_sa_warm']:.3g}\n")
    # ------------------------------------------------------------------ E
    S = read_csv(root / "E/sensitivity.csv")
    md.append("\n## E-2 — sensitivity (n = 20; returned p / final-state p)\n\n")
    conds = list(dict.fromkeys(r["cond"] for r in S))
    sm = ["R0", "R2", "N3", "L", "SA"]
    tab = []
    base = {m: np.mean([r["p"] for r in S if r["cond"] == "base" and r["method"] == m]) for m in sm}
    robust = {}
    for cnd in conds:
        line = [cnd]
        for m in sm:
            rs = [r for r in S if r["cond"] == cnd and r["method"] == m]
            if not rs:
                line.append("–")
                continue
            p_ = np.mean([r["p"] for r in rs])
            pf_ = np.nanmean([r["p_final"] for r in rs]) if m != "SA" else np.nan
            line.append(f"{p_:.2f} / {pf_:.2f}" if m != "SA" else f"{p_:.2f}")
            robust.setdefault(m, {})[cnd] = bool(abs(p_ - base[m]) <= 0.05)
        tab.append(line)
    V["E-2"] = robust
    md.append(table(["condition"] + sm, tab))
    Sc = read_csv(root / "E/scaling.csv")
    md.append("\n## E-3 — scaling (p of reaching the exact optimum for n ≤ 20, the labelled best-known value beyond)\n\n")
    tab = []
    for n in (12, 16, 20, 32, 48, 64):
        line = [n, Sc and next((r["reference"] for r in Sc if r["n"] == n), "")]
        for m in meths:
            rs = [r for r in Sc if r["n"] == n and r["method"] == m]
            line.append(f"{np.mean([r['p'] for r in rs]):.2f} ({med([r.get('tts_visit', np.nan) for r in rs]):.2g})")
        tab.append(line)
    md.append(table(["n", "reference"] + [f"{m} p (visit TTS99)" for m in meths], tab))
    V["E-3"] = {n: {m: float(np.mean([r["p"] for r in Sc if r["n"] == n and r["method"] == m])) for m in meths} for n in (12, 16, 20, 32, 48, 64)}
    # ------------------------------------------------------------------ recommendation
    osc = ["R0", "R1", "R2", "N1", "N2", "N3"]
    rec = []
    if all(tts["SA"] < tts[m] for m in osc) or all(tts["LS"] < tts[m] for m in osc):
        rec.append("SA" if tts["SA"] <= tts["LS"] else "LS")
    pr = {m: float(np.mean([r["p"] for r in b20 if r["method"] == m])) for m in osc}
    pfn = {m: float(np.mean([r["p_final"] for r in b20 if r["method"] == m])) for m in osc}
    br = max(("R0", "R1", "R2"), key=lambda m: pr[m])
    if pr[br] >= pr["N3"] - 0.02 and pfn[br] >= pfn["N3"] - 0.02:
        rec.append(f"reciprocal relaxation ({br})")
    if not V["D-1"]["met"]:
        rec.append("ordinary warm start over persistent state")
    V["recommendation"] = rec
    md.append(f"\n## Recommendation (mechanical)\n\n{'; '.join(rec)}\n")
    (root / "CRITERIA.md").write_text("\n".join(md))
    save_json(root / "criteria.json", V)
    print(json.dumps({k: v for k, v in V.items() if k in ("B-1", "B-2", "B-3", "C-1", "C-2", "C-3", "D-1", "recommendation")}, default=str)[:2000])


if __name__ == "__main__":
    main()
