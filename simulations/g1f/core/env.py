"""Environments, interventions, decision loss and causal ground truth (G1F).

State s = (p, v, z, r): a task oscillator (p, v) and a weakly coupled secondary mode (z, r).
  p' = v
  v' = f(p) - γ v + κ u + ε_z z + w          f(p) = -ω² p (linear)  or  p - p³ (double well)
  z' = r
  r' = -ω_z² z - γ_z r + ε_x p + κ_z u
Observations y = (p, z) + sensor noise. Exogenous disturbance w is held constant over each sample (dt).
Actions: 0 = none, 1 = push +U for D samples, 2 = push -U for D samples.
The structural causal model for individual counterfactuals is (s_t, w_{t:t+H}) -> outcome under each action: the
disturbance sequence is exogenous and shared across actions; draw 0 of the ground-truth bank is the realized one.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

ACTIONS = (0, 1, 2)


@dataclass
class Env:
    kind: str                 # "lin" | "nl"
    omega: float
    gamma: float
    kappa: float
    sw: float
    xmax: float
    omz: float = 3.5
    gz: float = 0.6
    ex: float = 0.5
    kz: float = 0.25
    ez: float = 0.15
    dt: float = 0.1
    n_sub: int = 4
    sv: float = 0.005
    U: float = 1.0
    D: int = 10
    H: int = 40
    c_act: float = 0.02
    P_viol: float = 2.0
    extra: dict = field(default_factory=dict)

    def target(self):
        return 0.0 if self.kind == "lin" else 1.0


def draw_env(rng, cfg, kind):
    e, k = cfg["env"], cfg[kind]
    return Env(kind=kind, omega=float(rng.uniform(0.8, 1.2)), gamma=float(rng.uniform(0.1, 0.3) if kind == "lin" else rng.uniform(0.2, 0.4)),
               kappa=float(rng.uniform(0.6, 1.0)), sw=k["sw"], xmax=k["xmax"], omz=float(rng.uniform(3.0, 4.0)), kz=float(rng.uniform(0.1, 0.4)),
               dt=e["dt"], n_sub=e["n_sub"], sv=e["sv"], U=e["U"], D=e["D"], H=e["H"], c_act=e["c_act"], P_viol=e["P_viol"])


def fmain(E, p):
    return -E.omega ** 2 * p if E.kind == "lin" else p - p ** 3


def deriv(E, S, u, w):
    p, v, z, r = S[..., 0], S[..., 1], S[..., 2], S[..., 3]
    return np.stack([v, fmain(E, p) - E.gamma * v + E.kappa * u + E.ez * z + w, r,
                     -E.omz ** 2 * z - E.gz * r + E.ex * p + E.kz * u], -1)


def step(E, S, u, w, n_sub=None):
    n = n_sub or E.n_sub
    h = E.dt / n
    for _ in range(n):
        k1 = deriv(E, S, u, w)
        k2 = deriv(E, S + 0.5 * h * k1, u, w)
        k3 = deriv(E, S + 0.5 * h * k2, u, w)
        k4 = deriv(E, S + h * k3, u, w)
        S = S + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return S


def simulate(E, S0, U, W, n_sub=None):
    """S0 (B,4); U, W (B,H) -> states (B,H+1,4)."""
    S = np.array(S0, float)
    out = [S]
    for t in range(U.shape[1]):
        S = step(E, S, U[:, t], W[:, t], n_sub)
        out.append(S)
    return np.stack(out, 1)


def action_seq(E, a, H=None, delay=0, probe=None):
    H = H or E.H
    u = np.zeros(H)
    if probe is not None:
        u[: len(probe)] = probe
    if a:
        u[delay: delay + E.D] = E.U if a == 1 else -E.U
    return u


def loss(E, P, a):
    """P (..., H+1) positions from the decision time; loss over samples 1..H."""
    x = P[..., 1:]
    track = np.mean((x - E.target()) ** 2, -1)
    viol = np.max(np.abs(x), -1) > E.xmax
    return track + E.c_act * (np.asarray(a) != 0) + E.P_viol * viol, viol


def run(E, T, rng, policy="random", Td=40, warm=0, S0=None, unlogged=0.0, sched=None):
    """Run the environment for T samples. At every Td-th sample after `warm` a decision point occurs and the behaviour
    policy chooses an action (random: uniform over ACTIONS; passive: always 0). `sched(t, E)` may return a modified
    environment (drift, regime changes). Returns a dict with states, inputs, disturbances, observations and logs."""
    S = np.zeros((T + 1, 4))
    S[0] = S0 if S0 is not None else [E.target(), 0, 0, 0]
    u = np.zeros(T)
    w = rng.normal(0, E.sw, T)
    dec, acts, logged_u = [], [], np.zeros(T)
    pend = []
    Et = E
    envs = []
    for t in range(T):
        if t >= warm and (t - warm) % Td == 0:
            a = int(rng.integers(0, 3)) if policy == "random" else 0
            dec.append(t)
            acts.append(a)
            pend = list(action_seq(E, a, E.D))
        if pend:
            u[t] = pend.pop(0)
        Et = sched(t, E) if sched else E
        envs.append(Et)
        S[t + 1] = step(Et, S[t][None], np.array([u[t]]), np.array([w[t]]))[0]
    logged_u[:] = u
    if unlogged > 0:
        drop = rng.random(len(dec)) < unlogged
        for t0, d in zip(dec, drop):
            if d:
                logged_u[t0: t0 + E.D] = 0.0
    y = S[:, [0, 2]] + rng.normal(0, E.sv, (T + 1, 2))
    return dict(S=S, u=u, w=w, y=y, dec=np.array(dec), acts=np.array(acts), logged_u=logged_u, envs=envs)


def ground_truth(E, s0, w_real, rng, M=64, extra=None):
    """Expected (interventional) and realized (individual counterfactual) outcomes of each action from state s0.
    Draw 0 uses the realized disturbance; common random numbers across actions. `extra` adds named input sequences."""
    H = E.H
    Wb = np.vstack([w_real[None, :H], rng.normal(0, E.sw, (M - 1, H))])
    seqs = {a: action_seq(E, a) for a in ACTIONS}
    if extra:
        seqs.update(extra)
    names = list(seqs)
    Ub = np.vstack([np.tile(seqs[n], (M, 1)) for n in names])
    Wt = np.tile(Wb, (len(names), 1))
    St = simulate(E, np.tile(s0, (len(names) * M, 1)), Ub, Wt)
    L, V = loss(E, St[:, :, 0], np.repeat([int(np.any(seqs[n] != 0)) for n in names], M))
    L, V = L.reshape(len(names), M), V.reshape(len(names), M)
    return dict(names=names, EL=L.mean(1), CF=L[:, 0], Vexp=V.mean(1), Vcf=V[:, 0], P0=St[names.index(0) * M, :, 0], L=L)
