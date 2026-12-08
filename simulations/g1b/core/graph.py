"""Network instances: topology, hop distances, shortest-path routing to a sink, noise regions, clusters.

Routing is a conventional shortest-path layer shared by every architecture (it is not part of any
architecture's adaptive mechanism). Multi-hop unicast between u and v costs hops(u, v) transmissions.
"""

from __future__ import annotations

from collections import deque

import numpy as np


def _connected(adj):
    N = len(adj)
    seen = {0}
    q = deque([0])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                q.append(v)
    return len(seen) == N


def _adj_from_A(A):
    return [list(np.flatnonzero(A[i])) for i in range(len(A))]


def make_topology(rng, N, kind="geometric", mean_degree=6.0):
    """Returns positions (N, 2) in the unit square and a symmetric boolean adjacency matrix."""
    for _ in range(500):
        if kind == "geometric":
            pos = rng.uniform(0, 1, (N, 2))
            D = np.linalg.norm(pos[:, None] - pos[None], axis=-1)
            r = np.sqrt(mean_degree / (np.pi * N)) * 1.15
            A = (D < r) & ~np.eye(N, dtype=bool)
        elif kind == "grid":
            w = int(np.ceil(np.sqrt(N)))
            ij = np.array([(k // w, k % w) for k in range(N)], float)
            pos = (ij + 0.5) / w + rng.normal(0, 0.01, (N, 2))
            D = np.abs(ij[:, None] - ij[None]).sum(-1)
            A = D == 1
        elif kind == "smallworld":  # Watts-Strogatz ring with k = mean_degree, rewiring 0.1
            k = int(round(mean_degree / 2))
            ang = 2 * np.pi * np.arange(N) / N
            pos = 0.5 + 0.45 * np.c_[np.cos(ang), np.sin(ang)]
            A = np.zeros((N, N), bool)
            for i in range(N):
                for d in range(1, k + 1):
                    j = (i + d) % N
                    if rng.uniform() < 0.1:
                        cand = [x for x in range(N) if x != i and not A[i, x]]
                        j = rng.choice(cand)
                    A[i, j] = A[j, i] = True
        else:
            raise ValueError(kind)
        if _connected(_adj_from_A(A)):
            return pos, A
    raise RuntimeError("no connected topology")


def hop_matrix(A):
    """All-pairs hop distances (BFS); unreachable = large."""
    N = len(A)
    adj = _adj_from_A(A)
    H = np.full((N, N), 10**6, int)
    for s in range(N):
        H[s, s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if H[s, v] > H[s, u] + 1:
                    H[s, v] = H[s, u] + 1
                    q.append(v)
    return H


def next_hop_paths(A):
    """paths[s][t] = list of nodes on one shortest path from s to t (excluding s, including t)."""
    N = len(A)
    adj = _adj_from_A(A)
    paths = [[None] * N for _ in range(N)]
    for s in range(N):
        par = {s: None}
        q = deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in par:
                    par[v] = u
                    q.append(v)
        for t in range(N):
            if t == s:
                paths[s][t] = []
            elif t in par:
                p, x = [], t
                while x != s:
                    p.append(x)
                    x = par[x]
                paths[s][t] = p[::-1]
    return paths


def kmeans_clusters(rng, pos, k, iters=30):
    N = len(pos)
    k = max(1, min(k, N))
    c = pos[rng.choice(N, k, replace=False)]
    for _ in range(iters):
        lab = np.argmin(((pos[:, None] - c[None]) ** 2).sum(-1), 1)
        for j in range(k):
            if np.any(lab == j):
                c[j] = pos[lab == j].mean(0)
    return np.argmin(((pos[:, None] - c[None]) ** 2).sum(-1), 1)


class Net:
    """A deployment's network: topology + derived routing/locality structures."""

    def __init__(self, pos, A, n_regions=4):
        self.pos, self.A = pos, A.copy()
        self.N = len(A)
        self.refresh()
        # noise regions: spatial quadrants (or fewer for small N)
        q = (pos[:, 0] > 0.5).astype(int) + 2 * (pos[:, 1] > 0.5).astype(int)
        self.region = q if n_regions == 4 else np.zeros(self.N, int)

    def refresh(self):
        self.adj = _adj_from_A(self.A)
        self.H = hop_matrix(self.A)
        self.paths = next_hop_paths(self.A)
        cen = np.argmin(np.linalg.norm(self.pos - 0.5, axis=1))
        reach = (self.H < 10**6).sum(1)
        self.sink = int(cen)
        self.deg = self.A.sum(1)
        self.maxdeg = int(self.deg.max())
        nb = np.full((self.N, max(1, self.maxdeg)), -1, int)
        for i, a in enumerate(self.adj):
            nb[i, :len(a)] = a
        self.nbr = nb
        self.reach = reach

    def ball(self, i, h):
        return np.flatnonzero(self.H[i] <= h)

    def ring(self, i, d):
        return np.flatnonzero(self.H[i] == d)

    def flood_cost(self, i, ttl):
        """Transmissions for a TTL-limited flood from i: every node within ttl-1 hops rebroadcasts once."""
        return int((self.H[i] <= ttl - 1).sum())

    def flood_receivers(self, i, ttl):
        return np.flatnonzero((self.H[i] <= ttl) & (self.H[i] > 0))

    def hops_to_sink(self):
        return self.H[:, self.sink].astype(float)

    def betweenness_load(self, dest=None):
        """Number of shortest paths (all sources -> dest, or all pairs) passing through each node as a relay."""
        load = np.zeros(self.N)
        dests = [dest] if dest is not None else range(self.N)
        for t in dests:
            for s in range(self.N):
                p = self.paths[s][t]
                if p:
                    for v in p[:-1]:
                        load[v] += 1
        return load
