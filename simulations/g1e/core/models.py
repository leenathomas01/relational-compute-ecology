"""Composition methods for G1E (deployable unless named ORACLE).

Every method gets the same development scenes (inputs x and target y). Methods that are modular use the same
component modules H, fitted from the single-component scenes only. No method reads u, s, Γ, c, λ or the world.
"""
from __future__ import annotations

from itertools import combinations

import numpy as np

from .signals import lags

SETTINGS = {  # tuning grids (≤ 4 settings each), chosen on tune worlds
    "LIN": [1e-4, 1e-2, 1.0],
    "FNB": [1e-4, 1e-2, 1.0],
    "POLY": [1e-6, 1e-3, 1e-1],
    "POLYRAW": [1e-4, 1e-2, 1.0],
    "MNL": [1e-4, 1e-3, 1e-2],
    "CMP": [None],
    "PMIX": [0.05, 0.1, 0.2],
    "SPS": [0.001, 0.01, 0.05],
    "ADD": [None],
}
B_METHODS = ["ADD", "LIN", "FNB", "POLY", "POLYRAW", "MNL", "CMP", "PMIX", "SPS"]


# ------------------------------------------------------------------ helpers
def ridge(X, y, a):
    XtX = X.T @ X
    d = float(np.mean(np.diag(XtX))) or 1.0
    return np.linalg.solve(XtX + a * d * np.eye(X.shape[1]), X.T @ y)


def lstsq_ops(n, p):
    return n * p * p + p ** 3


def nrmse_pool(preds, ys):
    e = np.concatenate([p - y for p, y in zip(preds, ys)])
    yy = np.concatenate(ys)
    v = np.sum((yy - yy.mean()) ** 2)
    out = float(np.sqrt(np.sum(e ** 2) / v)) if v > 0 else float("nan")
    return out


def check_window(scenes, min_n=100):
    """G1D lesson: a diagnostic computed on too few observations must fail loudly, not return NaN."""
    n = sum(len(s["y"]) for s in scenes)
    if n < min_n:
        raise ValueError(f"validation window has {n} < {min_n} observations")
    return n


def fit_modules(dev, K, L, a=1e-8):
    """Each component relationship h_k from scenes where k is the only active component."""
    H = np.zeros((K, L))
    seen = np.zeros(K, bool)
    res = []
    for k in range(K):
        sc = [s for s in dev if s["active"] == (k,)]
        if not sc:
            continue
        X = np.concatenate([lags(s["x"][:, k], L) for s in sc])
        y = np.concatenate([s["y"] for s in sc])
        H[k] = ridge(X, y, a)
        res.append(y - X @ H[k])
        seen[k] = True
    sig2 = float(np.var(np.concatenate(res))) if res else float("nan")
    return H, seen, sig2


def uhat(H, sc):
    X = lags(sc["x"], H.shape[1])               # (n, L, K)
    return np.einsum("nlk,kl->nk", X, H)


def pair_idx(K):
    return list(combinations(range(K), 2))


def poly_feats(U):
    K = U.shape[1]
    P = [U[:, i] * U[:, j] for i, j in pair_idx(K)]
    return np.column_stack(P + [U ** 2])        # K(K-1)/2 pairs then K squares


def split(dev):
    return [s for s in dev if not s.get("val")], [s for s in dev if s.get("val")]


class Model:
    def __init__(self, name, pred, info):
        self.name, self._pred, self.info = name, pred, info

    def predict(self, sc):
        return self._pred(sc)


# ------------------------------------------------------------------ methods
def m_add(dev, ctx, prm=None):
    H = ctx["H"]
    return Model("ADD", lambda s: uhat(H, s).sum(1), dict(params=H.size, ops=0))


def _rawX(sc, L):
    X = lags(sc["x"], L)
    return X.reshape(len(X), -1)


def m_lin(dev, ctx, a):
    L = ctx["L"]
    X = np.concatenate([_rawX(s, L) for s in dev])
    y = np.concatenate([s["y"] for s in dev])
    w = ridge(np.c_[X, np.ones(len(X))], y, a)
    return Model("LIN", lambda s: np.c_[_rawX(s, L), np.ones(len(s["y"]))] @ w, dict(params=w.size, ops=lstsq_ops(len(y), w.size)))


