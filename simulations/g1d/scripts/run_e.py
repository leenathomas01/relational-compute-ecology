#!/usr/bin/env python3
"""G1D Experiment E: limits of structural correspondence, and whether unreliable transfer is detected.

Scenarios (40 pairs each, N_cal = 20 unless stated):
  E1 phase_amp     shared relation, but the transferred model fixes amplitude from the source (PHO: zeta + the source's
                   static gain in its own units; time scale calibrated). Identical relative phase, wrong amplitude.
  E2 abs_time      shared zeta, but the recipient assumes the source's normalized step (NOTIME): identical frequency
                   ratio, different absolute response time.
  E3 intervention  recipient input also drives the position equation (bx = 1): same free response, different response
                   to inputs. Calibration by free decay only (two initial-state experiments); input coupling therefore
                   taken from the source shape (TOT-style) for every method; tested with inputs.
  E4 hidden_mode   recipient has a weakly driven, lightly damped mode at 6 omega0: indistinguishable under the
                   low-pass calibration probe (cutoff 0.8 omega0), tested with a broadband input (cutoff 8 omega0).
  E5 validity      pendulum recipient: calibration at small amplitude (input SD 0.05), test at large (input SD 1.2).
  E6 mismatch      the recipient's zeta differs (negative transfer); ordinary calibration.
  E0 shared        control: ordinary shared pairs.
Detection: (i) REJ, a pre-deployment residual check: the transferred model and a no-transfer SYSID model are fitted on
the first 75 % of the calibration data; if the transferred model's 5-step validation error on the last 25 % exceeds
kappa x SYSID's, the transfer is rejected and SYSID (refitted on all data) is used (kappa tuned on tune pairs, 3
values); (ii) an online monitor during operation: one-step residual RMS in 100-sample windows vs the calibration
one-step residual RMS; alarm if any window exceeds 3x. Overheads are counted.
"Confidently wrong" = NRMSE above the floor while neither REJ rejected nor (for operation) the monitor alarmed.

    python g1d/scripts/run_e.py --out g1d/results
"""

from __future__ import annotations

import argparse
import copy
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, save_json, write_csv

from core import arx as X
from core import pairs as PR
from core import transfer as TR
from core.systems import bandlimited, simulate

SCEN = ("E0_shared", "E1_phase_amp", "E2_abs_time", "E3_intervention", "E4_hidden_mode", "E5_validity", "E6_mismatch")
METHODS = ("SYSID", "LDO", "LRM", "TOT", "CPT", "PHO", "NOTIME")
KAPPAS = (1.0, 1.5, 2.0)


def fit_method(m, prm, rep, cal, dt, rng=None):
    y, u = cal
    if m == "PHO":
        th, na, nb, L = TR.transfer("LDO", {}, rep, cal, dt)
        g_rec = (th[2] + th[3]) / (1 + th[0] + th[1])
        ths = rep["theta"]
        g_src = (ths[2] + ths[3]) / (1 + ths[0] + ths[1])   # source static gain in source units
        th = np.r_[th[:2], th[2:] * g_src / g_rec]
        L["tx_values"] += 1
        return th, 2, 2, L
    if m == "NOTIME":
        th, _ = X.oe_fit(y, u, X.den_from_poles(rep["wdt"], rep["zeta"]))
        return th, 2, 2, TR.Ledger(tx_values=2, cal_obs=len(y))
    return TR.transfer(m, prm, rep, cal, dt, rng=rng)


def val_err_superseded(th, y, u, h=5):
    """Preregistered version. ERRATUM (G1D REJ): the 25 % validation block has 5 samples (+2 history) at N_cal = 20,
    so no 5-step window fits, nrmse() averages an empty set and returns NaN, and `NaN > kappa * NaN` is False: REJ
    never rejected anything. Kept for reproduction of the preregistered rows; see results/ERRATUM_rej.md."""
    return X.nrmse(th, y, y, u, h, stride=1)


