"""Experiment E — when should the system borrow? Decision policies over sequences of task executions.

Per-execution costs come from Experiments B and C (delay task: internal buffer vs calibrated borrowed line), priced
with three illustrative price sets (no claim about real prices; F gives symbolic break-even conditions). Scenario
uncertainty: which of K = 3 candidate lines are usable, their relative cost, how long a calibration stays valid
(exponential with mean n_life executions), availability, and the calibration price multiplier.
"""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, read_csv, save_json, write_csv  # noqa: E402

PRICES = {  # per op, per stored value per sample, per actuated sample, per observed sample, per unit impairment per sample
    "memory_dear": dict(op=1.0, mem=1.0, act=5.0, obs=1.0, imp=10.0),
    "balanced": dict(op=1.0, mem=0.1, act=5.0, obs=1.0, imp=10.0),
    "actuation_dear": dict(op=1.0, mem=0.1, act=50.0, obs=5.0, imp=100.0),
}
POLICIES = ["NEVER", "ALWAYS", "FIXED", "THRESHOLD", "COSTAWARE", "ADAPTIVE", "ORACLE"]
B = 4096          # samples per task execution
K = 3
H = 400           # executions per scenario
S = 200           # scenarios per cell
Q_BAD = 10.0      # penalty for an undetected bad execution, in units of one internal execution


def unit_costs(cfg, R, price):
    b = read_csv(f"{R}/B/eval.csv")
    c = read_csv(f"{R}/C/eval.csv")
    med = lambda m, k: float(np.median([r[k] for r in b if r["task"] == "DELAY" and r["method"] == m]))  # noqa: E731
    p = price
    c_int = B * (p["op"] * med("INT_OPT", "int_ops") + p["mem"] * med("INT_OPT", "int_storage"))
    c_ext = B * (p["op"] * med("EXT_CAL", "int_ops") + p["mem"] * med("EXT_CAL", "int_storage") + p["act"] * 1 + p["obs"] * 1
                 + p["imp"] * med("EXT_CAL", "impairment"))
    ver = [r for r in c if r["cond"] == "C2_drift" and r["method"] == "VERIFY_RECAL"]
    c_ver = B * (p["op"] * float(np.median([r["ver_ops_per_sample"] for r in ver])) + p["mem"] * float(np.median([r["ver_storage"] for r in ver])))
    act = med("EXT_CAL", "cal_act")
    c_cal = act * (p["act"] + p["obs"]) + p["op"] * med("EXT_CAL", "cal_ops") + p["mem"] * cfg["delay"]["D_task"] * act
    return dict(c_int=c_int, c_ext=c_ext, c_ver=c_ver, c_cal=c_cal)