def m_fnb(dev, ctx, a, M=256):
    L, K = ctx["L"], ctx["K"]
    r = np.random.default_rng(ctx["seed"] + 11)
    W = r.normal(size=(L * K, M)) * 1.5 / np.sqrt(L)
    b = r.uniform(-1, 1, M)

    def F(s):
        X = _rawX(s, L)
        return np.c_[X, np.tanh(X @ W + b), np.ones(len(X))]
    Fa = np.concatenate([F(s) for s in dev])
    y = np.concatenate([s["y"] for s in dev])
    w = ridge(Fa, y, a)
    return Model("FNB", lambda s: F(s) @ w, dict(params=w.size, ops=lstsq_ops(len(y), w.size)))


def m_poly(dev, ctx, a):
    H = ctx["H"]

    def F(s):
        U = uhat(H, s)
        return np.c_[U, poly_feats(U), np.ones(len(U))]
    Fa = np.concatenate([F(s) for s in dev])
    y = np.concatenate([s["y"] for s in dev])
    w = ridge(Fa, y, a)
    return Model("POLY", lambda s: F(s) @ w, dict(params=w.size, ops=lstsq_ops(len(y), w.size)))


def m_polyraw(dev, ctx, a):
    L = ctx["L"]
    iu = None

    def F(s):
        nonlocal iu
        X = _rawX(s, L)
        if iu is None:
            iu = np.triu_indices(X.shape[1])
        Q = (X[:, :, None] * X[:, None, :])[:, iu[0], iu[1]]
        return np.c_[X, Q, np.ones(len(X))]
    Fa = np.concatenate([F(s) for s in dev])
    y = np.concatenate([s["y"] for s in dev])
    w = ridge(Fa, y, a)
    return Model("POLYRAW", lambda s: F(s) @ w, dict(params=w.size, ops=lstsq_ops(len(y), w.size)))


def m_mnl(dev, ctx, wd, hid=32, iters=800, lr=0.01):
    """Conventional modular nonlinear model: component modules + a small MLP combiner with a linear skip."""
    H, K = ctx["H"], ctx["K"]
    U = np.concatenate([uhat(H, s) for s in dev])
    y = np.concatenate([s["y"] for s in dev])
    sd = U.std(0) + 1e-9
    Z = U / sd
    r = np.random.default_rng(ctx["seed"] + 13)
    P = dict(a=np.zeros(K), W1=r.normal(size=(K, hid)) / np.sqrt(K), b1=np.zeros(hid), w2=r.normal(size=hid) * 0.01, b2=np.zeros(1))
    m = {k: np.zeros_like(v) for k, v in P.items()}
    v2 = {k: np.zeros_like(v) for k, v in P.items()}
    n = len(y)
    for t in range(1, iters + 1):
        A = np.tanh(Z @ P["W1"] + P["b1"])
        e = Z @ P["a"] + A @ P["w2"] + P["b2"][0] - y
        gA = np.outer(e, P["w2"]) * (1 - A ** 2)
        g = dict(a=Z.T @ e / n, W1=Z.T @ gA / n, b1=gA.mean(0), w2=A.T @ e / n, b2=np.array([e.mean()]))
        for k in P:
            if k in ("W1", "w2", "a"):
                g[k] = g[k] + wd * P[k]
            m[k] = 0.9 * m[k] + 0.1 * g[k]
            v2[k] = 0.999 * v2[k] + 0.001 * g[k] ** 2
            P[k] = P[k] - lr * (m[k] / (1 - 0.9 ** t)) / (np.sqrt(v2[k] / (1 - 0.999 ** t)) + 1e-8)

    def pred(s):
        Zs = uhat(H, s) / sd
        return Zs @ P["a"] + np.tanh(Zs @ P["W1"] + P["b1"]) @ P["w2"] + P["b2"][0]
    npar = sum(v.size for v in P.values())
    return Model("MNL", pred, dict(params=npar, ops=iters * n * (K * hid * 3 + hid * 3), learn_updates=iters))


# ---- competent compositional predictor (shared interaction parameters, rank-one rule)
def pair_stats(dev, H, K):
    """Per observed pair: least-squares interaction coefficient of the additive residual on û_i û_j."""
    num, den = {}, {}
    for s in dev:
        if len(s["active"]) != 2:
            continue
        i, j = s["active"]
        U = uhat(H, s)
        r = s["y"] - U.sum(1)
        p = U[:, i] * U[:, j]
        num[(i, j)] = num.get((i, j), 0.0) + float(p @ r)
        den[(i, j)] = den.get((i, j), 0.0) + float(p @ p)
    return {e: num[e] / den[e] for e in num if den[e] > 0}, den


