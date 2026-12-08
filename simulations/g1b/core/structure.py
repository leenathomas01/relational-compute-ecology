"""Unsupervised structure learning from a unit's own view of development data.

No labels are used. Long-range pairs are node pairs whose exceedances (> theta_learn) co-occur far more
often than independence predicts; a node's context source is the node whose (locally computed) context
state is most elevated at the node's own triggers. A unit can only evaluate pairs / states it can see,
so the same rules give different structure to different architectures. Counter tables are learned state
and are charged as storage (N^2 for a central learner, bounded tables for local learners).
"""

from __future__ import annotations

import numpy as np


def pair_stats(fronts, sample=None):
    """Co-exceedance counts over episodes. sample: optional boolean block mask (periodic central survey)."""
    C = n = Tv = None
    for f in fronts:
        L = f.learn.astype(np.float32)
        if sample is not None:
            L = L * sample[None, : L.shape[1]]
            tv = float(sample[: L.shape[1]].sum())
        else:
            tv = float(L.shape[1])
        c = L @ L.T
        C = c if C is None else C + c
        n = L.sum(1) if n is None else n + L.sum(1)
        Tv = tv if Tv is None else Tv + tv
    return C, n, Tv


def pairs_from_stats(C, n, Tv, allowed, H, lift_min, cnt_min):
    N = len(n)
    with np.errstate(divide="ignore", invalid="ignore"):
        exp = np.outer(n, n) / max(Tv, 1.0)
        lift = np.where(exp > 0, C / exp, 0.0)
    ok = allowed & (H >= 3) & (C >= cnt_min) & (lift >= lift_min)
    ok = np.triu(ok | ok.T, 1)
    return [(int(a), int(b)) for a, b in np.argwhere(ok)], lift


def learn_pairs(fronts, allowed, H, cfg):
    d = cfg["detect"]
    C, n, Tv = pair_stats(fronts)
    return pairs_from_stats(C, n, Tv, allowed, H, d["lift_pair"], d["min_pair"])[0]


def ctx_stats(fronts):
    """A[i, k] = number of i's triggers at which k's state was ON; ntr[i]; pon[k]."""
    A = ntr = on = Tt = None
    for f in fronts:
        tr = f.trig.astype(np.float32)
        S = f.S.astype(np.float32)
        a = tr @ S.T
        A = a if A is None else A + a
        ntr = tr.sum(1) if ntr is None else ntr + tr.sum(1)
        on = S.sum(1) if on is None else on + S.sum(1)
        Tt = S.shape[1] if Tt is None else Tt + S.shape[1]
    return A, ntr, on / Tt


def ctx_from_stats(A, ntr, pon, allowed, cfg):
    d = cfg["detect"]
    N = len(ntr)
    out = {}
    with np.errstate(divide="ignore", invalid="ignore"):
        lift = (A / np.maximum(ntr[:, None], 1)) / np.maximum(pon[None, :], 1e-9)
    lift = np.where(allowed & (pon[None, :] >= d["min_pon"]) & ~np.eye(N, dtype=bool), lift, 0.0)
    for i in range(N):
        if ntr[i] < d["min_trig"]:
            continue
        k = int(np.argmax(lift[i]))
        if lift[i, k] >= d["lift_ctx"]:
            out[i] = k
    return out


def learn_ctx(fronts, allowed, cfg):
    A, ntr, pon = ctx_stats(fronts)
    return ctx_from_stats(A, ntr, pon, allowed, cfg)
