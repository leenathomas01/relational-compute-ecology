"""Component modes, their relationships, interaction rules and scenes (G1E).

A *component* k is an oscillatory mode s_k(t) = a_k(t) cos(2π f_k t + φ_k) with a slowly varying envelope a_k.
Its *relationship* (the capability acquired from that component alone) is a causal FIR h_k: u_k = h_k * s_k.
Observations are x_k = g_k s_k + sensor noise on every channel. The target composes the active components:

  add     y = Σ u_k
  pair    y = Σ u_k + Σ_{i<j} Γ_ij u_i u_j            Γ = λ c cᵀ (rank one; c = 1 gives one shared λ) or explicit G
  triple  pair + μ Σ_{i<j<k} c_i c_j c_k u_i u_j u_k
  sq      Σ u_k + Σ_{i<j} Γ_ij u_i u_j (u_i + u_j)    (an unfamiliar, degree-3 rule; used only as a stress test)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np
from scipy.signal import lfilter


@dataclass
class World:
    K: int
    f: np.ndarray
    h: np.ndarray
    c: np.ndarray
    lam: float
    rule: str = "pair"
    mu: float = 0.0
    G: np.ndarray | None = None
    sx: float = 0.01
    sy: float = 0.05
    amp: tuple = (0.5, 1.5)
    T: int = 512
    seed: int = 0
    extra: dict = field(default_factory=dict)

    @property
    def L(self):
        return self.h.shape[1]

    def gamma(self):
        g = np.array(self.G, float) if self.G is not None else self.lam * np.outer(self.c, self.c)
        np.fill_diagonal(g, 0.0)
        return g


def unit_fir(rng, f, L):
    h = rng.normal(size=L)
    H = np.sum(h * np.exp(-2j * np.pi * f * np.arange(L)))
    return h / abs(H)


def make_world(rng, cfg, K, rule="pair", cmode="ones", lam=None, mu=0.0, G=None):
    s = cfg["signal"]
    f = rng.uniform(*s["fband"], K)
    h = np.stack([unit_fir(rng, fk, s["L"]) for fk in f])
    if cmode == "ones":
        c = np.ones(K)
    else:
        c = rng.choice([-1.0, 1.0], K) * rng.uniform(*cfg["B"]["c"], K)
    if lam is None:
        lam = float(rng.choice([-1.0, 1.0]) * rng.uniform(*cfg["B"]["lam"]))
    return World(K=K, f=f, h=h, c=c, lam=lam, rule=rule, mu=mu, G=G, sx=s["sx"], sy=s["sy"], amp=tuple(s["amp"]),
                 T=s["T"], seed=int(rng.integers(2**31)))


def target(w: World, u, active, rule=None):
    rule = rule or w.rule
    act = list(active)
    y = u[:, act].sum(1) if act else np.zeros(len(u))
    if rule == "add":
        return y
    G = w.gamma()
    for i, j in combinations(sorted(act), 2):
        if rule == "sq":
            y = y + G[i, j] * u[:, i] * u[:, j] * (u[:, i] + u[:, j])
        else:
            y = y + G[i, j] * u[:, i] * u[:, j]
    if rule == "triple":
        for i, j, k in combinations(sorted(act), 3):
            y = y + w.mu * w.c[i] * w.c[j] * w.c[k] * u[:, i] * u[:, j] * u[:, k]
    return y


def envelope(rng, T, speed=1.0):
    t = np.arange(T)
    fe = rng.uniform(0.001, 0.006, 3) * speed
    pe = rng.uniform(0, 2 * np.pi, 3)
    return 1.0 + 0.5 * np.mean(np.sin(2 * np.pi * fe[:, None] * t + pe[:, None]), 0)


def scene(w: World, active, rng, amp=1.0, fscale=1.0, env_speed=1.0, gain=None, sx=None, rule=None, h=None, T=None):
    """Return a scene dict. `x` keeps the L-1 warm-up samples so causal lags can be formed; every other array is
    aligned to x[L-1:]."""
    T = T or w.T
    t = np.arange(T)
    s = np.zeros((T, w.K))
    for k in active:
        A = rng.uniform(*w.amp) * amp
        s[:, k] = A * envelope(rng, T, env_speed) * np.cos(2 * np.pi * w.f[k] * fscale * t + rng.uniform(0, 2 * np.pi))
    g = np.ones(w.K) if gain is None else np.asarray(gain)
    x = s * g + (w.sx if sx is None else sx) * rng.normal(size=(T, w.K))
    hh = w.h if h is None else h
    u = np.zeros_like(s)
    for k in active:
        u[:, k] = lfilter(hh[k], 1.0, s[:, k])
    o = w.L - 1
    u = u[o:]
    yc = target(w, u, active, rule)
    y = yc + w.sy * rng.normal(size=len(yc))
    return dict(x=x, s=s[o:], u=u, y=y, yc=yc, active=tuple(sorted(active)), L=w.L)


def lags(x, L):
    """(T, ...) -> (T-L+1, L, ...) with column l = x[t-l]."""
    T = x.shape[0]
    return np.stack([x[L - 1 - l: T - l] for l in range(L)], axis=1)


def all_pairs(K):
    return list(combinations(range(K), 2))


def is_bipartite(K, edges):
    """Per connected component of the graph (nodes that appear in edges): True if bipartite."""
    adj = {i: [] for i in range(K)}
    for i, j in edges:
        adj[i].append(j)
        adj[j].append(i)
    col, out = {}, {}
    for s0 in range(K):
        if s0 in col or not adj[s0]:
            continue
        col[s0], stack, nodes, bip = 0, [s0], [], True
        while stack:
            a = stack.pop()
            nodes.append(a)
            for b in adj[a]:
                if b not in col:
                    col[b] = 1 - col[a]
                    stack.append(b)
                elif col[b] == col[a]:
                    bip = False
        for n in nodes:
            out[n] = bip
    return out, col


def tree_plus(rng, nodes, n_extra):
    """Random spanning tree on `nodes` plus n_extra random extra edges; re-drawn until non-bipartite."""
    nodes = list(nodes)
    for _ in range(1000):
        perm = list(rng.permutation(nodes))
        edges = set()
        for a in range(1, len(perm)):
            b = perm[int(rng.integers(0, a))]
            edges.add(tuple(sorted((perm[a], b))))
        rest = [p for p in combinations(sorted(nodes), 2) if p not in edges]
        for k in rng.choice(len(rest), n_extra, replace=False):
            edges.add(rest[k])
        bip, _ = is_bipartite(max(nodes) + 1, edges)
        if not any(bip[n] for n in nodes):
            return sorted(edges)
    raise RuntimeError("no non-bipartite graph found")


def bipartite_graph(rng, A, B, n_edges):
    for _ in range(1000):
        cand = [(min(a, b), max(a, b)) for a in A for b in B]
        idx = rng.choice(len(cand), n_edges, replace=False)
        edges = sorted(cand[k] for k in idx)
        # connected?
        _, col = is_bipartite(max(A + B) + 1, edges)
        if all(n in col for n in A + B):
            seen, stack = {edges[0][0]}, [edges[0][0]]
            while stack:
                a = stack.pop()
                for i, j in edges:
                    for p, q in ((i, j), (j, i)):
                        if p == a and q not in seen:
                            seen.add(q)
                            stack.append(q)
            if len(seen) == len(A + B):
                return edges
    raise RuntimeError