def rank1(gam, K, prior=None, rho=0.0, weights=None, iters=200, restarts=8):
    """γ_ij ≈ s v_i v_j over observed edges: alternating least squares, both signs s, 8 seeded restarts each
    (single-start ALS can stall in a wrong sign pattern)."""
    edges = list(gam)
    if not edges:
        return np.zeros(K), 1.0, np.inf
    wts = weights or {e: 1.0 for e in edges}
    seen = sorted({i for e in edges for i in e})
    best = None
    r0 = np.random.default_rng(0)
    starts = [(s, k) for s in (1.0, -1.0) for k in range(restarts)]
    for s, k in starts:
        v = np.zeros(K)
        v[seen] = np.sqrt(max(np.median(np.abs(list(gam.values()))), 1e-6))
        if k > 0:
            v[seen] *= r0.choice([-1.0, 1.0], len(seen)) * r0.uniform(0.5, 1.5, len(seen))
        if prior is not None and k == 0:
            v[seen] = np.where(np.abs(prior[seen]) > 0, prior[seen], v[seen])
        for _ in range(iters):
            for i in seen:
                nb = [(j if a == i else a, gam[(a, j)], wts[(a, j)]) for (a, j) in edges if i in (a, j)]
                num = sum(w * s * g * v[j] for j, g, w in nb)
                den = sum(w * v[j] ** 2 for j, g, w in nb)
                pv = prior[i] if prior is not None else 0.0
                v[i] = (num + rho * pv) / (den + rho) if den + rho > 0 else v[i]
        loss = sum(wts[e] * (gam[e] - s * v[e[0]] * v[e[1]]) ** 2 for e in edges)
        if best is None or loss < best[2]:
            best = (v.copy(), s, loss)
    return best


def identifiable_pairs(K, edges):
    """Which unseen pairs have a uniquely determined rank-one coefficient given the observed edges."""
    from .signals import is_bipartite
    bip, col = is_bipartite(K, edges)
    comp = {}
    for i in range(K):
        if i in col and i not in comp:
            stack, comp[i] = [i], i
            while stack:
                a = stack.pop()
                for x, y in edges:
                    for p, q in ((x, y), (y, x)):
                        if p == a and q not in comp:
                            comp[q] = i
                            stack.append(q)
    out = {}
    for i, j in pair_idx(K):
        if i not in comp or j not in comp:
            out[(i, j)] = False                       # a component never seen in an interaction
        elif comp[i] != comp[j]:
            out[(i, j)] = False                       # relative sign between components unidentified
        elif bip[i]:
            out[(i, j)] = col[i] != col[j]            # bipartite: only cross-side products identified
        else:
            out[(i, j)] = True
    return out


class CMPModel:
    def __init__(self, H, v, s, mu=0.0, g=None):
        self.H, self.v, self.s, self.mu = H, v, s, mu
        self.g = np.ones(H.shape[0]) if g is None else g

    def parts(self, sc):
        U = uhat(self.H, sc) * self.g
        q = U @ self.v
        pair = 0.5 * (q ** 2 - (U ** 2) @ (self.v ** 2))
        W = U * self.v
        p1, p2, p3 = W.sum(1), (W ** 2).sum(1), (W ** 3).sum(1)
        e3 = (p1 ** 3 - 3 * p1 * p2 + 2 * p3) / 6
        return U.sum(1), pair, e3

    def predict(self, sc):
        a, p, t = self.parts(sc)
        return a + self.s * p + self.mu * t


def m_cmp(dev, ctx, prm=None, unseen="mean"):
    H, K = ctx["H"], ctx["K"]
    gam, den = pair_stats(dev, H, K)
    v, s, loss = rank1(gam, K)
    seen = np.zeros(K, bool)
    for e in gam:
        seen[list(e)] = True
    if seen.any() and unseen == "mean":
        v[~seen] = np.mean(v[seen])               # declared shared-rule default for components never seen paired
    mdl = CMPModel(H, v, s)
    # triple coefficient (only if triple scenes exist)
    tri = [sc for sc in dev if len(sc["active"]) == 3]
    if tri:
        num = den3 = 0.0
        for sc in tri:
            a, p, t = mdl.parts(sc)
            r = sc["y"] - a - s * p
            num += t @ r
            den3 += t @ t
        mdl.mu = num / den3 if den3 > 0 else 0.0
    ident = identifiable_pairs(K, list(gam))
    n = sum(len(sc["y"]) for sc in dev)
    info = dict(params=K + 2, ops=n * 4 + 300 * len(gam) * 4 + n * K * 3, ident=ident, edges=list(gam), v=v.tolist(), s=s, mu=mdl.mu)
    return Model("CMP", mdl.predict, info) if prm != "raw" else mdl


