"""Coordination architectures, privileged references and their resource ledgers.

Every architecture uses the same node front end (`signals.Front`), the same score definitions and the
same alarm rule; they differ only in *where* scores are computed (the decider of a location) and in
*which* data reach that decider, when, and at what communication cost.

Deployable
  CC     centralized continuous: every node's block value to the sink every block (tree collection)
  CET    centralized event-triggered: exceedances, send-on-delta level means and context-state changes to the sink
  FLN    fixed local processing: each node decides for itself from its own data + 1-hop broadcasts
  DMP    conventional message passing: FLN with TTL-h flooding of the same messages
  HIER   fixed two-level hierarchy: cluster heads decide local types; heads forward isolated exceedances
         and context states to the sink, which decides long-range types
  CDIR   centrally planned links (directory at the sink, periodic survey and re-planning) on top of FLN
  ADAPT  locally adaptive links (see adapt.py) on top of FLN
Diagnostic (labelled; not deployable)
  REF_S  full information, zero latency, true hidden structure (privileged)
  REF_L  full information, zero latency, structure learned centrally from development data
  LOCAL0 no communication at all: own data only (context-blind triggers)

Score definitions (location i, block t; `own`, neighbour and remote values are the transient stream as
visible at the decider; exceedance messages carry only values > theta_s):
  L   min(own(t), own(t-1))
  CN  3 min(own(t), m2(t))      with m2 = mean of the two largest neighbour values
  P   3 min(max_nbr(t-4), own(t-2), max_nbr(t))  (a front entering and leaving node i)
  CF  2 min(own(t), partner(t)) for a learned pair / active link
  (coincidence scores clip every value at `cap` and take the minimum, so every part must be present)
  W  sqrt(n) x trimmed mean of visible level means in the W ball (n >= 3)
  X   own(t) while the learned context source's state is ON (own(t) <= x_band)
"""

from __future__ import annotations

import numpy as np

from .adapt import AdaptState, Directory
from .env import TYPES
from .graph import kmeans_clusters
from .ledger import Ledger
from .signals import Front
from .structure import ctx_stats, learn_ctx, learn_pairs, pair_stats

ARCHS = ("CC", "CET", "FLN", "DMP", "HIER", "CDIR", "ADAPT")
REFS = ("REF_S", "REF_L", "LOCAL0")
INF = float("inf")


def settings(name, cfg):
    a = cfg["arch"]
    th = a["theta_s"]
    if name in ("CC",) + REFS:
        return [dict(theta_s=th[0])]
    if name in ("CET", "FLN", "CDIR"):
        return [dict(theta_s=t) for t in th]
    if name == "DMP":
        return [dict(theta_s=t, h=h) for t in th for h in a["dmp_h"]]
    if name == "HIER":
        return [dict(theta_s=t, k=k) for t in th for k in a["hier_clusters"]]
    if name == "ADAPT":
        return [dict(theta_s=t, eps=e, h=h) for t in th for e in a["adapt_eps"] for h in a["adapt_h"]]
    raise ValueError(name)


def _reach(net):
    """R[u, j]: data from j can reach u."""
    if hasattr(net, "broken"):
        return ~net.broken.T & (net.H.T < 10**6)
    return net.H.T < 10**6


def _top2(v):
    if v.shape[0] == 0:
        return np.zeros(v.shape[1])
    if v.shape[0] == 1:
        return v[0]
    p = np.partition(v, -2, axis=0)
    return p[-1] + p[-2]


def _trimmed(vals):
    """vals: (n, T) with NaN = invisible. sqrt(n) x mean after dropping max (n >= 3) and min (n >= 5)."""
    n = (~np.isnan(vals)).sum(0)
    x = np.where(np.isnan(vals), 0.0, vals)
    s = x.sum(0)
    hi = np.where(np.isnan(vals), -np.inf, vals).max(0)
    lo = np.where(np.isnan(vals), np.inf, vals).min(0)
    s = s - np.where(n >= 3, hi, 0) - np.where(n >= 5, lo, 0)
    m = n - (n >= 3) - (n >= 5)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(n >= 3, s / np.maximum(m, 1) * np.sqrt(np.maximum(m, 1)), 0.0)
    return np.nan_to_num(out)


