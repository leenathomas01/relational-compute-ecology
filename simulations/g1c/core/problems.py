"""Problem instances, the Ising / Max-Cut encoding, exact enumeration and decoding.

Discrete problem (what is being solved)
    Ising:   H(s) = sum_{i<j} J_ij s_i s_j = 1/2 s'Js,  s in {-1, +1}^n.   Minimize.
    Max-Cut: with non-negative weights w = J, cut(s) = (sum_{i<j} w_ij - H(s)) / 2.  Maximizing the cut is
             minimizing H. (Only the reg3 family is a Max-Cut instance proper; sk and torus are +/-J spin glasses.)

Continuous physical objective (what the dynamics see)
    E_K(theta) = 1/2 sum_ij J_ij cos(theta_i - theta_j) - (K/2) sum_i cos(2 theta_i)
    The XY part (K = 0) is a relaxation: restricting theta to {0, pi} gives exactly H(s) with s = cos theta, so
    min E_0 <= min H (the relaxation gap is min H - min E_0 >= 0). The second-harmonic term (SHIL) penalizes
    phases away from {0, pi}; it does not change H at binary points (it adds the constant -K n / 2).

Decoding: s_i = sign(cos theta_i) (O(n)); for XY states without SHIL, rotation-aware rounding tries the n + 1
distinct cut directions (O(n^2) sign evaluations + energy evaluations), as in rank-2 rounding.

A low continuous energy is not assumed to mean a correct discrete solution: decoded states are always
re-evaluated with H and compared with exhaustive enumeration (n <= 20) or labelled best-known values.
"""

from __future__ import annotations

import numpy as np

FAMILIES = ("sk", "reg3", "torus")
FAMILIES_ALL = FAMILIES + ("gauss",)   # gauss: SK with Gaussian couplings (used where precision matters, E)
TORUS = {12: (3, 4), 16: (4, 4), 20: (4, 5), 32: (4, 8), 48: (6, 8), 64: (8, 8)}
SPLIT = {"tune": 1, "eval": 2, "test": 9, "dseq": 3, "scale": 4}


def rng(cfg, split, fam, n, idx, comp=0):
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"],
                                                        spawn_key=(SPLIT[split], FAMILIES_ALL.index(fam), n, idx, comp)))


def regular3(r, n):
    for _ in range(1000):
        stubs = np.repeat(np.arange(n), 3)
        r.shuffle(stubs)
        pairs = stubs.reshape(-1, 2)
        if np.any(pairs[:, 0] == pairs[:, 1]):
            continue
        key = set()
        ok = True
        for a, b in pairs:
            k = (min(a, b), max(a, b))
            if k in key:
                ok = False
                break
            key.add(k)
        if ok:
            A = np.zeros((n, n))
            for a, b in key:
                A[a, b] = A[b, a] = 1
            return A
    raise RuntimeError("no simple 3-regular graph")


def raw_couplings(fam, n, r):
    if fam == "sk":
        J = np.triu(r.choice([-1.0, 1.0], (n, n)), 1)
        return J + J.T
    if fam == "gauss":
        J = np.triu(r.standard_normal((n, n)), 1)
        return J + J.T
    if fam == "reg3":
        return regular3(r, n)  # antiferromagnetic = unweighted Max-Cut
    if fam == "torus":
        a, b = TORUS[n]
        J = np.zeros((n, n))
        idx = lambda i, j: (i % a) * b + (j % b)  # noqa: E731
        for i in range(a):
            for j in range(b):
                for (di, dj) in ((1, 0), (0, 1)):
                    u, v = idx(i, j), idx(i + di, j + dj)
                    if u != v and J[u, v] == 0:
                        J[u, v] = J[v, u] = r.choice([-1.0, 1.0])
        return J
    raise ValueError(fam)


class Instance:
    def __init__(self, fam, n, J_raw, A_raw, name=""):
        self.fam, self.n, self.name = fam, n, name
        self.J_raw = J_raw
        self.scale = float(np.abs(J_raw).sum(1).max())
        self.J = J_raw / self.scale                 # normalized symmetric coupling S
        self.A = A_raw / self.scale                 # antisymmetric exploration coupling on the same support
        self.edges = int((np.triu(J_raw) != 0).sum())
        self.deg = (J_raw != 0).sum(1)
        self.E_star = None
        self.ground = None
        self.best_known = False

    def H(self, s):
        """Ising energy in raw units; s: (..., n) of +/-1."""
        s = np.asarray(s, float)
        return 0.5 * np.einsum("...i,ij,...j->...", s, self.J_raw, s)

    def cut(self, s):
        w = np.triu(self.J_raw).sum()
        return (w - self.H(s)) / 2


