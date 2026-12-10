"""Experiment D — initialization, decoupling and accelerated dynamics of the shadow."""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np
from scipy.linalg import expm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, save_json, write_csv  # noqa: E402
from core import decide as Dm  # noqa: E402
from core.env import ACTIONS, action_seq, ground_truth  # noqa: E402
from core.models import Shadow  # noqa: E402

INITS = ["SYNC", "OD", "PERIODIC", "RETAINED", "WARM", "COLD", "LONG"]


def estimate(rom, y, u, t, how, cfg, cache):
    ev = cfg["eval"]
    Td = cfg["env"]["Td"]
    if how == "SYNC":
        return rom.ekf(y, u, t, ev["W_sync"])[:2]
    if how == "OD":
        return rom.ekf(y, u, t, ev["W_od"])[:2]
    if how == "COLD":
        return np.array([y[t, 0], y[t, 0]]), np.eye(2) * 0.05
    if how == "PERIODIC":
        tp = (t // 200) * 200
        x, P = cache.setdefault(("sync", tp), rom.ekf(y, u, tp, ev["W_sync"])[:2])
        return rom.propagate(x, P, u, tp, t)
    back = Td if how in ("RETAINED", "WARM") else 10 * Td
    tp = t - back
    x, P = cache.setdefault(("sync", tp), rom.ekf(y, u, tp, ev["W_sync"])[:2])
    if how == "WARM":
        x, P = rom.propagate(x, P, u, tp, t - 5)
        return rom.ekf(y, u, t, 5, x, P)[:2]
    return rom.propagate(x, P, u, tp, t, use_inputs=False)      # autonomous evolution, no observations, no inputs


def d1_world(cfg, kind, idx, prm, split, inits=INITS, shadows=True):
    E, Edep, Rdev, Rev = Dm.make_world(cfg, kind, split, idx, exp=5)
    T = Dm.train(cfg, E, Rdev, prm)
    rom, LS = T["rom"], T["LS"]
    rng_gt, rng_m = Dm.rng_for(cfg, 5, Dm.SPLIT[split], 12, idx), Dm.rng_for(cfg, 5, Dm.SPLIT[split], 13, idx)
    y, u = Rev["y"], Rev["logged_u"]
    rows, cache = [], {}
    seqs = [action_seq(E, a) for a in ACTIONS]
    for k in range(10, len(Rev["dec"])):
        t = int(Rev["dec"][k])
        g = ground_truth(Edep, Rev["S"][t], Rev["w"][t:], rng_gt, cfg["env"]["M_gt"])
        seed = int(rng_m.integers(2**31))
        for how in inits:
            def est_roll():
                with np.errstate(all="ignore"):
                    x, P = estimate(rom, y, u, t, how, cfg, cache)
                    r, _ = rom.rollout(x, P, seqs, u[t - 1], cfg["eval"]["M"], E.H, np.random.default_rng(seed), LS)
                return x, r
            res, failed = Dm.guarded(est_roll)
            if failed:                                       # bounded no-action fallback, counted
                rows.append(dict(kind=kind, world=idx, k=k, init=how, err_p=float("nan"), err_v=float("nan"), fe=float("nan"),
                                 fe_var=float(np.var(g["P0"]) * len(g["P0"])), regret=float(g["EL"][0] - g["EL"].min()), failure=1))
                continue
            x, r = res
            c = int(np.argmin(r["EL"]))
            rows.append(dict(kind=kind, world=idx, k=k, init=how, err_p=float(x[0] - Rev["S"][t, 0]),
                             err_v=float((x[0] - x[1]) / E.dt - (Rev["S"][t, 0] - Rev["S"][t - 1, 0]) / E.dt),
                             fe=float(np.sum((r["mean_passive"] - g["P0"]) ** 2)), fe_var=float(np.var(g["P0"]) * len(g["P0"])),
                             regret=float(g["EL"][c] - g["EL"].min()), failure=0))
        if not shadows:
            continue
        # shadow variants (time compression, device lag, noise scaling, tolerance) on the on-demand estimate
        if k % 3 == 0:
            x, P = estimate(rom, y, u, t, "OD", cfg, cache)
            ref = None
            for nm, kw in (("a1", dict(alpha=1.0)), ("a10", dict(alpha=10.0)), ("a100", dict(alpha=100.0)), ("a1000", dict(alpha=1000.0)),
                           ("lag_a1", dict(alpha=1.0, tau_p=1e-3)), ("lag_a100", dict(alpha=100.0, tau_p=1e-3)), ("lag_a1000", dict(alpha=1000.0, tau_p=1e-3)),
                           ("unscaled_a100", dict(alpha=100.0, noise_scaling="unscaled")), ("unscaled_a1000", dict(alpha=1000.0, noise_scaling="unscaled")),
                           ("tol_0.05", dict(tol=0.05)), ("tol_0.2", dict(tol=0.2)), ("naive", dict(config="naive")), ("map", dict(integrator="map"))):
                sh = Shadow(rom, n_s=4, seed=idx, **kw)
                r, _ = sh.rollout(x, P, seqs, u[t - 1], cfg["eval"]["M"], E.H, np.random.default_rng(seed), LS)
                if ref is None:
                    ref = r
                c = int(np.argmin(r["EL"]))
                rows.append(dict(kind=kind, world=idx, k=k, init="shadow_" + nm, dEL=float(np.max(np.abs(r["EL"] - ref["EL"]))),
                                 dV=float(np.max(np.abs(r["V"] - ref["V"]))), regret=float(g["EL"][c] - g["EL"].min()),
                                 fe=float(np.sum((r["mean_passive"] - g["P0"]) ** 2)), fe_var=float(np.var(g["P0"]) * len(g["P0"]))))
    return rows


def d3_numerics():
    """Accumulated numerical error: RK4 (n_s substeps) and the sampled map vs the exact solution of a linear
    oscillator, as a function of horizon (noise-free, input held)."""
    out = []
    dt = 0.1
    for om, ga in ((0.8, 0.1), (1.2, 0.3), (3.5, 0.6)):
        A = np.array([[0, 1.0], [-om ** 2, -ga]])
        b = np.array([0, 1.0])
        Mx = np.zeros((3, 3))
        Mx[:2, :2], Mx[:2, 2] = A, b
        Ed = expm(Mx * dt)
        for n_s in (1, 2, 4, 16, "map"):
            x_ex = np.array([1.0, 0.0])
            x = x_ex.copy()
            for t in range(1, 641):
                uu = 1.0 if (t // 50) % 2 else 0.0
                x_ex = Ed[:2, :2] @ x_ex + Ed[:2, 2] * uu
                if n_s == "map":
                    x = np.array([x[0] + dt * (x[1] + dt * (A[1] @ x + uu)), x[1] + dt * (A[1] @ x + uu)])
                else:
                    h = dt / n_s
                    for _ in range(n_s):
                        f = lambda z: A @ z + b * uu  # noqa: E731
                        k1 = f(x)
                        k2 = f(x + 0.5 * h * k1)
                        k3 = f(x + 0.5 * h * k2)
                        k4 = f(x + h * k3)
                        x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                if t in (10, 40, 160, 640):
                    out.append(dict(omega_dt=om * dt, integrator=str(n_s), horizon=t, err=float(np.max(np.abs(x - x_ex)))))
    return out


def _job(a):
    return d1_world(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1f/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.out}/B/selected.json")
    split, n = ("dev", 1) if a.quick else ("eval", 12)
    if a.quick:
        cfg["eval"]["n_dec"] = 25
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, [(cfg, kind, i, sel[kind], split) for kind in ("lin", "nl") for i in range(n)]) for r in rr]
    write_csv(f"{a.out}/D/d1.csv", rows)
    write_csv(f"{a.out}/D/d3_numerics.csv", d3_numerics())
    for kind in ("lin", "nl"):
        for init in dict.fromkeys(r["init"] for r in rows):
            rr = [r for r in rows if r["kind"] == kind and r["init"] == init]
            fe = np.sqrt(sum(r["fe"] for r in rr) / sum(r["fe_var"] for r in rr))
            print(kind, init, "regret %.4f fe %.3f" % (np.mean([r["regret"] for r in rr]), fe),
                  "dEL %.2g" % np.median([r["dEL"] for r in rr]) if "dEL" in rr[0] else "", "|err_p| %.3g" % np.median([abs(r["err_p"]) for r in rr]) if "err_p" in rr[0] else "")


if __name__ == "__main__":
    main()