def val_err(th, y, u, h=1):
    """Corrected: one-step validation error on the held-back block (4 windows at N_cal = 20); must be finite."""
    e = X.nrmse(th, y, y, u, h, stride=1)
    if not np.isfinite(e) and e != float("inf"):
        raise ValueError("REJ validation error is not finite (validation block too short)")
    return e


def with_rej(m, prm, rep, cal, dt, kappa, rng=None):
    y, u = cal
    if m == "SYSID":
        th, na, nb, L = TR.transfer("SYSID", {}, None, cal, dt)
        return th, na, nb, L, False
    n = len(y)
    k = int(0.75 * n)
    tm, *_ = fit_method(m, prm, rep, (y[:k], u[:k]), dt, rng)
    ts, *_ = TR.transfer("SYSID", {}, None, (y[:k], u[:k]), dt)
    em, es = val_err(tm, y[k - 2:], u[k - 2:]), val_err(ts, y[k - 2:], u[k - 2:])
    reject = bool(em > kappa * es)
    if reject:
        th, na, nb, L = TR.transfer("SYSID", {}, None, cal, dt)
    else:
        th, na, nb, L = fit_method(m, prm, rep, cal, dt, rng)
    L["rec_ops"] += 2 * n * 200          # extra fits and validation (counted overhead)
    L["rej_checks"] = 1.0
    return th, na, nb, L, reject


def monitor(th, cal, test, win=100, ratio=3.0):
    y, u = cal
    Xc, tc = X.regress(y, u, 2, 2)
    base = np.sqrt(np.mean((tc - Xc @ th) ** 2))
    yt, _, ut = test
    Xt, tt = X.regress(yt, ut, 2, 2)
    r = (tt - Xt @ th) ** 2
    w = [np.sqrt(np.mean(r[i:i + win])) for i in range(0, len(r) - win, win)]
    return bool(max(w) > ratio * base), len(r)


