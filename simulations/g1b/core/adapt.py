"""Adaptive communication topology.

ADAPT (locally adaptive). Every node keeps the fixed 1-hop exchange of FLN. In addition it forms at most
`max_links` long-range subscriptions (it receives the source's exceedance messages by routed unicast) and
at most one context subscription (it receives the source's context-state changes). Discovery uses only
local information and bounded updates:

* exploration: each of a node's own learning-level exceedances is, with probability eps, flooded with
  TTL h as a beacon; a receiver >= 2 hops away counts beacons from that origin and how many coincided with
  its own exceedance in the same block (a bounded 12-entry candidate table, evicting the weakest entry);
* promotion: subscribe when coincidences >= 3 and lift = (c/n) / own exceedance rate >= lift_pair;
* maintenance: on an active link, lift is re-estimated from the full message stream; the link is dropped
  when lift < lift_drop after 20 learning-level messages, or after `silent` blocks without any message;
* context: at its own trigger a node, with probability eps, floods a query (TTL h); nodes whose local
  context state is ON reply with their own long-run ON fraction; the node subscribes to the replier with
  the highest lift (>= lift_ctx, >= 8 queries, >= 5 ON replies) and drops it if, after 15 triggers, the
  lift of the received state falls below 1.2.

No global routing instruction, future information, label or hidden-structure knowledge is used.
Multi-hop unicast rides on the conventional shortest-path routing layer shared by all architectures.

CDIR (centrally planned, conventional comparator). A directory at the sink learns pairs and contexts from
development data reported to it (CET-style), installs the same kinds of links (same per-node cap), and
during operation re-plans every `replan` blocks from a periodic survey (every 5th block all nodes report
their learning-level exceedances, triggers and context states to the sink).
"""

from __future__ import annotations

import numpy as np

from .structure import ctx_from_stats, pairs_from_stats


def _hops(net, a, b):
    h = net.H[a, b]
    return int(h) if h < 10**6 else None


