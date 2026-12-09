"""Method registry and tuning grids (<= 6 settings per method; C arms inherit K and a from the tuned global
adaptive method and tune only their trigger parameter, <= 3 settings)."""

from __future__ import annotations

import numpy as np

from . import discrete as X
from . import dynamics as D
from .problems import decode

OSC_B = ("R0", "R1", "R2", "N1", "N2", "N3")
DISC_B = ("SA", "LS")
LABEL = dict(R0="reciprocal relaxation (gradient flow, annealed SHIL)", R1="reciprocal + random restarts",
             R2="reciprocal + annealed stochastic perturbation", N1="fixed non-reciprocal coupling",
             N2="error-triggered non-reciprocal coupling (global stall)", N3="adaptive reciprocity (global stall, hysteresis, dwell, ramp, cap)",
             SA="simulated annealing", LS="multistart local search",
             G="global objective-triggered (= N3)", L="local frustration-triggered", P="periodic", RND="random, matched budget",
             LN="local frustration-triggered noise burst", NONE="no exploration")


def grid(name):
    if name == "R0":
        return [dict(K_max=K, anneal_frac=af) for K in (0.06, 0.125, 0.25) for af in (0.5, 0.9)]
    if name == "R1":
        return [dict(K_max=K, restarts=k) for K in (0.06, 0.125) for k in (2, 4, 8)]
    if name == "R2":
        return [dict(K_max=K, sigma0=s) for K in (0.06, 0.125) for s in (0.1, 0.3, 0.6)]
    if name == "N1":
        return [dict(K_max=K, mode="fixed", a=a) for K in (0.06, 0.125) for a in (0.1, 0.25, 0.5)]
    if name == "N2":
        return [dict(K_max=K, mode="trigger", a=a, best_so_far=True) for K in (0.06, 0.125) for a in (1.0, 3.0, 8.0)]
    if name == "N3":
        return [dict(K_max=K, mode="adaptive", a=a, best_so_far=True) for K in (0.06, 0.125) for a in (1.0, 3.0, 8.0)]
    if name == "SA":
        return [dict(T0=T0, T1=T1) for T0 in (0.25, 0.5, 1.0) for T1 in (0.02, 0.1)]
    if name == "LS":
        return [dict(steepest=True), dict(steepest=False)]
    raise ValueError(name)


def c_grid(name, base):
    """base: tuned N3 parameters (K_max, a) and, for RND/LN, tuned L parameters."""
    K, a = base["K_max"], base["a"]
    if name == "G":
        return [dict(K_max=K, mode="adaptive", a=a)]
    if name == "NONE":
        return [dict(K_max=K, anneal_frac=0.9)]
    if name == "L":
        return [dict(K_max=K, mode="local", a=a, theta_on=t) for t in (0.4, 0.5, 0.6)]
    if name == "P":
        return [dict(K_max=K, mode="periodic", a=a, duty=d) for d in (0.1, 0.2, 0.4)]
    if name == "RND":
        return [dict(K_max=K, mode="random", a=a, p_random=base["p_random"])]
    if name == "LN":
        return [dict(K_max=K, mode="local_noise", theta_on=base["theta_on"], burst=b) for b in (0.3, 0.6, 1.0)]
    raise ValueError(name)


def spec(name, prm):
    p = {k: v for k, v in prm.items() if k in D.Spec.__dataclass_fields__}
    return D.Spec(name, **p)


def budget(inst, cfg, steps=None):
    return (steps or cfg["dynamics"]["steps"]) * (2 * inst.edges + inst.n)


def run_method(name, prm, inst, theta0, cfg, seed, phys=None, steps=None):
    """Uniform entry point. Discrete methods start from the decoded initial phases (matched initialization)."""
    if name in ("SA", "SAw"):
        return X.sa(inst, decode(theta0) if prm.get("s0") is None else prm["s0"], budget(inst, cfg, steps), prm["T0"], prm["T1"], seed)
    if name == "LS":
        return X.local_search(inst, decode(theta0), budget(inst, cfg, steps), prm["steepest"], seed)
    return D.run(inst, theta0, spec(name, prm), cfg, seed, phys=phys, steps=steps)


def tts99(p, B):
    """Expected interactions to reach the optimum with 99 % confidence from independent runs of budget B."""
    if p >= 0.99:
        return float(B)
    if p <= 0:
        return float("inf")
    return float(B * np.log(0.01) / np.log(1 - p))


def tts_opt(first_hit, B):
    """Visit-based TTS99 with the best restart length tau <= B: min_tau tau ln(0.01) / ln(1 - P(first visit <= tau)).
    Assumes a visited optimum is recognized (requires evaluating the decoded state), so it is reported separately."""
    fh = np.asarray(first_hit, float)
    fin = np.sort(fh[np.isfinite(fh)])
    if not len(fin):
        return float("inf")
    best = float("inf")
    for k, tau in enumerate(fin):
        tau = max(tau, 1.0)
        p = (k + 1) / len(fh)
        best = min(best, tau if p >= 0.99 else tau * np.log(0.01) / np.log(1 - p))
    return float(best)
