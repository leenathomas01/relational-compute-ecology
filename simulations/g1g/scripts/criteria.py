"""Mechanical verdicts for the preregistered G1G criteria -> results/CRITERIA.md, criteria.json (F computed here)."""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import boot, load, load_json, read_csv, save_json  # noqa: E402

TASKS = ("DELAY", "FRAC", "BAND")
METHODS = ["INT_OPT", "INT_ROM", "INT_ANALOG", "EXT_FIXED", "EXT_CAL", "EXT_SELECT", "OFFLOAD", "OFFLOAD_RELAXED"]
LED = ["int_ops", "int_storage", "ext_act", "ext_obs", "drive_power", "impairment", "cal_samples", "cal_ops", "ports", "constructed", "comm",
       "remote_ops", "remote_storage", "latency", "settle"]


def g(r, k):
    v = r.get(k)
    return 0.0 if v is None or v != v else float(v)


def med(rows, k, **kw):
    v = [g(r, k) for r in rows if all(r.get(a) == b for a, b in kw.items())]
    return float(np.median(v)) if v else float("nan")


def floor_ok(rows, fl, fr, key="nrmse", **kw):
    v = np.array([r[key] for r in rows if all(r.get(a) == b for a, b in kw.items())], float)
    return bool(len(v) and np.mean(v <= fl) >= fr)


def f3(x):
    if isinstance(x, dict) and "median" in x:
        return f"{x['median']:+.3f} [{x['lo']:+.3f}, {x['hi']:+.3f}] (n={x['n']})"
    if isinstance(x, float):
        return f"{x:.3g}"
    return str(x)


