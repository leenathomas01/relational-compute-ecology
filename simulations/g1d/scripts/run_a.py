#!/usr/bin/env python3
"""G1D Experiment A: mathematical ground truth for dynamical correspondence.

Correspondence claim tested:  T o Phi_A(t) ~= Phi_B(alpha t) o T  with alpha = omega0_A / omega0_B
(a source time t_A corresponds to recipient time t_B = alpha t_A because tau = omega0_A t_A = omega0_B t_B).
T maps source state (q, q') to recipient state (x, x') via the reference scales:
  x = (x_refB / x_refA) q,   x' = (x_refB omega0_B) / (x_refA omega0_A) q';   inputs u_B = (u_refB / u_refA) u_A.
Admissible interventions: input waveforms defined in normalized time (step, impulse, sine at 0.7 omega0,
multisine, chirp) and initial-state changes. Metric: relative RMS state error over tau <= horizon on held-out
initial states and interventions. Classes: A1 exact (RLC vs m-c-k with equal zeta; positive control), A2
approximate (linear vs pendulum; validity domain in amplitude and horizon), A3 incompatible (vs first-order RC,
van der Pol, overdamped). A learned correspondence (alpha by search + a 2x2 linear state map by least squares, fitted
on calibration trajectories) is evaluated on held-out trajectories in every class.

    python g1d/scripts/run_a.py --out g1d/results/A
"""

from __future__ import annotations

import argparse
import copy

import numpy as np

from common import load, save_json, write_csv

from core import dims
from core import systems as S

DTAU = 0.05


def interventions(n, kind):
    tau = np.arange(n) * DTAU
    if kind == "free":
        return np.zeros(n)
    if kind == "step":
        return (tau > 2).astype(float)
    if kind == "impulse":
        w = np.zeros(n)
        w[int(2 / DTAU)] = 1 / DTAU * 0.5
        return w
    if kind == "sine":
        return np.sin(0.7 * tau)
    if kind == "multisine":
        return 0.5 * np.sin(0.4 * tau) + 0.3 * np.sin(1.3 * tau + 1) + 0.2 * np.sin(2.1 * tau + 2)
    if kind == "chirp":
        return np.sin(0.2 * tau + 0.02 * tau ** 2)
    raise ValueError(kind)


def run_normalized(sub, w, xi0, n):
    """Simulate a substrate on the normalized grid (dt = DTAU / omega0) for normalized input w and normalized
    initial state xi0; returns the dimensional state trajectory."""
    s = copy.copy(sub)
    s.dt = DTAU / sub.omega0
    s.noise = 0.0
    x_ref = sub.gain * sub.u_ref
    z0 = np.array([xi0[0] * x_ref, xi0[1] * x_ref * sub.omega0])
    _, _, Z = S.simulate(s, w * sub.u_ref, z0=z0, noise=False, substeps=8)
    return Z[:n]


def analytic_T(A, B, ZA):
    xA, xB = A.gain * A.u_ref, B.gain * B.u_ref
    return np.c_[ZA[:, 0] * xB / xA, ZA[:, 1] * xB * B.omega0 / (xA * A.omega0)]


def rel_err(P, Q):
    return float(np.sqrt(np.mean(np.sum((P - Q) ** 2, 1))) / max(np.sqrt(np.mean(np.sum(Q ** 2, 1))), 1e-300))


def drive(sub, w, dt, z0=None, amp=None):
    """Run `sub` with sample period dt on the input samples w (scaled to the substrate's input units)."""
    s = copy.copy(sub)
    s.dt, s.noise = dt, 0.0
    return S.simulate(s, w * (sub.u_ref if amp is None else amp), z0=z0, noise=False, substeps=8)[2]


def learned_T(A, B, cal_waves, test_waves, test_inits, ampB=None,
              alphas=10 ** np.linspace(-6, 6, 49)):
    """Learn the correspondence from data: for each candidate time ratio alpha, the recipient is driven by the
    source's input sample sequence at sample period alpha x dt_A (an admissible playback intervention); a 2x2 linear
    state map M (recipient ~= source @ M) is fitted by least squares on all calibration pairs; alpha with the smallest
    residual is kept (coarse grid then refinement). Held out: new input waveforms from rest, and new source initial
    states mapped through M as recipient initial states. No knowledge of either system's parameters is used."""
    dtA = DTAU / A.omega0                    # the source's own (known) sample period
    def fit(alpha_list):
        best = (np.inf, None, None)
        for al in alpha_list:
            ZA = np.vstack([drive(A, w, dtA) for w in cal_waves])
            ZB = np.vstack([drive(B, w, al * dtA, amp=ampB) for w in cal_waves])
            M, *_ = np.linalg.lstsq(ZA, ZB, rcond=None)
            rr = float(np.sum((ZA @ M - ZB) ** 2) / max(np.sum(ZB ** 2), 1e-300))
            if rr < best[0]:
                best = (rr, al, M)
        return best
    _, a0, _ = fit(alphas)
    _, a1, _ = fit(a0 * 10 ** np.linspace(-0.25, 0.25, 11))
    _, ah, M = fit(a1 * 10 ** np.linspace(-0.025, 0.025, 11))
    errs = [rel_err(drive(A, w, dtA) @ M, drive(B, w, ah * dtA, amp=ampB)) for w in test_waves]
    for z0 in test_inits:
        n = len(test_waves[0])
        za = drive(A, np.zeros(n), dtA, z0=z0)
        zb = drive(B, np.zeros(n), ah * dtA, z0=z0 @ M, amp=ampB)
        errs.append(rel_err(za @ M, zb))
    return ah, float(np.median(errs)), float(np.max(errs))