class Vis:
    """Delivery model for one episode: epochs, reachability, delays, optional loss and budgets."""

    def __init__(self, ep, cfg, seed=0):
        self.ep, self.cfg = ep, cfg
        self.N, self.T = ep.N, ep.T
        self.idx = ep.epoch_index()
        self.nets = [n for _, n, _ in ep.epochs]
        self.R = np.stack([_reach(n) for n in self.nets])
        self.Adj = np.stack([n.A for n in self.nets])
        self.Hs = np.stack([np.minimum(n.H, 10**6) for n in self.nets]).astype(float)
        self.H0 = self.nets[0].H
        self.sink = self.nets[0].sink
        self.lat = cfg["comm"]["latency"]
        self.U = np.random.default_rng(seed).uniform(size=(self.N, self.T))
        self.surv_r = None
        self.surv_b = None
        self.keep = None

    def routed(self, u, j):
        ok = self.R[self.idx, u, j]
        if self.surv_r is not None:
            ok = ok & (self.U[j] < self.surv_r[u, j])
        if self.keep is not None:
            ok = ok & self.keep[j]
        return ok

    def bcast(self, u, j):
        ok = self.Adj[self.idx, j, u]
        if self.surv_b is not None:
            ok = ok & (self.U[j] < self.surv_b[j])
        if self.keep is not None:
            ok = ok & self.keep[j]
        return ok

    def arrival(self, dec, dd):
        """Function (i, t) -> arrival block at the sink of an alarm decided at dec[i] at t."""
        def f(i, t):
            e = self.idx[min(t, self.T - 1)]
            u = dec[i]
            if not self.R[e, self.sink, u]:
                return INF
            return t + dd[i] + self.Hs[e, u, self.sink] * self.lat
        return f

    def set_loss(self, tx_node):
        """Bandwidth (values per node per block, payload + metadata): Poisson arrivals with the node's mean
        load; the fraction above capacity is lost. Link and adaptation traffic of ADAPT/CDIR is not included
        in the load (it is small relative to the base exchange; an approximation in their favour)."""
        B = self.cfg["comm"]["bandwidth"]
        if not B:
            return
        lam = np.maximum(tx_node / self.T, 1e-9)
        from scipy.stats import poisson
        k = np.arange(0, int(lam.max() * 4 + 4 * np.sqrt(lam.max()) + B + 5))
        loss = np.array([(np.clip(k - B, 0, None) * poisson.pmf(k, l)).sum() / l for l in lam])
        keep = 1 - loss
        net = self.nets[0]
        self.surv_b = keep
        S = np.ones((self.N, self.N))
        for j in range(self.N):
            for u in range(self.N):
                p = net.paths[j][u]
                if p is not None:
                    S[u, j] = keep[j] * np.prod([keep[v] for v in p[:-1]]) if p else 1.0
        self.surv_r = S

    def set_budget(self, orig):
        """Originated-message budget per node per 100 blocks (resource starvation)."""
        b = self.cfg["comm"]["budget"]
        if not b:
            return
        keep = np.ones_like(orig, bool)
        for w0 in range(0, self.T, 100):
            seg = orig[:, w0:w0 + 100]
            c = np.cumsum(seg, 1)
            keep[:, w0:w0 + 100] = c <= b
        self.keep = keep


