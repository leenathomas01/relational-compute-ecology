"""Experiment D — interaction discovery policies under explicit resource limits.

All policies see the same development data: component modules (from singles), all-active scenes split into a fit and
a validation part, and the residual of the additive model. None sees test data, true pairs or counterfactual utility.
ORACLE (true pairs) is a privileged diagnostic only.
"""
from __future__ import annotations

import numpy as np

from .models import lstsq_ops, pair_idx, uhat

POLICIES = ["FIXED", "RAND", "RESID", "CONF", "SPARSE", "UTIL", "PHYS1", "PHYSFB", "ORACLE"]
SETTINGS = {"FIXED": [None], "RAND": [0.0, 0.01, 0.05], "RESID": [1.5, 2.0, 3.0], "CONF": [4.0, 8.0, 16.0],
            "SPARSE": [0.001, 0.01, 0.05], "UTIL": [0.005, 0.02, 0.05], "PHYS1": [None], "PHYSFB": [0.001, 0.01, 0.05],
            "ORACLE": [None]}
BW = 0.015  # band half-width (cycles/sample) around each product frequency for the physical filter bank


class Ledger(dict):
    def add(self, k, v):
        self[k] = self.get(k, 0) + v


def cand_names(K):
    return [("p", i, j) for i, j in pair_idx(K)] + [("s", k, k) for k in range(K)]


def feats(H, scs):
    from .models import poly_feats
    U = [uhat(H, s) for s in scs]
    return np.concatenate([poly_feats(u) for u in U]), np.concatenate([s["y"] - u.sum(1) for s, u in zip(scs, U)])


def fit_sel(Xf, rf, sel):
    return np.linalg.lstsq(Xf[:, sel], rf, rcond=None)[0] if sel else np.zeros(0)


def vmse(Xf, rf, Xv, rv, sel):
    w = fit_sel(Xf, rf, sel)
    return float(np.mean((rv - (Xv[:, sel] @ w if sel else 0)) ** 2))


def run_policy(name, prm, H, fitd, vald, K, Bmax, seed, true_pairs, fhat=None, sig=None):
    """Returns (selected candidate indices, ledger, predictor builder)."""
    C = cand_names(K)
    L = Ledger(generated=0, evaluated=0, screened=0, monitor=0, ops=0, comm=0)
    rng = np.random.default_rng(seed + 29)
    npairs = len(pair_idx(K))
    if name in ("PHYS1", "PHYSFB"):
        return run_phys(name, prm, H, fitd, vald, K, Bmax, L, fhat)
    Xf, rf = feats(H, fitd)
    Xv, rv = feats(H, vald)
    n, nv = len(rf), len(rv)
    sel = []
    if name == "ORACLE":
        sel = [C.index(("p",) + tuple(p)) for p in true_pairs]
        L.add("generated", len(sel))
    elif name == "FIXED":
        sel = sorted(rng.choice(npairs, min(Bmax, npairs), replace=False).tolist())
        L.add("generated", len(sel))
    elif name == "RAND":
        best = vmse(Xf, rf, Xv, rv, sel)
        for _ in range(2 * Bmax):
            if len(sel) >= Bmax:
                break
            pool = [k for k in range(len(C)) if k not in sel]
            tri = rng.choice(pool, min(4, len(pool)), replace=False)
            L.add("generated", len(tri))
            sc = []
            for k in tri:
                sc.append((vmse(Xf, rf, Xv, rv, sel + [int(k)]), int(k)))
                L.add("evaluated", 1)
                L.add("ops", lstsq_ops(n, len(sel) + 1) + nv * (len(sel) + 1))
            m, k = min(sc)
            if m < best * (1 - prm):
                sel.append(k)
                best = m
    elif name == "RESID":
        L.add("monitor", 1)
        e = np.sqrt(vmse(Xf, rf, Xv, rv, sel))
        while e > prm * sig and len(sel) < min(Bmax, npairs):   # deviation: stop when no new pair remains (K = 4 crash)
            pool = [k for k in range(npairs) if k not in sel]
            k = int(rng.choice(pool))
            sel.append(k)
            L.add("generated", 1)
            L.add("ops", lstsq_ops(n, len(sel)) + nv * len(sel))
            e = np.sqrt(vmse(Xf, rf, Xv, rv, sel))
            L.add("monitor", 1)
    elif name == "CONF":
        L.add("generated", len(C))
        cn = (Xf - Xf.mean(0)).T @ (rf - rf.mean()) / (np.linalg.norm(Xf - Xf.mean(0), axis=0) * np.linalg.norm(rf - rf.mean()) + 1e-12)
        tst = np.abs(cn) * np.sqrt(n - 2) / np.sqrt(np.maximum(1 - cn ** 2, 1e-12))
        L.add("screened", len(C))
        L.add("ops", len(C) * n)
        order = [int(k) for k in np.argsort(-tst) if tst[k] > prm]
        sel = sorted(order[:Bmax])
    elif name in ("SPARSE", "UTIL"):
        L.add("generated", len(C))
        best = vmse(Xf, rf, Xv, rv, sel)
        while len(sel) < Bmax:
            res = rf - (Xf[:, sel] @ fit_sel(Xf, rf, sel) if sel else 0)
            cor = np.abs(Xf.T @ res) / (np.linalg.norm(Xf, axis=0) + 1e-12)
            cor[sel] = -1
            L.add("screened", len(C))
            L.add("ops", len(C) * n)
            top = [int(np.argmax(cor))] if name == "SPARSE" else [int(k) for k in np.argsort(-cor)[:8]]
            sc = []
            for k in top:
                sc.append((vmse(Xf, rf, Xv, rv, sel + [k]), k))
                L.add("evaluated", 1)
                L.add("ops", lstsq_ops(n, len(sel) + 1) + nv * (len(sel) + 1))
            m, k = min(sc)
            if m > best * (1 - prm):
                break
            sel.append(k)
            best = m
    L.add("comm", 2 * n * L["generated"])
    L["stored"] = len(sel)
    L["discarded"] = L["generated"] - len(sel)
    allsc = fitd + vald
    Xa, ra = feats(H, allsc)
    w = fit_sel(Xa, ra, sel)
    L.add("ops", lstsq_ops(len(ra), len(sel)))

    def pred(s):
        from .models import poly_feats
        U = uhat(H, s)
        return U.sum(1) + (poly_feats(U)[:, sel] @ w if sel else 0)
    return [C[k] for k in sel], L, pred


