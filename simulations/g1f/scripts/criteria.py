"""Mechanical verdicts for the preregistered G1F criteria -> results/CRITERIA.md, criteria.json."""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import boot, load, load_json, read_csv, save_json  # noqa: E402
from core import analysis as An  # noqa: E402

POLS = ("FIXED", "EVENT", "UNC", "RESID", "VOC", "RAND")


def f3(x):
    if isinstance(x, dict) and "median" in x:
        return f"{x['median']:+.4f} [{x['lo']:+.4f}, {x['hi']:+.4f}] (n={x['n']})"
    if isinstance(x, float):
        return f"{x:.3g}" if (x != 0 and abs(x) < 1e-3) else f"{x:.3f}"
    return str(x)


def by_world(rows):
    out = {}
    for r in rows:
        out.setdefault(int(r["world"]), []).append(r)
    return out


def world_metric(rows, method, xmax, key="regret", safety=True):
    return {w: An.metrics(rr, method, xmax, safety)[key] for w, rr in by_world(rows).items()}


def paired_m(rows, a, b, xmax, key="regret"):
    pa, pb = world_metric(rows, a, xmax, key), world_metric(rows, b, xmax, key)
    ks = sorted(set(pa) & set(pb))
    return boot([pa[k] - pb[k] for k in ks])


def mean_m(rows, method, xmax, key="regret", safety=True):
    return float(np.mean(list(world_metric(rows, method, xmax, key, safety).values())))


