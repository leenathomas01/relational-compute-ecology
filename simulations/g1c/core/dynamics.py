"""Batched continuous phase-oscillator dynamics with reciprocal and non-reciprocal coupling and exploration
controllers.

    d theta_i = [ sum_j W_ij(t) sin(theta_i - theta_j) - K(t) sin(2 theta_i) + omega_i ] dt + sigma(t) dB_i
    W(t) = S + a(t) A          (global exploration: scalar a(t) per run)
    W(t) = S + diag(a(t)) A    (local exploration: a_i(t) scales node i's incoming antisymmetric part)

S = J (normalized, symmetric), A antisymmetric on the support of S, 0 <= a <= a_max (bounded).
With a = 0, omega = 0, sigma = 0 the flow is the gradient flow of E_K (problems.continuous_energy): at fixed K,
dE_K/dt = -|grad E_K|^2 <= 0. With a != 0 the vector field is not a gradient (its Jacobian is not symmetric) and
no scalar energy is assumed; E_K is then only a monitored quantity.

Every quantity a controller reads is declared and charged:
  global trigger / best-so-far: one evaluation of the continuous energy or of the decoded Ising energy per check
  (|E| coupling terms + n values gathered at a central monitor = centralized supervision);
  local trigger: each node compares its phase with its neighbours' (deg_i terms per node per check; no gathering).
Audit-side checks (time-to-target, loss of a found optimum, descent violations) are not charged.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .problems import continuous_energy, decode

MODES = ("none", "fixed", "trigger", "adaptive", "local", "periodic", "random", "local_noise")


@dataclass
class Spec:
    name: str
    K_max: float = 1.0
    anneal_frac: float = 0.7
    restarts: int = 1
    sigma0: float = 0.0           # annealed Langevin noise (linear to 0)
    mode: str = "none"
    a: float = 0.0                # a for fixed / a_on for trigger / a_max for adaptive, local, periodic, random
    theta_on: float = 0.5         # local frustration threshold
    duty: float = 0.2             # periodic duty cycle
    period: float = 20.0
    p_random: float = 0.0         # random: per-check start probability (matched to a local method's budget)
    burst: float = 0.5            # local_noise: noise SD while ON
    best_so_far: bool = False
    extra: dict = field(default_factory=dict)


@dataclass
class Physics:
    """Non-idealities (Experiment E). Applied identically to every oscillator method."""
    omega_sd: float = 0.0         # natural-frequency mismatch
    drift_sd: float = 0.0         # random-walk drift of omega per sqrt(time unit)
    noise_sd: float = 0.0         # constant phase noise
    coupling_mismatch: float = 0.0  # independent multiplicative error on J_ij and J_ji (breaks reciprocity)
    bits: int = 0                 # coupling quantization (0 = exact)
    clip: float = 0.0             # clip |J_ij| (normalized) at this value (0 = none)


def realize_couplings(inst, phys, r):
    J = inst.J.copy()
    if phys.clip:
        J = np.clip(J, -phys.clip, phys.clip)
    if phys.bits:
        m = np.abs(J).max()
        q = 2 ** (phys.bits - 1) - 1
        J = np.round(J / m * q) / q * m
    if phys.coupling_mismatch:
        J = J * (1 + phys.coupling_mismatch * r.standard_normal(J.shape))  # independent for ij and ji
    return J


def K_of(t_frac, spec):
    return spec.K_max * np.minimum(1.0, t_frac / max(spec.anneal_frac, 1e-9))


def run(inst, theta0, spec, cfg, seed, phys=None, steps=None, record=False, A_override=None):
    """Integrate R runs (theta0: (R, n)). Returns a dict of per-run results and resource counters."""
    phys = phys or Physics()
    d, ex = cfg["dynamics"], cfg["explore"]
    r = np.random.default_rng(seed)
    R, n = theta0.shape
    steps = steps or d["steps"]
    dt = d["dt"]
    T = steps * dt
    Jr = realize_couplings(inst, phys, r)
    A = inst.A if A_override is None else A_override
    S_sym = inst.J  # the declared objective always uses the exact symmetric couplings
    deg = inst.deg.astype(float)
    absrow = np.abs(inst.J).sum(1)
    E_star = inst.E_star
    edges = inst.edges
    per_step = 2 * edges + n
    omega = phys.omega_sd * r.standard_normal((R, n))
    theta = theta0.copy()
    seg = steps // spec.restarts
    # controller state
    a = np.zeros(R) if spec.mode in ("fixed", "trigger", "adaptive", "periodic") else np.zeros((R, n))
    if spec.mode == "fixed":
        a[:] = spec.a
    on = np.zeros(R if a.ndim == 1 else (R, n), bool)
    since = np.zeros_like(on, dtype=float)      # time since last switch
    on_time = np.zeros_like(on, dtype=float)
    frus_time = np.zeros((R, n))
    E_hist = []
    # results
    best_H = np.full(R, np.inf)
    best_s = np.zeros((R, n))
    first_hit = np.full(R, np.nan)              # coupling interactions at first audit hit of the optimum
    hit = np.zeros(R, bool)
    C = dict(steps=0, interactions=0.0, obj_evals=0.0, monitor_values=0.0, local_monitor=0.0, decode_ops=0.0,
             switches=0.0, adapt_ops=0.0, init_reset=float(R * n), readout=0.0, descent_viol=0.0, descent_checks=0.0,
             explore_time=0.0)
    trace = [] if record else None
    end_relax_t = (1 - ex["end_relax"]) * T
    for k in range(steps):
        kk = k % seg
        if kk == 0 and k > 0:  # restart segment: keep best, re-initialize
            s_ = decode(theta)
            H_ = inst.H(s_)
            better = H_ < best_H
            best_H[better], best_s[better] = H_[better], s_[better]
            C["obj_evals"] += R; C["interactions"] += R * edges; C["decode_ops"] += R * n; C["monitor_values"] += R * n
            theta = r.uniform(0, 2 * np.pi, (R, n))
            C["init_reset"] += R * n
        t = k * dt
        tf = kk / seg
        K = K_of(tf, spec)
        c, s = np.cos(theta), np.sin(theta)
        Jc, Js = c @ Jr.T, s @ Jr.T
        if spec.mode in ("none", "local_noise") or (a.ndim == 1 and not a.any()) or (a.ndim == 2 and not a.any()):
            Wc, Ws = Jc, Js
        else:
            Ac, As = c @ A.T, s @ A.T
            aa = a[:, None] if a.ndim == 1 else a
            Wc, Ws = Jc + aa * Ac, Js + aa * As
        field_ = s * Wc - c * Ws - K * np.sin(2 * theta) + omega
        noise = spec.sigma0 * (1 - k / steps) + phys.noise_sd
        dth = field_ * dt
        if noise:
            dth = dth + noise * np.sqrt(dt) * r.standard_normal((R, n))
        if spec.mode == "local_noise" and on.any():
            dth = dth + on * spec.burst * np.sqrt(dt) * r.standard_normal((R, n))
        # audit: descent of E_K at fixed K over this step (not charged)
        if k % d["audit_every"] == 0:
            e0 = continuous_energy(theta, S_sym, K)
            e1 = continuous_energy(theta + dth, S_sym, K)
            C["descent_checks"] += R
            C["descent_viol"] += float((e1 - e0 > 1e-9).sum())
            s_ = decode(theta)
            H_ = inst.H(s_)
            if E_star is not None:
                newhit = (np.abs(H_ - E_star) < 1e-9) & ~hit
                first_hit[newhit] = (k + 1) * per_step
                hit |= newhit
            if record:
                trace.append((t, continuous_energy(theta, S_sym, 0.0).copy(), H_.copy(), np.array(a, copy=True)))
        theta = theta + dth
        if phys.drift_sd:
            omega = omega + phys.drift_sd * np.sqrt(dt) * r.standard_normal((R, n))
        C["steps"] += R  # per-run steps summed over the batch (fixed after the held-out run; see report)
        C["interactions"] += R * per_step
        # ---------------- controllers at checks
        if (k + 1) % d["check_every"] == 0:
            tc = (k + 1) * dt
            dtc = d["check_every"] * dt
            if spec.best_so_far:
                s_ = decode(theta)
                H_ = inst.H(s_)
                better = H_ < best_H
                best_H[better], best_s[better] = H_[better], s_[better]
                C["obj_evals"] += R; C["interactions"] += R * edges; C["decode_ops"] += R * n; C["monitor_values"] += R * n
            explore_ok = bool(tc < end_relax_t)
            no_explore = not explore_ok
            if spec.mode in ("trigger", "adaptive"):
                E_now = continuous_energy(theta, S_sym, 0.0)  # XY part: independent of the SHIL ramp
                C["obj_evals"] += R; C["interactions"] += R * edges; C["monitor_values"] += R * n
                E_hist.append(E_now)
                w = int(round(ex["window"] / dtc))
                if len(E_hist) > w:
                    stall = (E_hist[-1 - w] - E_now) < ex["eps_on"] * np.abs(E_now)
                else:
                    stall = np.zeros(R, bool)
                since += dtc
                if spec.mode == "trigger":
                    on_t = on & (since < ex["t_on"])
                    start = ~on & stall & explore_ok
                    stop = on & ~on_t
                    on = (on_t | start) & explore_ok
                    since[start | stop] = 0
                    a = np.where(on, spec.a, 0.0)
                else:
                    cap_ok = on_time < ex["cap"] * T
                    start = ~on & stall & (since >= ex["dwell_off"]) & cap_ok & explore_ok
                    stop = on & ((since >= ex["dwell_on"]) | ~cap_ok | no_explore)
                    on = (on | start) & ~stop
                    since[start | stop] = 0
                    target = np.where(on, spec.a, 0.0)
                    a = a + np.clip(target - a, -ex["ramp"] * dtc * spec.a, ex["ramp"] * dtc * spec.a) if spec.a else a
                    C["adapt_ops"] += R
                C["switches"] += float((start | stop).sum())
            elif spec.mode in ("local", "local_noise", "random"):
                since += dtc
                cap_ok = on_time < ex["cap"] * T
                if spec.mode == "random":
                    start = ~on & (r.uniform(size=(R, n)) < spec.p_random) & cap_ok & explore_ok
                else:
                    e_i = np.cos(theta) * (np.cos(theta) @ S_sym.T) + np.sin(theta) * (np.sin(theta) @ S_sym.T)
                    f = (e_i + absrow) / (2 * absrow)
                    C["local_monitor"] += float(R * deg.sum())
                    frustrated = f > spec.theta_on
                    frus_time = np.where(frustrated, frus_time + dtc, 0.0)
                    start = ~on & (frus_time >= ex["dwell_off"]) & (since >= ex["dwell_off"]) & cap_ok & explore_ok
                if inst.ground is not None and start.any():  # audit (not charged): are starts on misaligned nodes?
                    s_ = decode(theta)
                    ov = s_ @ inst.ground.T
                    g = inst.ground[np.abs(ov).argmax(1)] * np.sign(ov[np.arange(R), np.abs(ov).argmax(1)])[:, None]
                    mis = s_ != g
                    C["starts_misaligned"] = C.get("starts_misaligned", 0.0) + float((start & mis).sum())
                    C["starts"] = C.get("starts", 0.0) + float(start.sum())
                    C["base_misaligned"] = C.get("base_misaligned", 0.0) + float(mis[start.any(1)].mean() * start.sum())
                stop = on & (since >= ex["dwell_on"])
                if spec.mode != "random":
                    stop = stop & ((f < spec.theta_on - ex["frus_off_gap"]) | (since >= 2 * ex["dwell_on"]))
                stop = stop | (on & (~cap_ok | no_explore))
                on = (on | start) & ~stop
                since[start | stop] = 0
                C["switches"] += float((start | stop).sum())
                C["adapt_ops"] += float(R * n)
                if spec.mode in ("local", "random"):
                    target = np.where(on, spec.a, 0.0)
                    a = a + np.clip(target - a, -ex["ramp"] * dtc * spec.a, ex["ramp"] * dtc * spec.a) if spec.a else a
            elif spec.mode == "periodic":
                ph = (tc % spec.period) / spec.period
                new_on = (ph < spec.duty) & explore_ok
                C["switches"] += float(R * (new_on != bool(on[0])))
                on[:] = new_on
                a = np.where(on, spec.a, 0.0)
            on_time += on * dtc
    # final readout
    s_fin = decode(theta)
    H_fin = inst.H(s_fin)
    C["readout"] += R * n
    C["decode_ops"] += R * n
    if spec.best_so_far or spec.restarts > 1:
        better = H_fin < best_H
        best_H[better], best_s[better] = H_fin[better], s_fin[better]
        C["obj_evals"] += R; C["interactions"] += R * edges
        ret_s, ret_H = best_s, best_H
    else:
        ret_s, ret_H = s_fin, H_fin
    # diagnostics of the end state (at the final controller state)
    c, s = np.cos(theta), np.sin(theta)
    aa = a[:, None] if np.ndim(a) == 1 else a
    vel = s * (c @ Jr.T + aa * (c @ A.T)) - c * (s @ Jr.T + aa * (s @ A.T)) - K * np.sin(2 * theta) + omega
    out = dict(ret_s=ret_s, ret_H=ret_H, fin_s=s_fin, fin_H=H_fin, first_hit=first_hit, hit=hit,
               speed=np.abs(vel - vel.mean(1, keepdims=True)).mean(1), drift=np.abs(vel.mean(1)), unlocked=np.abs(np.sin(theta)).mean(1) > d["binarized"],
               on_frac=(on_time / T) if np.ndim(on_time) == 1 else on_time.mean(1) / T,
               E_cont=continuous_energy(theta, S_sym, 0.0), theta=theta, counters=C, per_step=per_step, T=T)
    if E_star is not None:
        out["ok"] = np.abs(ret_H - E_star) < 1e-9
        out["fin_ok"] = np.abs(H_fin - E_star) < 1e-9
        out["lost"] = hit & ~out["fin_ok"]
    if record:
        out["trace"] = trace
    return out
