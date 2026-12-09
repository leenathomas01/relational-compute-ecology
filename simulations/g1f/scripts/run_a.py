"""Experiment A — causal ground truth, exact checks, and when passive data identify the intervention law."""
import argparse
import os
import sys

import numpy as np
from scipy.linalg import expm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, save_json, write_csv  # noqa: E402
from core.decide import rng_for  # noqa: E402
from core.env import ACTIONS, action_seq, draw_env, ground_truth, loss, run, simulate, step  # noqa: E402
from core.models import LagModel, LossSpec  # noqa: E402


def lin_matrices(E):
    A = np.array([[0, 1, 0, 0], [-E.omega ** 2, -E.gamma, E.ez, 0], [0, 0, 0, 1], [E.ex, 0, -E.omz ** 2, -E.gz]])
    B = np.array([[0, 0], [E.kappa, 1], [0, 0], [E.kz, 0]])            # columns: u, w
    Mx = np.zeros((6, 6))
    Mx[:4, :4], Mx[:4, 4:] = A, B
    Ed = expm(Mx * E.dt)
    return Ed[:4, :4], Ed[:4, 4:]


def gauss_quad(E, s0, a):
    """Exact expected tracking loss of the true linear environment (ZOH) by moment propagation."""
    Ad, Bd = lin_matrices(E)
    m, P = s0.copy(), np.zeros((4, 4))
    s = action_seq(E, a)
    tot = 0.0
    for t in range(E.H):
        m = Ad @ m + Bd[:, 0] * s[t]
        P = Ad @ P @ Ad.T + np.outer(Bd[:, 1], Bd[:, 1]) * E.sw ** 2
        tot += m[0] ** 2 + P[0, 0]
    return tot / E.H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1f/results/A")
    ap.add_argument("--seed", type=int, default=505)
    ap.add_argument("--worlds", type=int, default=10)
    a = ap.parse_args()
    cfg = load()
    chk, rows = {}, []
    cons, rk, zoh, mc_ok, mc_n = 0.0, 0.0, 0.0, 0, 0
    mat = {"lin": [], "nl": []}
    for kind in ("lin", "nl"):
        for i in range(a.worlds):
            rng = rng_for(cfg, 1, a.seed, {"lin": 0, "nl": 1}[kind], i)
            E = draw_env(rng, cfg, kind)
            R = run(E, 200 + 40 * 40 + E.H, rng, warm=200)
            for k, t in enumerate(R["dec"][:30]):
                g = ground_truth(E, R["S"][t], R["w"][t:], rng)
                # consistency: the counterfactual of the action actually taken equals the factual outcome
                fact = loss(E, R["S"][t: t + E.H + 1, 0][None], R["acts"][k])[0][0]
                cons = max(cons, abs(fact - g["CF"][R["acts"][k]]))
                EL = g["EL"]
                mat[kind].append(dict(best=int(np.argmin(EL)), gain=float(EL[0] - EL.min()), cf_best=int(np.argmin(g["CF"])),
                                      cf_reg_of_expected_best=float(g["CF"][int(np.argmin(EL))] - g["CF"].min()), vmin=float(g["Vexp"].min())))
                if k < 5:
                    U = np.tile(action_seq(E, 1), (4, 1))
                    W = rng.normal(0, E.sw, (4, E.H))
                    s4, s64 = simulate(E, np.tile(R["S"][t], (4, 1)), U, W, 4), simulate(E, np.tile(R["S"][t], (4, 1)), U, W, 64)
                    rk = max(rk, float(np.max(np.abs(s4 - s64))))
                    if kind == "lin":
                        Ad, Bd = lin_matrices(E)
                        x = R["S"][t].copy()
                        for tt in range(E.H):
                            x = Ad @ x + Bd[:, 0] * U[0, tt] + Bd[:, 1] * W[0, tt]
                        zoh = max(zoh, float(np.max(np.abs(x - s64[0, -1]))))
                        for act in ACTIONS:
                            # Monte Carlo (4096 draws) vs exact Gaussian moments of the tracking term
                            Wm = rng.normal(0, E.sw, (4096, E.H))
                            Sm = simulate(E, np.tile(R["S"][t], (4096, 1)), np.tile(action_seq(E, act), (4096, 1)), Wm)
                            tr = np.mean(Sm[:, 1:, 0] ** 2, 1)
                            ex = gauss_quad(E, R["S"][t], act)
                            mc_ok += abs(tr.mean() - ex) <= 3 * tr.std() / np.sqrt(4096)
                            mc_n += 1
    chk.update(A1_consistency_max=cons, A1_rk4_4_vs_64=rk, A1_zoh_vs_rk4=zoh, A1_mc_vs_exact_within_3se=mc_ok / max(mc_n, 1), A1_mc_cases=mc_n)
    for kind in ("lin", "nl"):
        m = mat[kind]
        chk[f"A3_{kind}"] = dict(frac_best_not_none=float(np.mean([r["best"] != 0 for r in m])), mean_gain=float(np.mean([r["gain"] for r in m])),
                                 frac_gain_gt_0p05=float(np.mean([r["gain"] > 0.05 for r in m])), best_counts=np.bincount([r["best"] for r in m], minlength=3).tolist(),
                                 frac_no_action_resolves=float(np.mean([r["vmin"] >= 0.5 for r in m])))
        chk[f"A4_{kind}"] = dict(frac_expected_best_not_realized_best=float(np.mean([r["best"] != r["cf_best"] for r in m])),
                                 mean_cf_regret_of_interventional_optimum=float(np.mean([r["cf_reg_of_expected_best"] for r in m])))

    # A2: observationally equivalent environments that respond differently to interventions; identification regimes
    for i in range(a.worlds):
        rng = rng_for(cfg, 1, a.seed, 5, i)
        E = draw_env(rng, cfg, "lin")
        from dataclasses import replace
        Q = replace(E, kappa=-E.kappa, kz=-E.kz)
        r1 = run(E, 3000, np.random.default_rng(100 + i), policy="passive", warm=10 ** 9)
        r2 = run(Q, 3000, np.random.default_rng(100 + i), policy="passive", warm=10 ** 9)
        obs_diff = float(np.max(np.abs(r1["y"] - r2["y"])))
        # (i) passive data: the input never varies, so the information about the input gain (Σ u²) is exactly zero
        passive_ok = bool(np.sum(r1["u"] ** 2) > 0)
        # (ii) confounded observational data: an operator who perceives the disturbance counteracts it
        rng_o = np.random.default_rng(200 + i)
        T = 4000
        S = np.zeros((T + 1, 4))
        w = rng_o.normal(0, E.sw, T)
        u = np.clip(-0.5 * w / E.sw + 0.1 * rng_o.normal(size=T), -E.U, E.U)
        for t in range(T):
            S[t + 1] = step(E, S[t][None], np.array([u[t]]), np.array([w[t]]))[0]
        y = S[:, [0, 2]] + rng_o.normal(0, E.sv, (T + 1, 2))
        conf = LagModel(E.dt, False, False, E.sv).fit(y, u)
        # (iii) randomized experiments
        rr = run(E, 4200, np.random.default_rng(300 + i), warm=200)
        rand = LagModel(E.dt, False, False, E.sv).fit(rr["y"], rr["logged_u"])
        k_conf, k_rand = conf.th[-2] + conf.th[-1], rand.th[-2] + rand.th[-1]
        # decision consequence on 30 snapshots
        LS = LossSpec(E)
        reg = {"conf": [], "rand": []}
        for t in rr["dec"][5:35]:
            g = ground_truth(E, rr["S"][t], rr["w"][t:], np.random.default_rng(t))
            for nm, mdl in (("conf", conf), ("rand", rand)):
                x, Pc, _ = mdl.ekf(rr["y"], rr["logged_u"], int(t), 400)
                res, _ = mdl.rollout(x, Pc, [action_seq(E, b) for b in ACTIONS], rr["u"][t - 1], 32, E.H, np.random.default_rng(int(t)), LS)
                reg[nm].append(g["EL"][int(np.argmin(res["EL"]))] - g["EL"].min())
        rows.append(dict(world=i, kappa=E.kappa, obs_max_diff=obs_diff, passive_identifiable=passive_ok, kappa_conf=k_conf, kappa_rand=k_rand,
                         rel_err_conf=abs(k_conf - E.kappa) / E.kappa, rel_err_rand=abs(k_rand - E.kappa) / E.kappa,
                         regret_conf=float(np.mean(reg["conf"])), regret_rand=float(np.mean(reg["rand"]))))
    chk["A2"] = dict(obs_max_diff=max(r["obs_max_diff"] for r in rows), passive_identifiable_any=any(r["passive_identifiable"] for r in rows),
                     median_rel_err_conf=float(np.median([r["rel_err_conf"] for r in rows])), median_rel_err_rand=float(np.median([r["rel_err_rand"] for r in rows])),
                     regret_conf=float(np.mean([r["regret_conf"] for r in rows])), regret_rand=float(np.mean([r["regret_rand"] for r in rows])),
                     regret_diffs=[r["regret_conf"] - r["regret_rand"] for r in rows])
    os.makedirs(a.out, exist_ok=True)
    write_csv(f"{a.out}/A2_identification.csv", rows)
    save_json(f"{a.out}/checks.json", chk)
    for k, v in chk.items():
        print(k, v)


if __name__ == "__main__":
    main()
