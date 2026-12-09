"""Mechanical verdicts for the preregistered G1E criteria (PREREGISTRATION.md) -> results/CRITERIA.md, criteria.json."""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import boot, load, load_json, read_csv, save_json  # noqa: E402


def eq(a, b):
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return str(a) == str(b)


def sel(rows, **kw):
    return [r for r in rows if all(eq(r.get(k), v) for k, v in kw.items())]


def vals(rows, key="nrmse", by="world", **kw):
    return {r[by]: r[key] for r in sel(rows, **kw)}


def med(rows, key="nrmse", **kw):
    v = [r[key] for r in sel(rows, **kw)]
    return float(np.median(v)) if v else float("nan")


def paired(rows, a, b, field="method", by="world", **kw):
    pa, pb = vals(rows, by=by, **{field: a}, **kw), vals(rows, by=by, **{field: b}, **kw)
    ks = sorted(set(pa) & set(pb))
    return boot([pa[k] - pb[k] for k in ks])


def unpaired(x, y, seed=0, B=2000):
    x, y = np.asarray(x, float), np.asarray(y, float)
    r = np.random.default_rng(seed)
    d = [np.median(x[r.integers(0, len(x), len(x))]) - np.median(y[r.integers(0, len(y), len(y))]) for _ in range(B)]
    return dict(n=int(min(len(x), len(y))), median=float(np.median(x) - np.median(y)), lo=float(np.quantile(d, 0.025)), hi=float(np.quantile(d, 0.975)))


def floor_ok(rows, fl, frac, key="nrmse", **kw):
    v = np.array([r[key] for r in sel(rows, **kw)], float)
    return bool(len(v) and np.mean(v <= fl) >= frac)