class AdaptState:
    def __init__(self, N, prm, cfg, seed):
        self.N, self.prm, self.cfg = N, prm, cfg
        a = cfg["arch"]
        self.eps, self.h = prm["eps"], prm["h"]
        self.m = a["adapt_max_links"]
        self.lift_drop, self.silent = a["adapt_lift_drop"], a["adapt_silent"]
        self.lift_pair = cfg["detect"]["lift_pair"]
        self.lift_ctx = cfg["detect"]["lift_ctx"]
        self.rng = np.random.default_rng(seed)
        self.cand = [dict() for _ in range(N)]
        self.links = [dict() for _ in range(N)]        # i -> {o: [t_start, n2, c2, last_t]}
        self.subs = [set() for _ in range(N)]          # o -> {i}
        self.ctxc = [dict() for _ in range(N)]         # i -> {o: [c_on, q0, pon]}
        self.Q = np.zeros(N, int)
        self.ctx_link = [None] * N                     # [o, t_start, ntr, non]
        self.ctx_subs = [set() for _ in range(N)]
        self.n_learn = np.zeros(N)
        self.n_blocks = np.zeros(N)
        self.n_on = np.zeros(N)
        self.clock = 0
        self.log = []                                  # (global t, kind, action, i, o)

    def p(self, i):
        return max(self.n_learn[i], 1.0) / max(self.n_blocks[i], 1.0)

    def pon(self, o):
        return max(self.n_on[o], 1.0) / max(self.n_blocks[o], 1.0)

    def learned_values(self):
        return 2 * sum(len(c) for c in self.cand) + 4 * sum(len(l) for l in self.links) + \
            3 * sum(len(c) for c in self.ctxc) + 4 * sum(x is not None for x in self.ctx_link) + 3 * self.N

    # ------------------------------------------------------------------
    def run(self, ep, fr, L, record=True):
        """Advance through one episode. Returns (pair link intervals, ctx link intervals) in episode time."""
        N, T = self.N, ep.T
        idx = ep.epoch_index()
        nets = [n for _, n, _ in ep.epochs]
        lp, lc = [], []
        open_p = {(i, o): v[0] for i in range(N) for o, v in self.links[i].items()}
        open_c = {i: (x[0], x[1]) for i, x in enumerate(self.ctx_link) if x is not None}
        t_ep0 = self.clock
        learn, exc, trig, S, Sch, valid = fr.learn, fr.exc, fr.trig, fr.S, fr.Sch, fr.valid
        for t in range(T):
            g = self.clock
            net = nets[idx[t]]
            self.n_blocks += valid[:, t]
            self.n_learn += learn[:, t]
            self.n_on += S[:, t] & valid[:, t]
            # ---- exploration beacons
            for o in np.flatnonzero(learn[:, t]):
                if self.rng.random() >= self.eps:
                    continue
                L.add("tx_adapt", net.flood_cost(o, self.h))
                L.add("payload", net.flood_cost(o, self.h))
                L.add("meta", 5 * net.flood_cost(o, self.h))
                for i in net.flood_receivers(o, self.h):
                    if net.H[i, o] < 2 or not valid[i, t] or o in self.links[i]:
                        continue
                    c = self.cand[i]
                    if o not in c:
                        if len(c) >= 12:
                            w = min(c, key=lambda k: (c[k][1], c[k][0]))
                            del c[w]
                        c[o] = [0, 0]
                    c[o][0] += 1
                    c[o][1] += int(learn[i, t])
                    L.add("adapt", 1)
                    n, cc = c[o]
                    if cc >= 3 and (cc / n) / self.p(i) >= self.lift_pair and len(self.links[i]) < self.m \
                            and len(self.subs[o]) < 2 * self.m:
                        hh = _hops(net, i, o)
                        if hh is None:
                            continue
                        L.add("tx_adapt", hh); L.add("payload", hh); L.add("meta", 4 * hh)
                        self.links[i][o] = [g, 0, 0, g]
                        self.subs[o].add(i)
                        del c[o]
                        L.add("links_formed", 1)
                        self.log.append((g, "pair", "form", int(i), int(o)))
                        open_p[(i, o)] = g
            # ---- link traffic and maintenance
            for o in np.flatnonzero(exc[:, t]):
                for i in list(self.subs[o]):
                    hh = _hops(net, o, i)
                    if hh is None:
                        continue
                    L.add("tx_data", hh); L.add("rx", hh); L.add("payload", hh); L.add("meta", 4 * hh)
                    st = self.links[i][o]
                    st[3] = g
                    if learn[o, t]:
                        st[1] += 1
                        st[2] += int(learn[i, t])
                        L.add("adapt", 1)
                        if st[1] >= 20 and (st[2] / st[1]) / self.p(i) < self.lift_drop:
                            self._drop(i, o, g, net, L, open_p, lp, t_ep0, "weak")
            if t % 50 == 0:
                for i in range(N):
                    for o in list(self.links[i]):
                        if g - self.links[i][o][3] > self.silent:
                            self._drop(i, o, g, net, L, open_p, lp, t_ep0, "silent")
            # ---- context queries
            for i in np.flatnonzero(trig[:, t]):
                x = self.ctx_link[i]
                if x is not None:
                    x[2] += 1
                    x[3] += int(x[4])  # believed state at i (last delivered change)
                    if x[2] >= 15 and (x[3] / x[2]) / self.pon(x[0]) < 1.2:
                        self._drop_ctx(i, g, net, L, open_c, lc, t_ep0)
                if self.rng.random() >= self.eps:
                    continue
                L.add("tx_adapt", net.flood_cost(i, self.h)); L.add("payload", net.flood_cost(i, self.h))
                L.add("meta", 5 * net.flood_cost(i, self.h))
                self.Q[i] += 1
                cc = self.ctxc[i]
                for o in net.flood_receivers(i, self.h):
                    if not (S[o, t] and valid[o, t]):
                        continue
                    hh = _hops(net, o, i)
                    if hh is None:
                        continue
                    L.add("tx_adapt", hh); L.add("payload", 2 * hh); L.add("meta", 4 * hh)
                    if o not in cc:
                        if len(cc) >= 8:
                            w = min(cc, key=lambda k: cc[k][0])
                            del cc[w]
                        cc[o] = [0, self.Q[i] - 1, 0.0]
                    cc[o][0] += 1
                    cc[o][2] = self.pon(o)
                    L.add("adapt", 1)
                if self.ctx_link[i] is None and cc:
                    best, bl = None, 0.0
                    for o, (c_on, q0, pon) in cc.items():
                        nq = self.Q[i] - q0
                        if nq >= 8 and c_on >= 5:
                            lift = (c_on / nq) / max(pon, 1e-3)
                            if lift >= self.lift_ctx and lift > bl:
                                best, bl = o, lift
                    if best is not None:
                        hh = _hops(net, i, best) or 0
                        L.add("tx_adapt", hh); L.add("payload", hh); L.add("meta", 4 * hh)
                        self.ctx_link[i] = [int(best), g, 0, 0, bool(S[best, t])]
                        self.ctx_subs[best].add(i)
                        L.add("links_formed", 1)
                        self.log.append((g, "ctx", "form", int(i), int(best)))
                        open_c[i] = (int(best), g)
            # ---- context link traffic (state changes)
            for o in np.flatnonzero(Sch[:, t]):
                for i in self.ctx_subs[o]:
                    hh = _hops(net, o, i)
                    if hh is None:
                        continue
                    L.add("tx_data", hh); L.add("rx", hh); L.add("payload", hh); L.add("meta", 4 * hh)
                    self.ctx_link[i][4] = bool(S[o, t])
            self.clock += 1
        # close intervals at episode end (they continue in the state)
        end = self.clock
        for (i, o), s in open_p.items():
            lp.append((i, o, max(s, t_ep0) - t_ep0, end - t_ep0))
        for i, (o, s) in open_c.items():
            lc.append((i, o, max(s, t_ep0) - t_ep0, end - t_ep0))
        L.add("learned", self.learned_values())
        return lp, lc

    def _drop(self, i, o, g, net, L, open_p, lp, t_ep0, why):
        hh = _hops(net, i, o) or 0
        L.add("tx_adapt", hh); L.add("payload", hh); L.add("meta", 4 * hh)
        del self.links[i][o]
        self.subs[o].discard(i)
        L.add("links_dropped", 1)
        self.log.append((g, "pair", "drop_" + why, int(i), int(o)))
        s = open_p.pop((i, o), None)
        if s is not None:
            lp.append((i, o, max(s, t_ep0) - t_ep0, g - t_ep0))

    def _drop_ctx(self, i, g, net, L, open_c, lc, t_ep0):
        o = self.ctx_link[i][0]
        hh = _hops(net, i, o) or 0
        L.add("tx_adapt", hh); L.add("payload", hh); L.add("meta", 4 * hh)
        self.ctx_link[i] = None
        self.ctx_subs[o].discard(i)
        L.add("links_dropped", 1)
        self.log.append((g, "ctx", "drop", int(i), int(o)))
        s = open_c.pop(i, None)
        if s is not None:
            lc.append((i, o, max(s[1], t_ep0) - t_ep0, g - t_ep0))

    def snapshot_links(self):
        return [(i, o) for i in range(self.N) for o in self.links[i]], \
            [(i, x[0]) for i, x in enumerate(self.ctx_link) if x is not None]