def antisym(J_raw, r):
    sgn = np.triu(r.choice([-1.0, 1.0], J_raw.shape), 1)
    A = sgn * np.abs(np.triu(J_raw, 1))
    return A - A.T


def make(cfg, split, fam, n, idx, solve=True):
    r = rng(cfg, split, fam, n, idx)
    J = raw_couplings(fam, n, r)
    A = antisym(J, rng(cfg, split, fam, n, idx, 1))
    inst = Instance(fam, n, J, A, f"{split}-{fam}-{n}-{idx}")
    if solve and n <= 22:
        exact(inst)
    return inst


def exact(inst, chunk=1 << 16, keep=256):
    """Exhaustive enumeration with s_{n-1} = +1 fixed (global flip symmetry)."""
    n = inst.n
    m = n - 1
    best = np.inf
    gs = []
    J = inst.J_raw
    for start in range(0, 1 << m, chunk):
        k = np.arange(start, min(start + chunk, 1 << m))
        bits = ((k[:, None] >> np.arange(m)) & 1).astype(np.int8)
        S = np.empty((len(k), n))
        S[:, :m] = 1 - 2 * bits
        S[:, m] = 1
        E = 0.5 * np.einsum("ki,ij,kj->k", S, J, S)
        e = E.min()
        if e < best - 1e-9:
            best = e
            gs = [S[i].copy() for i in np.flatnonzero(E <= e + 1e-9)[:keep]]
        elif e <= best + 1e-9 and len(gs) < keep:
            gs += [S[i].copy() for i in np.flatnonzero(E <= best + 1e-9)[: keep - len(gs)]]
    inst.E_star = float(best)
    inst.ground = np.array(gs)
    return inst


def decode(theta):
    return np.where(np.cos(theta) >= 0, 1.0, -1.0)


def round_xy(theta, inst):
    """Rotation-aware rounding of an XY state: best over every distinct half-plane cut.

    s_i(alpha) = sign(cos(theta_i - alpha)) changes sign at alpha = theta_i + pi/2 (mod pi); alpha and
    alpha + pi give globally flipped partitions (equal H). With k distinct boundaries on [0, pi) there are k
    distinct partitions up to global flip, one per arc between consecutive boundaries; one candidate is taken at
    the midpoint of every arc (including the wrap-around arc). Corrected 2026-12-09 (G1C erratum; the original
    enumeration, kept as round_xy_superseded, tested alpha = theta_i and could miss partitions).
    Returns (s, H(s), operations) where operations counts sign evaluations and energy-term evaluations."""
    b = np.sort(np.mod(np.asarray(theta, float) + np.pi / 2, np.pi))
    keep = np.r_[True, np.diff(b) > 1e-12]
    b = b[keep]
    if len(b) > 1 and (b[0] + np.pi - b[-1]) <= 1e-12:  # boundaries at 0 and pi coincide modulo pi
        b = b[:-1]
    nxt = np.r_[b[1:], b[0] + np.pi]
    cand = np.mod((b + nxt) / 2, np.pi)
    best, bs = np.inf, None
    for c in cand:
        s = np.where(np.cos(theta - c) >= 0, 1.0, -1.0)
        e = inst.H(s)
        if e < best:
            best, bs = e, s
    return bs, float(best), len(cand) * (inst.n + inst.edges)


def round_xy_superseded(theta, inst):
    """ORIGINAL G1C implementation (defective: candidates at theta_i mod pi, not between boundaries
    theta_i + pi/2 mod pi; misses partitions when phases cluster). Kept only to reproduce superseded results."""
    th = np.mod(theta, np.pi)
    cand = np.concatenate([[0.0], np.sort(th) + 1e-9])
    best, bs = np.inf, None
    for c in cand:
        s = np.where(np.cos(theta - c) >= 0, 1.0, -1.0)
        e = inst.H(s)
        if e < best:
            best, bs = e, s
    return bs, float(best), len(cand) * (inst.n + inst.edges)


def overlap(s, ground):
    """max |<s, g>| / n over listed ground states (global flip handled by the absolute value)."""
    return float(np.abs(ground @ s).max() / len(s))


def continuous_energy(theta, J, K=0.0):
    """E_K for normalized couplings J (theta: (..., n))."""
    c, s = np.cos(theta), np.sin(theta)
    xy = 0.5 * (np.einsum("...i,ij,...j->...", c, J, c) + np.einsum("...i,ij,...j->...", s, J, s))
    return xy - 0.5 * K * np.cos(2 * theta).sum(-1)