# ---- error-gated physical-style mixing
def mixer_bank(K, M, seed):
    r = np.random.default_rng(seed + 17)
    return np.vstack([np.ones(K), r.normal(size=(max(M - 1, 0), K))])[:M]


def m_pmix(dev, ctx, gate, block=4):
    """A shared medium with quadratic mixer elements. Mixer 0 sees the plain superposition of all modes; the others
    see fixed random couplings (the device, drawn once per world). Each mode also passes its own square-law element.
    Mixers are recruited in blocks while the validation error stays above `gate` (no utility test)."""
    H, K = ctx["H"], ctx["K"]
    M_max = K * (K + 1) // 2
    W = mixer_bank(K, M_max, ctx["seed"])
    fit, val = split(dev)
    check_window(val)

    def F(s, m):
        U = uhat(H, s)
        return U.sum(1), np.c_[U ** 2, (U @ W[:m].T) ** 2, np.ones(len(U))]

    def solve(scs, m):
        A = [F(s, m) for s in scs]
        X = np.concatenate([a[1] for a in A])
        r = np.concatenate([s["y"] - a[0] for s, a in zip(scs, A)])
        return ridge(X, r, 1e-6)

    def vnrmse(m):
        if m == 0:
            return nrmse_pool([uhat(H, s).sum(1) for s in val], [s["y"] for s in val])
        w = solve(fit, m)
        return nrmse_pool([F(s, m)[0] + F(s, m)[1] @ w for s in val], [s["y"] for s in val])
    m, e, evals = 0, vnrmse(0), 1
    if not np.isfinite(e):
        raise ValueError("non-finite validation error")
    while e > gate and m < M_max:
        m = min(m + block, M_max)
        e = vnrmse(m)
        evals += 1
    if m == 0:
        return Model("PMIX", lambda s: uhat(H, s).sum(1), dict(params=0, mixers=0, ops=0, evals=evals))
    w = solve(dev, m)
    n = sum(len(s["y"]) for s in dev)
    return Model("PMIX", lambda s: F(s, m)[0] + F(s, m)[1] @ w,
                 dict(params=w.size, mixers=m, ops=evals * lstsq_ops(n, K + m + 1) + n * m * K, evals=evals, val_nrmse=e))


# ---- adaptive sparse interaction selection (orthogonal matching pursuit, validation stopping)
def omp(Xf, rf, Xv, rv, tol, cap):
    sel, best = [], float(np.mean(rv ** 2))
    evals = 0
    w = np.zeros(0)
    while len(sel) < cap:
        res = rf - (Xf[:, sel] @ w if sel else 0)
        cor = np.abs(Xf.T @ res) / (np.linalg.norm(Xf, axis=0) + 1e-12)
        cor[sel] = -1
        k = int(np.argmax(cor))
        if cor[k] <= 0:
            break
        trial = sel + [k]
        wt = np.linalg.lstsq(Xf[:, trial], rf, rcond=None)[0]
        evals += 1
        mv = float(np.mean((rv - Xv[:, trial] @ wt) ** 2))
        if mv > best * (1 - tol):
            break
        sel, w, best = trial, wt, mv
    return sel, evals


def m_sps(dev, ctx, tol):
    H, K = ctx["H"], ctx["K"]
    fit, val = split(dev)
    check_window(val)

    def D(scs):
        U = [uhat(H, s) for s in scs]
        return np.concatenate([poly_feats(u) for u in U]), np.concatenate([s["y"] - u.sum(1) for s, u in zip(scs, U)])
    Xf, rf = D(fit)
    Xv, rv = D(val)
    sel, evals = omp(Xf, rf, Xv, rv, tol, Xf.shape[1])
    Xa, ra = D(dev)
    w = np.linalg.lstsq(Xa[:, sel], ra, rcond=None)[0] if sel else np.zeros(0)

    def pred(s):
        U = uhat(H, s)
        return U.sum(1) + (poly_feats(U)[:, sel] @ w if sel else 0)
    n = len(ra)
    return Model("SPS", pred, dict(params=len(sel), selected=len(sel), ops=evals * (n * Xa.shape[1] + lstsq_ops(n, len(sel) + 1)), evals=evals))


FIT = dict(ADD=m_add, LIN=m_lin, FNB=m_fnb, POLY=m_poly, POLYRAW=m_polyraw, MNL=m_mnl, CMP=m_cmp, PMIX=m_pmix, SPS=m_sps)
