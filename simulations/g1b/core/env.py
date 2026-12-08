"""Distributed synthetic environment for G1B.

A *deployment* is a network instance plus hidden structure (long-range partner pairs for CF events,
context groups for X events). Deployable architectures never receive the hidden structure; it is used
for generation, for privileged references and for scoring only (the audit side of the boundary).

An *episode* is T blocks of standardized block statistics z[node, t] (noise SD 1) containing:
AR(1) node noise with a regional common mode, single-node nuisances, trigger-like decoys, sensor
dropouts (NaN), and six event types:

  L   local: one node, two blocks, large                 (locally detectable)
  CN  coincidence near: centre + 2 neighbours, one block  (needs 1-hop combination)
  CF  coincidence far: hidden partner pair >= 3 hops      (needs long-range combination)
  P   propagating: a single-node front moving 1 hop / 2 blocks along a random path (needs 1-hop sequences)
  W   weak diffuse offset over a 2-hop ball, long          (needs spatial + temporal integration)
  X   member trigger while its hidden context node is ON  (context-dependent relationship)

Seeds: SeedSequence(base_seed, spawn_key=(split, N, deployment, episode, component)).
"""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from .graph import Net, make_topology

ROOT = Path(__file__).resolve().parents[1]
TYPES = ("L", "CN", "CF", "P", "W", "X")
SPLIT_ID = {"dev": 1, "tune": 2, "eval": 3, "test": 9}


def load(name="base"):
    with open(ROOT / "configs" / f"{name}.toml", "rb") as f:
        return tomllib.load(f)


def deep_update(d, u):
    for k, v in u.items():
        if isinstance(v, dict) and isinstance(d.get(k), dict):
            deep_update(d[k], v)
        else:
            d[k] = v
    return d


def with_overrides(cfg, over):
    return deep_update(copy.deepcopy(cfg), over or {})


def rng(cfg, split, N, dep, ep, comp, salt=0):
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"],
                                                        spawn_key=(SPLIT_ID[split], N, dep, ep, comp, salt)))


# ---------------------------------------------------------------- deployment
class Deployment:
    def __init__(self, cfg, split, N, dep):
        self.cfg, self.split, self.N, self.dep = cfg, split, N, dep
        r = rng(cfg, split, N, dep, 0, 1)
        g = cfg["graph"]
        pos, A = make_topology(r, N, g["kind"], g["mean_degree"])
        self.net = Net(pos, A, g["noise_regions"])
        self.pairs = self._pairs(rng(cfg, split, N, dep, 0, 2))
        self.groups = self._groups(rng(cfg, split, N, dep, 0, 3))
        self.pairs_alt = self._pairs(rng(cfg, split, N, dep, 0, 4))   # used only by the structure-change condition

    def _pairs(self, r):
        c = self.cfg["events"]["CF"]
        H = self.net.H
        n = max(1, int(round(c["pairs_per_node"] * self.N)))
        used, out = set(), []
        for lo in (c["min_hops"], 2):
            cand = [(i, j) for i in range(self.N) for j in range(i + 1, self.N) if lo <= H[i, j] <= c["max_hops"]]
            r.shuffle(cand)
            for i, j in cand:
                if len(out) >= n:
                    break
                if i not in used and j not in used:
                    out.append((i, j))
                    used |= {i, j}
            if len(out) >= n:
                break
        return out

    def _groups(self, r):
        c = self.cfg["events"]["X"]
        H = self.net.H
        n = max(1, int(round(c["groups_per_node"] * self.N)))
        used, out = set(), []
        order = r.permutation(self.N)
        for k in order:
            if len(out) >= n:
                break
            if k in used:
                continue
            for lo in (c["min_hops"], 1):
                mem = [j for j in r.permutation(self.N) if j not in used and j != k and lo <= H[k, j] <= c["max_hops"]]
                if len(mem) >= c["members"]:
                    break
            if len(mem) < 2:
                continue
            mem = [int(x) for x in mem[: c["members"]]]
            out.append((int(k), mem))
            used |= {k, *mem}
        return out

    @property
    def ctx_of(self):
        """Hidden member -> context node map (privileged)."""
        m = {}
        for k, mem in self.groups:
            for j in mem:
                m[j] = k
        return m


