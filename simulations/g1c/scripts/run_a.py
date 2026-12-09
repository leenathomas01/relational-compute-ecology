#!/usr/bin/env python3
"""G1C Experiment A: mathematical correctness on analytically tractable systems, then small frustrated
networks with exhaustively verified optima.

    python g1c/scripts/run_a.py --out g1c/results/A
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from common import load, save_json

from core import analytic as an
from core import dynamics as D
from core import problems as P

SPLIT = "eval"   # --quick uses "test"
Q = 1.0         # --quick shrinks instance counts


def two_element():
    J = 1.0
    W = np.array([[0, J], [J, 0]], float)
    r = np.random.default_rng(1)
    finals = [an.integrate(r.uniform(0, 2 * np.pi, 2), W, T=40) for _ in range(20)]
    phi_err = max(abs(an.wrap(f[0] - f[1] - np.pi)) for f in finals)
    ev_pi = np.sort(np.linalg.eigvals(an.jacobian(np.array([np.pi, 0.0]), W)).real)
    ev_0 = np.sort(np.linalg.eigvals(an.jacobian(np.array([0.0, 0.0]), W)).real)
    jac_err = float(np.abs(an.jacobian(np.array([0.3, 1.1]), W) - an.num_jacobian(np.array([0.3, 1.1]), W)).max())
    ok = phi_err < 1e-6 and np.allclose(ev_pi, [-2 * J, 0], atol=1e-9) and np.allclose(ev_0, [0, 2 * J], atol=1e-9) and jac_err < 1e-6
    return dict(phi_err=phi_err, eig_antiphase=ev_pi.tolist(), eig_inphase=ev_0.tolist(), analytic_antiphase=[-2 * J, 0],
                analytic_inphase=[0, 2 * J], jacobian_fd_err=jac_err, passed=bool(ok))


def triangle():
    W = an.complete(3)
    r = np.random.default_rng(2)
    E = [float(continuous_xy(an.integrate(r.uniform(0, 2 * np.pi, 3), W, T=60), W)) for _ in range(20)]
    th = np.array([0, 2 * np.pi / 3, 4 * np.pi / 3])
    ev = np.sort(np.linalg.eigvals(an.jacobian(th, W)).real)
    Emin, gs = an.brute_force(W)
    sb = np.array([1, 1, -1])
    evb = np.sort(np.linalg.eigvals(an.jacobian(np.where(sb > 0, 0.0, np.pi), W)).real)
    Kc = an.shil_threshold(sb, W)
    ok = (max(abs(e + 1.5) for e in E) < 1e-6 and np.allclose(ev, [-1.5, -1.5, 0], atol=1e-9) and abs(Emin + 1) < 1e-12
          and len(gs) == 6 and np.allclose(evb, [-3, 0, 1], atol=1e-9) and abs(Kc - 0.5) < 1e-9)
    return dict(xy_min_reached=[min(E), max(E)], analytic_xy_min=-1.5, eig_120=ev.tolist(), ising_min=Emin,
                n_ground=len(gs), relaxation_gap=Emin - (-1.5), eig_binary_K0=evb.tolist(), shil_threshold=Kc,
                analytic_shil_threshold=0.5, passed=bool(ok))


def continuous_xy(theta, W):
    return P.continuous_energy(theta, W, 0.0)


def rings():
    out, ok = [], True
    r = np.random.default_rng(3)
    for n in range(4, 10):
        W = an.ring(n)
        Emin, _ = an.brute_force(W)
        ising = -n if n % 2 == 0 else -n + 2
        xy = -n if n % 2 == 0 else -n * np.cos(np.pi / n)
        d = np.pi - (0 if n % 2 == 0 else np.pi / n)
        th = np.arange(n) * d
        ev = np.sort(np.linalg.eigvals(an.jacobian(th, W)).real)
        ev_an = np.sort([2 * np.cos(d) * (1 - np.cos(2 * np.pi * m / n)) for m in range(n)])
        Es = [continuous_xy(an.integrate(r.uniform(0, 2 * np.pi, n), W, T=150, dt=0.02), W) for _ in range(30)]
        frac = float(np.mean(np.abs(np.array(Es) - xy) < 1e-4))
        good = abs(Emin - ising) < 1e-12 and np.allclose(ev, ev_an, atol=1e-9) and min(Es) > xy - 1e-6 and \
            abs(continuous_xy(th, W) - xy) < 1e-9
        ok = ok and good
        out.append(dict(n=n, ising_min=Emin, analytic_ising=ising, xy_min=float(xy), gap=float(ising - xy),
                        eig_match=bool(np.allclose(ev, ev_an, atol=1e-9)), frac_runs_to_xy_min=frac, passed=bool(good)))
    return dict(rings=out, passed=bool(ok))


def dissipation(cfg):
    r = np.random.default_rng(4)
    inst = P.make(cfg, "test", "sk", 12, 0)
    W = inst.J
    errs = []
    for _ in range(20):
        th = r.uniform(0, 2 * np.pi, 12)
        a, b = an.descent_rates(th, W, 0.7)
        errs.append(abs(a - b) / max(abs(b), 1e-12))
    th = r.uniform(0, 2 * np.pi, 12)
    E = []
    s0 = th.sum()
    x = th.copy()
    for _ in range(3000):
        E.append(P.continuous_energy(x, W, 0.0))
        x = an.integrate(x, W, 0.0, dt=0.01, T=0.01)
    inc = float(np.max(np.diff(E)))
    drift_sym = float(abs(x.sum() - s0))
    WA = W + 1.0 * inst.A
    y = th.copy()
    for _ in range(3000):
        y = an.integrate(y, WA, 0.0, dt=0.01, T=0.01)
    drift_nr = float(abs(y.sum() - s0))
    Mnr = an.jacobian(th, WA, 0.0)
    asym = float(np.abs(Mnr - Mnr.T).max())
    ok = max(errs) < 1e-5 and inc < 1e-10 and drift_sym < 1e-9
    return dict(grad_identity_max_rel_err=max(errs), max_energy_increase_rk4=inc, phase_sum_drift_symmetric=drift_sym,
                phase_sum_drift_nonreciprocal=drift_nr, jacobian_asymmetry_nonreciprocal=asym, passed=bool(ok))


def nonreciprocal_motion(cfg):
    """Is there persistent motion / non-monotone XY energy under W = S + aA?"""
    res = []
    for fam in ("sk", "reg3", "torus"):
        inst = P.make(cfg, "test", fam, 12, 1)
        for a in (0.5, 1, 2, 4, 8):
            r = np.random.default_rng(5)
            th0 = r.uniform(0, 2 * np.pi, (32, 12))
            o = D.run(inst, th0, D.Spec("nr", K_max=0.0, mode="fixed", a=a), cfg, 1, steps=2000)
            res.append(dict(fam=fam, a=a, frac_nonstationary=float((o["speed"] > cfg["dynamics"]["stationary"]).mean()),
                            descent_violation_rate=o["counters"]["descent_viol"] / o["counters"]["descent_checks"]))
    return res


def convergence(cfg):
    """Euler dt 0.1 vs 0.05 vs 0.025 (same physical time, same initial phases), reciprocal annealed dynamics."""
    rows = []
    for fam in P.FAMILIES:
        for i in range(max(1, int(6 * Q))):
            inst = P.make(cfg, SPLIT, fam, 20, i)
            th0 = np.random.default_rng(100 + i).uniform(0, 2 * np.pi, (cfg["protocol"]["runs"], 20))
            outs = {}
            for dt in (0.1, 0.05, 0.025):
                c2 = json.loads(json.dumps(cfg))
                c2["dynamics"]["dt"] = dt
                c2["dynamics"]["check_every"] = int(round(cfg["dynamics"]["check_every"] * 0.1 / dt))
                c2["dynamics"]["audit_every"] = int(round(cfg["dynamics"]["audit_every"] * 0.1 / dt))
                outs[dt] = D.run(inst, th0, D.Spec("R0", K_max=1.0), c2, 1, steps=int(round(200 / dt)))
            agree = float(np.mean(np.all(outs[0.1]["fin_s"] * outs[0.025]["fin_s"][:, :1] == outs[0.025]["fin_s"] * outs[0.1]["fin_s"][:, :1], 1)))
            rows.append(dict(fam=fam, inst=i, p_dt01=float(outs[0.1]["ok"].mean()), p_dt005=float(outs[0.05]["ok"].mean()),
                             p_dt0025=float(outs[0.025]["ok"].mean()), agree_01_0025=agree))
    p1 = np.mean([r["p_dt01"] for r in rows])
    p3 = np.mean([r["p_dt0025"] for r in rows])
    return dict(rows=rows, pooled_p_dt01=float(p1), pooled_p_dt0025=float(p3), passed=bool(abs(p1 - p3) <= 0.05))


def relaxation(cfg):
    """XY relaxation (K = 0) and SHIL-annealed dynamics on eval instances with exact optima."""
    rows = []
    R = 32
    for fam in P.FAMILIES:
        for n in cfg["meta"]["exact_sizes"]:
            for i in range(max(1, int(cfg["protocol"]["eval_instances"] // 2 * Q))):
                inst = P.make(cfg, SPLIT, fam, n, i)
                th0 = np.random.default_rng(200 + i).uniform(0, 2 * np.pi, (R, n))
                xy = D.run(inst, th0, D.Spec("XY", K_max=0.0), cfg, 1)
                E0 = xy["E_cont"] * inst.scale
                Hr = np.array([P.round_xy(t, inst)[1] for t in xy["theta"]])
                sh = D.run(inst, th0, D.Spec("R0", K_max=1.0), cfg, 1)
                E1 = sh["E_cont"] * inst.scale
                H1 = sh["fin_H"]
                mis = 0
                tot = 0
                for a in range(R):
                    for b in range(a + 1, R):
                        if abs(E1[a] - E1[b]) > 1e-6 and abs(H1[a] - H1[b]) > 1e-9:
                            tot += 1
                            mis += (E1[a] < E1[b]) != (H1[a] < H1[b])
                rows.append(dict(fam=fam, n=n, inst=i, E_star=inst.E_star, xy_min=float(E0.min()),
                                 gap_observed=float(inst.E_star - E0.min()), rounding_never_below=bool(Hr.min() >= inst.E_star - 1e-9),
                                 p_round_opt=float(np.mean(np.abs(Hr - inst.E_star) < 1e-9)),
                                 p_shil_opt=float(np.mean(np.abs(H1 - inst.E_star) < 1e-9)),
                                 rho_E0_H_xy=float(spearmanr(E0, Hr).correlation) if np.std(Hr) > 0 else np.nan,
                                 misordered_pairs_shil=float(mis / tot) if tot else np.nan))
    return rows


def nr_destabilization(cfg):
    """Fraction of binary equilibria reached by reciprocal annealing (K = K_max) that W = S + aA destabilizes,
    split by whether the state is optimal. Exploration that cannot destabilize a locked state cannot move it."""
    rows = []
    for fam in P.FAMILIES:
        for i in range(max(1, int(8 * Q))):
            inst = P.make(cfg, SPLIT, fam, 20, i)
            th0 = np.random.default_rng(300 + i).uniform(0, 2 * np.pi, (32, 20))
            for K in (0.5, 1.0, 2.0):
                o = D.run(inst, th0, D.Spec("R0", K_max=K), cfg, 1)
                for a in (0.5, 1, 2, 4, 8):
                    for s, okk in zip(o["fin_s"], o["fin_ok"]):
                        th = np.where(s > 0, 0.0, np.pi)
                        lam = np.linalg.eigvals(an.jacobian(th, inst.J + a * inst.A, K)).real.max()
                        lam0 = np.linalg.eigvalsh(an.jacobian(th, inst.J, K)).max()
                        rows.append(dict(fam=fam, inst=i, K=K, a=a, optimal=bool(okk), stable_symmetric=bool(lam0 < 1e-9),
                                         destabilized=bool(lam > 1e-9 and lam0 < 1e-9)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1c/results/A")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    global SPLIT, Q
    if a.quick:
        SPLIT, Q = "test", 0.2
    cfg = load()
    out = Path(a.out)
    res = dict(two_element=two_element(), triangle=triangle(), rings=rings(), dissipation=dissipation(cfg),
               convergence=convergence(cfg))
    res["nonreciprocal_motion"] = nonreciprocal_motion(cfg)
    save_json(out / "checks.json", res)
    from common import write_csv
    write_csv(out / "relaxation.csv", relaxation(cfg))
    write_csv(out / "nr_destabilization.csv", nr_destabilization(cfg))
    for k in ("two_element", "triangle", "rings", "dissipation", "convergence"):
        print(k, res[k]["passed"])


if __name__ == "__main__":
    main()
