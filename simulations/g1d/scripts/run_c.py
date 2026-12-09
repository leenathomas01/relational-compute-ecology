#!/usr/bin/env python3
"""G1D Experiment C: disconnect the teacher.

After transfer at N_cal = 20 the source and every source model are removed (a guard object raises on any access).
The recipient is evaluated alone on: familiar inputs, unseen initial conditions (free response), unfamiliar
disturbance combinations (steps + chirp + impulses), a changed time constant (omega0 x 1.15), a changed absolute input
scale (x 20; a linear recipient must be invariant), unmodelled state interventions (velocity kicks), a long quiet
interval before the input, slow parameter drift (zeta x 1.5, omega0 x 1.1 across the run), and the mismatch
(negative-transfer) pairs. Post-transfer experience: K further recipient samples (K in {0, 50, 200, 800}) are added
to the calibration set and the *same* method is refitted (its transferred representation retained); the no-transfer
reference (SYSID) receives the identical samples. DIRECT gets the same total information as a method: N_cal + K
samples plus as many extra recipient samples as the method transmitted values (two values per sample).
DRIVEN (synchronization arm): while connected, the recipient outputs the source's live response replayed at the
learned time ratio through the learned output map; after disconnection it has no model (persistence forecast).

    python g1d/scripts/run_c.py --out g1d/results
"""

from __future__ import annotations

import argparse
import copy
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, write_csv

from core import arx as X
from core import pairs as PR
from core import transfer as TR
from core.systems import bandlimited, simulate

METHODS = ("SYSID", "NT4", "PHASE", "LDO", "LRM", "CPT", "TOT", "FULLFT")
SCEN = ("familiar", "unseen_init", "disturbance", "time_const", "scale", "intervention", "quiet", "drift")
KS = (0, 50, 200, 800)


class Gone:
    def __getattr__(self, k):
        raise AssertionError("source accessed after disconnection")

    def __getitem__(self, k):
        raise AssertionError("source accessed after disconnection")