def pair(r, zeta=None, kindB="mech"):
    z = zeta if zeta is not None else r.uniform(0.05, 0.4)
    return S.make_elec(r, z), (S.make_mech(r, z) if kindB == "mech" else S.make_elec(r, z))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1d/results/A")
    ap.add_argument("--pairs", type=int, default=20)
    a = ap.parse_args()
    cfg = load()
    r = np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(102,)))  # 101 was used for development runs
    n = int(30 / DTAU)
    kinds = ("free", "step", "impulse", "sine", "multisine", "chirp")
    rows = []
    # ---------------- A1 exact equivalence (positive control)
    for p in range(a.pairs):
        A, B = pair(r)
        for kind in kinds:
            for k in range(3):
                xi0 = r.uniform(-1, 1, 2) if (k or kind == "free") else np.zeros(2)
                w = interventions(n, kind)
                ZA = run_normalized(A, w, xi0, n)
                ZB = run_normalized(B, w, xi0, n)
                e = rel_err(analytic_T(A, B, ZA), ZB)
                alpha = A.omega0 / B.omega0
                rows.append(dict(cls="A1", pair=p, kind=kind, init=k, err=e, alpha=alpha, zetaA=A.zeta, zetaB=B.zeta))
    # time-rescaling direction: B driven by the same input samples at sample period f x dt_A, f = alpha or 1/alpha
    wrong = []
    for p in range(10):
        A, B = pair(r)
        alpha = A.omega0 / B.omega0
        w = interventions(n, "multisine")
        xi0 = r.uniform(-1, 1, 2)
        dtA = DTAU / A.omega0
        xA, xB = A.gain * A.u_ref, B.gain * B.u_ref
        ZA = drive(A, w, dtA, z0=np.array([xi0[0] * xA, xi0[1] * xA * A.omega0]))
        for label, f in (("alpha", alpha), ("1/alpha", 1 / alpha)):
            ZB = drive(B, w, f * dtA, z0=np.array([xi0[0] * xB, xi0[1] * xB * B.omega0]))
            wrong.append(dict(pair=p, rescale=label, alpha=alpha, err=rel_err(analytic_T(A, B, ZA), ZB)))
    # dimensional consistency: changing units leaves normalized trajectories unchanged
    A, B = pair(r)
    w = interventions(n, "chirp")
    xi0 = np.array([0.3, -0.2])
    Z1 = run_normalized(B, w, xi0, n)
    Bm = copy.copy(B)
    # mechanical in grams, millimetres, milliseconds: m [g] = 1e3 m[kg]; k [g/ms^2] = k[kg/s^2] * 1e3 / 1e6
    m_g, k_gms, c_gms = B.phys["m"] * 1e3, B.phys["k"] * 1e-3, B.phys["c"]
    Bm.omega0 = np.sqrt(k_gms / m_g)                  # 1/ms
    Bm.zeta = c_gms / (2 * np.sqrt(m_g * k_gms))      # c [g/ms] = c [kg/s]
    Bm.gain = 1.0 / k_gms * 1e3                       # mm per (g mm/ms^2) -> consistent length unit mm
    Bm.u_ref = B.u_ref * 1e3 * 1e3 / 1e6              # N -> g mm / ms^2
    Z2 = run_normalized(Bm, w, xi0, n)
    xr1, xr2 = B.gain * B.u_ref, Bm.gain * Bm.u_ref
    n1 = np.c_[Z1[:, 0] / xr1, Z1[:, 1] / (xr1 * B.omega0)]
    n2 = np.c_[Z2[:, 0] / xr2, Z2[:, 1] / (xr2 * Bm.omega0)]
    unit_err = float(np.abs(n1 - n2).max())
    # ---------------- A2 approximate: linear RLC vs pendulum with equal zeta, amplitude sweep
    a2 = []
    for p in range(10):
        z = r.uniform(0.05, 0.3)
        A = S.make_elec(r, z)
        Bp = S.make_mech(r, z)
        Bp.kind = "pendulum"
        Bp.gain = 1.0                                  # input in units of equivalent small-angle deflection
        Bp.u_ref = 1.0
        for amp in (0.05, 0.1, 0.2, 0.4, 0.8, 1.2, 2.0):
            for kind in ("free", "multisine", "step"):
                w = interventions(n, kind) * (amp if kind != "free" else 0.0)
                xi0 = np.array([amp, 0.0]) if kind == "free" else np.zeros(2)
                ZA = run_normalized(A, w, xi0, n)
                ZB = run_normalized(Bp, w, xi0, n)
                TA = analytic_T(A, Bp, ZA)
                for hor in (5, 10, 20, 30):
                    m = int(hor / DTAU)
                    a2.append(dict(pair=p, amp=amp, kind=kind, horizon=hor, err=rel_err(TA[:m], ZB[:m])))
    # ---------------- A3 incompatible + learned correspondence in every class
    lrn = []
    for p in range(6):
        z = r.uniform(0.05, 0.3)
        A = S.make_elec(r, z)
        cands = {"A1_mech": S.make_mech(r, z)}
        rc = S.make_mech(r, z)
        rc.kind = "rc"
        cands["A3_rc"] = rc
        vdp = S.make_mech(r, z)
        vdp.kind = "vdp"
        vdp.extra = dict(mu=1.0)
        vdp.gain, vdp.u_ref = 1.0, 1.0
        cands["A3_vdp"] = vdp
        cands["A3_overdamped"] = S.make_mech(r, 1.5)
        pend = S.make_mech(r, z)
        pend.kind = "pendulum"
        pend.gain, pend.u_ref = 1.0, 1.0
        cands["A2_pendulum_small"] = pend
        for name, B in cands.items():
            small = name.startswith("A2")
            ampB = 0.1 if small else (None if B.kind in ("mech", "elec") else 0.6)
            m_ = n // 2
            waves = [interventions(m_, k) for k in ("sine", "chirp")]
            tests = [interventions(m_, k) for k in ("multisine", "step")]
            xA = A.gain * A.u_ref
            inits = [np.array([0.5 * xA, 0.0]), np.array([0.0, 0.5 * xA * A.omega0])]
            ahat, e_med, e_max = learned_T(A, B, waves, tests, inits, ampB=ampB)
            at = A.omega0 / B.omega0 if B.kind in ("mech", "pendulum") else np.nan
            lrn.append(dict(pair=p, target=name, alpha_true=at, alpha_hat=ahat, heldout_err=e_med, heldout_err_max=e_max))
    # ---------------- numerical convergence (pendulum RK4 substeps)
    Bp = S.make_mech(r, 0.1)
    Bp.kind, Bp.gain, Bp.u_ref = "pendulum", 1.0, 1.0
    w = interventions(n, "multisine") * 0.8
    s8 = copy.copy(Bp); s8.dt = DTAU / Bp.omega0; s8.noise = 0
    Z8 = S.simulate(s8, w, z0=np.array([1.0, 0]), noise=False, substeps=8)[2]
    Z64 = S.simulate(s8, w, z0=np.array([1.0, 0]), noise=False, substeps=64)[2]
    conv = float(np.abs(Z8 - Z64).max() / np.abs(Z64).max())
    lin = S.make_mech(r, 0.2)
    lin2 = copy.copy(lin); lin2.dt = DTAU / lin.omega0; lin2.noise = 0
    Ze = S.simulate(lin2, w, z0=np.array([1e-3, 0]), noise=False)[2]
    lin2.kind = "duffing"; lin2.extra = dict(beta=0.0)
    Zr = S.simulate(lin2, w, z0=np.array([1e-3, 0]), noise=False, substeps=16)[2]
    conv_lin = float(np.abs(Ze - Zr).max() / np.abs(Ze).max())
    write_csv(f"{a.out}/A1_exact.csv", rows)
    write_csv(f"{a.out}/A1_time_direction.csv", wrong)
    write_csv(f"{a.out}/A2_validity.csv", a2)
    write_csv(f"{a.out}/A_learned_correspondence.csv", lrn)
    res = dict(dims=dims.checks(), unit_change_max_err=unit_err, rk4_substep_convergence=conv, exact_vs_rk4_linear=conv_lin,
               A1_max_err=float(max(x["err"] for x in rows)),
               time_direction={k: float(np.median([w_["err"] for w_ in wrong if w_["rescale"] == k])) for k in ("alpha", "1/alpha")})
    save_json(f"{a.out}/checks.json", res)
    print(res)
    for t in sorted(set(x["target"] for x in lrn)):
        v = [x for x in lrn if x["target"] == t]
        print(t, "median held-out err", round(float(np.median([x["heldout_err"] for x in v])), 4),
              "alpha_hat/true", np.round([x["alpha_hat"] / x["alpha_true"] for x in v if x["alpha_true"] == x["alpha_true"]], 3)[:4])


if __name__ == "__main__":
    main()