# ======================================================================== views
class View:
    name = "?"
    central = False
    hW = 2

    def __init__(self, ep, fr, vis, struct, prm, cfg):
        self.ep, self.fr, self.vis, self.st, self.prm, self.cfg = ep, fr, vis, struct, prm, cfg
        self.net = ep.dep.net
        self.N, self.T = ep.N, ep.T

    # --- to override
    def dec(self, i, typ):
        return i

    def own(self, i, typ):
        return self.fr.Zf[i]

    def nbv(self, i, typ):
        nb = self.net.adj[i]
        return np.stack([self.fr.Zc[j] * self.vis.bcast(i, j) for j in nb]) if nb else np.zeros((0, self.T))

    def remote(self, i, j, typ):
        return self.fr.Zc[j] * self.vis.routed(self.dec(i, typ), j)

    def state(self, i, k):
        return self.fr.S[k] & self.vis.routed(self.dec(i, "X"), k)

    def ball(self, i):
        return self.net.ball(i, self.hW)

    def kmeans(self, i):
        b = self.ball(i)
        u = self.dec(i, "W")
        return np.stack([np.where(self.vis.routed(u, j), self.fr.mh[j], np.nan) for j in b])

    def pair_terms(self):
        """List of (location, partner, active mask over T or None)."""
        return [(a, b, None) for a, b in self.st.get("pairs", [])]

    def ctx_terms(self):
        return [(i, k, None) for i, k in self.st.get("ctx", {}).items()]

    def data_delay(self, i, typ):
        srcs = {"L": [i], "CN": [i, *self.net.adj[i]], "P": [i, *self.net.adj[i]], "W": list(self.ball(i)),
                "CF": [i], "X": [i]}[typ]
        u = self.dec(i, typ)
        return max(self.vis.H0[j, u] for j in srcs) * self.vis.lat

    # --- common score computation
    def scores(self):
        N, T = self.N, self.T
        out = {}
        for typ in TYPES:
            out[typ] = np.zeros((N, T), np.float32)
        cap = self.cfg["detect"]["cap"]
        for i in range(N):
            o = self.own(i, "L")
            s = np.minimum(o, np.r_[0.0, o[:-1]])
            out["L"][i] = s
            o = np.minimum(self.own(i, "CN"), cap)
            nb = np.minimum(self.nbv(i, "CN"), cap)
            t2 = 0.5 * _top2(nb)
            out["CN"][i] = 3 * np.minimum(o, t2)
            mx = nb.max(0) if len(nb) else np.zeros(T)
            out["P"][i] = 3 * np.minimum(np.minimum(np.r_[np.zeros(4), mx[:-4]], np.r_[0.0, 0.0, o[:-2]]), mx)
            kmv = self.kmeans(i)
            out["W"][i] = _trimmed(kmv)
        cf_lat = np.zeros(N)
        for a, b, act in self.pair_terms():
            s = 2 * np.minimum(np.minimum(self.own(a, "CF"), cap), np.minimum(self.remote(a, b, "CF"), cap))
            if act is not None:
                s = s * act
            out["CF"][a] = np.maximum(out["CF"][a], s)
            cf_lat[a] = max(cf_lat[a], self.vis.H0[b, self.dec(a, "CF")] * self.vis.lat)
        x_lat = np.zeros(N)
        for i, k, act in self.ctx_terms():
            st = self.state(i, k)
            if act is not None:
                st = st & act
            ox = self.own(i, "X")
            out["X"][i] = np.maximum(out["X"][i], ox * st * (ox <= self.cfg["detect"]["x_band"]))
            x_lat[i] = max(x_lat[i], self.vis.H0[k, self.dec(i, "X")] * self.vis.lat)
        dec = {typ: np.array([self.dec(i, typ) for i in range(N)]) for typ in TYPES}
        dd = {typ: np.array([self.data_delay(i, typ) for i in range(N)]) for typ in TYPES}
        dd["CF"] = np.maximum(dd["CF"], cf_lat)
        dd["X"] = np.maximum(dd["X"], x_lat)
        return out, dec, dd

    # --- accessibility audit: did the required data reach a decider?
    def accessible(self, events):
        acc = np.zeros(len(events), bool)
        ctx_true = self.ep.dep.ctx_of
        cache = {}

        def nb(i):
            if i not in cache:
                cache[i] = self.nbv(i, "CN")
            return cache[i]
        pt = self.pair_terms()
        ct = self.ctx_terms()
        for k, e in enumerate(events):
            t0, ns, typ = e["t0"], e["nodes"], e["type"]
            t0c = min(t0, self.T - 1)
            if typ == "L":
                acc[k] = self.own(ns[0], "L")[t0c] > 0
            elif typ == "CN":
                c = ns[0]
                nbr = self.net.adj[c]
                v = nb(c)[:, t0c]
                vis = sum(v[nbr.index(j)] > 0 for j in ns[1:] if j in nbr) if len(v) else 0
                acc[k] = self.own(c, "CN")[t0c] > 0 and vis >= 1
            elif typ == "P":
                sp = self.cfg["events"]["P"]["speed_blocks_per_hop"]
                ok = False
                for d in range(1, len(ns) - 1):
                    m, a_, b_ = ns[d], ns[d - 1], ns[d + 1]
                    tm = [min(t0 + sp * x, self.T - 1) for x in (d - 1, d, d + 1)]
                    v = nb(m)
                    if not len(v):
                        continue
                    nbr = self.net.adj[m]
                    ok = ok or (self.own(m, "P")[tm[1]] > 0 and v[nbr.index(a_), tm[0]] > 0 and v[nbr.index(b_), tm[2]] > 0)
                acc[k] = ok
            elif typ == "W":
                acc[k] = (~np.isnan(self.kmeans(e["loc"])[:, min(t0 + 40, self.T - 1)])).sum() >= 3
            elif typ == "CF":
                a, b = ns
                ok = False
                for (x, y, act) in pt:
                    if {x, y} == {a, b} and (act is None or act[t0c]):
                        ok = ok or (self.own(x, "CF")[t0c] > 0 and self.remote(x, y, "CF")[t0c] > 0)
                acc[k] = ok
            elif typ == "X":
                i = ns[0]
                ok = False
                for (x, kk, act) in ct:
                    if x == i and kk == ctx_true.get(i) and (act is None or act[t0c]):
                        ok = self.own(i, "X")[t0c] > 0 and bool(self.state(i, kk)[t0c])
                acc[k] = ok
        return acc