def f3(x):
    if isinstance(x, dict) and "median" in x:
        return f"{x['median']:+.3f} [{x['lo']:+.3f}, {x['hi']:+.3f}] (n={x['n']})"
    if isinstance(x, float):
        return f"{x:.3g}" if (x != 0 and abs(x) < 1e-3) else f"{x:.3f}"
    return str(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default="g1e/results")
    a = ap.parse_args()
    cfg = load()
    R = a.res
    FL, FR = cfg["task"]["floor"], cfg["task"]["floor_frac"]
    out, md = {}, ["# G1E — preregistered criteria (mechanical verdicts)", ""]

    # ---------------------------------------------------------------- A
    ch = load_json(f"{R}/A/checks.json")
    a1 = max(ch["A1_superposition_max_err"], ch["A2_product_amp_err"], ch["A2_product_phase_err"], ch["A2_leakage"], ch["A2_am_err"])
    out["A-1"] = dict(max_err=a1, met=bool(a1 <= 1e-9))
    a2 = max(ch["A3_diff_collision_err"], ch["A3_amp_split_err"], ch["A3_sign_err"])
    out["A-2"] = dict(max_err=a2, rank_full=ch["A4_rank_full_product"], rank_diff=ch["A4_rank_difference_band"],
                      met=bool(a2 <= 1e-9 and ch["A4_rank_full_product"][0] == 3 and ch["A4_rank_difference_band"][0] == 2))
    wo, wi = ch["A5d_irrelevant_product_nrmse_without_with"]
    a3 = dict(a=ch["A5a_diff_freq_bin_err_max"] == 0, b=ch["A5b_nrmse_frequency_only"] >= 0.99 and ch["A5b_nrmse_with_amp_phase"] <= 1e-6,
              d=wi >= wo - 1e-4, e=ch["A5e_obs_diff"] <= 1e-9 and ch["A5e_target_diff"] >= 1)
    out["A-3"] = dict(parts=a3, met=bool(all(a3.values())))
    t, b, o = ch["A6_tree_plus"], ch["A6_bipartite"], ch["A6_tree_only"]
    out["A-4"] = dict(tree_plus=t, bipartite=b, tree_only=o,
                      met=bool(t["jac_rank"] == [8] and t["max_err_identifiable"] <= 1e-4 and b["jac_rank"] == [7] and o["jac_rank"] == [7]
                               and (b["max_err_identifiable"] or 0) <= 1e-4 and (o["max_err_identifiable"] or 0) <= 1e-4))
    md += ["## A — exact controls", "",
           f"* **A-1 {'met' if out['A-1']['met'] else 'not met'}.** superposition, product and AM amplitudes/phases/leakage: max error {f3(a1)}.",
           f"* **A-2 {'met' if out['A-2']['met'] else 'not met'}.** colliding difference products, amplitude split and sign flip: max observation difference {f3(a2)}; "
           f"Jacobian rank of (a₁, a₂, φ₁, φ₂) → product {ch['A4_rank_full_product'][0]}/4, difference band {ch['A4_rank_difference_band'][0]}/4.",
           f"* **A-3 {'met' if out['A-3']['met'] else 'not met'}.** (a) difference frequency recovered exactly: {a3['a']}; (b) frequency-only prediction NRMSE "
           f"{ch['A5b_nrmse_frequency_only']:.3f} vs with amplitude and phase {f3(ch['A5b_nrmse_with_amp_phase'])}; (d) irrelevant product feature: NRMSE "
           f"{wo:.4f} without, {wi:.4f} with (worse in {ch['A5d_frac_worse_with_product']:.0%} of cases); (e) phase-blind observation identical "
           f"({f3(ch['A5e_obs_diff'])}) while the target differs by {ch['A5e_target_diff']:.2f}.",
           f"* **A-4 {'met' if out['A-4']['met'] else 'not met'}.** rank-one law from a pair curriculum: tree + 3 edges (odd cycle) Jacobian rank {t['jac_rank']} of 8, "
           f"held-out reconstruction error {f3(t['max_err_identifiable'])}; bipartite rank {b['jac_rank']} ({b['identifiable_heldout']:.0%} of held-out pairs identifiable); "
           f"tree only rank {o['jac_rank']} ({o['identifiable_heldout']:.0%}).", ""]

    # ---------------------------------------------------------------- B
    ev = read_csv(f"{R}/B/eval.csv")
    meths = ["ORACLE", "ADD", "LIN", "FNB", "POLY", "POLYRAW", "MNL", "CMP", "PMIX", "SPS"]
    CONV = ["POLY", "POLYRAW", "SPS", "MNL", "CMP"]
    out["B-0"] = dict(add=med(ev, fam="B1", group="heldout", method="ADD"), met=floor_ok(ev, FL, FR, fam="B1", group="heldout", method="ADD"))
    b1 = {"B2_disjoint": med(ev, fam="B2", group="disjoint", method="ADD"), "B3_heldout": med(ev, fam="B3", group="heldout", method="ADD")}
    out["B-1"] = dict(add=b1, met=bool(all(v > FL for v in b1.values())))
    cells = dict(B2_disjoint=("B2", "disjoint"), B3_heldout=("B3", "heldout"), B1_heldout=("B1", "heldout"), B2_cross=("B2", "cross"),
                 B3BIP_cross=("B3BIP", "cross"), B3BIP_within=("B3BIP", "within"), B3U_heldout=("B3U", "heldout"), B3_familiar=("B3", "familiar"),
                 B2_familiar=("B2", "familiar"), B3_single=("B3", "single"))
    tab = {c: {m: med(ev, fam=f, group=g, method=m) for m in meths} for c, (f, g) in cells.items()}
    meets = {c: [m for m in meths if m != "ORACLE" and floor_ok(ev, FL, FR, fam=f, group=g, method=m)] for c, (f, g) in cells.items()}
    out["B-2"] = dict(meets_floor=meets["B2_disjoint"])
    out["B-3"] = dict(meets_floor=meets["B3_heldout"])
    idf = {}
    for c, (f, g) in dict(B3U=("B3U", "heldout"), B3BIP_within=("B3BIP", "within"), B3_heldout=("B3", "heldout"), B3BIP_cross=("B3BIP", "cross")).items():
        v = np.array([r["ident_frac"] for r in sel(ev, fam=f, group=g, method="CMP")], float)
        idf[c] = dict(mean_ident=float(v.mean()), frac_worlds_flagged=float(np.mean(v < 1)))
    out["B-4"] = dict(ident=idf, met=bool(idf["B3U"]["frac_worlds_flagged"] >= 0.9 and idf["B3BIP_within"]["frac_worlds_flagged"] >= 0.9
                                          and idf["B3_heldout"]["mean_ident"] >= 0.9))
    p1 = {}
    for c in ("B2_disjoint", "B3_heldout"):
        f, g = cells[c]
        best = min(CONV, key=lambda m: tab[c][m])
        d = paired(ev, "PMIX", best, fam=f, group=g)
        p1[c] = dict(best_conventional=best, best_median=tab[c][best], pmix=tab[c]["PMIX"], delta=d,
                     better=bool(d["median"] <= -0.10 * tab[c][best] and d["hi"] < 0), worse=bool(d["lo"] > 0))
    out["P-1"] = dict(cells=p1, met=bool(any(v["better"] for v in p1.values()) and not any(v["worse"] for v in p1.values())))
    out["B_table"] = tab
    hdr = ["| cell | " + " | ".join(meths) + " |", "|---" * (len(meths) + 1) + "|"]
    lines = [f"| {c} | " + " | ".join(f"{tab[c][m]:.3f}" for m in meths) + " |" for c in cells]
    md += ["## B — compositional generalization (median NRMSE, 30 worlds per family)", ""] + hdr + lines + ["",
           f"* **B-0 {'met' if out['B-0']['met'] else 'not met'}.** additive composition of independently acquired relations: ADD {out['B-0']['add']:.3f} on held-out pairs.",
           f"* **B-1 {'met' if out['B-1']['met'] else 'not met'}.** the interaction is task-relevant (ADD above the floor): " + ", ".join(f"{k} {v:.3f}" for k, v in b1.items()) + ".",
           f"* **B-2.** shared rule on components never seen interacting (B2 disjoint), methods meeting the floor: {meets['B2_disjoint']}.",
           f"* **B-3.** structural rule on unfamiliar combinations (B3 held-out), methods meeting the floor: {meets['B3_heldout']}.",
           f"* **B-4 {'met' if out['B-4']['met'] else 'not met'}.** CMP identifiability flag: " + "; ".join(f"{k}: mean identifiable {v['mean_ident']:.2f}, worlds flagged {v['frac_worlds_flagged']:.2f}" for k, v in idf.items())
           + ". Unidentifiable cells are reported, not scored.",
           f"* **P-1 {'met' if out['P-1']['met'] else 'not met'} (physical-style utility).** " + "; ".join(
               f"{c}: PMIX {v['pmix']:.3f} vs best conventional {v['best_conventional']} {v['best_median']:.3f}, Δ {f3(v['delta'])}" for c, v in p1.items()) + ".", ""]

    # ---------------------------------------------------------------- C
    cr = read_csv(f"{R}/C/eval.csv")
    acq = {t: dict(median=med(cr, arm="acquisition", test=t), ok=floor_ok(cr, FL, FR, arm="acquisition", test=t)) for t in ("component", "CMP", "POLY", "PMIX")}
    out["C-0"] = acq
    arms = list(dict.fromkeys(r["arm"] for r in cr if r["arm"].startswith(("STORE", "FADE", "PRIOR", "ADD"))))
    tests = ["familiar", "heldout", "single", "amp2", "freq110", "env_fast4", "time_stretch"]
    ctab = {arm: {t: med(cr, arm=arm, test=t) for t in tests} for arm in arms}
    fade = {arm: ctab[arm]["familiar"] for arm in arms if arm.startswith("FADE")}
    out["C-1"] = dict(store_familiar={k: ctab[k]["familiar"] for k in arms if k.startswith("STORE")}, fade_familiar=fade,
                      met=bool(all(v > FL for k, v in fade.items() if k.endswith("_1000"))))
    sc, sd = med(cr, arm="SYNC_connected", test="familiar"), med(cr, arm="SYNC_disconnected", test="familiar")
    out["C-2"] = dict(connected=sc, disconnected=sd, met=bool(sd > FL))
    out["C-3"] = dict(cmp=ctab["STORE_CMP"]["heldout"], poly=ctab["STORE_POLY"]["heldout"], pmix=ctab["STORE_PMIX"]["heldout"],
                      met=bool(floor_ok(cr, FL, FR, arm="STORE_CMP", test="heldout") and not floor_ok(cr, FL, FR, arm="STORE_POLY", test="heldout")))
    out["C-4"] = {arm: {t: ctab[arm][t] for t in ("amp2", "freq110", "env_fast4", "time_stretch")} for arm in ("STORE_CMP", "STORE_POLY", "ADD")}
    r0, r1, p1_ = med(cr, arm="CMP", test="reuse0"), med(cr, arm="CMP", test="reuse1"), med(cr, arm="POLY", test="reuse1")
    out["C-5"] = dict(cmp_reuse0=r0, cmp_reuse1=r1, poly_reuse1=p1_, add=med(cr, arm="ADD", test="reuse"),
                      met=bool(floor_ok(cr, FL, FR, arm="CMP", test="reuse1") and not floor_ok(cr, FL, FR, arm="POLY", test="reuse1")))
    seq = {s: dict(ctxA=med(cr, arm=f"SEQ_{s}", test="ctxA"), ctxB=med(cr, arm=f"SEQ_{s}", test="ctxB")) for s in ("FT", "REG", "REPLAY", "MOD")}
    seq["before"] = dict(ctxA=med(cr, arm="SEQ_before", test="ctxA"))
    out["C-6"] = dict(seq=seq, met=bool(seq["FT"]["ctxA"] > FL and floor_ok(cr, FL, FR, arm="SEQ_MOD", test="ctxA") and floor_ok(cr, FL, FR, arm="SEQ_MOD", test="ctxB")))
    unl = {}
    for arm in ("UNL_HARD", "UNL_REVISE", "UNL_FT", "UNL_RESET"):
        curve = {n: med(cr, arm=arm, test=f"n{n}") for n in (0, 1, 2, 4, 8)}
        unl[arm] = dict(curve=curve, n_to_floor=next((n for n in (1, 2, 4, 8) if floor_ok(cr, FL, FR, arm=arm, test=f"n{n}")), None))
    out["C-7"] = unl
    ct = ["| arm | " + " | ".join(tests) + " |", "|---" * (len(tests) + 1) + "|"] + [f"| {arm} | " + " | ".join(f"{ctab[arm][t]:.3f}" for t in tests) + " |" for arm in arms]
    md += ["## C — persistence (30 worlds; median NRMSE after the teacher is removed)", ""] + ct + ["",
           "* **C-0 acquisition.** " + "; ".join(f"{k} {v['median']:.3f} (floor {'met' if v['ok'] else 'not met'})" for k, v in acq.items()) + ".",
           f"* **C-1 {'met' if out['C-1']['met'] else 'not met'}.** stored parameters keep the familiar composite; fading traces after Q = {cfg['C']['Q']} samples: "
           + ", ".join(f"{k} {v:.3f}" for k, v in fade.items()) + ".",
           f"* **C-2 {'met' if out['C-2']['met'] else 'not met'}.** synchronization with the live teacher (one-step-late residual) {sc:.3f}; disconnected {sd:.3f}.",
           f"* **C-3 {'met' if out['C-3']['met'] else 'not met'}.** held-out combinations after disconnection: CMP {out['C-3']['cmp']:.3f}, POLY {out['C-3']['poly']:.3f}, PMIX {out['C-3']['pmix']:.3f}.",
           f"* **C-5 {'met' if out['C-5']['met'] else 'not met'}.** reuse with a separately acquired component: CMP with no paired example {r0:.3f}, with one {r1:.3f}; POLY with one {p1_:.3f}; ADD {out['C-5']['add']:.3f}.",
           f"* **C-6 {'met' if out['C-6']['met'] else 'not met'}.** sequential contexts with conflicting rules (context A before: {seq['before']['ctxA']:.3f}): "
           + "; ".join(f"{k} A {v['ctxA']:.3f} / B {v['ctxB']:.3f}" for k, v in seq.items() if k != "before") + ".",
           "* **C-7.** unlearning a reversed interaction, held-out NRMSE after n new scenes: " + "; ".join(
               f"{k[4:]} " + "/".join(f"{x:.2f}" for x in v["curve"].values()) + f" (floor at n = {v['n_to_floor']})" for k, v in unl.items()) + ".", ""]

    # ---------------------------------------------------------------- D
    dr = read_csv(f"{R}/D/eval.csv")
    pols = ["FIXED", "RAND", "RESID", "CONF", "SPARSE", "UTIL", "PHYS1", "PHYSFB", "ORACLE"]
    Ks = cfg["D"]["K"]
    DF = 0.3
    dt = {p: {K: dict(nrmse=med(dr, key="nrmse_int", policy=p, K=K), floor=floor_ok(dr, DF, FR, key="nrmse_int", policy=p, K=K),
                     fd=float(np.mean([r["fd"] for r in sel(dr, policy=p, K=K)])), tp=float(np.mean([r["tp"] for r in sel(dr, policy=p, K=K)])),
                     fdc=float(np.mean([r["fd_collision"] for r in sel(dr, policy=p, K=K)])), red=float(np.mean([r["redundant"] for r in sel(dr, policy=p, K=K)])),
                     gen=float(np.median([r["L_generated"] for r in sel(dr, policy=p, K=K)])), ops=float(np.median([r["L_ops"] for r in sel(dr, policy=p, K=K)])),
                     single=med(dr, key="single_nrmse", policy=p, K=K)) for K in Ks} for p in pols}
    out["D-1"] = dt
    out["D-2"] = {}
    for K in Ks:
        pa = vals(dr, key="nrmse_int", policy="RESID", K=K)
        pb = vals(dr, key="nrmse_int", policy="SPARSE", K=K)
        out["D-2"][str(K)] = boot([pa[k] - pb[k] for k in sorted(set(pa) & set(pb))])
    out["D-2"]["met"] = bool(sum(out["D-2"][str(K)]["lo"] > 0 for K in Ks) >= 2)
    d3 = {}
    for K in Ks:
        pa = vals(dr, key="nrmse_int", policy="PHYSFB", K=K)
        pb = vals(dr, key="nrmse_int", policy="SPARSE", K=K)
        d3[str(K)] = dict(delta=boot([pa[k] - pb[k] for k in sorted(set(pa) & set(pb))]), ops_ratio=dt["PHYSFB"][K]["ops"] / dt["SPARSE"][K]["ops"])
    out["D-3"] = dict(cells=d3, phys1_floor={K: dt["PHYS1"][K]["floor"] for K in Ks},
                      met=bool(sum(d3[str(K)]["delta"]["lo"] > 0 for K in Ks) >= 2))
    out["D-4"] = {p: max([K for K in Ks if dt[p][K]["floor"]], default=None) for p in pols}
    dep = [p for p in pols if p != "ORACLE" and dt[p][Ks[-1]]["floor"] and dt[p][Ks[-1]]["fd"] <= 1.0]
    out["D-5"] = dict(candidates=dep, recommended=min(dep, key=lambda p: (dt[p][Ks[-1]]["nrmse"] > 1.1 * min(dt[q][Ks[-1]]["nrmse"] for q in dep), dt[p][Ks[-1]]["ops"])) if dep else None)
    dtab = ["| policy | " + " | ".join(f"K={K}" for K in Ks) + " | FD (K=32) | collisions (K=32) | generated (K=32) | ops (K=32) |", "|---" * (len(Ks) + 5) + "|"]
    for p in pols:
        dtab.append(f"| {p} | " + " | ".join(f"{dt[p][K]['nrmse']:.3f}{'' if dt[p][K]['floor'] else '✗'}" for K in Ks)
                    + f" | {dt[p][Ks[-1]]['fd']:.1f} | {dt[p][Ks[-1]]['fdc']:.1f} | {dt[p][Ks[-1]]['gen']:.0f} | {dt[p][Ks[-1]]['ops']:.2g} |")
    md += ["## D — interaction discovery tax (30 worlds per K; interaction NRMSE, ✗ = floor 0.3 not met)", ""] + dtab + ["",
           f"* **D-2 {'met' if out['D-2']['met'] else 'not met'}.** residual-triggered generation minus sparse selection: " + "; ".join(f"K={K} {f3(out['D-2'][str(K)])}" for K in Ks) + ".",
           f"* **D-3 {'met' if out['D-3']['met'] else 'not met'}.** physical mixer + filter bank minus sparse selection: " + "; ".join(
               f"K={K} {f3(v['delta'])}, ops ×{v['ops_ratio']:.1f}" for K, v in d3.items()) + f"; single global mixer meets floor: {out['D-3']['phys1_floor']}.",
           "* **D-4.** largest K meeting the floor: " + ", ".join(f"{p} {v}" for p, v in out["D-4"].items()) + ".",
           f"* **D-5.** recommended deployable policy at K = {Ks[-1]} (floor met, ≤ 1 false discovery on average, cheapest within 10 % of the best): {out['D-5']['recommended']} (eligible: {dep}).", ""]

    # ---------------------------------------------------------------- E
    er = read_csv(f"{R}/E/eval.csv")
    EM = ["ORACLE", "ADD", "CMP_HARD", "CMP_REV", "DIRECT", "MNL", "LIB"]
    d3n = [r["nrmse"] for r in sel(er, depth="3", cur="nominal", test="nominal", method="CMP_REV")]
    wdn = [r["nrmse"] for r in sel(er, depth="wide", cur="nominal", test="nominal", method="CMP_REV")]
    growth = {str(d): med(er, depth=str(d), cur="nominal", test="noise", method="CMP_REV") for d in (1, 2, 3)}
    out["E-1"] = dict(depth3_vs_wide=unpaired(d3n, wdn), noise_by_depth=growth, nominal_by_depth={str(d): med(er, depth=str(d), cur="nominal", test="nominal", method="CMP_REV") for d in (1, 2, 3, "wide")})
    e2 = {d: paired(er, "CMP_REV", "CMP_HARD", depth=d, cur="inherit", test="nominal") for d in ("2", "3")}
    out["E-2"] = dict(cells=e2, met=bool(all(v["hi"] < 0 for v in e2.values())))
    e3 = {m: paired(er, "CMP_REV", m, depth="3", cur="nominal", test="nominal") for m in ("DIRECT", "MNL", "LIB")}
    out["E-3"] = dict(cells=e3, cmp_floor=floor_ok(er, FL, FR, depth="3", cur="nominal", test="nominal", method="CMP_REV"),
                      direct_floor=floor_ok(er, FL, FR, depth="3", cur="nominal", test="nominal", method="DIRECT"),
                      met=bool(e3["DIRECT"]["hi"] < 0 and floor_ok(er, FL, FR, depth="3", cur="nominal", test="nominal", method="CMP_REV")))
    unf = {m: med(er, depth=d, cur="nominal", test="unfamiliar_rule", method=m) for d in ("3",) for m in EM[1:]}
    out["E-4"] = dict(unfamiliar=unf, met=bool(all(not floor_ok(er, FL, FR, depth="3", cur="nominal", test="unfamiliar_rule", method=m) for m in EM[1:])),
                      timescale={m: med(er, depth="3", cur="nominal", test="timescale", method=m) for m in EM[1:]})
    econ = {m: dict(params=med(er, key="law_params", depth="3", cur="nominal", test="nominal", method=m), ops=med(er, key="ops", depth="3", cur="nominal", test="nominal", method=m),
                    composite_scenes=med(er, key="composite_scenes", depth="3", cur="nominal", test="nominal", method=m)) for m in EM[1:]}
    out["E-5"] = econ
    ch_ = [r["choice"] for r in sel(er, method="LIB", test="nominal")]
    out["E-6"] = {f"{d}/{c}": {k: sum(1 for r in sel(er, method="LIB", test="nominal", depth=d, cur=c) if r["choice"] == k) for k in sorted(set(ch_))}
                  for d, c in (("2", "nominal"), ("3", "nominal"), ("2", "inherit"), ("3", "inherit"))}
    cellsE = [("1", "nominal"), ("2", "nominal"), ("3", "nominal"), ("wide", "nominal"), ("3", "few"), ("2", "inherit"), ("3", "inherit")]
    tE = ["nominal", "noise", "calib", "timescale", "shift", "unfamiliar_rule"]
    et = ["| depth / curriculum | method | " + " | ".join(tE) + " |", "|---" * (len(tE) + 2) + "|"]
    for d, c in cellsE:
        for m in ("CMP_HARD", "CMP_REV", "DIRECT", "MNL", "LIB"):
            et.append(f"| {d} / {c} | {m} | " + " | ".join(f"{med(er, depth=d, cur=c, test=t, method=m):.3f}" for t in tE) + " |")
    md += ["## E — depth, limits and economics (30 worlds per cell; median NRMSE on held-out triples)", ""] + et + ["",
           f"* **E-1.** depth 3 (7 terms) minus wide depth 1 (7 terms), CMP_REV: {f3(out['E-1']['depth3_vs_wide'])}; under 5× sensor noise by depth: "
           + ", ".join(f"{k}: {v:.3f}" for k, v in growth.items()) + ".",
           f"* **E-2 {'met' if out['E-2']['met'] else 'not met'}.** revisable minus immutable inheritance (component 0 inherited with a 0.6 gain error): "
           + "; ".join(f"depth {k}: {f3(v)}" for k, v in e2.items()) + ".",
           f"* **E-3 {'met' if out['E-3']['met'] else 'not met'}.** composition minus direct training, depth 3 held-out: " + "; ".join(f"vs {k} {f3(v)}" for k, v in e3.items()) + ".",
           f"* **E-4 {'met' if out['E-4']['met'] else 'not met'}.** an unfamiliar interaction rule defeats every method: " + ", ".join(f"{k} {v:.3f}" for k, v in unf.items())
           + "; sampling-timescale change: " + ", ".join(f"{k} {v:.3f}" for k, v in out["E-4"]["timescale"].items()) + ".",
           "* **E-5.** law parameters / modeled ops (depth 3): " + "; ".join(f"{k} {v['params']:.0f} / {v['ops']:.2g}" for k, v in econ.items()) + f"; composite development scenes {econ['DIRECT']['composite_scenes']:.0f}.",
           "* **E-6.** library choices: " + "; ".join(f"{k}: {v}" for k, v in out["E-6"].items()) + ".", ""]

    # ---------------------------------------------------------------- recommendation
    rec = []
    if out["P-1"]["met"]:
        rec.append("Physical-style mixing (PMIX) earns its place for shared-rule composition (P-1 met).")
    else:
        bc = {c: v["best_conventional"] for c, v in out["P-1"]["cells"].items()}
        rec.append(f"P-1 not met: recommend the conventional method that wins each cell ({bc}) over physical-style mixing.")
    rec.append(f"Interaction discovery: {out['D-5']['recommended']} (D-5).")
    rec.append("Treat inherited relations as revisable priors (E-2 met)." if out["E-2"]["met"] else "E-2 not met: no evidence that revisable inheritance helps here.")
    out["recommendation"] = rec
    md += ["## Recommendation (preregistered rule)", ""] + [f"* {x}" for x in rec] + [""]
    save_json(f"{R}/criteria.json", out)
    with open(f"{R}/CRITERIA.md", "w") as f:
        f.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
