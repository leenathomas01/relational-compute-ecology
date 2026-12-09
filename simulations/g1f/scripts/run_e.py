"""Experiment E — stale models, false confidence and reconciliation.

The environment changes during deployment; the system keeps observing it (under a logged random operating policy, or
passively in E6) and must decide at each decision point. Decisions are scored against ground truth from the
environment as it is at that time. Strategies use the reduced-order model (the shadow's model).
"""
import argparse
import copy
import os
import sys
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, write_csv  # noqa: E402
from core import decide as Dm  # noqa: E402
from core.env import ACTIONS, action_seq, draw_env, ground_truth, run, step  # noqa: E402
from core.models import LagModel, LossSpec, _feat_p  # noqa: E402

CONDS = ["E1_drift", "E2_reversal", "E3_hidden_mode", "E4_transfer", "E5_missing_actions", "E6_contexts"]
N_DEC, WARM, T_CHANGE_DEC = 120, 200, 40
W_E = 200
PROBE = (0.5, 5)


def schedule(cond, E, T):
    tc = WARM + T_CHANGE_DEC * 40
    if cond == "E1_drift":
        return lambda t, E0: replace(E0, kappa=E0.kappa * (1 - 0.8 * t / T), gamma=E0.gamma * (1 + 0.5 * t / T))
    if cond in ("E2_reversal",):
        return lambda t, E0: E0 if t < tc else replace(E0, kappa=-E0.kappa, kz=-E0.kz)
    if cond == "E3_hidden_mode":
        return lambda t, E0: E0 if t < tc else replace(E0, kz=2.0, ez=1.0)
    if cond == "E5_missing_actions":
        return lambda t, E0: E0 if t < tc else replace(E0, kappa=0.4 * E0.kappa)
    if cond == "E6_contexts":
        return lambda t, E0: E0 if ((t - WARM) // 400) % 2 == 0 else replace(E0, kappa=-E0.kappa, kz=-E0.kz)
    return None


def with_theta(rom, th):
    m = copy.copy(rom)
    m.th = np.array(th, float)
    return m


def rls_path(rom, y, u, t_end, lam=0.998, prior_n=500):
    """Recursive least squares with exponential forgetting on the ROM regression, starting from the given model as a
    revisable prior (weight ≈ prior_n samples). Returns θ at every sample up to t_end."""
    dt = rom.dt
    th = rom.th.copy()
    d = len(th)
    P = np.eye(d) / (0.3 * prior_n)
    tr0 = np.trace(P)
    out = np.zeros((t_end + 1, d))
    out[:2] = th
    for t in range(1, t_end):
        phi = _feat_p(np.array(y[t, 0]), np.array(y[t - 1, 0]), np.array(0.0), np.array(u[t]), np.array(u[t - 1]), dt, rom.nl, False)
        target = (y[t + 1, 0] - 2 * y[t, 0] + y[t - 1, 0]) / dt ** 2
        k = P @ phi / (lam + phi @ P @ phi)
        th = th + k * (target - phi @ th)
        P = P - np.outer(k, phi @ P)
        if np.trace(P) < 10 * tr0:                   # anti-windup: stop forgetting when the data are not exciting
            P = P / lam
        out[t + 1] = th
    return out


def resid_ratio(rom, y, u, t, n=200):
    n = min(n, t - 2)
    x0 = y[t - n: t, 0]
    xm = y[t - n - 1: t - 1, 0]
    pred = np.array([rom.step(np.array([a, b]), np.float64(u[k]), np.float64(u[k - 1]))[0] for a, b, k in zip(x0, xm, range(t - n, t))])
    r = (y[t - n + 1: t + 1, 0] - pred) / (rom.dt ** 2 * rom.se)
    return float(np.sqrt(np.mean(r ** 2)))


FAILS = []


def decide(rom, y, u, t, LS, E, M, seed, H=None, u_prev=None):
    """Rollout decision; a non-finite estimate or rollout is an explicit failure that falls back to no action."""
    H = H or E.H
    try:
        x, P, _ = rom.ekf(y, u, t, W_E)
        seqs = [action_seq(E, a, H=H) for a in ACTIONS]
        with np.errstate(all="ignore"):
            r, _ = rom.rollout(x, P, seqs, u[t - 1] if u_prev is None else u_prev, M, H, np.random.default_rng(seed), LS)
        if not np.all(np.isfinite(r["EL"])):
            raise ValueError("non-finite rollout")
        return int(np.argmin(r["EL"])), r
    except (ValueError, np.linalg.LinAlgError):
        FAILS.append(t)
        return 0, dict(EL=np.zeros(3), se=np.full(3, np.inf))


def e_world(cfg, cond, idx, prm, split):
    rng = Dm.rng_for(cfg, 6, Dm.SPLIT[split], CONDS.index(cond), idx)
    kind = "lin" if cond in ("E2_reversal", "E6_contexts", "E4_transfer") else "nl"
    E = draw_env(rng, cfg, kind)
    T = WARM + N_DEC * 40 + E.H
    M = cfg["eval"]["M"]
    LS = LossSpec(E)
    nl = kind == "nl"
    # development data (before any change)
    if cond == "E4_transfer":
        Rdev = run(E, WARM + 10 * 40, Dm.rng_for(cfg, 6, Dm.SPLIT[split], 20, idx), warm=WARM)    # short local data
        src = replace(E, kappa=0.4 * E.kappa)
        Rsrc = run(src, WARM + 100 * 40, Dm.rng_for(cfg, 6, Dm.SPLIT[split], 21, idx), warm=WARM)
        prior = LagModel(E.dt, nl, False, E.sv).fit(Rsrc["y"], Rsrc["logged_u"])                  # transferred relation
    else:
        Rdev = run(E, WARM + 100 * 40, Dm.rng_for(cfg, 6, Dm.SPLIT[split], 20, idx), warm=WARM)
    rom = LagModel(E.dt, nl, False, E.sv).fit(Rdev["y"], Rdev["logged_u"])
    react = Dm.React(prm["react_lam"]).fit(Rdev, E, LS)
    lib = None
    if cond == "E6_contexts":
        Eb = replace(E, kappa=-E.kappa, kz=-E.kz)
        Rb = run(Eb, WARM + 100 * 40, Dm.rng_for(cfg, 6, Dm.SPLIT[split], 22, idx), warm=WARM)
        lib = [rom, LagModel(E.dt, nl, False, E.sv).fit(Rb["y"], Rb["logged_u"])]
    sched = schedule(cond, E, T)
    R = run(E, T, Dm.rng_for(cfg, 6, Dm.SPLIT[split], 23, idx), policy="passive" if cond == "E6_contexts" else "random",
            warm=WARM, sched=sched, unlogged=0.5 if cond == "E5_missing_actions" else 0.0)
    y, u = R["y"], R["logged_u"]
    rng_gt, rng_m = Dm.rng_for(cfg, 6, Dm.SPLIT[split], 24, idx), Dm.rng_for(cfg, 6, Dm.SPLIT[split], 25, idx)
    t_last = int(R["dec"][N_DEC - 1])
    if cond == "E4_transfer":
        rev_from_prior = rls_path(prior, y, u, t_last + 1)        # transferred relation as a revisable prior
    revpath = rls_path(rom, y, u, t_last + 1)
    cur = dict(RESID=rom, EXPIRE=rom)
    last_refit = dict(RESID=-10 ** 9, EXPIRE=WARM)
    rows = []
    for k in range(N_DEC):
        t = int(R["dec"][k])
        Et = R["envs"][t]
        probe_seq = {f"p{a}": np.r_[np.full(PROBE[1], PROBE[0] * E.U), np.zeros(E.H - PROBE[1])] + action_seq(E, a, delay=PROBE[1]) for a in ACTIONS} if cond == "E6_contexts" else None
        g = ground_truth(Et, R["S"][t], R["w"][t:], rng_gt, cfg["env"]["M_gt"], probe_seq)
        EL = dict(zip(g["names"], g["EL"]))
        best = min(EL[a] for a in ACTIONS)
        seed = int(rng_m.integers(2**31))
        nf0 = len(FAILS)
        res = {}
        alarm = resid_ratio(cur["RESID"], y, u, t) > 1.5
        if alarm and t - last_refit["RESID"] >= 400 and t >= 802:
            cur["RESID"] = LagModel(E.dt, nl, False, E.sv).fit(y[t - 800: t + 1], u[t - 800: t])
            last_refit["RESID"] = t
        if t - last_refit["EXPIRE"] >= 800:
            cur["EXPIRE"] = LagModel(E.dt, nl, False, E.sv).fit(y[t - 800: t + 1], u[t - 800: t])
            last_refit["EXPIRE"] = t
        res["STALE"] = decide(rom, y, u, t, LS, E, M, seed)[0]
        res["RESID"] = decide(cur["RESID"], y, u, t, LS, E, M, seed)[0]
        res["EXPIRE"] = decide(cur["EXPIRE"], y, u, t, LS, E, M, seed)[0]
        mrev = with_theta(rom, revpath[t])
        c, r = decide(mrev, y, u, t, LS, E, M, seed)
        res["REV"] = c
        # uncertainty bound: act only if the advantage over no action is at least two standard errors
        res["REV_UNC"] = c if (c == 0 or r["EL"][0] - r["EL"][c] >= 2 * r["se"][0]) else 0
        res["REACT"] = int(np.argmin(react.predict(y, t, E.dt)))
        if cond == "E4_transfer":
            res["IMMUTABLE"] = decide(prior, y, u, t, LS, E, M, seed)[0]
            res["SCRATCH"] = res["STALE"]
            res["REV_PRIOR"] = decide(with_theta(prior, rev_from_prior[t]), y, u, t, LS, E, M, seed)[0]
            res["REV_SCRATCH"] = res["REV"]
        regret = {s: EL[a] - best for s, a in res.items()}
        extra = {}
        if cond == "E6_contexts":
            ctx = 0 if ((t - WARM) // 400) % 2 == 0 else 1
            ca, ra = decide(lib[0], y, u, t, LS, E, M, seed)
            cb, rb = decide(lib[1], y, u, t, LS, E, M, seed)
            regret["GUESS"] = EL[ca] - best
            regret["ABSTAIN"] = EL[ca if ca == cb else 0] - best
            regret["ORACLE_CTX"] = EL[[ca, cb][ctx]] - best
            # likelihood on the recent passive window cannot separate the contexts
            ll = [resid_ratio(m_, y, u, t) for m_ in lib]
            regret["LIB_RESID"] = EL[[ca, cb][int(np.argmin(ll))]] - best
            # targeted experiment: a small push, observe its response, pick the context by fit, then decide
            S = R["S"][t].copy()
            yp, up = [y[: t + 1]], list(u[: t])
            for j in range(PROBE[1]):
                S = step(Et, S[None], np.array([PROBE[0] * E.U]), np.array([R["w"][t + j]]))[0]
                yp.append((S[[0, 2]] + Dm.rng_for(cfg, 6, 99, idx, k, j).normal(0, E.sv, 2))[None])
                up.append(PROBE[0] * E.U)
            yp = np.vstack(yp)
            up = np.array(up + [0.0])
            fit = [resid_ratio(m_, yp, up, t + PROBE[1], n=PROBE[1]) for m_ in lib]
            pick = int(np.argmin(fit))
            cp, _ = decide(lib[pick], yp, up, t + PROBE[1], LS, E, M, seed, H=E.H - PROBE[1], u_prev=PROBE[0] * E.U)
            regret["PROBE"] = EL[f"p{cp}"] - best
            extra = dict(ctx=ctx, probe_correct=int(pick == ctx), lib_resid_correct=int(int(np.argmin(ll)) == ctx),
                         alarm_lib=int(min(ll) > 1.5))
        for s, rg in regret.items():
            rows.append(dict(cond=cond, world=idx, k=k, t=t, post=int(t >= WARM + T_CHANGE_DEC * 40), strategy=s, regret=float(rg),
                             alarm=int(alarm), refit=int(last_refit["RESID"] == t), failures=len(FAILS) - nf0, **extra))
    return rows


def _job(a):
    return e_world(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1f/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    split, n = ("dev", 1) if a.quick else ("eval", 10)
    jobs = [(cfg, c, i, sel["lin" if c in ("E2_reversal", "E6_contexts", "E4_transfer") else "nl"], split) for c in CONDS for i in range(n)]
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/E/eval.csv", rows)
    for c in CONDS:
        ss = list(dict.fromkeys(r["strategy"] for r in rows if r["cond"] == c))
        print(c, {s: (round(float(np.mean([r["regret"] for r in rows if r["cond"] == c and r["strategy"] == s and not r["post"]])), 3),
                      round(float(np.mean([r["regret"] for r in rows if r["cond"] == c and r["strategy"] == s and r["post"]])), 3)) for s in ss})


if __name__ == "__main__":
    main()