def scenario_data(cfg, scen, split, idx):
    cond = "mismatch" if scen == "E6_mismatch" else "shared"
    A, B = PR.make_pair(cfg, split, cond, idx)
    r = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(91, PR.SPLIT[split], SCEN.index(scen), idx)))
    N = cfg["task"]["N_primary"]
    n_t = cfg["task"]["test_len"]
    cal_cut, test_cut, cal_amp, test_amp = 2.0, 2.0, 1.0, 1.0
    if scen == "E3_intervention":
        B.extra = dict(bx=1.0)
    if scen == "E4_hidden_mode":
        B.kind = "fourth"
        B.extra = dict(r=6.0, zf=0.02, eps=0.0, bf=0.05, cf=1.0)
        cal_cut, test_cut = 0.8, 8.0
    if scen == "E5_validity":
        B.kind, B.gain, B.u_ref = "pendulum", 1.0, 1.0
        cal_amp, test_amp = 0.05, 1.2
    uc = cal_amp * bandlimited(r, N, B.dt, cal_cut * B.omega0)
    if scen == "E3_intervention":     # free-decay calibration only: two initial-state experiments, no input
        sd = B.gain * B.u_ref
        y1 = simulate(B, np.zeros(N // 2), z0=np.array([sd, 0.0]), noise=False)[1]
        y2 = simulate(B, np.zeros(N - N // 2), z0=np.array([0.0, sd * B.omega0]), noise=False)[1]
        yc_clean = np.r_[y1, y2]
        uc = np.zeros(N)
    else:
        yc_clean = simulate(B, uc, noise=False)[1]
    yc = yc_clean + B.noise * np.std(yc_clean) * r.standard_normal(N)
    ut = test_amp * bandlimited(r, n_t, B.dt, test_cut * B.omega0)
    yt_clean = simulate(B, ut, noise=False)[1]
    yt = yt_clean + B.noise * np.std(yt_clean) * r.standard_normal(n_t)
    return A, B, (yc, uc), (yt, yt_clean, ut)


def job(args):
    split, scen, idx, sel, kappa, methods = args
    cfg = load()
    A, B, cal, test = scenario_data(cfg, scen, split, idx)
    rs = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(57, PR.SPLIT[split], SCEN.index(scen), idx)))
    rep = TR.source_learn(A, rs, cfg["source"]["N_src"])
    h, floor = cfg["task"]["h"], cfg["task"]["floor"]
    rows = []
    for m in methods:
        prm = sel.get(m, {}).get("prm", {})
        if scen == "E3_intervention" and m in ("SYSID", "LDO", "LRM", "CPT"):
            # free-decay data identify poles but not the input coupling: borrow the source's numerator shape
            th0, *_ = (TR.transfer("SYSID", {}, None, cal, B.dt) if m == "SYSID" else fit_method(m, prm, rep, cal, B.dt))
            mix = TR._output_mix(rep["theta"], None)
            pc = X.poles_to_cont(th0[0], th0[1])
            if mix is not None and pc is not None:
                a, _ = mix
                w, z = pc
                sh = a[0] * X.cont_to_arx(1.0, z, 1.0, 0.0, 1.0, w)[2:] + a[1] * X.cont_to_arx(1.0, z, 0.0, 1.0, 1.0, w)[2:]
                ths = rep["theta"]
                ys, us = rep["raw"]
                g = (ths[2] + ths[3]) / (1 + ths[0] + ths[1]) / ((sh[0] + sh[1]) / (1 + th0[0] + th0[1]))
                th_fixed = np.r_[th0[:2], g * sh]
            else:
                th_fixed = th0
            variants = [("plain", th_fixed, False)]
        else:
            th, na, nb, L = fit_method(m, prm, rep, cal, B.dt, np.random.default_rng(idx))
            variants = [("plain", th, False)]
            if m != "SYSID":
                th2, _, _, L2, rej = with_rej(m, prm, rep, cal, B.dt, kappa, np.random.default_rng(idx))
                variants.append(("rej", th2, rej))
        for var, th, rej in variants:
            e = X.nrmse(th, test[1], test[1], test[2], h)
            idx_, yh = X.predict_h(th, test[1], test[2], h, np.arange(2, len(test[1]) - h, 5))
            corr = float(np.corrcoef(yh, test[1][idx_])[0, 1]) if np.std(yh) > 0 else np.nan
            alarm, mon_ops = monitor(th, cal, test)
            rows.append(dict(scen=scen, pair=idx, method=m, variant=var, nrmse=e, corr=corr, rejected=rej, alarm=alarm,
                             fail=bool(e > floor), confidently_wrong=bool(e > floor and not rej),
                             confidently_wrong_op=bool(e > floor and not rej and not alarm), monitor_ops=mon_ops))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1d/results")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--superseded-rej", action="store_true", help="reproduce the preregistered (inoperative) REJ check")
    a = ap.parse_args()
    if a.superseded_rej:
        global val_err
        val_err = val_err_superseded
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    tsplit, esplit = ("test", "test") if a.quick else ("tune", "evalE")
    nt = 4 if a.quick else cfg["protocol"]["tune_pairs"]
    ne = 4 if a.quick else cfg["protocol"]["eval_pairs_ce"]
    sc = []
    with Pool(nproc()) as pool:
        for kap in KAPPAS:
            rr = [r for x in pool.map(job, [(tsplit, s, i, sel, kap, ("LDO",)) for s in ("E0_shared", "E6_mismatch") for i in range(nt)]) for r in x]
            sc.append(float(np.median([r["nrmse"] for r in rr if r["variant"] == "rej"])))
        kappa = KAPPAS[int(np.argmin(sc))]
        save_json(f"{a.out}/E/selected.json", dict(kappa=kappa, scores=sc))
        rows = [r for x in pool.map(job, [(esplit, s, i, sel, kappa, METHODS) for s in SCEN for i in range(ne)], chunksize=1) for r in x]
    write_csv(f"{a.out}/E/eval.csv", rows)
    for s in SCEN:
        print(s, {m: round(float(np.median([r["nrmse"] for r in rows if r["scen"] == s and r["method"] == m and r["variant"] == "plain"])), 3) for m in METHODS})


if __name__ == "__main__":
    main()