class CentralView(View):
    central = True

    def dec(self, i, typ):
        return self.vis.sink

    def own(self, i, typ):
        return self.fr.Zc[i] * self.vis.routed(self.vis.sink, i)

    def nbv(self, i, typ):
        nb = self.net.adj[i]
        return np.stack([self.fr.Zc[j] * self.vis.routed(self.vis.sink, j) for j in nb]) if nb else np.zeros((0, self.T))


class CCView(CentralView):
    def own(self, i, typ):
        return self.fr.Zf[i] * self.vis.routed(self.vis.sink, i)

    def nbv(self, i, typ):
        nb = self.net.adj[i]
        return np.stack([self.fr.Zf[j] * self.vis.routed(self.vis.sink, j) for j in nb]) if nb else np.zeros((0, self.T))

    def remote(self, i, j, typ):
        return self.fr.Zf[j] * self.vis.routed(self.vis.sink, j)

    def kmeans(self, i):
        b = self.ball(i)
        return np.stack([np.where(self.vis.routed(self.vis.sink, j), self.fr.m[j], np.nan) for j in b])


class RefView(CCView):
    """Diagnostic: everything visible instantly (observations still subject to dropouts)."""

    def own(self, i, typ):
        return self.fr.Zf[i]

    def nbv(self, i, typ):
        nb = self.net.adj[i]
        return self.fr.Zf[nb] if nb else np.zeros((0, self.T))

    def remote(self, i, j, typ):
        return self.fr.Zf[j]

    def state(self, i, k):
        return self.fr.S[k]

    def kmeans(self, i):
        return self.fr.m[self.ball(i)]

    def data_delay(self, i, typ):
        return 0.0


class Local0View(RefView):
    def dec(self, i, typ):
        return i

    def nbv(self, i, typ):
        return np.zeros((0, self.T))

    def kmeans(self, i):
        return np.stack([self.fr.m[i]] * 3)  # n = 3 copies of own level: own mean x sqrt(1) after trimming

    def ctx_terms(self):
        return [(i, i, None) for i in range(self.N)]  # context-blind: every trigger

    def state(self, i, k):
        return np.ones(self.T, bool)


class FLNView(View):
    hW = 1

    def remote(self, i, j, typ):
        return self.fr.Zc[j] * self.vis.bcast(i, j) if self.vis.H0[i, j] == 1 else np.zeros(self.T)

    def state(self, i, k):
        return self.fr.S[k] & self.vis.bcast(i, k)

    def kmeans(self, i):
        b = self.ball(i)
        return np.stack([np.where((j == i) | self.vis.bcast(i, j), self.fr.mh[j], np.nan) for j in b])


class DMPView(View):
    @property
    def hW(self):
        return min(self.prm["h"], 2)

    def kmeans(self, i):
        b = self.ball(i)
        return np.stack([np.where((j == i) | self.vis.routed(i, j), self.fr.mh[j], np.nan) for j in b])