# ---------------------------------------------------------------------- CDIR
def _cap_pairs(pairs, lift, m):
    """Directed links (i <- o) for both partners, at most m per receiving node, strongest first."""
    cand = []
    for a, b in pairs:
        cand += [(lift[a, b], a, b), (lift[a, b], b, a)]
    cand.sort(reverse=True)
    out, cnt = [], {}
    for _, i, o in cand:
        if cnt.get(i, 0) < m:
            out.append((int(i), int(o)))
            cnt[i] = cnt.get(i, 0) + 1
    return out


class Directory:
    def __init__(self, N, cfg, dev_pair_stats, dev_ctx_stats, H):
        self.N, self.cfg, self.H = N, cfg, H
        self.m = cfg["arch"]["adapt_max_links"]
        self.dev_p, self.dev_c = dev_pair_stats, dev_ctx_stats
        self.links, self.ctx = self._plan(*dev_pair_stats, dev_ctx_stats)

    def _plan(self, C, n, Tv, cstats):
        d = self.cfg["detect"]
        pairs, lift = pairs_from_stats(C, n, Tv, np.ones_like(C, bool), self.H, d["lift_pair"], d["min_pair"])
        A, ntr, pon = cstats
        ctx = ctx_from_stats(A, ntr, pon, np.ones((self.N, self.N), bool), self.cfg)
        return _cap_pairs(pairs, lift, self.m), ctx

    def install_cost(self, net, links, ctx, L):
        for i, o in links:
            h = net.H[net.sink, i] + net.H[i, o]
            L.add("tx_adapt", h); L.add("payload", 2 * h); L.add("meta", 4 * h)
        for i, k in ctx.items():
            h = net.H[net.sink, i] + net.H[i, k]
            L.add("tx_adapt", h); L.add("payload", 2 * h); L.add("meta", 4 * h)

    def run(self, ep, fr, L):
        """Operate through one scored episode with periodic re-planning from a 1-in-5 block survey."""
        R = self.cfg["arch"]["cdir_replan"]
        T = ep.T
        net = ep.epochs[0][1]
        sample = (np.arange(T) % 5) == 0
        hs = net.hops_to_sink()
        links, ctx = list(self.links), dict(self.ctx)
        lp, lc = [], []
        cur_s = 0
        open_p = {l: 0 for l in links}
        open_c = {i: (k, 0) for i, k in ctx.items()}
        for t1 in range(R, T + 1, R):
            seg = slice(cur_s, t1)
            # survey cost for this segment
            rep = (fr.learn[:, seg] | fr.trig[:, seg]) & sample[None, seg]
            c = float((rep.sum(1) * hs).sum()) + float((fr.S[:, seg] & sample[None, seg]).any(1).sum() * hs.mean())
            L.add("tx_adapt", c); L.add("payload", c); L.add("meta", 4 * c)
            L.add("learn", float(rep.sum()) * 2)
            if t1 >= T:
                break
            # re-plan from (0.5 x development statistics) + 5 x sampled statistics so far
            f = _Sub(fr, slice(0, t1), sample[:t1])
            C, n, Tv = self.dev_p
            Cs = (f.learn.astype(np.float32) @ f.learn.T.astype(np.float32))
            ns, Ts = f.learn.sum(1), float(sample[:t1].sum())
            P2 = (0.5 * C + 5 * Cs, 0.5 * n + 5 * ns, 0.5 * Tv + 5 * Ts)
            A, ntr, pon = self.dev_c
            As = f.trig.astype(np.float32) @ f.S.T.astype(np.float32)
            C2 = (0.5 * A + 5 * As, 0.5 * ntr + 5 * f.trig.sum(1), pon)
            new_links, new_ctx = self._plan(*P2, C2)
            add = [l for l in new_links if l not in open_p]
            rem = [l for l in list(open_p) if l not in new_links]
            for l in rem:
                lp.append((l[0], l[1], open_p.pop(l), t1))
                L.add("links_dropped", 1)
            for l in add:
                open_p[l] = t1
                L.add("links_formed", 1)
            self.install_cost(net, add, {}, L)
            for i in list(open_c):
                if new_ctx.get(i) != open_c[i][0]:
                    k, s = open_c.pop(i)
                    lc.append((i, k, s, t1))
            for i, k in new_ctx.items():
                if i not in open_c:
                    open_c[i] = (k, t1)
                    self.install_cost(net, [], {i: k}, L)
            cur_s = t1
        for l, s in open_p.items():
            lp.append((l[0], l[1], s, T))
        for i, (k, s) in open_c.items():
            lc.append((i, k, s, T))
        L.add("learned", 2 * self.N * self.N + 3 * self.N)
        return lp, lc


class _Sub:
    def __init__(self, fr, seg, sample):
        self.learn = fr.learn[:, seg] & sample[None, :]
        self.trig = fr.trig[:, seg] & sample[None, :]
        self.S = fr.S[:, seg] & sample[None, :]