def simulate(uc, n_life, alpha, kcal, seed):
    r = np.random.default_rng(seed)
    usable = r.random((S, K)) < 0.6
    mult = r.uniform(0.8, 1.5, (S, K))
    avail = r.random((S, H, K)) < alpha
    lives = r.exponential(n_life, (S, K, H)).astype(int) + 1        # validity of the j-th calibration of candidate k
    ci, ce, cv, cc = uc["c_int"], uc["c_ext"], uc["c_ver"], uc["c_cal"] * kcal
    out = {}
    for pol in POLICIES:
        tot = np.zeros(S)
        for s_ in range(S):
            cost = 0.0
            known = np.zeros(K, int)                 # 0 unknown, 1 usable, -1 unusable
            cal_left = np.zeros(K, int)              # executions left in the current calibration's validity
            ncal = np.zeros(K, int)
            obs_life, util_sum, util_n = [], np.zeros(K), np.zeros(K)
            fixed_ok = None
            for t in range(H):
                if pol == "NEVER":
                    cost += ci
                    continue
                if pol == "ORACLE":
                    ks = [k for k in range(K) if usable[s_, k]]
                    best = None
                    for k in ks:                       # expected per-execution cost with recalibration at expiry
                        e = alpha * (ce * mult[s_, k] + cc / n_life) + (1 - alpha) * ci
                        if best is None or e < best[0]:
                            best = (e, k)
                    if best is None or best[0] >= ci:
                        cost += ci
                        continue
                    k = best[1]
                    if not avail[s_, t, k]:
                        cost += ci
                        continue
                    if cal_left[k] <= 0:
                        cost += cc
                        cal_left[k] = lives[s_, k, ncal[k]]
                        ncal[k] += 1
                    cost += ce * mult[s_, k]
                    cal_left[k] -= 1
                    continue
                if pol == "FIXED":
                    k = 0
                    if fixed_ok is None:
                        cost += cc
                        fixed_ok = bool(usable[s_, 0])
                        cal_left[0] = lives[s_, 0, 0]
                    if not fixed_ok or not avail[s_, t, 0]:
                        cost += ci
                        continue
                    cost += ce * mult[s_, 0]
                    if cal_left[0] <= 0:
                        cost += Q_BAD * ci                    # expired relation, never verified
                    cal_left[0] -= 1
                    continue
                # policies with verification and recalibration
                cand = [k for k in range(K) if known[k] >= 0]
                if pol in ("ALWAYS", "THRESHOLD"):
                    k = next((k for k in range(K) if known[k] == 1), next((k for k in range(K) if known[k] == 0), None))
                    if pol == "THRESHOLD" and k is not None and known[k] == 1:
                        n_seen = max(1, t)
                        a_hat = np.mean(avail[s_, :t, k]) if t > 5 else 1.0
                        if a_hat < 0.6:
                            k = None
                elif pol == "COSTAWARE":
                    life_hat = np.mean(obs_life) if obs_life else 10.0
                    a_hat = {k: (np.mean(avail[s_, :t, k]) if t > 5 else 0.8) for k in range(K)}
                    best = None
                    for k in cand:
                        m_hat = mult[s_, k] if known[k] == 1 else 1.0
                        need_cal = cal_left[k] <= 0
                        gain = a_hat[k] * min(life_hat, H - t) * (ci - ce * m_hat - cv) - (cc if need_cal else 0.0)
                        if best is None or gain > best[0]:
                            best = (gain, k)
                    k = best[1] if best and best[0] > 0 else None
                else:  # ADAPTIVE: estimated realized net saving per execution, optimistic for untried candidates
                    est = {k: (util_sum[k] / util_n[k] if util_n[k] else np.inf) for k in cand}
                    k = max(est, key=est.get) if est else None
                    if k is not None and est[k] <= 0:
                        k = None
                    if r.random() < 0.02 and cand:
                        k = cand[int(r.integers(len(cand)))]
                if k is None or not avail[s_, t, k]:
                    cost += ci
                    continue
                spent = 0.0
                if known[k] == 0 or cal_left[k] <= 0:
                    spent += cc
                    if not usable[s_, k]:
                        known[k] = -1
                        cost += spent + ci
                        util_sum[k] += ci - (spent + ci)
                        util_n[k] += 1
                        continue
                    known[k] = 1
                    cal_left[k] = lives[s_, k, min(ncal[k], H - 1)]
                    ncal[k] += 1
                spent += ce * mult[s_, k] + cv
                cal_left[k] -= 1
                if cal_left[k] < 0:                    # verification detects the expired relation: fall back this time
                    spent += ci
                    obs_life.append(lives[s_, k, max(ncal[k] - 1, 0)])
                    cal_left[k] = 0
                cost += spent
                util_sum[k] += ci - spent
                util_n[k] += 1
            tot[s_] = cost / (H * ci)
        out[pol] = tot
    return out


def cell(a):
    uc, pname, n_life, alpha, kcal, seed = a
    res = simulate(uc, n_life, alpha, kcal, seed)
    return [dict(price=pname, n_life=n_life, alpha=alpha, kcal=kcal, policy=p, rel_cost=float(np.mean(v)), rel_cost_sd=float(np.std(v))) for p, v in res.items()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1g/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    global S
    if a.quick:
        S = 20
    ucs = {p: unit_costs(cfg, a.out, pr) for p, pr in PRICES.items()}
    amort = {p: dict(**uc, saving_per_exec=uc["c_int"] - uc["c_ext"] - uc["c_ver"],
                     N_star=(uc["c_cal"] / (uc["c_int"] - uc["c_ext"] - uc["c_ver"])) if uc["c_int"] - uc["c_ext"] - uc["c_ver"] > 0 else None)
             for p, uc in ucs.items()}
    save_json(f"{a.out}/E/amortization.json", amort)
    jobs = [(ucs[p], p, nl, al, kc, cfg["meta"]["base_seed"] + 7 * i) for i, (p, nl, al, kc) in enumerate(
        (p, nl, al, kc) for p in PRICES for nl in (2, 20, 200) for al in (0.5, 1.0) for kc in (1, 10))]
    from common import nproc
    with Pool(nproc()) as pool:
        rows = [r for rr in pool.map(cell, jobs) for r in rr]
    write_csv(f"{a.out}/E/eval.csv", rows)
    print(amort)
    for p in PRICES:
        rr = [r for r in rows if r["price"] == p]
        print(p, {pol: round(float(np.mean([r["rel_cost"] for r in rr if r["policy"] == pol])), 3) for pol in POLICIES})


if __name__ == "__main__":
    main()