# ------------------------------------------------------------ physical-style mixing
def bands(fhat, K):
    out = []
    for i, j in pair_idx(K):
        out.append((fhat[i] + fhat[j], abs(fhat[i] - fhat[j])))
    return out


def band_mask(n, centers):
    fr = np.fft.rfftfreq(n)
    m = np.zeros(len(fr), bool)
    for c in centers:
        m |= np.abs(fr - c) <= BW
    return m


def phys_channels(H, s, K, fhat):
    U = uhat(H, s)
    z = U.sum(1) ** 2                                   # one global square-law mixer
    Z = np.fft.rfft(z)
    ch = [np.fft.irfft(Z * band_mask(len(z), b), n=len(z)) for b in bands(fhat, K)]
    return U.sum(1), z, np.column_stack(ch)


def run_phys(name, prm, H, fitd, vald, K, Bmax, L, fhat):
    def D(scs, mode):
        A, B = [], []
        for s in scs:
            a, z, ch = phys_channels(H, s, K, fhat)
            U = uhat(H, s)
            A.append(np.c_[z, U ** 2] if mode == 1 else ch)
            B.append(s["y"] - a)
        return np.concatenate(A), np.concatenate(B)
    npairs = len(pair_idx(K))
    if name == "PHYS1":
        X, r = D(fitd + vald, 1)
        w = np.linalg.lstsq(X, r, rcond=None)[0]
        L.update(generated=1, stored=X.shape[1], discarded=0, ops=lstsq_ops(len(r), X.shape[1]), comm=K * len(r))

        def pred(s):
            a, z, _ = phys_channels(H, s, K, fhat)
            return a + np.c_[z, uhat(H, s) ** 2] @ w
        return [("mixer", -1, -1)], L, pred
    Xf, rf = D(fitd, 2)
    Xv, rv = D(vald, 2)
    n, nv = len(rf), len(rv)
    L.add("generated", npairs)                          # one filter channel per candidate pair
    L.add("ops", (n + nv) * (np.log2(512) * 2 + npairs * np.log2(512)))
    sel, best = [], float(np.mean(rv ** 2))
    while len(sel) < Bmax:
        res = rf - (Xf[:, sel] @ fit_sel(Xf, rf, sel) if sel else 0)
        cor = np.abs(Xf.T @ res) / (np.linalg.norm(Xf, axis=0) + 1e-12)
        cor[sel] = -1
        L.add("screened", npairs)
        k = int(np.argmax(cor))
        m = vmse(Xf, rf, Xv, rv, sel + [k])
        L.add("evaluated", 1)
        L.add("ops", npairs * n + lstsq_ops(n, len(sel) + 1))
        if m > best * (1 - prm):
            break
        sel.append(k)
        best = m
    Xa, ra = D(fitd + vald, 2)
    w = fit_sel(Xa, ra, sel)
    L.update(stored=len(sel), discarded=npairs - len(sel), comm=K * (n + nv))

    def pred(s):
        a, z, ch = phys_channels(H, s, K, fhat)
        return a + (ch[:, sel] @ w if sel else 0)
    P = pair_idx(K)
    return [("p",) + P[k] for k in sel], L, pred


def collisions(f, pairs_true, K):
    """For each candidate pair: does its sum or difference band overlap a band of a true pair (other than itself)?"""
    tb = {p: (f[p[0]] + f[p[1]], abs(f[p[0]] - f[p[1]])) for p in pairs_true}
    out = {}
    for i, j in pair_idx(K):
        b = (f[i] + f[j], abs(f[i] - f[j]))
        out[(i, j)] = any(abs(x - y) <= 2 * BW for q, tbq in tb.items() if q != (i, j) for x in b for y in tbq)
    return out
