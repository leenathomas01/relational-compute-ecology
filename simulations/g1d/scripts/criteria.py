"""Mechanical verdicts for the preregistered G1D criteria (PREREGISTRATION.md).

Reads results/{A,B,C,D,E}; writes results/CRITERIA.md and results/criteria.json. No thresholds are chosen here
that are not in the preregistration.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, read_csv, save_json  # noqa: E402

B_RES = 2000


def boot(d, seed=0):
    d = np.asarray([x for x in d if x == x], float)
    if len(d) == 0:
        return dict(n=0, median=np.nan, lo=np.nan, hi=np.nan)
    r = np.random.default_rng(seed)
    bs = np.median(d[r.integers(0, len(d), (B_RES, len(d)))], axis=1)
    return dict(n=int(len(d)), median=float(np.median(d)), lo=float(np.quantile(bs, 0.025)), hi=float(np.quantile(bs, 0.975)))


def eq(a, b):
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return str(a) == str(b)


def by_pair(rows, **kw):
    out = {}
    for r in rows:
        if all(eq(r.get(k), v) for k, v in kw.items()):
            out[r["pair"]] = r["nrmse"]
    return out


def paired(rows, a, b, **kw):
    pa, pb = by_pair(rows, method=a, **kw), by_pair(rows, method=b, **kw)
    ks = sorted(set(pa) & set(pb))
    return boot([pa[k] - pb[k] for k in ks])


def med(rows, **kw):
    v = list(by_pair(rows, **kw).values())
    return float(np.median(v)) if v else np.nan


def floor_ok(rows, cfg, **kw):
    v = np.array(list(by_pair(rows, **kw).values()), float)
    return bool(len(v) and np.mean(v <= cfg["task"]["floor"]) >= cfg["task"]["floor_frac"])


def fmt(x, nd=3):
    if isinstance(x, dict) and "median" in x:
        return f"{x['median']:+.{nd}f} [{x['lo']:+.{nd}f}, {x['hi']:+.{nd}f}] (n={x['n']})"
    if isinstance(x, float):
        return f"{x:.{nd}g}" if (abs(x) < 1e-3 and x != 0) else f"{x:.{nd}f}"
    return str(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default="g1d/results")
    ap.add_argument("--edir", default="E", help="Experiment E directory under --res (erratum re-run: rejfix/E)")
    ap.add_argument("--tag", default="", help="suffix for the output files")
    a = ap.parse_args()
    cfg = load()
    R, out, md = a.res, {}, ["# G1D — preregistered criteria (mechanical verdicts)", ""]
    Np, floor, grid = cfg["task"]["N_primary"], cfg["task"]["floor"], cfg["task"]["N_cal"]

    # ---------------- A
    ch = load_json(f"{R}/A/checks.json")
    lrn = read_csv(f"{R}/A/A_learned_correspondence.csv")
    a2 = read_csv(f"{R}/A/A2_validity.csv")
    a1 = dict(A1_max_err=ch["A1_max_err"], dir_alpha=ch["time_direction"]["alpha"], dir_inv=ch["time_direction"]["1/alpha"],
              unit=ch["unit_change_max_err"], dims=all(ch["dims"].values()), rk4=ch["rk4_substep_convergence"],
              exact_vs_rk4=ch["exact_vs_rk4_linear"])
    a1["met"] = bool(a1["A1_max_err"] <= 1e-9 and a1["dir_alpha"] <= 1e-9 and a1["dir_inv"] >= 0.1 and a1["unit"] <= 1e-9
                     and a1["dims"] and a1["rk4"] <= 1e-6 and a1["exact_vs_rk4"] <= 1e-6)
    out["A-1"] = a1
    amps = sorted(set(r["amp"] for r in a2))
    ok = [x for x in amps if np.median([r["err"] for r in a2 if r["amp"] == x and r["horizon"] == 20]) <= 0.05]
    out["A-2"] = dict(validity_amp=max(ok) if ok else None,
                      err_h20={str(x): float(np.median([r["err"] for r in a2 if r["amp"] == x and r["horizon"] == 20])) for x in amps})
    tg = sorted(set(r["target"] for r in lrn))
    lm = {t: float(np.median([r["heldout_err"] for r in lrn if r["target"] == t])) for t in tg}
    af = {t: float(np.mean([abs(r["alpha_hat"] / r["alpha_true"] - 1) <= 0.05 for r in lrn if r["target"] == t]))
          for t in tg if all(r["alpha_true"] == r["alpha_true"] for r in lrn if r["target"] == t)}
    out["A-3"] = dict(median_err=lm, alpha_within_5pct=af,
                      met=bool(lm.get("A1_mech", 9) <= 0.05 and lm.get("A2_pendulum_small", 9) <= 0.05
                               and all(v >= 0.3 for t, v in lm.items() if t.startswith("A3"))))
    md += ["## A — ground truth", "",
           f"* **A-1 {'met' if a1['met'] else 'not met'}.** max exact error {fmt(a1['A1_max_err'])}; time direction α {fmt(a1['dir_alpha'])} vs 1/α "
           f"{fmt(a1['dir_inv'])}; unit change {fmt(a1['unit'])}; dimensions {a1['dims']}; RK4 substeps {fmt(a1['rk4'])}; exact vs RK4 {fmt(a1['exact_vs_rk4'])}.",
           f"* **A-2 (descriptive).** pendulum validity amplitude (median error ≤ 0.05 at τ = 20): {out['A-2']['validity_amp']}; "
           + ", ".join(f"{k}: {v:.3f}" for k, v in out["A-2"]["err_h20"].items()),
           f"* **A-3 {'met' if out['A-3']['met'] else 'not met'}.** learned held-out median error: "
           + ", ".join(f"{k} {v:.3f}" for k, v in lm.items()) + "; α̂ within 5 %: " + ", ".join(f"{k} {v:.2f}" for k, v in af.items()), ""]

    # ---------------- B
    ev = read_csv(f"{R}/B/eval.csv")
    S = dict(cond="shared", N=Np)
    b1 = paired(ev, "LDO", "SYSID", **S)
    msys = med(ev, method="SYSID", **S)
    b1_met = bool(b1["median"] <= -0.10 * msys and b1["hi"] < 0 and floor_ok(ev, cfg, method="LDO", **S))
    out["B-1"] = dict(delta=b1, sysid_median=msys, ldo_median=med(ev, method="LDO", **S),
                      ldo_floor=floor_ok(ev, cfg, method="LDO", **S), vs_NT4=paired(ev, "LDO", "NT4", **S),
                      PHASE_vs_SYSID=paired(ev, "PHASE", "SYSID", **S), LRM_vs_SYSID=paired(ev, "LRM", "SYSID", **S), met=b1_met)
    mL = out["B-1"]["ldo_median"]
    b2 = {m: med(ev, method=m, **S) for m in ("CPT", "FULLFT", "TOT")}
    out["B-2"] = dict(medians=b2, ldo=mL, met=bool(all(mL <= v + 0.01 for v in b2.values())))
    meths = sorted(set(r["method"] for r in ev))
    nstar = {m: next((N for N in grid if floor_ok(ev, cfg, method=m, cond="shared", N=N)), None) for m in meths}
    nstar_mm = {m: next((N for N in grid if floor_ok(ev, cfg, method=m, cond="mismatch", N=N)), None) for m in meths}

    def step_below(x, y):
        if x is None:
            return False
        return y is None or grid.index(x) < grid.index(y)
    out["B-3"] = dict(Nstar_shared=nstar, Nstar_mismatch=nstar_mm, ldo_more_data_efficient=step_below(nstar["LDO"], nstar["SYSID"]))
    out["B-4"] = {str(N): dict(delta=paired(ev, "LDO", "SYSID", cond="mismatch", N=N)) for N in (20, 40, 80)}
    for v in out["B-4"].values():
        v["negative_transfer"] = bool(v["delta"]["median"] > 0 and v["delta"]["lo"] > 0)

    def coordgap(m):
        same = [r["nrmse"] for r in ev if r["method"] == m and r["cond"] == "shared" and eq(r["N"], Np) and r["same_coord"] in (True, "True")]
        diff = [r["nrmse"] for r in ev if r["method"] == m and r["cond"] == "shared" and eq(r["N"], Np) and r["same_coord"] in (False, "False")]
        return dict(same=float(np.median(same)) if same else np.nan, diff=float(np.median(diff)) if diff else np.nan,
                    gap=float(np.median(diff) - np.median(same)) if same and diff else np.nan, n_same=len(same), n_diff=len(diff))
    out["B-5"] = {m: coordgap(m) for m in ("PHASE", "TOT", "LDO", "SYSID")}
    out["B-6"] = {m: dict(median=med(ev, method=m, **S), vs_SYSID=paired(ev, m, "SYSID", **S)) for m in ("RAW", "NORM")}
    tab = ["| method | " + " | ".join(f"N={N}" for N in grid) + " | mismatch N=20 |", "|---" * (len(grid) + 2) + "|"]
    order = [m for m in ("ORACLE", "SYSID", "NT4", "LDO", "PHASE", "LRM", "TOT", "CPT", "FULLFT", "NORM", "RAW") if m in meths]
    for m in order:
        tab.append(f"| {m} | " + " | ".join(f"{med(ev, method=m, cond='shared', N=N):.3f}" for N in grid)
                   + f" | {med(ev, method=m, cond='mismatch', N=Np):.3f} |")
    out["B_table"] = {m: {str(N): med(ev, method=m, cond="shared", N=N) for N in grid} for m in order}
    md += ["## B — what must be transferred", "", "Median 10-step NRMSE (shared ζ unless stated; 60 pairs per condition):", ""] + tab + ["",
           f"* **B-1 {'met' if b1_met else 'not met'}.** Δ(LDO − SYSID) at N = {Np}: {fmt(b1)}; SYSID median {msys:.3f}, LDO {mL:.3f} "
           f"(floor {'met' if out['B-1']['ldo_floor'] else 'not met'}); Δ(LDO − NT4) {fmt(out['B-1']['vs_NT4'])}; "
           f"Δ(PHASE − SYSID) {fmt(out['B-1']['PHASE_vs_SYSID'])}; Δ(LRM − SYSID) {fmt(out['B-1']['LRM_vs_SYSID'])}.",
           f"* **B-2 {'met' if out['B-2']['met'] else 'not met'}.** LDO {mL:.3f} vs " + ", ".join(f"{k} {v:.3f}" for k, v in b2.items()) + ".",
           f"* **B-3.** N* (shared): " + ", ".join(f"{k} {v}" for k, v in nstar.items()) + f"; LDO more data-efficient than SYSID: {out['B-3']['ldo_more_data_efficient']}."
           f" N* (mismatch): " + ", ".join(f"{k} {v}" for k, v in nstar_mm.items()) + ".",
           "* **B-4.** mismatch Δ(LDO − SYSID): " + "; ".join(f"N={k}: {fmt(v['delta'])} → negative transfer {v['negative_transfer']}" for k, v in out["B-4"].items()) + ".",
           "* **B-5.** median NRMSE, coordinate types differ − match (shared, N=20): "
           + "; ".join(f"{k} {v['gap']:+.3f} ({v['n_diff']}/{v['n_same']})" for k, v in out["B-5"].items()) + ".",
           "* **B-6.** " + "; ".join(f"{k} median {v['median']:.3f}, Δ vs SYSID {fmt(v['vs_SYSID'])}" for k, v in out["B-6"].items()) + ".", ""]

    # ---------------- C
    cr = read_csv(f"{R}/C/eval.csv")
    dc = [r for r in cr if r["method"] == "DRIVEN" and r["cond"] == "shared"]
    conn = float(np.median([r["nrmse"] for r in dc if r["connected"] in (True, "True")]))
    disc = float(np.median([r["nrmse"] for r in dc if r["connected"] in (False, "False")]))
    out["C-1"] = dict(connected=conn, disconnected=disc, met=bool(conn <= floor < disc))
    KS = sorted(set(int(r["K"]) for r in cr if r["method"] == "LDO"))
    c2 = {str(K): paired(cr, "LDO", "SYSID", cond="shared", scen="familiar", K=K) for K in KS}
    out["C-2"] = dict(delta=c2, met=bool(c2["0"]["hi"] < 0), retained_K=[K for K in KS if c2[str(K)]["hi"] < 0])
    out["C-3"] = {str(K): paired(cr, "LDO", "DIRECT_LDO", cond="shared", scen="familiar", K=K) for K in KS}
    scs = [s for s in dict.fromkeys(r["scen"] for r in cr if r["method"] == "LDO")]
    cm = sorted(set(r["method"] for r in cr if r["method"] != "DRIVEN" and not r["method"].startswith("DIRECT")))
    out["C-4"] = {s: {m: {str(K): med(cr, method=m, cond="shared", scen=s, K=K) for K in KS} for m in cm} for s in scs}
    out["C-5"] = {str(K): paired(cr, "LDO", "SYSID", cond="mismatch", scen="familiar", K=K) for K in KS}
    tabc = ["| scenario | " + " | ".join(f"{m} K=0" for m in ("SYSID", "LDO", "LRM", "TOT", "CPT", "NT4")) + " | LDO K=800 | SYSID K=800 |",
            "|---" * 9 + "|"]
    for s in scs:
        tabc.append(f"| {s} | " + " | ".join(f"{out['C-4'][s][m]['0']:.3f}" for m in ("SYSID", "LDO", "LRM", "TOT", "CPT", "NT4"))
                    + f" | {out['C-4'][s]['LDO'][str(KS[-1])]:.3f} | {out['C-4'][s]['SYSID'][str(KS[-1])]:.3f} |")
    md += ["## C — disconnect the teacher (40 pairs per condition)", "",
           f"* **C-1 {'met' if out['C-1']['met'] else 'not met'}.** DRIVEN (live source through the learned map) median {conn:.3f} while connected; "
           f"after disconnection the best it can do is a persistence forecast, median {disc:.3f}.",
           f"* **C-2 {'met' if out['C-2']['met'] else 'not met'}.** Δ(LDO − SYSID), shared, familiar: "
           + "; ".join(f"K={k}: {fmt(v)}" for k, v in c2.items()) + f". Retained (CI < 0) at K ∈ {out['C-2']['retained_K']}.",
           "* **C-3.** Δ(LDO − DIRECT_LDO) (same total information as samples): " + "; ".join(f"K={k}: {fmt(v)}" for k, v in out["C-3"].items()) + ".",
           "* **C-5.** mismatch Δ(LDO − SYSID): " + "; ".join(f"K={k}: {fmt(v)}" for k, v in out["C-5"].items()) + ".",
           "", "C-4 (descriptive), shared, median NRMSE:", ""] + tabc + [""]

    # ---------------- D
    dr = read_csv(f"{R}/D/eval.csv")
    led = ("L_tx_values", "L_metadata", "L_map_params", "L_cal_obs", "L_src_samples", "L_src_ops", "L_rec_ops", "L_learn_updates",
           "L_persist_values", "L_connected")
    front = {}
    for m in order:
        rr = [r for r in ev if r["method"] == m and r["cond"] == "shared" and eq(r["N"], Np)]
        front[m] = dict(nrmse=med(ev, method=m, **S), **{k[2:]: float(np.median([float(r.get(k, np.nan) or 0) for r in rr])) for k in led})
    out["D-1"] = front
    save_ = (grid.index(nstar["SYSID"]) if nstar["SYSID"] else None, grid.index(nstar["LDO"]) if nstar["LDO"] else None)
    if nstar["LDO"] and nstar["SYSID"] and nstar["SYSID"] > nstar["LDO"]:
        saved = nstar["SYSID"] - nstar["LDO"]
        out["D-2"] = dict(cal_saved_per_recipient=saved, source_cost=cfg["source"]["N_src"] + 1,
                          break_even_R=int(np.ceil(cfg["source"]["N_src"] / saved)))
    else:
        out["D-2"] = dict(cal_saved_per_recipient=0, break_even_R=None, note="LDO does not reach the floor with fewer samples than SYSID")
    pairs_d = sorted(set(r["pair"] for r in dr))
    base_ldo = {c: float(np.median([v for k, v in by_pair(ev, method="LDO", cond=c, N=Np).items() if k in pairs_d])) for c in ("shared", "mismatch")}
    qd = {}
    for b in (4, 8, 16):
        qd[str(b)] = {m: med(dr, method=f"{m}@{b}b", cond="shared", N=Np) for m in ("LDO", "CPT", "FULLFT", "TOT")}
    okb = [b for b in (4, 8, 16) if abs(qd[str(b)]["LDO"] - base_ldo["shared"]) <= 0.01]
    out["D-3"] = dict(quant=qd, ldo_32bit=base_ldo["shared"], min_bits=min(okb) if okb else None)
    lib = {c: {K: med(dr, method=f"LIB{K}", cond=c, N=Np) for K in (4, 8, 16, 32)} for c in ("shared", "mismatch")}
    out["D-4"] = dict(lib=lib, ldo=base_ldo, best_lib={c: min(v.items(), key=lambda kv: kv[1]) for c, v in lib.items()})
    tabd = ["| method | NRMSE | tx values | map params | cal obs | src samples | src ops | rec ops | connected |", "|---" * 9 + "|"]
    for m, v in front.items():
        tabd.append(f"| {m} | {v['nrmse']:.3f} | {v['tx_values']:.0f} | {v['map_params']:.0f} | {v['cal_obs']:.0f} | {v['src_samples']:.0f} | "
                    f"{v['src_ops']:.2g} | {v['rec_ops']:.2g} | {v['connected']:.0f} |")
    md += ["## D — economics (modeled counts; shared, N = 20; medians)", ""] + tabd + ["",
           f"* **D-2.** {out['D-2']}",
           f"* **D-3.** LDO at 32 bits {base_ldo['shared']:.3f}; quantized: " + "; ".join(f"{b} b: " + ", ".join(f"{m} {v:.3f}" for m, v in d.items()) for b, d in qd.items())
           + f"; smallest bit width within 0.01: {out['D-3']['min_bits']}.",
           "* **D-4.** library LIB-K median NRMSE: " + "; ".join(f"{c}: " + ", ".join(f"K={K} {v:.3f}" for K, v in d.items()) for c, d in lib.items())
           + f"; LDO on the same pairs: shared {base_ldo['shared']:.3f}, mismatch {base_ldo['mismatch']:.3f}.", ""]

    # ---------------- E
    er = read_csv(f"{R}/{a.edir}/eval.csv")
    kap = load_json(f"{R}/{a.edir}/selected.json")["kappa"]
    target = dict(E1_phase_amp="PHO", E2_abs_time="NOTIME", E3_intervention="LDO", E4_hidden_mode="LDO", E5_validity="LDO")
    e1 = {}
    for s, m in target.items():
        e1[s] = dict(method=m, median=med(er, scen=s, method=m, variant="plain"),
                     sysid=med(er, scen=s, method="SYSID", variant="plain"))
        e1[s]["fails"] = bool(e1[s]["median"] > floor)
    out["E-1"] = dict(per=e1, met=all(v["fails"] for v in e1.values()))
    corr = float(np.median([r["corr"] for r in er if r["scen"] == "E1_phase_amp" and r["method"] == "PHO" and r["variant"] == "plain"]))
    out["E-2"] = dict(corr=corr, nrmse=e1["E1_phase_amp"]["median"], met=bool(corr >= 0.9 and e1["E1_phase_amp"]["median"] > floor))

    def rej_stats(s, m="LDO"):
        plain = {r["pair"]: r for r in er if r["scen"] == s and r["method"] == m and r["variant"] == "plain"}
        rej = {r["pair"]: r for r in er if r["scen"] == s and r["method"] == m and r["variant"] == "rej"}
        fails = [p for p, r in plain.items() if r["fail"] in (True, "True")]
        rejf = [p for p in fails if p in rej and rej[p]["rejected"] in (True, "True")]
        all_rej = [p for p in rej if rej[p]["rejected"] in (True, "True")]
        cw = [p for p in fails if p not in rejf and plain[p]["alarm"] not in (True, "True")]
        return dict(n=len(plain), fails=len(fails), rejected_of_fails=len(rejf), reject_rate_all=len(all_rej) / max(len(rej), 1) if rej else np.nan,
                    has_rej=bool(rej), confidently_wrong=len(cw), cw_frac_of_fails=len(cw) / len(fails) if fails else np.nan,
                    rej_median=med(er, scen=s, method=m, variant="rej") if rej else np.nan)
    s6, s0 = rej_stats("E6_mismatch"), rej_stats("E0_shared")
    det = s6["rejected_of_fails"] / s6["fails"] if s6["fails"] else np.nan
    out["E-3"] = dict(kappa=kap, E6=s6, E0=s0, detect_frac=det, met=bool(det == det and det >= 0.5 and s0["reject_rate_all"] <= 0.2))
    out["E-4"] = {s: dict(**rej_stats(s), confidently_wrong_flag=None) for s in ("E3_intervention", "E4_hidden_mode", "E5_validity")}
    for v in out["E-4"].values():
        v["confidently_wrong_flag"] = bool(v["cw_frac_of_fails"] == v["cw_frac_of_fails"] and v["cw_frac_of_fails"] >= 0.5)
    scen = list(dict.fromkeys(r["scen"] for r in er))
    em = sorted(set(r["method"] for r in er))
    tabe = ["| scenario | " + " | ".join(em) + " | LDO+REJ |", "|---" * (len(em) + 2) + "|"]
    for s in scen:
        tabe.append(f"| {s} | " + " | ".join(f"{med(er, scen=s, method=m, variant='plain'):.3f}" for m in em)
                    + f" | {med(er, scen=s, method='LDO', variant='rej'):.3f} |")
    md += ["## E — limits of correspondence (40 pairs per scenario; median NRMSE)", ""] + tabe + ["",
           f"* **E-1 {'met' if out['E-1']['met'] else 'not met'}.** " + "; ".join(f"{s} ({v['method']}) {v['median']:.3f} vs SYSID {v['sysid']:.3f}" for s, v in e1.items()) + ".",
           f"* **E-2 {'met' if out['E-2']['met'] else 'not met'}.** PHO in E1: median correlation {corr:.3f}, NRMSE {out['E-2']['nrmse']:.3f}.",
           f"* **E-3 {'met' if out['E-3']['met'] else 'not met'}.** κ = {kap}; E6: {s6['rejected_of_fails']}/{s6['fails']} failing LDO transfers rejected; "
           f"E0: rejection rate {s0['reject_rate_all']:.2f} ({s0['n']} pairs). LDO+REJ medians E0 {s0['rej_median']:.3f}, E6 {s6['rej_median']:.3f}.",
           "* **E-4.** confidently wrong (failure neither rejected nor flagged online) as a fraction of failures: "
           + "; ".join(f"{s}: {v['confidently_wrong']}/{v['fails']} (REJ {'available' if v['has_rej'] else 'not applicable'}) → {v['confidently_wrong_flag']}" for s, v in out["E-4"].items()) + ".", ""]

    # ---------------- recommendation
    if not out["B-1"]["met"]:
        rec = "SYSID (conventional system identification): the relational benefit criterion B-1 is not met."
    elif not out["B-2"]["met"]:
        rec = "conventional transfer (" + min(b2, key=b2.get) + "): it meets or beats LDO (B-2 not met)."
    else:
        rec = (f"LDO for calibration budgets below N*(SYSID) = {nstar['SYSID']}, " +
               ("with the REJ validation check (E-3 met)." if out["E-3"]["met"] else "but E-3 is not met, so SYSID where mismatch is possible."))
    out["recommendation"] = rec
    md += ["## Recommendation (preregistered rule)", "", rec, ""]
    sfx = f"_{a.tag}" if a.tag else ""
    save_json(f"{R}/criteria{sfx}.json", out)
    with open(f"{R}/CRITERIA{sfx}.md", "w") as f:
        f.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