def scenario(cfg, B, name, r):
    """Returns (y_noisy, y_clean, u) of the recipient (possibly modified) under the scenario."""
    n = cfg["task"]["test_len"]
    Bs = copy.copy(B)
    u = bandlimited(r, n, B.dt, 2 * B.omega0)
    z0 = None
    if name == "unseen_init":
        # repeated free decays from new (large) initial states every 300 samples; windows spanning a reset excluded
        return _kicked(Bs, np.zeros(n), r, every=300, scale=3.0)
    if name == "disturbance":
        t = np.arange(n)
        u = 0.6 * ((t // 400) % 2) + 0.4 * np.sin(0.002 * t ** 1.5 * B.omega0 * B.dt) + (t % 517 == 0) * 4.0
    if name == "time_const":
        Bs.omega0 = B.omega0 * 1.15
    if name == "scale":
        u = 20 * u
    if name == "intervention":
        return _kicked(Bs, u, r, every=250, scale=1.0)
    if name == "quiet":
        u = np.r_[np.zeros(2000), u[: n - 2000]]
    if name == "drift":
        return _drifting(Bs, u, r)
    yc = simulate(Bs, u, noise=False)[1]
    yn = yc + B.noise * np.std(yc) * r.standard_normal(n)
    return yn, yc, u


def _kicked(B, u, r, every, scale):
    from core.systems import discretize
    A_, B_ = B.AB()
    Ad, Bd = discretize(A_, B_, B.dt)
    C = B.C()
    z = np.zeros(2)
    y = np.zeros(len(u))
    sd = B.gain * B.u_ref
    for k in range(len(u)):
        if k % every == 0:
            z = z + np.array([0.0, scale * sd * B.omega0 * r.standard_normal()])
        y[k] = C @ z
        z = Ad @ z + Bd * u[k]
    return y + B.noise * np.std(y) * r.standard_normal(len(u)), y, u


def _drifting(B, u, r):
    from core.systems import discretize
    n = len(u)
    z = np.zeros(2)
    y = np.zeros(n)
    Bs = copy.copy(B)
    for k in range(n):
        f = k / n
        if k % 50 == 0:
            Bs.zeta, Bs.omega0 = B.zeta * (1 + 0.5 * f), B.omega0 * (1 + 0.1 * f)
            A_, B_ = Bs.AB()
            Ad, Bd = discretize(A_, B_, B.dt)
        y[k] = B.C() @ z
        z = Ad @ z + Bd * u[k]
    return y + B.noise * np.std(y) * r.standard_normal(n), y, u


def pair_job(args):
    split, cond, idx, sel = args
    cfg = load()
    h = cfg["task"]["h"]
    A, B = PR.make_pair(cfg, split, cond, idx)
    rs = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(56, PR.SPLIT[split], PR.CONDS[cond], idx)))
    rep = TR.source_learn(A, rs, cfg["source"]["N_src"])
    N0 = cfg["task"]["N_primary"]
    cal, _, _ = PR.recipient_data(cfg, B, split, cond, idx, N0 + max(KS) + 2000)
    rows = []
    # ---- DRIVEN synchronization arm (connected), using LRM's learned ratio and output map
    th_l, _, _, L_l = TR.transfer("LRM", {}, rep, (cal[0][:N0], cal[1][:N0]), B.dt, rng=np.random.default_rng(idx))
    r_sc = np.random.default_rng(idx + 1000)
    yn, yc, u = scenario(cfg, B, "familiar", r_sc)
    sr, coef = L_l["lrm_ratio"], L_l["lrm_coef"]
    M = int(np.ceil(len(u) * sr)) + 4
    tA = np.arange(M) / sr
    yA = simulate(A, np.interp(tA, np.arange(len(u)), u), rng=np.random.default_rng(idx + 7))[0]
    yAB = np.interp(np.arange(len(u)), tA, yA)
    yhat = coef[0] * yAB + coef[1] * np.gradient(yAB) + coef[2]
    drv_conn = float(np.sqrt(np.mean((yhat[200:] - yc[200:]) ** 2)) / np.std(yc))
    pers = float(np.sqrt(np.mean((yc[200:-h] - yc[200 + h:]) ** 2)) / np.std(yc))
    rows.append(dict(cond=cond, pair=idx, method="DRIVEN", scen="familiar", K=0, nrmse=drv_conn, connected=True))
    rows.append(dict(cond=cond, pair=idx, method="DRIVEN", scen="familiar", K=0, nrmse=pers, connected=False))
    # ---- disconnect: every later step sees only `gone` in place of the source representation
    reps = {m: rep for m in METHODS}
    fitted = {}
    for m in METHODS:
        for K in KS:
            c = (cal[0][:N0 + K], cal[1][:N0 + K])
            th, na, nb, L = TR.transfer(m, sel[m]["prm"], rep, c, B.dt, rng=np.random.default_rng(idx))
            fitted[(m, K)] = (th, na, nb, L)
    del reps
    rep = Gone()   # noqa: F841  (any later access would raise)
    for m in METHODS:
        for K in KS:
            th, na, nb, L = fitted[(m, K)]
            for sc in SCEN:
                yn, yc, u = scenario(cfg, B, sc, np.random.default_rng(idx * 31 + SCEN.index(sc)))
                ev = np.arange(0, len(u), 300) if sc == "unseen_init" else None
                rows.append(dict(cond=cond, pair=idx, method=m, scen=sc, K=K, nrmse=X.nrmse(th, yc, yc, u, h, na=na, nb=nb, events=ev),
                                 tx_values=L["tx_values"], connected=False))
    # DIRECT: same total information as each method (extra recipient samples = transmitted values / 2)
    for m in METHODS:
        if m == "SYSID":
            continue
        for K in KS:
            extra = int(np.ceil(fitted[(m, 0)][3]["tx_values"] / 2))
            Ntot = min(N0 + K + extra, len(cal[0]))
            th, na, nb, _ = TR.transfer("SYSID", {}, None, (cal[0][:Ntot], cal[1][:Ntot]), B.dt)
            yn, yc, u = scenario(cfg, B, "familiar", np.random.default_rng(idx * 31))
            rows.append(dict(cond=cond, pair=idx, method=f"DIRECT_{m}", scen="familiar", K=K, nrmse=X.nrmse(th, yc, yc, u, h),
                             extra_samples=Ntot - N0 - K, connected=False))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1d/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    split = "test" if a.quick else "evalC"
    n = 4 if a.quick else cfg["protocol"]["eval_pairs_ce"]
    jobs = [(split, c, i, sel) for c in ("shared", "mismatch") for i in range(n)]
    with Pool(nproc()) as pool:
        rows = [r for x in pool.map(pair_job, jobs, chunksize=1) for r in x]
    write_csv(f"{a.out}/C/eval.csv", rows)
    for m in METHODS + ("DRIVEN",):
        v = [r["nrmse"] for r in rows if r["method"] == m and r["scen"] == "familiar" and r["K"] == 0 and r["cond"] == "shared"]
        print(m, np.round(np.median(v), 3))


if __name__ == "__main__":
    main()