class LinkView(FLNView):
    """FLN plus time-varying long-range links (ADAPT or CDIR)."""

    def remote(self, i, j, typ):
        return self.fr.Zc[j] * self.vis.routed(i, j)

    def state(self, i, k):
        return self.fr.S[k] & self.vis.routed(i, k)

    def _mask(self, ivs):
        out = []
        for i, o, s, e in ivs:
            m = np.zeros(self.T, bool)
            m[int(s):int(e)] = True
            out.append((i, o, m))
        return out

    def pair_terms(self):
        return self._mask(self.st["link_iv"])

    def ctx_terms(self):
        return self._mask(self.st["ctx_iv"])


class HierView(View):
    def dec(self, i, typ):
        if typ == "L":
            return i
        if typ in ("CF", "X"):
            return self.vis.sink
        return self.st["head"][self.st["cl"][i]]

    def own(self, i, typ):
        if typ == "L":
            return self.fr.Zf[i]
        if typ in ("CF", "X"):
            return self.st["Ziso"][i] * self.vis.routed(self.vis.sink, i)
        return self.fr.Zc[i] * self.vis.routed(self.dec(i, typ), i)

    def nbv(self, i, typ):
        u = self.dec(i, typ)
        cl = self.st["cl"]
        nb = [j for j in self.net.adj[i]]
        if not nb:
            return np.zeros((0, self.T))
        return np.stack([self.fr.Zc[j] * self.vis.routed(u, j) * (cl[j] == cl[i]) for j in nb])

    def remote(self, i, j, typ):
        return self.st["Ziso"][j] * self.vis.routed(self.vis.sink, j)

    def state(self, i, k):
        return self.fr.S[k] & self.vis.routed(self.vis.sink, k)

    def kmeans(self, i):
        cl = self.st["cl"]
        b = [j for j in self.ball(i) if cl[j] == cl[i]]
        u = self.dec(i, "W")
        if not b:
            return np.full((1, self.T), np.nan)
        return np.stack([np.where(self.vis.routed(u, j), self.fr.mh[j], np.nan) for j in b])

    def data_delay(self, i, typ):
        d = super().data_delay(i, typ)
        if typ in ("CF", "X"):  # member -> head -> sink detour + 2-block isolation buffer at the head
            h = self.st["head"][self.st["cl"][i]]
            d = (self.vis.H0[i, h] + self.vis.H0[h, self.vis.sink]) * self.vis.lat + 2
        return d


VIEWS = dict(CC=CCView, CET=CentralView, FLN=FLNView, DMP=DMPView, HIER=HierView, CDIR=LinkView,
             ADAPT=LinkView, REF_S=RefView, REF_L=RefView, LOCAL0=Local0View)


# ======================================================================== preparation (development phase)
def _isolated(fr, cl, net):
    """Exceedances with no same-cluster neighbour exceedance within +-2 blocks (forwarded by HIER heads)."""
    N, T = fr.exc.shape
    nbx = np.zeros((N, T), bool)
    for i in range(N):
        nb = [j for j in net.adj[i] if cl[j] == cl[i]]
        if nb:
            e = fr.exc[nb].any(0)
            for s in (-2, -1, 0, 1, 2):
                nbx[i] |= np.roll(e, s)
    return fr.exc & ~nbx


class _IsoFront:
    def __init__(self, fr, iso):
        self.learn = fr.learn & iso
        self.trig = fr.trig & iso
        self.S = fr.S


