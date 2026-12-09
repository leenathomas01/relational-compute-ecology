"""Conventional discrete baselines (competent, incremental implementations), compiled with numba.

Cost model (same currency as the oscillator dynamics: coupling interactions = coupling-term reads / updates):
  SA attempt: read the local field h_i and compare (1); an accepted flip updates the neighbours' fields (deg_i).
  Local search: computing all fields at a (re)start costs 2|E|; a steepest-descent scan reads n fields; a flip
  updates deg_i fields; first-improvement reads one field per tested node.
Both track the best energy incrementally (no extra global evaluations). Audit: interactions at the first visit
of the exact optimum (not charged).
"""

from __future__ import annotations

import numpy as np
from numba import njit


def csr(J):
    n = len(J)
    idx, val, ptr = [], [], [0]
    for i in range(n):
        nz = np.flatnonzero(J[i])
        idx += list(nz)
        val += list(J[i, nz])
        ptr.append(len(idx))
    return np.array(ptr, np.int64), np.array(idx, np.int64), np.array(val, np.float64)


@njit(cache=True)
def _sa(ptr, idx, val, scale, s0, budget, T0, T1, E_star, seed, has_star):
    np.random.seed(seed)
    n = len(s0)
    s = s0.copy()
    h = np.zeros(n)
    for i in range(n):
        for k in range(ptr[i], ptr[i + 1]):
            h[i] += val[k] * s[idx[k]]
    E = 0.0
    for i in range(n):
        E += 0.5 * s[i] * h[i]
    best = E
    bs = s.copy()
    cost = 0.0
    first = -1.0
    if has_star and abs(E - E_star) < 1e-9:
        first = 0.0
    lr = np.log(T1 / T0)
    while cost < budget:
        for i in range(n):
            T = T0 * np.exp(lr * min(cost / budget, 1.0))
            dE = -2.0 * s[i] * h[i]
            cost += 1.0
            if dE <= 0.0 or np.random.random() < np.exp(-dE / scale / T):
                si = s[i]
                s[i] = -si
                for k in range(ptr[i], ptr[i + 1]):
                    h[idx[k]] += -2.0 * si * val[k]
                cost += ptr[i + 1] - ptr[i]
                E += dE
                if E < best - 1e-12:
                    best = E
                    bs[:] = s
                if has_star and first < 0 and abs(E - E_star) < 1e-9:
                    first = cost
            if cost >= budget:
                break
    return best, E, bs, first


@njit(cache=True)
def _ls(ptr, idx, val, s0, budget, steepest, E_star, seed, has_star):
    np.random.seed(seed)
    n = len(s0)
    s = s0.copy()
    best = 1e300
    bs = s.copy()
    cost = 0.0
    first = -1.0
    nstarts = 0
    E = 0.0
    while cost < budget:
        h = np.zeros(n)
        for i in range(n):
            for k in range(ptr[i], ptr[i + 1]):
                h[i] += val[k] * s[idx[k]]
        cost += ptr[n]
        E = 0.0
        for i in range(n):
            E += 0.5 * s[i] * h[i]
        nstarts += 1
        improved = True
        while improved and cost < budget:
            improved = False
            if steepest:
                bi, bd = -1, 0.0
                for i in range(n):
                    d = -2.0 * s[i] * h[i]
                    if d < bd - 1e-12:
                        bd, bi = d, i
                cost += n
                cand = np.array([bi]) if bi >= 0 else np.zeros(0, np.int64)
            else:
                cand = np.random.permutation(n)
            for i in cand:
                if i < 0:
                    continue
                d = -2.0 * s[i] * h[i]
                if not steepest:
                    cost += 1
                if d < -1e-12:
                    si = s[i]
                    s[i] = -si
                    for k in range(ptr[i], ptr[i + 1]):
                        h[idx[k]] += -2.0 * si * val[k]
                    cost += ptr[i + 1] - ptr[i]
                    E += d
                    improved = True
                    if has_star and first < 0 and abs(E - E_star) < 1e-9:
                        first = cost
                if cost >= budget:
                    break
        if E < best:
            best = E
            bs[:] = s
        if has_star and first < 0 and abs(E - E_star) < 1e-9:
            first = cost
        for i in range(n):
            s[i] = 1.0 if np.random.random() < 0.5 else -1.0
    return best, E, bs, first, nstarts


def sa(inst, s0, budget, T0, T1, seed):
    """Simulated annealing (Metropolis, sequential sweeps, geometric schedule in normalized units).
    s0: (R, n) initial spins (matched to the oscillators' decoded initial phases)."""
    ptr, idx, val = csr(inst.J_raw)
    R = len(s0)
    out = dict(ret_H=np.zeros(R), fin_H=np.zeros(R), ret_s=np.zeros_like(s0), first_hit=np.full(R, np.nan))
    has = inst.E_star is not None
    for r in range(R):
        b, e, bs, f = _sa(ptr, idx, val, inst.scale, s0[r].astype(np.float64), float(budget), T0, T1,
                          inst.E_star if has else 0.0, seed + r, has)
        out["ret_H"][r], out["fin_H"][r], out["ret_s"][r] = b, e, bs
        out["first_hit"][r] = f if f >= 0 else np.nan
    return _finish(inst, out, budget, R)


def local_search(inst, s0, budget, steepest, seed):
    ptr, idx, val = csr(inst.J_raw)
    R = len(s0)
    out = dict(ret_H=np.zeros(R), fin_H=np.zeros(R), ret_s=np.zeros_like(s0), first_hit=np.full(R, np.nan),
               starts=np.zeros(R))
    has = inst.E_star is not None
    for r in range(R):
        b, e, bs, f, ns = _ls(ptr, idx, val, s0[r].astype(np.float64), float(budget), bool(steepest),
                              inst.E_star if has else 0.0, seed + r, has)
        out["ret_H"][r], out["fin_H"][r], out["ret_s"][r] = b, e, bs
        out["first_hit"][r] = f if f >= 0 else np.nan
        out["starts"][r] = ns
    return _finish(inst, out, budget, R)


def _finish(inst, out, budget, R):
    out["counters"] = dict(interactions=float(budget) * R, obj_evals=0.0, monitor_values=0.0, init_reset=float(R * inst.n),
                           readout=float(R * inst.n))
    if inst.E_star is not None:
        out["ok"] = np.abs(out["ret_H"] - inst.E_star) < 1e-9
        out["fin_ok"] = np.abs(out["fin_H"] - inst.E_star) < 1e-9
    return out