# ---------------------------------------------------------------- episode
def _ar1(e, rho):
    return lfilter([np.sqrt(1 - rho * rho)], [1, -rho], e, axis=-1)


def _noise(r, shape, tail):
    if tail == "t3":
        return r.standard_t(3, shape) / np.sqrt(3.0)
    return r.standard_normal(shape)


class Episode:
    """z: (N, T) float with NaN = dropout; events: list of dicts; plus the time-varying network."""

    def __init__(self, dep, ep, cfg=None, cond=None):
        cfg = cfg or dep.cfg
        self.cfg, self.dep, self.ep = cfg, dep, ep
        self.cond = cond or {}
        N, T = dep.N, cfg["protocol"]["T"]
        self.N, self.T = N, T
        net = dep.net
        R = lambda comp: rng(cfg, dep.split, N, dep.dep, ep + 1, comp)  # noqa: E731
        nz = cfg["noise"]
        # ---- noise
        r = R(10)
        e = _ar1(_noise(r, (N, T), nz["tail"]), nz["rho"])
        nreg = int(net.region.max()) + 1
        rho_c = nz["rho_slow"] if nz.get("slow_common") else nz["rho"]
        g = _ar1(_noise(r, (nreg, T), "gauss"), rho_c)
        c = nz["c"]
        z = np.sqrt(1 - c) * e + np.sqrt(c) * g[net.region]
        self.noise_scale = np.ones(T)
        z *= nz["scale"]
        sig = np.zeros((N, T))
        # ---- nuisances and decoys
        r = R(11)
        for key in ("nuisance", "decoy"):
            p = cfg[key]
            m = r.uniform(size=(N, T)) < p["rate"]
            sig[m] += r.uniform(*p["amp"], m.sum())
        self.events = []
        mult = self.cond.get("rate_mult", 1.0)
        ev = cfg["events"]
        # ---- L
        r = R(12)
        for i in range(N):
            for t0 in self._times(r, ev["L"]["rate"] * mult, T - 2):
                a = r.uniform(*ev["L"]["amp"])
                sig[i, t0:t0 + 2] += a
                self._add("L", t0, [i], i, a)
        # ---- CN
        r = R(13)
        for i in range(N):
            nb = net.adj[i]
            if len(nb) < 2:
                continue
            for t0 in self._times(r, ev["CN"]["rate"] * mult, T - 1):
                js = [i] + list(r.choice(nb, 2, replace=False))
                a = r.uniform(*ev["CN"]["amp"], 3)
                sig[js, t0] += a
                self._add("CN", t0, [int(x) for x in js], i, float(a.mean()))
        # ---- CF (pairs may change at T/2 in the structure-change condition)
        r = R(14)
        for half, pairs in self._pair_schedule(dep, T):
            lo, hi = half
            for (i, j) in pairs:
                for t0 in self._times(r, ev["CF"]["rate"] * mult, hi - lo) + lo:
                    a = r.uniform(*ev["CF"]["amp"], 2)
                    sig[[i, j], t0] += a
                    self._add("CF", int(t0), [i, j], i, float(a.mean()), pair=(i, j))
        # ---- P: single-node front moving along a random walk without revisits
        r = R(15)
        sp, ns_ = ev["P"]["speed_blocks_per_hop"], ev["P"]["steps"]
        for i in range(N):
            for t0 in self._times(r, ev["P"]["rate"] * mult, T - sp * ns_ - 1):
                path = [i]
                for _ in range(ns_):
                    nxt = [j for j in net.adj[path[-1]] if j not in path]
                    if not nxt:
                        break
                    path.append(int(r.choice(nxt)))
                if len(path) < 3:
                    continue
                for d, j in enumerate(path):
                    sig[j, t0 + sp * d] += r.uniform(*ev["P"]["amp"])
                self._add("P", t0, path, i, float(np.mean(ev["P"]["amp"])))
        # ---- W
        r = R(16)
        dur = ev["W"]["duration"]
        for i in range(N):
            for t0 in self._times(r, ev["W"]["rate"] * mult, T - dur):
                b = net.ball(i, ev["W"]["hops"])
                sig[b, t0:t0 + dur] += ev["W"]["amp"]
                self._add("W", t0, [int(x) for x in b], i, ev["W"]["amp"])
        # ---- X: context Markov states and member triggers
        r = R(17)
        x = ev["X"]
        self.ctx_state = np.zeros((len(dep.groups), T), bool)
        for gi, (k, mem) in enumerate(dep.groups):
            on, t = r.uniform() < x["mean_on"] / (x["mean_on"] + x["mean_off"]), 0
            while t < T:
                d = int(np.ceil(r.exponential(x["mean_on"] if on else x["mean_off"])))
                self.ctx_state[gi, t:t + d] = on
                t += d
                on = not on
            sig[k, self.ctx_state[gi]] += x["on_level"]
            for j in mem:
                ts = np.flatnonzero(self.ctx_state[gi] & (r.uniform(size=T) < x["rate_on"] * mult))
                for t0 in ts:
                    a = r.uniform(*x["amp"])
                    sig[j, t0] += a
                    self._add("X", int(t0), [j], j, a, ctx=k)
        # ---- condition-specific corruptions
        r = R(18)
        if "drift_frac" in self.cond:  # sensor drift: linear ramp on a fraction of nodes
            nd = max(1, int(round(self.cond["drift_frac"] * N)))
            for i in r.choice(N, nd, replace=False):
                sig[i] += np.linspace(0, self.cond["drift_amp"], T)
        if "common_steps" in self.cond:  # common-mode errors: regional offset steps
            for _ in range(r.poisson(self.cond["common_steps"])):
                reg, t0 = r.integers(nreg), r.integers(0, T - 300)
                sig[net.region == reg, t0:t0 + 300] += self.cond["common_amp"]
        if "noise_after" in self.cond:  # saturation: noise scale changes after tuning (all of the episode)
            z *= self.cond["noise_after"]
        self.z = z + sig
        # ---- dropouts
        r = R(19)
        d = cfg["dropout"]
        self.drop = np.zeros((N, T), bool)
        for i in range(N):
            for t0 in self._times(r, d["rate"], T):
                self.drop[i, t0:t0 + int(r.exponential(d["mean_len"])) + 1] = True
        # ---- network epochs: (t_start, Net, failed node set)
        self.failed = np.zeros((N, T), bool)
        self.epochs = self._epochs(R(20))
        self.drop |= self.failed
        self.z[self.drop] = np.nan
        self.events.sort(key=lambda e: e["t0"])
        self._observability()

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _times(r, rate, T):
        if T <= 0:
            return np.zeros(0, int)
        return np.flatnonzero(r.uniform(size=int(T)) < rate)

    def _add(self, typ, t0, nodes, loc, amp, **kw):
        self.events.append(dict(type=typ, t0=int(t0), nodes=list(nodes), loc=int(loc), amp=float(amp), **kw))

    def _pair_schedule(self, dep, T):
        if self.cond.get("structure_change"):
            return [((0, T // 2), dep.pairs), ((T // 2, T), dep.pairs_alt)]
        return [((0, T), dep.pairs)]

    def _epochs(self, r):
        from .graph import Net
        net = self.dep.net
        N, T = self.N, self.T
        eps = [(0, net, frozenset())]
        A = net.A.copy()
        if "link_fail" in self.cond:  # remove a fraction of links for the whole episode (keep connectivity)
            E = np.argwhere(np.triu(A))
            r.shuffle(E)
            kill = int(round(self.cond["link_fail"] * len(E)))
            for (i, j) in E:
                if kill <= 0:
                    break
                A2 = A.copy()
                A2[i, j] = A2[j, i] = False
                from .graph import hop_matrix
                if (hop_matrix(A2) < 10**6).all():
                    A, kill = A2, kill - 1
            eps = [(0, Net(net.pos, A, 4 if net.region.max() > 0 else 1), frozenset())]
        if "node_fail" in self.cond:
            t_f = int(self.cond.get("fail_at", T // 3))
            nf = max(1, int(round(self.cond["node_fail"] * N)))
            if self.cond.get("fail_nodes") is not None:
                dead = list(self.cond["fail_nodes"])
            else:
                cand = [i for i in range(N) if i != net.sink]
                dead = list(r.choice(cand, nf, replace=False))
            self.failed[dead, t_f:] = True
            base = eps[0][1]
            broken = _NetView(base, dead)               # old routes, dead relays drop traffic
            A2 = base.A.copy()
            A2[dead, :] = False
            A2[:, dead] = False
            rep = Net(base.pos, A2, 4 if base.region.max() > 0 else 1)
            rep.sink = base.sink
            eps = [eps[0], (t_f, broken, frozenset(dead)),
                   (t_f + self.cfg["comm"]["route_repair"], rep, frozenset(dead))]
            if t_f == 0:
                eps = [(0, rep, frozenset(dead))]
            self.dead = dead
        if "partition" in self.cond:
            t1, t2 = T // 3, 2 * T // 3
            base = eps[0][1]
            A2 = base.A.copy()
            side = base.pos[:, 0] > 0.5
            A2[np.ix_(side, ~side)] = False
            A2[np.ix_(~side, side)] = False
            cut = Net(base.pos, A2, 4 if base.region.max() > 0 else 1)
            cut.sink = base.sink
            eps = [eps[0], (t1, cut, frozenset()), (t2, base, frozenset())]
        return eps

    def epoch_index(self):
        idx = np.zeros(self.T, int)
        for k, (t0, _, _) in enumerate(self.epochs):
            idx[t0:] = k
        return idx

    def _observability(self):
        """Mark events whose required observations are missing (dropout / failure): information absent."""
        ctx_of = self.dep.ctx_of
        Kc = self.cfg["detect"]["Kc"]
        for e in self.events:
            t0, ns = e["t0"], e["nodes"]
            ok = ~self.drop[ns, min(t0, self.T - 1)]
            if e["type"] == "L":
                obs = bool(ok.all()) and not self.drop[ns[0], min(t0 + 1, self.T - 1)]
            elif e["type"] == "CN":
                obs = ok.sum() >= 2
            elif e["type"] == "CF":
                obs = bool(ok.all())
            elif e["type"] == "P":
                sp = self.cfg["events"]["P"]["speed_blocks_per_hop"]
                seen = [not self.drop[j, min(t0 + sp * d, self.T - 1)] for d, j in enumerate(ns)]
                obs = any(all(seen[d:d + 3]) for d in range(len(seen) - 2))
            elif e["type"] == "W":
                seg = self.drop[ns, t0:t0 + self.cfg["events"]["W"]["duration"]]
                obs = seg.mean() < 0.5
            else:  # X: trigger node observed and context node observed in the window that defines its state
                k = ctx_of[ns[0]]
                obs = bool(ok.all()) and not self.drop[k, max(0, t0 - Kc):t0 + 1].any()
            e["observed"] = bool(obs)


class _NetView:
    """Network during route repair: old routes, but paths through dead nodes are broken."""

    def __init__(self, base, dead):
        self.__dict__.update({k: v for k, v in base.__dict__.items()})
        self.dead = set(int(d) for d in dead)
        N = base.N
        self.broken = np.zeros((N, N), bool)
        for s in range(N):
            for t in range(N):
                p = base.paths[s][t]
                if s in self.dead or t in self.dead or (p and any(v in self.dead for v in p[:-1])):
                    self.broken[s, t] = True
        self.ball = base.ball
        self.ring = base.ring
        self.flood_cost = base.flood_cost
        self.flood_receivers = base.flood_receivers
        self.hops_to_sink = base.hops_to_sink


def episodes(cfg, split, N, dep_ids, ep_ids, cond=None):
    for d in dep_ids:
        D = Deployment(cfg, split, N, d)
        for e in ep_ids:
            yield D, Episode(D, e, cfg, cond)