def prepare(name, prm, dep, cfg, dev_eps):
    """Development phase for one deployment. Returns a state dict and the setup ledger."""
    net = dep.net
    N = dep.N
    delta = cfg["arch"]["delta"]
    L = Ledger()
    fronts = [Front(e, prm["theta_s"], delta, cfg) for e in dev_eps]
    allH = np.ones((N, N), bool)
    st = dict(name=name)
    if name == "REF_S":
        st["pairs"] = list(dep.pairs)
        st["ctx"] = dict(dep.ctx_of)
        return st, L
    if name in ("REF_L", "CC", "CET"):
        st["pairs"] = learn_pairs(fronts, allH, net.H, cfg)
        st["ctx"] = learn_ctx(fronts, allH, cfg)
        L.add("learned", N * N + N * N)
        return st, L
    if name == "LOCAL0":
        return st, L
    if name == "FLN":
        al = net.H <= 1
        st["pairs"] = learn_pairs(fronts, al, net.H, cfg)
        st["ctx"] = learn_ctx(fronts, al, cfg)
        L.add("learned", float(2 * (net.deg + 1).sum()))
        return st, L
    if name == "DMP":
        al = net.H <= prm["h"]
        st["pairs"] = learn_pairs(fronts, al, net.H, cfg)
        st["ctx"] = learn_ctx(fronts, al, cfg)
        L.add("learned", float(2 * al.sum()))
        return st, L
    if name == "HIER":
        k = max(1, int(round(prm["k"] * N)))
        r = np.random.default_rng(dep.dep * 1009 + N)
        cl = kmeans_clusters(r, net.pos, k)
        heads = {}
        for c in np.unique(cl):
            mem = np.flatnonzero(cl == c)
            heads[int(c)] = int(mem[np.argmin(net.H[np.ix_(mem, mem)].sum(1))])
        st["cl"], st["head"] = cl, heads
        iso = [_IsoFront(f, _isolated(f, cl, net)) for f in fronts]
        st["pairs"] = learn_pairs(iso, allH, net.H, cfg)
        st["ctx"] = learn_ctx(iso, allH, cfg)
        L.add("learned", 2 * N * N)
        return st, L
    if name == "CDIR":
        D = Directory(N, cfg, pair_stats(fronts), ctx_stats(fronts), net.H)
        hs = net.hops_to_sink()
        for f in fronts:  # development reporting to the directory (CET-style, learning-level only)
            c = float(((f.learn | f.trig).sum(1) * hs).sum() + (f.Sch.sum(1) * hs).sum())
            L.add("tx_adapt", c); L.add("payload", c); L.add("meta", 4 * c)
        D.install_cost(net, D.links, D.ctx, L)
        st["dir"] = D
        return st, L
    if name == "ADAPT":
        S = AdaptState(N, prm, cfg, seed=dep.dep * 7919 + N)
        for e, f in zip(dev_eps, fronts):
            S.run(e, f, L)
        st["adapt"] = S
        return st, L
    raise ValueError(name)


# ======================================================================== one scored episode
def run_episode(name, prm, st, ep, cfg, seed=0):
    """Returns (scores, dec, dd, view, ledger). For ADAPT the state continues to adapt (copy per episode)."""
    import copy
    fr = Front(ep, prm["theta_s"], cfg["arch"]["delta"], cfg)
    vis = Vis(ep, cfg, seed)
    L = Ledger()
    st = dict(st)
    if name == "ADAPT":
        S = copy.deepcopy(st["adapt"])
        lp, lc = S.run(ep, fr, L)
        st["link_iv"], st["ctx_iv"] = lp, lc
        st["adapt_end"] = S
    elif name == "CDIR":
        D = copy.deepcopy(st["dir"])
        lp, lc = D.run(ep, fr, L)
        st["link_iv"], st["ctx_iv"] = lp, lc
    if name == "HIER":
        st["Ziso"] = np.where(_isolated(fr, st["cl"], ep.dep.net), fr.Zc, 0.0)
    _comm(name, prm, st, ep, fr, vis, L, cfg)
    V = VIEWS[name](ep, fr, vis, st, prm, cfg)
    s, dec, dd = V.scores()
    _proc(name, prm, st, ep, fr, L, cfg)
    return s, dec, dd, V, L


def _orig(fr):
    return fr.exc.astype(int) + fr.msend + fr.Sch