def methods_for(kind):
    base = ["REACT", "ANALYTIC"]
    for m in An.MODELS:
        base += [f"{m}_ALWAYS_SYNC", f"{m}_ALWAYS_OD"] + [f"{m}_{p}_0.25" for p in POLS]
    return base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default="g1f/results")
    a = ap.parse_args()
    cfg = load()
    R = a.res
    CAP, VM = cfg["task"]["capture_floor"], cfg["task"]["viol_margin"]
    out, md = {}, ["# G1F — preregistered criteria (mechanical verdicts)", ""]

    # ------------------------------------------------------------ A
    ch = load_json(f"{R}/A/checks.json")
    a1 = ch["A1_consistency_max"] <= 1e-12 and ch["A1_rk4_4_vs_64"] <= 1e-6 and ch["A1_zoh_vs_rk4"] <= 1e-9 and ch["A1_mc_vs_exact_within_3se"] >= 0.95
    out["A-1"] = dict(met=bool(a1), **{k: ch[k] for k in ("A1_consistency_max", "A1_rk4_4_vs_64", "A1_zoh_vs_rk4", "A1_mc_vs_exact_within_3se")})
    A2 = ch["A2"]
    d2 = boot(A2["regret_diffs"])
    a2 = A2["obs_max_diff"] == 0 and not A2["passive_identifiable_any"] and A2["median_rel_err_conf"] >= 0.2 and A2["median_rel_err_rand"] <= 0.1 and d2["lo"] > 0
    out["A-2"] = dict(met=bool(a2), regret_conf_minus_rand=d2, **{k: A2[k] for k in A2 if k != "regret_diffs"})
    a3 = all(ch[f"A3_{k}"]["frac_best_not_none"] >= 0.2 and ch[f"A3_{k}"]["mean_gain"] >= 0.05 for k in ("lin", "nl"))
    out["A-3"] = dict(met=bool(a3), lin=ch["A3_lin"], nl=ch["A3_nl"])
    out["A-4"] = dict(lin=ch["A4_lin"], nl=ch["A4_nl"])
    md += ["## A — causal ground truth", "",
           f"* **A-1 {'met' if a1 else 'not met'}.** factual = counterfactual of the taken action (max difference {f3(ch['A1_consistency_max'])}); RK4 4 vs 64 substeps "
           f"{f3(ch['A1_rk4_4_vs_64'])}; exact ZOH vs RK4 {f3(ch['A1_zoh_vs_rk4'])}; Monte Carlo within 3 SE of exact Gaussian moments in {ch['A1_mc_vs_exact_within_3se']:.0%} of {ch['A1_mc_cases']} cases.",
           f"* **A-2 {'met' if a2 else 'not met'}.** environments with opposite actuation give identical passive observations (max difference {f3(A2['obs_max_diff'])}); passive data carry no input "
           f"information; input gain from confounded operating data: median relative error {A2['median_rel_err_conf']:.2f}; from randomized probes {A2['median_rel_err_rand']:.3f}; "
           f"decision regret with the confounded model minus randomized {f3(d2)}.",
           f"* **A-3 {'met' if a3 else 'not met'}.** best action is not 'none' in {ch['A3_lin']['frac_best_not_none']:.0%} (linear) and {ch['A3_nl']['frac_best_not_none']:.0%} (double well) of "
           f"decision points; mean available improvement {ch['A3_lin']['mean_gain']:.3f} / {ch['A3_nl']['mean_gain']:.3f}; no action keeps the violation risk below 50 % in "
           f"{ch['A3_lin']['frac_no_action_resolves']:.0%} / {ch['A3_nl']['frac_no_action_resolves']:.0%}.",
           f"* **A-4 (individual counterfactuals).** the interventionally optimal action is not the best under the realized disturbance in {ch['A4_lin']['frac_expected_best_not_realized_best']:.0%} / "
           f"{ch['A4_nl']['frac_expected_best_not_realized_best']:.0%} of decisions (mean counterfactual regret {ch['A4_lin']['mean_cf_regret_of_interventional_optimum']:.3f} / "
           f"{ch['A4_nl']['mean_cf_regret_of_interventional_optimum']:.3f}): no deployable method can do better without knowing future disturbances.", ""]

    # ------------------------------------------------------------ B
    rows = read_csv(f"{R}/B/rows.csv")
    worlds = read_csv(f"{R}/B/worlds.csv")
    tab, out["B"] = {}, {}
    md += ["## B — does the shadow earn its existence? (30 worlds per environment; mean interventional regret)", ""]
    for kind in ("lin", "nl"):
        rr = [r for r in rows if r["kind"] == kind]
        xm = cfg[kind]["xmax"]
        meths = ["ORACLE", "ORACLE32"] + methods_for(kind)
        tab[kind] = {}
        for m in meths:
            tab[kind][m] = dict(regret=mean_m(rr, m, xm), captured=mean_m(rr, m, xm, "captured"), viol=mean_m(rr, m, xm, "viol"),
                                wrong=mean_m(rr, m, xm, "wrong_intervention"), act=mean_m(rr, m, xm, "activation"), cf=mean_m(rr, m, xm, "cf_regret"))
        conv = [m for m in methods_for(kind) if not m.startswith("SHADOW")]
        shad = [m for m in methods_for(kind) if m.startswith("SHADOW")]
        bc = min(conv, key=lambda m: tab[kind][m]["regret"])
        bs = min(shad, key=lambda m: tab[kind][m]["regret"])
        d = paired_m(rr, bs, bc, xm)
        res = dict(best_conventional=bc, best_shadow=bs, delta=d, better=bool(d["median"] <= -0.1 * tab[kind][bc]["regret"] and d["hi"] < 0), worse=bool(d["lo"] > 0))
        res["B-2"] = paired_m(rr, "ROM_ALWAYS_SYNC", "REACT", xm)
        res["B-3"] = dict(delta=paired_m(rr, "ROM_ALWAYS_SYNC", "FULL_ALWAYS_SYNC", xm))
        res["B-4"] = paired_m(rr, "SHADOW_ALWAYS_OD", "ROM_ALWAYS_OD", xm)
        bcond = min([f"ROM_{p}_0.25" for p in POLS], key=lambda m: tab[kind][m]["regret"])
        res["B-5"] = dict(best=bcond, delta=paired_m(rr, bcond, "ROM_ALWAYS_OD", xm), ratio=tab[kind][bcond]["regret"] / max(tab[kind]["ROM_ALWAYS_OD"]["regret"], 1e-12))
        if kind == "lin":
            agree = np.mean([int(r["ch_ANALYTIC"]) == int(r["ch_FULL_sync"]) for r in rr])
            res["B-6"] = dict(analytic_full_agreement=float(agree))
        ov = tab[kind]["ORACLE32"]["viol"]
        res["B-7"] = [m for m in methods_for(kind) if tab[kind][m]["captured"] >= CAP and tab[kind][m]["viol"] <= tab[kind]["ORACLE"]["viol"] + VM]
        fe = {m: float(np.sqrt(sum(r[f"fe_{m}"] for r in rr) / sum(r["fe_var"] for r in rr))) for m in An.MODELS}
        res["B-8"] = dict(forecast_nrmse=fe, regret={m: tab[kind][f"{m}_ALWAYS_SYNC"]["regret"] for m in An.MODELS})
        out["B"][kind] = res
        lines = ["| method | regret | captured | violation | wrong intervention | activation | CF regret |", "|---|---|---|---|---|---|---|"]
        for m in meths:
            t = tab[kind][m]
            lines.append(f"| {m} | {t['regret']:.4f} | {t['captured']:.3f} | {t['viol']:.3f} | {t['wrong']:.3f} | {t['act']:.2f} | {t['cf']:.4f} |")
        md += [f"### {kind}", ""] + lines + ["",
               f"* **B-1 ({kind}).** best shadow {bs} vs best conventional {bc}: Δ {f3(d)} → {'shadow better' if res['better'] else ('shadow worse' if res['worse'] else 'no difference shown')}.",
               f"* **B-2.** rollouts (ROM, synchronized) minus reactive: {f3(res['B-2'])}. **B-3.** reduced order minus full order: {f3(res['B-3']['delta'])}.",
               f"* **B-4.** physical-style integration minus the same model's map (on-demand): {f3(res['B-4'])}.",
               f"* **B-5.** best conditional activation at 25 % ({bcond}) minus always-on (on-demand): {f3(res['B-5']['delta'])}.",
               (f"* **B-6.** analytic Gaussian rule and full-model Monte Carlo choose the same action in {res['B-6']['analytic_full_agreement']:.0%} of decisions." if kind == "lin" else ""),
               f"* **B-7.** methods capturing ≥ {CAP:.0%} of the available improvement within the violation margin: {res['B-7']}.",
               "* **B-8.** forecast NRMSE (passive, 4 time units) " + ", ".join(f"{m} {v:.3f}" for m, v in fe.items()) + " vs regret " + ", ".join(f"{m} {v:.4f}" for m, v in res["B-8"]["regret"].items()) + ".", ""]
    b1 = [out["B"][k] for k in ("lin", "nl")]
    out["B-1"] = dict(met=bool(any(x["better"] for x in b1) and not any(x["worse"] for x in b1)))
    md += [f"* **B-1 overall {'met' if out['B-1']['met'] else 'not met'}.**", ""]

    # ------------------------------------------------------------ C
    out["C"] = {}
    md += ["## C — when should a model be activated?", ""]
    eps = 0.02
    for kind in ("lin", "nl"):
        rr = [r for r in rows if r["kind"] == kind]
        xm = cfg[kind]["xmax"]
        typ = dict(reactive_sufficient=0, rollout_helps=0, model_fails=0, decision_irrelevant=0, no_action_resolves=0)
        for r in rr:
            EL = np.array([r[f"EL{x}"] for x in (0, 1, 2)])
            b = EL.min()
            rr_ = EL[An.filt(r, int(r["ch_REACT"]), xm)] - b
            rm_ = EL[An.filt(r, int(r["ch_ROM_od"]), xm)] - b
            if EL.max() - b <= eps:
                typ["decision_irrelevant"] += 1
            if min(r[f"V{x}"] for x in (0, 1, 2)) >= 0.5:
                typ["no_action_resolves"] += 1
            if rr_ <= eps:
                typ["reactive_sufficient"] += 1
            elif rm_ <= eps:
                typ["rollout_helps"] += 1
            else:
                typ["model_fails"] += 1
        typ = {k: v / len(rr) for k, v in typ.items()}
        pol = {p: dict(regret=tab[kind][f"ROM_{p}_0.25"]["regret"], act=tab[kind][f"ROM_{p}_0.25"]["act"]) for p in POLS}
        orc = dict(regret=mean_m(rr, "ROM_ORACLEACT_opt", xm), act=mean_m(rr, "ROM_ORACLEACT_opt", xm, "activation"))
        resid_vs_rand = paired_m(rr, "ROM_RESID_0.25", "ROM_RAND_0.25", xm)
        abst = dict(regret=mean_m(rr, "ROM_ALWAYS_OD_ABST", xm), wrong=mean_m(rr, "ROM_ALWAYS_OD_ABST", xm, "wrong_intervention"),
                    base_regret=tab[kind]["ROM_ALWAYS_OD"]["regret"], base_wrong=tab[kind]["ROM_ALWAYS_OD"]["wrong"],
                    delta=paired_m(rr, "ROM_ALWAYS_OD_ABST", "ROM_ALWAYS_OD", xm))
        frontier = {}
        for p in POLS:
            frontier[p] = {b: mean_m(rr, f"ROM_{p}_{b}", xm) for b in (0.1, 0.25, 0.5)}
        out["C"][kind] = dict(types=typ, policies=pol, oracle_activation=orc, resid_vs_rand=resid_vs_rand, abstain=abst, frontier=frontier)
        md += [f"* **C-1 ({kind}) decision types.** " + ", ".join(f"{k} {v:.0%}" for k, v in typ.items()) + ".",
               f"* **C-2 ({kind}) activation at a 25 % budget (ROM).** " + ", ".join(f"{p} {v['regret']:.4f} (act {v['act']:.2f})" for p, v in pol.items())
               + f"; always-on {tab[kind]['ROM_ALWAYS_OD']['regret']:.4f}; reactive {tab[kind]['REACT']['regret']:.4f}. Residual-triggered minus random: {f3(resid_vs_rand)}.",
               f"* **C-3 ({kind}) perfect activation knowledge** (privileged): regret {orc['regret']:.4f} activating {orc['act']:.0%} of decisions.",
               "* frontier (regret at budgets 10 / 25 / 50 %): " + "; ".join(f"{p} " + "/".join(f"{v:.4f}" for v in d.values()) for p, d in frontier.items()) + ".",
               f"* **C-6 ({kind}) abstention** (act only if the advantage over no action exceeds 2 Monte Carlo SE): wrong interventions {abst['base_wrong']:.3f} → {abst['wrong']:.3f}; "
               f"regret {abst['base_regret']:.4f} → {abst['regret']:.4f} (Δ {f3(abst['delta'])}).", ""]
    c2 = read_csv(f"{R}/C/c2.csv")
    wm = {}
    for r in c2:
        wm.setdefault(int(r["world"]), []).append(r)
    def cdelta(x, y):
        return boot([np.mean([r[f"reg_{x}"] for r in v]) - np.mean([r[f"reg_{y}"] for r in v]) for v in wm.values()])
    out["C-4"] = dict(means={k: float(np.mean([r[f"reg_{k}"] for r in c2])) for k in ("BASE", "MORE", "OBSERVE", "VOI", "REACT", "BEST_IMMEDIATE")},
                      more_minus_base=cdelta("MORE", "BASE"), observe_minus_base=cdelta("OBSERVE", "BASE"), voi_minus_base=cdelta("VOI", "BASE"),
                      defer_rate=float(np.mean([r["defer_VOI"] for r in c2])))
    c3 = read_csv(f"{R}/C/c3_rows.csv")
    xm = cfg["nl"]["xmax"]
    out["C-5"] = dict(rom_minus_react=paired_m(c3, "ROM_ALWAYS_OD", "REACT", xm), captured_rom=mean_m(c3, "ROM_ALWAYS_OD", xm, "captured"),
                      captured_react=mean_m(c3, "REACT", xm, "captured"), oracle32_captured=mean_m(c3, "ORACLE32", xm, "captured"),
                      policies={p: mean_m(c3, f"ROM_{p}_0.25", xm) for p in POLS}, always=mean_m(c3, "ROM_ALWAYS_OD", xm))
    md += [f"* **C-4 (degraded sensor, double well).** mean regret: " + ", ".join(f"{k} {v:.4f}" for k, v in out["C-4"]["means"].items())
           + f". More rollouts minus base {f3(out['C-4']['more_minus_base'])}; observe-then-decide minus base {f3(out['C-4']['observe_minus_base'])}; "
           f"value-of-information deferral minus base {f3(out['C-4']['voi_minus_base'])} (defers {out['C-4']['defer_rate']:.0%}).",
           f"* **C-5 (twice the disturbance).** ROM minus reactive {f3(out['C-5']['rom_minus_react'])}; captured: ROM {out['C-5']['captured_rom']:.2f}, reactive "
           f"{out['C-5']['captured_react']:.2f}, privileged planner {out['C-5']['oracle32_captured']:.2f}.", ""]

    # ------------------------------------------------------------ D
    d1 = read_csv(f"{R}/D/d1.csv")
    out["D"] = {}
    md += ["## D — decoupling and accelerated dynamics", ""]
    for kind in ("lin", "nl"):
        rr = [r for r in d1 if r["kind"] == kind]
        inits = list(dict.fromkeys(r["init"] for r in rr))
        wmean = lambda init, key: {w: np.mean([r[key] for r in rr if r["init"] == init and int(r["world"]) == w]) for w in sorted({int(r["world"]) for r in rr})}  # noqa: E731
        summ = {}
        for i in inits:
            x = [r for r in rr if r["init"] == i]
            summ[i] = dict(regret=float(np.mean([r["regret"] for r in x])), fe=float(np.sqrt(sum(r["fe"] for r in x) / sum(r["fe_var"] for r in x))))
            if "dEL" in x[0] and x[0].get("dEL") == x[0].get("dEL") and x[0].get("dEL") is not None:
                summ[i]["dEL_max"] = float(np.nanmax([r["dEL"] for r in x]))
                summ[i]["dV_max"] = float(np.nanmax([r["dV"] for r in x]))
            if "err_p" in x[0] and x[0].get("err_p") == x[0].get("err_p"):
                summ[i]["err_p"] = float(np.median([abs(r["err_p"]) for r in x if r["err_p"] == r["err_p"]] or [np.nan]))
        def dlt(i, j="SYNC"):
            A_, B_ = wmean(i, "regret"), wmean(j, "regret")
            return boot([A_[w] - B_[w] for w in A_])
        cmp = {i: dlt(i) for i in ("OD", "PERIODIC", "RETAINED", "WARM", "COLD", "LONG")}
        out["D"][kind] = dict(summary=summ, vs_sync=cmp)
        md += [f"### {kind}", "", "| initialization / shadow variant | regret | forecast NRMSE | extra |", "|---|---|---|---|"]
        for i, v in summ.items():
            ex = ", ".join(f"{k} {f3(v[k])}" for k in ("err_p", "dEL_max", "dV_max") if k in v)
            md.append(f"| {i} | {v['regret']:.4f} | {v['fe']:.3f} | {ex} |")
        md += ["", "* vs continuous synchronization (regret Δ): " + "; ".join(f"{k} {f3(v)}" for k, v in cmp.items()) + ".", ""]
    sl, sn = out["D"]["lin"]["summary"], out["D"]["nl"]["summary"]
    legit = max(sl[f"shadow_a{x}"]["dEL_max"] for x in (10, 100, 1000)) <= 1e-9 and max(sn[f"shadow_a{x}"]["dEL_max"] for x in (10, 100, 1000)) <= 1e-9
    broken = sl["shadow_lag_a1000"]["dEL_max"] > 0.1 and sn["shadow_lag_a1000"]["dEL_max"] > 0.1
    out["D-2"] = dict(legit_rescaling_exact=bool(legit), fixed_device_timescale_breaks=bool(broken), met=bool(legit and broken),
                      unscaled_noise_dV=[sl["shadow_unscaled_a1000"]["dV_max"], sn["shadow_unscaled_a1000"]["dV_max"]])
    od_ok = all(out["D"][k]["vs_sync"]["OD"]["hi"] <= 0.1 * max(out["D"][k]["summary"]["SYNC"]["regret"], 1e-3) for k in ("lin", "nl"))
    stale = all(out["D"][k]["vs_sync"][i]["lo"] > 0 for k in ("lin", "nl") for i in ("COLD", "LONG"))
    out["D-1"] = dict(on_demand_matches_sync=bool(od_ok), cold_and_long_worse=bool(stale), met=bool(od_ok and stale))
    num = read_csv(f"{R}/D/d3_numerics.csv")
    out["D-3"] = {f"{r['integrator']}@{r['omega_dt']:.2f}/h{int(r['horizon'])}": r["err"] for r in num if int(r["horizon"]) in (40, 640)}
    # D-4: safety filter with the shadow's proposals (B rows)
    d4 = {}
    for kind in ("lin", "nl"):
        rr = [r for r in rows if r["kind"] == kind]
        xm = cfg[kind]["xmax"]
        d4[kind] = dict(viol_filtered=mean_m(rr, "SHADOW_ALWAYS_OD", xm, "viol"), viol_unfiltered=mean_m(rr, "SHADOW_ALWAYS_OD", xm, "viol", safety=False),
                        regret_filtered=mean_m(rr, "SHADOW_ALWAYS_OD", xm), regret_unfiltered=mean_m(rr, "SHADOW_ALWAYS_OD", xm, safety=False),
                        veto=mean_m(rr, "SHADOW_ALWAYS_OD", xm, "veto"))
    out["D-4"] = d4
    md += [f"* **D-1 {'met' if out['D-1']['met'] else 'not met'}.** on-demand estimation (40 samples) matches continuous synchronization: {od_ok}; cold start and a long autonomous interval are worse: {stale}.",
           f"* **D-2 {'met' if out['D-2']['met'] else 'not met'}.** time compression up to 1000× with no device time constant changes the expected losses by ≤ 10⁻⁹: {legit}; a fixed 10⁻³ device lag breaks it at 1000×: {broken}; "
           f"unscaled injected noise changes the estimated violation probabilities by up to {out['D-2']['unscaled_noise_dV'][0]:.2f} / {out['D-2']['unscaled_noise_dV'][1]:.2f}.",
           "* **D-3 (numerics, error at horizons 40 / 640).** " + "; ".join(f"{k} {v:.2g}" for k, v in out["D-3"].items()) + ".",
           "* **D-4 (independent safety filter on shadow proposals).** " + "; ".join(f"{k}: violation {v['viol_unfiltered']:.3f} → {v['viol_filtered']:.3f}, regret {v['regret_unfiltered']:.4f} → {v['regret_filtered']:.4f}, vetoes {v['veto']:.3f}" for k, v in d4.items()) + ".", ""]

    # ------------------------------------------------------------ E
    er = read_csv(f"{R}/E/eval.csv")
    conds = list(dict.fromkeys(r["cond"] for r in er))
    out["E"] = {}
    md += ["## E — stale models, false confidence and reconciliation (10 worlds per condition; mean regret before / after the change)", ""]
    lines = ["| condition | " + " | ".join(["STALE", "RESID", "EXPIRE", "REV", "REV_UNC", "REACT"]) + " |", "|---" * 7 + "|"]
    for c in conds:
        rc = [r for r in er if r["cond"] == c]
        ss = list(dict.fromkeys(r["strategy"] for r in rc))
        summ = {s: dict(pre=float(np.mean([r["regret"] for r in rc if r["strategy"] == s and not r["post"]])),
                        post=float(np.mean([r["regret"] for r in rc if r["strategy"] == s and r["post"]])), all=float(np.mean([r["regret"] for r in rc if r["strategy"] == s])))
                for s in ss}
        al = [r for r in rc if r["strategy"] == "STALE"]
        pre_alarm = float(np.mean([r["alarm"] for r in al if not r["post"]]))
        post_alarm = float(np.mean([r["alarm"] for r in al if r["post"]]))
        delays = []
        for w in sorted({int(r["world"]) for r in al}):
            ks = [int(r["k"]) for r in al if int(r["world"]) == w and r["post"] and r["alarm"]]
            delays.append(min(ks) - 40 if ks else np.nan)
        out["E"][c] = dict(summary=summ, alarm_pre=pre_alarm, alarm_post=post_alarm, detect_delay_decisions=float(np.nanmedian(delays)) if np.any(np.isfinite(delays)) else None,
                           failures=int(sum(r.get("failures", 0) or 0 for r in rc)))
        if c != "E6_contexts":
            lines.append(f"| {c} | " + " | ".join(f"{summ[s]['pre']:.3f} / {summ[s]['post']:.3f}" for s in ["STALE", "RESID", "EXPIRE", "REV", "REV_UNC", "REACT"]) + " |")
    md += lines + [""]

    def wd(c, a_, b_, post=None):
        rc = [r for r in er if r["cond"] == c and (post is None or r["post"] == post)]
        ws = sorted({int(r["world"]) for r in rc})
        return boot([np.mean([r["regret"] for r in rc if int(r["world"]) == w and r["strategy"] == a_]) - np.mean([r["regret"] for r in rc if int(r["world"]) == w and r["strategy"] == b_]) for w in ws])
    e2 = out["E"]["E2_reversal"]
    out["E-1"] = dict(stale_post_over_pre=e2["summary"]["STALE"]["post"] / max(e2["summary"]["STALE"]["pre"], 1e-9), delay=e2["detect_delay_decisions"],
                      resid_minus_stale_post=wd("E2_reversal", "RESID", "STALE", 1), rev_minus_stale_post=wd("E2_reversal", "REV", "STALE", 1),
                      met=bool(e2["summary"]["STALE"]["post"] > 10 * max(e2["summary"]["STALE"]["pre"], 1e-3)))
    e4 = wd("E4_transfer", "REV_PRIOR", "IMMUTABLE")
    out["E-2"] = dict(rev_prior_minus_immutable=e4, rev_prior_minus_scratch=wd("E4_transfer", "REV_PRIOR", "SCRATCH"), met=bool(e4["hi"] < 0))
    r6 = [r for r in er if r["cond"] == "E6_contexts"]
    s6 = out["E"]["E6_contexts"]["summary"]
    lib_ok = float(np.mean([r["lib_resid_correct"] for r in r6 if r["strategy"] == "STALE"]))
    probe_ok = float(np.mean([r["probe_correct"] for r in r6 if r["strategy"] == "STALE"]))
    alarm6 = float(np.mean([r["alarm"] for r in r6 if r["strategy"] == "STALE"]))
    ctxB_stale = float(np.mean([r["regret"] for r in r6 if r["strategy"] == "STALE" and r["ctx"] == 1]))
    out["E-3"] = dict(alarm_rate=alarm6, lib_resid_correct=lib_ok, stale_regret_in_other_context=ctxB_stale,
                      met=bool(alarm6 <= 0.1 and lib_ok <= 0.6 and ctxB_stale > 5 * max(s6["ORACLE_CTX"]["all"], 1e-3)))
    pg = wd("E6_contexts", "PROBE", "GUESS")
    pa_ = wd("E6_contexts", "PROBE", "ABSTAIN")
    out["E-4"] = dict(probe_correct=probe_ok, probe_minus_guess=pg, probe_minus_abstain=pa_, met=bool(probe_ok >= 0.9 and pg["hi"] < 0))
    harm = lambda s: float(np.mean([r["regret"] > 0.1 for r in r6 if r["strategy"] == s]))  # noqa: E731
    out["E-5"] = dict(harmful_rate={s: harm(s) for s in ("GUESS", "ABSTAIN", "PROBE", "LIB_RESID", "ORACLE_CTX")}, abstain_minus_guess=wd("E6_contexts", "ABSTAIN", "GUESS"))
    md += [f"* **E-1 {'met' if out['E-1']['met'] else 'not met'}.** actuator reversal: the stale model's regret rises {out['E-1']['stale_post_over_pre']:.0f}×; residual alarm after a median of "
           f"{out['E-1']['delay']} decisions; residual-triggered re-identification minus stale (after) {f3(out['E-1']['resid_minus_stale_post'])}; revisable (RLS) minus stale {f3(out['E-1']['rev_minus_stale_post'])}.",
           f"* **E-2 {'met' if out['E-2']['met'] else 'not met'}.** a transferred relation with a 0.4× input gain, used as a revisable prior vs immutable: {f3(e4)}; vs a fit on the short local data {f3(out['E-2']['rev_prior_minus_scratch'])}.",
           f"* **E-3 {'met' if out['E-3']['met'] else 'not met'}.** two contexts with identical passive behaviour and opposite actuation: residual alarm rate {alarm6:.2f}; passive-likelihood context choice correct "
           f"{lib_ok:.0%}; the single (stale) model's regret in the other context {ctxB_stale:.3f} vs {s6['ORACLE_CTX']['all']:.4f} with the right model.",
           f"* **E-4 {'met' if out['E-4']['met'] else 'not met'}.** a small targeted push (0.5 U for 5 samples) identifies the context in {probe_ok:.0%} of decisions; probe minus guess {f3(pg)}; probe minus abstain {f3(pa_)}.",
           "* **E-5 (conservative fallback).** decisions with regret > 0.1: " + ", ".join(f"{k} {v:.2f}" for k, v in out["E-5"]["harmful_rate"].items()) + f"; abstain minus guess {f3(out['E-5']['abstain_minus_guess'])}.",
           "* other conditions: " + "; ".join(f"{c}: " + ", ".join(f"{s} {v['post']:.3f}" for s, v in out['E'][c]['summary'].items()) + f" (alarms before/after {out['E'][c]['alarm_pre']:.2f}/{out['E'][c]['alarm_post']:.2f}, failures {out['E'][c]['failures']})"
                                    for c in ("E1_drift", "E3_hidden_mode", "E4_transfer", "E5_missing_actions")) + ".", ""]

    # ------------------------------------------------------------ F
    out["F"] = {}
    md += ["## F — resource accounting (modeled operations per decision; not energy or time)", ""]
    for kind in ("lin", "nl"):
        rr = [r for r in rows if r["kind"] == kind]
        ws = {int(w["world"]): w for w in worlds if w["kind"] == kind}
        led = {}
        for m in ["REACT", "ANALYTIC"] + [f"{mm}_{x}" for mm in An.MODELS for x in ("ALWAYS_SYNC", "ALWAYS_OD", "EVENT_0.25", "UNC_0.25", "RESID_0.25", "VOC_0.25", "FIXED_0.25")]:
            Ls = [An.ledger(v, m, ws[w]) for w, v in by_world(rr).items()]
            led[m] = {k: float(np.mean([L[k] for L in Ls])) for k in Ls[0]}
            led[m]["total"] = float(sum(led[m].values()))
            led[m]["regret"] = tab[kind][m]["regret"]
        always = led["ROM_ALWAYS_SYNC"]
        conds_ = {m: v for m, v in led.items() if m.startswith("ROM_") and m.split("_")[1] in POLS}
        matched = {m: v for m, v in conds_.items() if v["regret"] <= 1.1 * always["regret"] + 0.002}
        best = min(matched, key=lambda m: matched[m]["total"]) if matched else None
        out["F"][kind] = dict(ledger=led, matched_conditional=best, ratio=(matched[best]["total"] / always["total"]) if best else None,
                              event_rom=led["ROM_EVENT_0.25"], event_shadow=led["SHADOW_EVENT_0.25"])
        cats = list(next(iter(led.values())).keys())
        md += [f"### {kind}", "", "| method | " + " | ".join(c for c in cats if c not in ("regret",)) + " | regret |", "|---" * (len(cats) + 1) + "|"]
        for m, v in led.items():
            md.append(f"| {m} | " + " | ".join(f"{v[c]:.3g}" for c in cats if c != "regret") + f" | {v['regret']:.4f} |")
        md += ["", f"* **F-1 ({kind}).** cheapest conditional ROM policy within 10 % of always-on regret: {best} "
                   + (f"at {out['F'][kind]['ratio']:.2f}× the always-on total." if best else "— none matches always-on quality."), ""]
    out["F-2"] = dict(met=bool(all(out["F"][k]["matched_conditional"] and out["F"][k]["ratio"] < 0.5 for k in ("lin", "nl"))))
    md += [f"* **F-2 {'met' if out['F-2']['met'] else 'not met'}.** conditional activation reduces total modeled work by more than half at matched decision quality in both environments.", ""]

    # ------------------------------------------------------------ recommendation
    rec = []
    if not out["B-1"]["met"]:
        rec.append("B-1 not met: recommend the conventional winner in each environment (" + ", ".join(f"{k}: {out['B'][k]['best_conventional']}" for k in ("lin", "nl")) + ") over the physical-style shadow.")
    else:
        rec.append("B-1 met: the decoupled shadow earns its place where it won.")
    rec.append("Activation: " + ("conditional activation is recommended where F-2 holds." if out["F-2"]["met"] else "keep the model always on (or use the reactive rule where it suffices); conditional activation did not cut total work at matched quality in both environments."))
    rec.append("Interventions with unidentified actuation: use a targeted probe (E-4) or abstain; never re-identify the intervention law from passive data.")
    out["recommendation"] = rec
    md += ["## Recommendation (preregistered rule)", ""] + [f"* {x}" for x in rec] + [""]
    save_json(f"{R}/criteria.json", out)
    with open(f"{R}/CRITERIA.md", "w") as f:
        f.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
