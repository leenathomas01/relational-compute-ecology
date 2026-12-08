"""Analytical detectability bounds (kept separate from privileged references and deployable results).

For each event the bound assumes an observer that knows exactly which node-blocks are affected and by how
much, sees every raw observation, and tests that single hypothesis against Gaussian noise with the true
covariance (AR(1) in time, common mode within a noise region, scale). Nuisances, decoys, dropouts, unknown
location/time and the transient front end are ignored, so the bound is optimistic:

    d'^2 = s' Sigma^-1 s,      P_D(bound) = Phi(d' - z_{1 - alpha}),   alpha = fa_target x 1e-5

(one test per node-block at the matched false-alarm rate). X additionally needs the context source's state;
its bound multiplies by the probability that a known-amplitude level test over the preceding Kc blocks
decides ON, and reports separately the precision ceiling imposed by indistinguishable decoys.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import norm


def _sigma(nodes, times, region, c, rho, scale):
    n = len(nodes)
    S = np.empty((n, n))
    for a in range(n):
        for b in range(n):
            tt = rho ** abs(times[a] - times[b])
            sp = (1 - c) * (nodes[a] == nodes[b]) + c * (region[nodes[a]] == region[nodes[b]])
            S[a, b] = tt * sp
    return S * scale ** 2


def _ar_sum(T, rho):
    """1' R^-1 1 for an AR(1) correlation matrix of size T."""
    if T == 1:
        return 1.0
    return (T - (T - 2) * rho) / (1 + rho)  # closed form for AR(1)


def event_dprime(e, cfg, region, sp_blocks=2):
    nz = cfg["noise"]
    c, rho, sc = nz["c"], nz["rho"], nz.get("scale", 1.0)
    if nz.get("slow_common"):
        rho_c = nz["rho_slow"]
    else:
        rho_c = rho
    typ = e["type"]
    a = e["amp"]
    if typ == "W":
        ns = e["nodes"]
        Tn = cfg["events"]["W"]["duration"]
        # Sigma = (1-c) I (x) R_rho + c B (x) R_rhoc ; for 1-vectors use per-region aggregation
        regs = {}
        for j in ns:
            regs.setdefault(region[j], 0)
            regs[region[j]] += 1
        # exact for one region; for several regions the common modes are independent -> add
        q = 0.0
        for r, k in regs.items():
            # exact when the common mode has the node-noise correlation (d'^2 = a^2 k S_T / (1 - c + c k));
            # an approximation when the common mode is slow (rho_slow)
            va = (1 - c) * k / _ar_sum(Tn, rho)       # var of time-mean of node-sum (approx, GLS weights)
            vb = c * k * k / _ar_sum(Tn, rho_c)
            q += (a * k) ** 2 / (va + vb) / sc ** 2
        return float(np.sqrt(q))
    if typ == "L":
        nodes, times, amps = [e["nodes"][0]] * 2, [0, 1], [a, a]
    elif typ in ("CN", "CF"):
        nodes, times, amps = e["nodes"], [0] * len(e["nodes"]), [a] * len(e["nodes"])
    elif typ == "P":
        nodes = e["nodes"]
        times = [sp_blocks * d for d in range(len(nodes))]
        amps = [a] * len(nodes)
    else:  # X trigger itself
        nodes, times, amps = e["nodes"], [0], [a]
    S = _sigma(nodes, times, region, c, rho if not nz.get("slow_common") else rho, sc)
    s = np.array(amps, float)
    return float(np.sqrt(s @ np.linalg.solve(S, s)))


def event_bound(e, cfg, region):
    alpha = cfg["protocol"]["fa_target"] * 1e-5
    z = norm.isf(alpha)
    d = event_dprime(e, cfg, region)
    p = float(norm.cdf(d - z))
    if e["type"] == "X":
        x = cfg["events"]["X"]
        Kc = cfg["detect"]["Kc"]
        dc = x["on_level"] * np.sqrt(_ar_sum(Kc, cfg["noise"]["rho"])) / cfg["noise"].get("scale", 1.0)
        p *= float(norm.cdf(dc / 2) ** 1)  # symmetric ON/OFF test at the midpoint
    return d, p


def x_precision_ceiling(cfg):
    """Decoys are trigger-shaped and context-independent: even a perfect detector that knows the state cannot
    separate them from consequential triggers that occur while ON."""
    x = cfg["events"]["X"]
    return x["rate_on"] / (x["rate_on"] + cfg["decoy"]["rate"])