def price_cost(L, p, U=None, perspective="marginal"):
    """Cost per output sample under price vector p. One-off costs (calibration, ports, construction) are amortized over
    U samples of use. 'total' adds the borrowed structure's own existence (its component count, priced like a stored
    value) shared over its users."""
    c = (p["op"] * L["int_ops"] + p["mem"] * L["int_storage"] + p["act"] * L["ext_act"] + p["obs"] * L["ext_obs"] + p["imp"] * L["impairment"]
         + p["comm"] * L["comm"] + p["op"] * L["remote_ops"] + p["mem"] * L["remote_storage"])
    if U:
        c += (p["act"] + p["obs"]) * L["cal_act"] / U + p["op"] * L["cal_ops"] / U + p["port"] * L["ports"] / U + p["mem"] * L["constructed"] * 0
    c += p["mem"] * L["constructed"]                     # a constructed element is held for the whole use, like a stored value
    if perspective == "total":
        c += p["mem"] * L.get("infra", 0.0) / p.get("users", 1)
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", default="g1g/results")
    a = ap.parse_args()
    cfg = load()
    R = a.res
    FL, FR = cfg["run"]["floor"], cfg["run"]["floor_frac"]
    out, md = {}, ["# G1G — preregistered criteria (mechanical verdicts)", ""]

    # ---------------------------------------------------------------- A
    ch = load_json(f"{R}/A/checks.json")
    k = ch["A2_ladder_kernel_over_gl_at_10_100_300_500_800"]
    out["A-1"] = dict(met=bool(ch["A1_ladder_zoh_vs_rk4"] <= 1e-8 and ch["A1_ladder_superposition"] <= 1e-12), zoh=ch["A1_ladder_zoh_vs_rk4"], sup=ch["A1_ladder_superposition"])
    out["A-2"] = dict(met=bool(all(0.95 <= v <= 1.05 for v in k[:4])), ratios=k)
    out["A-3"] = dict(met=bool(ch["A3_line_delay_within_1"][0] == ch["A3_line_delay_within_1"][1] and ch["A4_resonator_peak_rel_err_max"] <= 0.01),
                      delay=ch["A3_line_delay_within_1"], res=ch["A4_resonator_peak_rel_err_max"])
    cost = ch["A5_borrowing_cost_nonzero"]
    out["A-4"] = dict(met=bool(ch["A5_loading_changes_kernel_rel"] >= 0.1 and all(v["drive_power"] > 0 and v["impairment"] > 0 for v in cost.values())),
                      loading=ch["A5_loading_changes_kernel_rel"], settle=ch["A5_settle_samples"], cost=cost)
    md += ["## A — ground truth", "",
           f"* **A-1 {'met' if out['A-1']['met'] else 'not met'}.** ladder exact discretization vs RK4 {f3(ch['A1_ladder_zoh_vs_rk4'])}; superposition {f3(ch['A1_ladder_superposition'])}.",
           f"* **A-2 {'met' if out['A-2']['met'] else 'not met'}.** the unloaded ladder's co-located response divided by the half-order integration weights at n = 10, 100, 300, 500, 800: {k}.",
           f"* **A-3 {'met' if out['A-3']['met'] else 'not met'}.** line delay recovered within one sample in {ch['A3_line_delay_within_1'][0]}/{ch['A3_line_delay_within_1'][1]}; resonator peak within {ch['A4_resonator_peak_rel_err_max']:.2%} of f₀.",
           f"* **A-4 {'met' if out['A-4']['met'] else 'not met'}.** a sensor's loading changes the ladder's response by {ch['A5_loading_changes_kernel_rel']:.0%}; restoration times (samples) {ch['A5_settle_samples']}; "
           "borrowing at the design drive: " + "; ".join(f"{t} drive power {v['drive_power']:.3g}, impairment {v['impairment']:.2f}" for t, v in cost.items()) + ".",
           f"* **A-5.** internal realizations of the half-order integration: {ch['A6_frac_internal']}.", ""]

    # ---------------------------------------------------------------- B
    b = read_csv(f"{R}/B/eval.csv")
    tab = {}
    md += ["## B — does incorporation provide independent utility? (30 worlds per task; medians)", "",
           "| task | method | NRMSE | floor | int ops | int storage | drive power | impairment | cal samples | ports | constructed | comm | latency |",
           "|---" * 13 + "|"]
    for t in TASKS:
        tab[t] = {}
        for m in METHODS:
            rr = [r for r in b if r["task"] == t and r["method"] == m]
            d = {k: med(rr, k) for k in LED}
            d["nrmse"] = med(rr, "nrmse")
            d["floor"] = floor_ok(b, FL, FR, task=t, method=m)
            d["deadline"] = d["latency"] == 0
            d["imp_gt1"] = float(np.mean([g(r, "impairment") > 1 for r in rr]))
            tab[t][m] = d
            md.append(f"| {t} | {m} | {d['nrmse']:.3f} | {'✓' if d['floor'] else '✗'} | {d['int_ops']:.0f} | {d['int_storage']:.0f} | {d['drive_power']:.3g} | {d['impairment']:.2f} | "
                      f"{d['cal_samples']:.0f} | {d['ports']:.0f} | {d['constructed']:.0f} | {d['comm']:.0f} | {d['latency']:.0f} |")
    md.append("")
    b1 = {}
    for t in TASKS:
        ints = [m for m in ("INT_OPT", "INT_ROM") if tab[t][m]["floor"]]
        exts = [m for m in ("EXT_CAL", "EXT_SELECT") if tab[t][m]["floor"] and tab[t][m]["deadline"]]
        dom = {e: all(tab[t][e]["int_ops"] < tab[t][i]["int_ops"] and tab[t][e]["int_storage"] < tab[t][i]["int_storage"] for i in ints) for e in exts}
        trade = {e: [i for i in ints if (tab[t][e]["int_storage"] < tab[t][i]["int_storage"]) != (tab[t][e]["int_ops"] < tab[t][i]["int_ops"])] for e in exts}
        b1[t] = dict(internal_meeting=ints, external_meeting=exts, dominates=dom, tradeoff_against=trade)
    out["B-1"] = dict(per_task=b1, met=bool(any(any(v["dominates"].values()) for v in b1.values())))
    bandx = [m for m in ("EXT_CAL", "EXT_SELECT") if tab["BAND"][m]["floor"] and tab["BAND"][m]["int_ops"] < tab["BAND"]["INT_OPT"]["int_ops"]]
    out["B-2"] = dict(met=bool(not bandx), band=dict((m, (tab["BAND"][m]["nrmse"], tab["BAND"][m]["int_ops"])) for m in ("INT_OPT", "EXT_CAL", "EXT_SELECT")))
    out["B-3"] = {t: dict(analog_floor=tab[t]["INT_ANALOG"]["floor"], analog_ops=tab[t]["INT_ANALOG"]["int_ops"], analog_storage=tab[t]["INT_ANALOG"]["int_storage"],
                          constructed=tab[t]["INT_ANALOG"]["constructed"]) for t in TASKS}
    out["B-4"] = dict(met=bool(not any(tab[t]["EXT_FIXED"]["floor"] for t in TASKS)), nrmse={t: tab[t]["EXT_FIXED"]["nrmse"] for t in TASKS})
    out["B-5"] = {t: dict(floor=tab[t]["OFFLOAD"]["floor"], deadline=tab[t]["OFFLOAD"]["deadline"], relaxed_floor=tab[t]["OFFLOAD_RELAXED"]["floor"]) for t in TASKS}
    pairs = {t: boot([r["nrmse"] - s["nrmse"] for r, s in zip(sorted([r for r in b if r["task"] == t and r["method"] == "EXT_CAL"], key=lambda r: r["world"]),
                                                                  sorted([r for r in b if r["task"] == t and r["method"] == "INT_ROM"], key=lambda r: r["world"]))]) for t in TASKS}
    md += [f"* **B-1 {'met' if out['B-1']['met'] else 'not met'} (borrowing dominates every internal implementation that meets the floor, in internal ops and storage).** "
           + "; ".join(f"{t}: internal meeting {v['internal_meeting']}, external meeting {v['external_meeting']}, dominates {v['dominates']}, trade-off vs {v['tradeoff_against']}" for t, v in b1.items()) + ".",
           f"* **B-2 {'met' if out['B-2']['met'] else 'not met'} (negative control: borrowing a resonator for a biquad).** " + ", ".join(f"{m} NRMSE {v[0]:.3f} with {v[1]:.0f} internal ops" for m, v in out["B-2"]["band"].items()) + ".",
           "* **B-3 (physics vs existence).** an internally constructed copy of the same physics: " + "; ".join(f"{t} floor {v['analog_floor']}, {v['analog_ops']:.0f} ops, {v['analog_storage']:.0f} storage, {v['constructed']:.0f} constructed elements" for t, v in out["B-3"].items()) + ".",
           f"* **B-4 {'met' if out['B-4']['met'] else 'not met'} (a datasheet decoder is not enough).** EXT_FIXED NRMSE " + ", ".join(f"{t} {v:.3f}" for t, v in out["B-4"]["nrmse"].items()) + ".",
           "* **B-5 (ordinary offloading).** " + "; ".join(f"{t}: floor {v['floor']}, deadline {v['deadline']}, floor with relaxed deadline {v['relaxed_floor']}" for t, v in out["B-5"].items()) + ".",
           "* calibrated borrowing minus the reduced-order internal implementation (NRMSE): " + "; ".join(f"{t} {f3(v)}" for t, v in pairs.items()) + ".", ""]

    # ---------------------------------------------------------------- C
    c = read_csv(f"{R}/C/eval.csv")
    c1 = {}
    for t in ("DELAY", "FRAC"):
        c1[t] = {}
        for m in ("SYSID", "REVPRIOR", "LIBRARY"):
            c1[t][m] = {N: med([r for r in c if r["cond"] == "C1" and r["task"] == t and r["method"] == m and r["N_cal"] == N], "nrmse") for N in (64, 256, 1024, 4096)}
            c1[t][m + "_N_floor"] = next((N for N in (64, 256, 1024, 4096) if floor_ok([r for r in c if r["cond"] == "C1" and r["task"] == t and r["method"] == m and r["N_cal"] == N], FL, FR)), None)
        c1[t]["FIXED"] = med([r for r in c if r["cond"] == "C1" and r["task"] == t and r["method"] == "FIXED"], "nrmse")
    out["C-1"] = c1
    cd = [r for r in c if r["cond"] == "C2_drift"]
    c2 = {m: dict(nrmse=med(cd, "nrmse", method=m), late=med(cd, "late_nrmse", method=m), floor_late=floor_ok(cd, FL, FR, key="late_nrmse", method=m),
                  cal_samples=med(cd, "cal_samples", method=m), ver_ops=med(cd, "ver_ops_per_sample", method=m), ver_storage=med(cd, "ver_storage", method=m),
                  int_storage=med(cd, "int_storage", method=m), recals=med(cd, "recals", method=m)) for m in ("CAL_ONCE", "VERIFY_RECAL", "VERIFY_FALLBACK", "VERIFY_REVPRIOR")}
    dl = [r["first_alarm"] - r["first_bad"] for r in cd if r["method"] == "VERIFY_RECAL" and r.get("first_alarm") is not None and r.get("first_bad") is not None]
    out["C-2"] = dict(per=c2, detection_lag_median=float(np.median(dl)) if dl else None,
                      met=bool(not c2["CAL_ONCE"]["floor_late"] and (c2["VERIFY_RECAL"]["floor_late"] or c2["VERIFY_FALLBACK"]["floor_late"])))
    ca = [r for r in c if r["cond"] == "C3_access"]
    c3 = {m: dict(nrmse=med(ca, "nrmse", method=m), floor=floor_ok(ca, FL, FR, method=m), storage=med(ca, "int_storage", method=m)) for m in ("NONE", "COLD", "WARM", "INTERNAL")}
    out["C-3"] = dict(per=c3, met=bool(not c3["NONE"]["floor"] and not c3["COLD"]["floor"] and c3["WARM"]["floor"] and c3["WARM"]["storage"] >= c3["INTERNAL"]["storage"]))
    cs = [r for r in c if r["cond"] == "C3_switch"]
    out["C-4"] = {m: med(cs, "nrmse", method=m) for m in ("SWITCH_COLD", "SWITCH_PREDRIVE")}
    cl = [r for r in c if r["cond"] == "C4_loading"]
    out["C-5"] = {f"{m}@{gs}": med([r for r in cl if r["method"] == m and r["g_s"] == gs], "nrmse") for m in ("FIXED", "CAL") for gs in (0.0, 0.1, 0.3)}
    cr = [r for r in c if r["cond"] == "C4_release"]
    out["C-6"] = dict(release_samples=med(cr, "release_samples"), settle_model=med(cr, "settle_model"), residual_impairment=med(cr, "residual_impairment"),
                      never_released=int(sum(1 for r in cr if r.get("release_samples") is None)))
    md += ["## C — coupling, identification and release (20 worlds)", "",
           "* **C-1 (calibration budget, median NRMSE at 64/256/1024/4096 samples).** " + "; ".join(
               f"{t}: FIXED {v['FIXED']:.3f}, " + ", ".join(f"{m} " + "/".join(f"{x:.3f}" for x in v[m].values()) + f" (floor at {v[m + '_N_floor']})" for m in ("SYSID", "REVPRIOR", "LIBRARY")) for t, v in c1.items()) + ".",
           f"* **C-2 {'met' if out['C-2']['met'] else 'not met'} (drift; verification by sparse stored samples).** " + "; ".join(
               f"{m}: overall {v['nrmse']:.3f}, last quarter {v['late']:.3f}, recalibrations {v['recals']:.0f}, calibration samples {v['cal_samples']:.0f}, verification {v['ver_ops']:.3g} ops/sample + {v['ver_storage']:.0f} stored"
               for m, v in c2.items()) + f"; first alarm minus first window above the floor (negative = early warning): {out['C-2']['detection_lag_median']} samples.",
           f"* **C-3 {'met' if out['C-3']['met'] else 'not met'} (loss of access 20 %: a safe fallback costs the storage saving).** " + "; ".join(f"{m} {v['nrmse']:.3f} (storage {v['storage']:.0f})" for m, v in c3.items()) + ".",
           "* **C-4 (switching lines).** " + ", ".join(f"{m} {v:.3f}" for m, v in out["C-4"].items()) + " (NRMSE over 2048 samples after the switch).",
           "* **C-5 (sensor loading g_s).** " + ", ".join(f"{k} {v:.3f}" for k, v in out["C-5"].items()) + ".",
           f"* **C-6 (release of the ladder).** the occupied node returns within 1 % of its in-use excursion after {out['C-6']['release_samples']:.0f} samples (slowest-mode estimate {out['C-6']['settle_model']:.0f}); "
           f"residual impairment after release {out['C-6']['residual_impairment']:.2f}.", ""]

    # ---------------------------------------------------------------- D
    d = read_csv(f"{R}/D/eval.csv")
    d1 = {}
    for t in TASKS:
        rr = [r for r in d if r["cond"] == "D1_tradeoff" and r["task"] == t]
        curve = {ti: dict(nrmse=med(rr, "nrmse", design_imp=ti), imp=med(rr, "impairment", design_imp=ti)) for ti in (0.1, 0.25, 0.5, 1.0, 2.0, 4.0)}
        feas = [ti for ti in curve if floor_ok(rr, FL, FR, design_imp=ti) and float(np.mean([r["impairment"] <= 1 for r in rr if r["design_imp"] == ti])) >= FR]
        d1[t] = dict(curve=curve, feasible=feas)
    out["D-1"] = dict(per=d1, met=bool(not d1["BAND"]["feasible"] or min(d1["BAND"]["feasible"]) >= 1.0))
    sat = [r for r in d if r["cond"] == "D1_saturation"]
    out["D-1s"] = {ti: dict(nrmse=med(sat, "nrmse", design_imp=ti), clipped=med(sat, "clipped", design_imp=ti)) for ti in (0.5, 1.0, 2.0, 4.0)}
    sh = [r for r in d if r["cond"] == "D2_sharing"]
    d2 = {(M, m): dict(nrmse=med(sh, "nrmse_mean", M=M, method=m), imp=med(sh, "impairment", M=M, method=m), meet=med(sh, "users_meeting", M=M, method=m),
                       storage=med(sh, "int_storage_total", M=M, method=m)) for M in (1, 2, 4) for m in ("SIMULTANEOUS", "SPLIT_POWER", "SCHEDULED_COLD", "SCHEDULED_WARM", "ALLOCATED", "INTERNAL")}
    out["D-2"] = dict(per={f"{k[0]}:{k[1]}": v for k, v in d2.items()},
                      met=bool(all(d2[(M, m)]["meet"] < M for M in (2, 4) for m in ("SIMULTANEOUS", "SPLIT_POWER"))
                               and all(d2[(M, "SCHEDULED_WARM")]["storage"] >= d2[(M, "INTERNAL")]["storage"] for M in (2, 4))))
    aw = [r for r in d if r["cond"] == "D3_access"]
    out["D-3"] = {f"{phi}:{m}": dict(nrmse=med(aw, "nrmse", phi=phi, method=m), storage=med(aw, "int_storage", phi=phi, method=m), borrowed=med(aw, "borrowed_frac", phi=phi, method=m))
                  for phi in (1.0, 0.5, 0.25) for m in ("COLD", "WARM")}
    out["D-4"] = {t: tab[t]["EXT_CAL"]["imp_gt1"] for t in TASKS}
    md += ["## D — contention and environmental burden (20 worlds)", "",
           "* **D-1 (task error vs impairment of the primary function, design impairment 0.1 → 4).** " + "; ".join(
               f"{t}: " + ", ".join(f"{ti}: {v['nrmse']:.3f}/{v['imp']:.2f}" for ti, v in x["curve"].items()) + f" → feasible within the admissible limit at {x['feasible']}" for t, x in d1.items())
           + f". **{'met' if out['D-1']['met'] else 'not met'}**: the resonator needs impairment ≥ 1 to meet the floor.",
           "* **saturation (ladder actuator limited to 3× the design drive s.d.).** " + ", ".join(f"design {ti}: NRMSE {v['nrmse']:.3f}, clipped {v['clipped']:.3f}" for ti, v in out["D-1s"].items()) + ".",
           f"* **D-2 {'met' if out['D-2']['met'] else 'not met'} (sharing one line among M users).** " + "; ".join(f"M={k[0]} {k[1]}: NRMSE {v['nrmse']:.3f}, impairment {v['imp']:.2f}, users at floor {v['meet']:.0f}, internal storage {v['storage']:.0f}" for k, v in d2.items() if k[0] > 1) + ".",
           "* **D-3 (access windows φ).** " + "; ".join(f"{k}: NRMSE {v['nrmse']:.3f}, storage {v['storage']:.0f}, borrowed {v['borrowed']:.2f}" for k, v in out["D-3"].items()) + ".",
           "* **D-4 (no uncounted burden).** share of B worlds where calibrated borrowing exceeded the admissible impairment: " + ", ".join(f"{t} {v:.2f}" for t, v in out["D-4"].items()) + ".", ""]

    # ---------------------------------------------------------------- E
    e = read_csv(f"{R}/E/eval.csv")
    am = load_json(f"{R}/E/amortization.json")
    pols = ["NEVER", "ALWAYS", "FIXED", "THRESHOLD", "COSTAWARE", "ADAPTIVE", "ORACLE"]
    e2 = {}
    for p in am:
        rr = [r for r in e if r["price"] == p]
        means = {pol: float(np.mean([r["rel_cost"] for r in rr if r["policy"] == pol])) for pol in pols}
        cells = sorted({(r["n_life"], r["alpha"], r["kcal"]) for r in rr})
        best_dep = {pol: 0 for pol in pols if pol != "ORACLE"}
        never_best = 0
        for cc in cells:
            v = {pol: next(r["rel_cost"] for r in rr if r["policy"] == pol and (r["n_life"], r["alpha"], r["kcal"]) == cc) for pol in pols if pol != "ORACLE"}
            bp = min(v, key=v.get)
            best_dep[bp] += 1
            never_best += v["NEVER"] <= min(v.values()) + 1e-9
        e2[p] = dict(mean_rel_cost=means, best_counts=best_dep, cells=len(cells), never_best=never_best,
                     fixed_vs_adaptive=means["FIXED"] - means["ADAPTIVE"])
    out["E-1"] = {p: dict(N_star=v["N_star"], saving_per_exec=v["saving_per_exec"]) for p, v in am.items()}
    out["E-2"] = e2
    md += ["## E — when should the system borrow? (36 cells × 200 scenarios; mean cost relative to never borrowing)", "",
           "* **E-1 (executions to amortize one calibration).** " + "; ".join(f"{p}: {('%.1f' % v['N_star']) if v['N_star'] else 'never (borrowing costs more per execution)'}" for p, v in out["E-1"].items()) + ".",
           "* **E-2.** " + "; ".join(f"{p}: " + ", ".join(f"{k} {x:.3f}" for k, x in v["mean_rel_cost"].items()) + f"; best deployable per cell {v['best_counts']}; never borrowing is best in {v['never_best']}/{v['cells']} cells"
                                       for p, v in e2.items()) + ".", ""]

    # ---------------------------------------------------------------- F
    rng = np.random.default_rng(0)
    grid = []
    for _ in range(4000):
        grid.append(dict(op=1.0, mem=10 ** rng.uniform(-3, 1), act=10 ** rng.uniform(-1, 2), imp=10 ** rng.uniform(0, 3), comm=10 ** rng.uniform(-1, 2), port=10 ** rng.uniform(2, 6)))
    for p in grid:
        p["obs"] = p["act"] / 5
    U = cfg["run"]["T_eval"] * 100                      # a use of 100 evaluation records amortizes the one-off costs
    fr = {}
    for t in ("DELAY", "FRAC"):
        Ls = {}
        for m in METHODS:
            L = {k: tab[t][m][k] for k in LED}
            L["cal_act"] = med([r for r in b if r["task"] == t and r["method"] == m], "cal_act")
            L["infra"] = {"DELAY": cfg["delay"]["D_nom"], "FRAC": 2 * cfg["ladder"]["N"]}[t] if m.startswith("EXT") else 0.0
            Ls[m] = L
        elig = [m for m in METHODS if tab[t][m]["floor"] and tab[t][m]["deadline"] and tab[t][m]["impairment"] <= 1 and m != "OFFLOAD_RELAXED"]
        res = {}
        for persp in ("marginal", "total"):
            wins = {m: 0 for m in elig}
            for p in grid:
                cst = {m: price_cost(Ls[m], p, U, persp) for m in elig}
                wins[min(cst, key=cst.get)] += 1
            res[persp] = {m: v / len(grid) for m, v in wins.items()}
        fr[t] = dict(eligible=elig, share=res, ledger=Ls)
    out["F"] = fr
    # symbolic break-even coefficients, delay task, borrowed line vs internal buffer and vs offloading
    E_, I_, O_ = tab["DELAY"]["EXT_CAL"], tab["DELAY"]["INT_OPT"], tab["DELAY"]["OFFLOAD"]
    out["F-sym"] = dict(dStorage=I_["int_storage"] - E_["int_storage"], dOps=E_["int_ops"] - I_["int_ops"], act=E_["ext_act"], obs=E_["ext_obs"], imp=E_["impairment"],
                        cal_act=med([r for r in b if r["task"] == "DELAY" and r["method"] == "EXT_CAL"], "cal_act"),
                        cal_ops=med([r for r in b if r["task"] == "DELAY" and r["method"] == "EXT_CAL"], "cal_ops"))
    s_ = out["F-sym"]
    md += ["## F — full accounting and feasibility", "",
           "System boundary: the computing system plus the borrowed structure's ports; the structure's primary function is "
           "outside the computer but inside the accounting (impairment). Perspectives: *marginal* (the structure exists; its "
           "construction is sunk) and *total* (its components are charged like held values, shared over its users).", "",
           f"* **Break-even, delay task (per output sample; one-off costs over U samples of use).** Borrowing the line beats the internal buffer iff "
           f"p_mem·{s_['dStorage']:.0f} > p_op·{s_['dOps']:.0f} + (p_act + p_obs)·1 + p_imp·{s_['imp']:.2f} + [(p_act + p_obs)·{s_['cal_act']:.0f} + p_op·{s_['cal_ops']:.3g} + p_port·2]/U "
           f"(+ p_mem·{cfg['delay']['D_nom']}/users under the total perspective).",
           "* **Price-space shares (4000 log-uniform price vectors; methods meeting floor, deadline and admissible impairment; U = 100 records).** " + "; ".join(
               f"{t} {persp}: " + ", ".join(f"{m} {v:.0%}" for m, v in x["share"][persp].items()) for t, x in fr.items() for persp in ("marginal", "total")) + ".", ""]

    # ---------------------------------------------------------------- recommendation
    rec = []
    shares = {t: sum(v for m, v in fr[t]["share"]["marginal"].items() if m.startswith("EXT")) for t in fr}
    dom_tasks = [t for t, v in out["B-1"]["per_task"].items() if any(v["dominates"].values())]
    rec.append(f"B-1 {'met' if out['B-1']['met'] else 'not met'}: calibrated borrowing uses fewer internal operations and less storage than every "
               f"internal implementation meeting the floor in {dom_tasks or 'no task'}; counting actuation, observation, impairment and calibration, "
               "it is the cheapest eligible method in " + ", ".join(f"{t} {v:.0%}" for t, v in shares.items()) + " of sampled price space (marginal perspective) and "
               + ", ".join(f"{t} {sum(v for m, v in fr[t]['share']['total'].items() if m.startswith('EXT')):.0%}" for t in fr) + " (total perspective).")
    if max(shares.values()) >= 0.5 and out["B-1"]["met"]:
        rec.append("Borrowing is recommended for the task(s) where it wins most of price space, with verification and a warm fallback.")
    else:
        rec.append("Recommend internal computation (reduced-order where it meets the floor) by default; borrow an existing structure only in the "
                   "price regions where it wins (stored values expensive relative to actuation, observation and impairment), with exclusive, "
                   "long-lived access, verification and an affordable fallback.")
    out["recommendation"] = rec
    md += ["## Recommendation (preregistered rule)", ""] + [f"* {x}" for x in rec] + [""]
    save_json(f"{R}/criteria.json", out)
    with open(f"{R}/CRITERIA.md", "w") as f:
        f.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