def _comm(name, prm, st, ep, fr, vis, L, cfg):
    """Data-plane communication of one scored episode (alarms are added after thresholding)."""
    net = ep.dep.net
    N, T = ep.N, ep.T
    hs = net.hops_to_sink()
    n_exc = fr.exc.sum(1).astype(float)
    n_ms = fr.msend.sum(1).astype(float)
    n_sc = fr.Sch.sum(1).astype(float)
    n_all = n_exc + n_ms + n_sc
    tx_node = np.zeros(N)
    if name in REFS:
        return
    if name == "CC":
        alive = fr.valid.sum(1).astype(float)
        tx = float((alive > 0).sum() - 1) * T
        pay = float((fr.valid.sum(1) * hs).sum())
        L.add("tx_data", tx); L.add("rx", tx); L.add("payload", pay); L.add("meta", 3 * tx + pay)
        L.add("msgs", tx)
        sub = net.betweenness_load(dest=net.sink) + 1  # values each node forwards per block (own + subtree)
        tx_node = T * (2 * sub + 3)
        tx_node[net.sink] = 0
    elif name == "CET":
        tx = float((n_all * hs).sum())
        L.add("tx_data", tx); L.add("rx", tx); L.add("payload", tx); L.add("meta", 4 * tx); L.add("msgs", n_all.sum())
        tx_node = 5 * _relay_load(net, n_all, net.sink)
    elif name in ("FLN", "ADAPT", "CDIR"):
        tx = float(n_all.sum())
        L.add("tx_data", tx); L.add("rx", float((n_all * net.deg).sum())); L.add("payload", tx)
        L.add("meta", 3 * tx); L.add("msgs", tx)
        tx_node = 4 * n_all
    elif name == "DMP":
        fc = np.array([net.flood_cost(j, prm["h"]) for j in range(N)], float)
        tx = float((n_all * fc).sum())
        L.add("tx_data", tx); L.add("rx", float((n_all * fc).sum() * net.deg.mean())); L.add("payload", tx)
        L.add("meta", 5 * tx); L.add("msgs", n_all.sum())
        tx_node = 6 * n_all * fc
    elif name == "HIER":
        cl, head = st["cl"], st["head"]
        hh = np.array([net.H[j, head[cl[j]]] for j in range(N)], float)
        hhs = np.array([net.H[head[cl[j]], net.sink] for j in range(N)], float)
        n_iso = (st["Ziso"] > 0).sum(1).astype(float)
        tx = float((n_all * hh).sum() + ((n_iso + n_sc) * hhs).sum())
        L.add("tx_data", tx); L.add("rx", tx); L.add("payload", tx); L.add("meta", 4 * tx)
        L.add("msgs", n_all.sum() + (n_iso + n_sc).sum())
        tx_node = 5 * n_all * np.maximum(hh, 1)
    vis.set_loss(tx_node + 1e-9)
    vis.set_budget(fr.valid.astype(int) if name == "CC" else _orig(fr))


def _relay_load(net, n, dest):
    load = np.zeros(net.N)
    for j in range(net.N):
        p = net.paths[j][dest]
        if p:
            load[j] += n[j]
            for v in p[:-1]:
                load[v] += n[j]
    return load


def _proc(name, prm, st, ep, fr, L, cfg):
    """Modeled processing and storage counts."""
    net = ep.dep.net
    N, T = ep.N, ep.T
    alive = float(fr.valid.sum())
    L.add("fe", 3 * alive)  # transient, level, context state per valid node-block (node or sink side)
    exc = fr.exc.sum(1).astype(float)
    deg = net.deg.astype(float)
    npairs = len(st.get("pairs", [])) + len(st.get("link_iv", []))
    if name in ("CC", "REF_S", "REF_L"):
        L.add("score", 6 * N * T)
        L.add("store_peak", N * (cfg["detect"]["K"] + 3) + N)
        L.add("store_total", N * (cfg["detect"]["K"] + 3) + N)
    elif name == "LOCAL0":
        L.add("score", 4 * alive)
        L.add("store_total", N * (cfg["detect"]["K"] + 2))
    elif name in ("CET", "HIER"):
        L.add("score", float(((deg + 1) * 3 * exc).sum() + fr.msend.sum() * 13 + fr.Sch.sum() * 4 + 2 * npairs))
        L.add("store_peak", 5 * N)
        L.add("store_total", 5 * N + N * (cfg["detect"]["K"] + 1))
    else:  # node-local deciders: L every block, CN/P/X on own or received exceedance, W on level arrival
        rec = (exc * deg).sum() if name != "DMP" else (exc * np.array([net.flood_cost(j, prm["h"]) for j in range(N)])).sum()
        L.add("score", float(alive + 3 * (exc.sum() + rec) + fr.msend.sum() * (deg.mean() + 1)))
        per = 5 * (deg + 1)
        if name == "DMP":
            per = 5 * np.array([len(net.ball(i, prm["h"])) for i in range(N)], float)
        L.add("store_peak", float(per.max() + 4 * cfg["arch"]["adapt_max_links"]))
        L.add("store_total", float(per.sum() + N * (cfg["detect"]["K"] + 1)))


def add_alarm_costs(alarms, dec_of, net, L):
    for a in alarms:
        u = dec_of[a["type"]][a["loc"]]
        h = float(net.H[u, net.sink])
        L.add("tx_alarm", h); L.add("payload", 2 * h); L.add("meta", 4 * h)
