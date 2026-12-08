#!/usr/bin/env python3
"""G1B Experiment C: emergent specialization, causal contribution and reorganization after removal.

C1 roles. For each held-out deployment (N = base size) the adaptive topology (ADAPT) and the centrally
planned comparator (CDIR) are trained on three independent development histories (same network, sensors
and hidden structure; different event realizations). Role features per node: links provided (others
subscribe to it), links held, context links provided / held. Reported: share of role variance attributable
to history (within-node across-history variance / total), R^2 of node-mean roles on fixed properties
(sensor access: true partner / context source / member / exceedance rate; position: degree, hops to sink,
relay load), alignment with the true structure, and the same after re-drawing the hidden structure on the
same network (structure-swap control). Response selectivity (alarm-type distribution) is compared with the
fixed-role FLN and CET.

C2 causal contribution. Single-node ablations (node absent for the whole scored episode) on the first
`n_ablate` deployments for ADAPT, CDIR, CET and FLN: change in detections of events that do not involve the
ablated node as a sensor (coordination contribution) and of all events.

C3 removal. Three nodes removed at T/3: the three most-subscribed ADAPT providers (`providers`), the three
largest relays (`relays`), or three random non-sink nodes (`random`). Recall of still-observable events in
windows [0, T/3), [T/3, 2T/3), [2T/3, T) for ADAPT, CDIR, CET, FLN; ADAPT link re-formations are logged.

    python g1b/scripts/run_c.py --tune g1b/results/tune --out g1b/results/C
"""

from __future__ import annotations

import argparse
import copy
from multiprocessing import Pool

import numpy as np

from common import load, load_json, nproc, save_json, write_csv

from core import arch as A
from core import run as RN
from core.env import TYPES, Deployment, Episode
from core.metrics import match
from core.signals import Front

ROLE = ("prov_pair", "hold_pair", "prov_ctx", "hold_ctx")


def roles_from(N, links, ctx):
    R = np.zeros((N, 4))
    for i, o in links:
        R[o, 0] += 1
        R[i, 1] += 1
    for i, k in ctx:
        R[k, 2] += 1
        R[i, 3] += 1
    return R


def fixed_props(D, cfg, fronts):
    N = D.N
    net = D.net
    part = np.zeros(N)
    for a, b in D.pairs:
        part[[a, b]] = 1
    src = np.zeros(N)
    mem = np.zeros(N)
    for k, ms in D.groups:
        src[k] = 1
        mem[ms] = 1
    exc = np.mean([f.learn.mean(1) for f in fronts], 0)
    load = net.betweenness_load()
    return dict(partner=part, ctx_source=src, member=mem, exc_rate=exc, degree=net.deg.astype(float),
                hops_sink=net.hops_to_sink(), relay_load=load / max(load.max(), 1))


def swapped(D, cfg):
    """Same network and sensors, re-drawn hidden structure (pairs and context groups)."""
    from core.env import rng
    D2 = copy.copy(D)
    D2.pairs = D._pairs(rng(cfg, D.split, D.N, D.dep, 0, 5))
    D2.groups = D._groups(rng(cfg, D.split, D.N, D.dep, 0, 6))
    return D2


def c1_job(args):
    d, sel, N, split = args
    cfg = load()
    D0 = Deployment(cfg, split, N, d)
    out = dict(dep=d, roles={}, props=None, align={})
    for variant, D in (("orig", D0), ("swap", swapped(D0, cfg))):
        for h in range(3 if variant == "orig" else 1):
            dev = [Episode(D, 100 * h + k, cfg) for k in range(cfg["protocol"]["n_dev"])]
            for name in ("ADAPT", "CDIR"):
                prm = sel[name]["prm"]
                if name == "ADAPT":
                    st, _ = A.prepare(name, dict(prm), D, cfg, dev)
                    S = st["adapt"]
                    S.rng = np.random.default_rng(1000 * d + h)
                    links, ctx = S.snapshot_links()
                else:
                    st, _ = A.prepare(name, prm, D, cfg, dev)
                    links, ctx = st["dir"].links, list(st["dir"].ctx.items())
                R = roles_from(N, links, ctx)
                out["roles"][f"{variant}|{name}|{h}"] = R.tolist()
                true = set(D.pairs) | {(b, a) for a, b in D.pairs}
                out["align"][f"{variant}|{name}|{h}"] = dict(
                    links=len(links), correct=sum(l in true for l in links), possible=len(true),
                    ctx=len(ctx), ctx_correct=sum(D.ctx_of.get(i) == k for i, k in ctx), ctx_possible=len(D.ctx_of))
            if variant == "orig" and h == 0:
                out["props"] = {k: v.tolist() for k, v in fixed_props(D, cfg, [Front(e, 2.1, 0.15, cfg) for e in dev[:2]]).items()}
        if variant == "swap":
            out["props_swap"] = {k: v.tolist() for k, v in fixed_props(D, cfg, [Front(e, 2.1, 0.15, cfg) for e in dev[:2]]).items()}
    return out


def _events_detected(name, prm, st, ep, thr, cfg, seed):
    s, dec, dd, V, L = A.run_episode(name, prm, st, ep, cfg, seed=seed)
    rec = dict(dep=0, ep=0, N=ep.N, T=ep.T, scores=s, dec=dec, dd=dd, events=ep.events, H=ep.dep.net.H,
               net=ep.dep.net, arr={t: V.vis.arrival(dec[t], dd[t]) for t in TYPES}, ledger=L, setup=L, acc=None)
    al = RN.alarms_for(rec, thr, cfg)
    det, det_loc, lat, truth, fa = match(al, ep.events, ep.dep.net.H, cfg)
    return det, al, truth, fa, (st.get("adapt_end") if False else None)


def c2_job(args):
    name, prm, thr, d, N, split = args
    cfg = load()
    D = Deployment(cfg, split, N, d)
    dev = [Episode(D, k, cfg) for k in range(cfg["protocol"]["n_dev"])]
    st, _ = A.prepare(name, prm, D, cfg, dev)
    e_id = cfg["protocol"]["n_dev"]
    base = Episode(D, e_id, cfg)
    det0, al0, tr0, _, _ = _events_detected(name, prm, st, base, thr, cfg, seed=d * 131 + e_id)
    out = []
    for i in range(N):
        if i == D.net.sink:
            continue
        ep = Episode(D, e_id, cfg, dict(node_fail=1.0 / N, fail_nodes=[i], fail_at=0))
        det, al, tr, _, _ = _events_detected(name, prm, st, ep, thr, cfg, seed=d * 131 + e_id)
        # an X event also requires its context source as a sensor (fix after the held-out run: the first run
        # counted context-source ablations as coordination losses; see the report's deviations)
        not_i = np.array([i not in e["nodes"] and e.get("ctx") != i for e in base.events], bool)
        types = np.array([e["type"] for e in base.events])
        row = dict(arch=name, dep=d, node=i, base_det=int(det0.sum()), base_det_noti=int(det0[not_i].sum()),
                   d_all=int(det.sum() - det0.sum()), d_noti=int(det[not_i].sum() - det0[not_i].sum()))
        for t in ("CF", "X"):
            m = not_i & (types == t)
            row[f"d_noti_{t}"] = int(det[m].sum() - det0[m].sum())
        n_true = np.zeros(len(TYPES))
        for a, tr in zip(al0, tr0):
            if tr and a["loc"] == i:
                n_true[TYPES.index(a["type"])] += 1
        row["alarm_types"] = n_true.tolist()
        out.append(row)
    return out


def c3_job(args):
    names, sel, thr, d, N, split, mode = args
    cfg = load()
    D = Deployment(cfg, split, N, d)
    dev = [Episode(D, k, cfg) for k in range(cfg["protocol"]["n_dev"])]
    st_a, _ = A.prepare("ADAPT", sel["ADAPT"]["prm"], D, cfg, dev)
    links, _ = st_a["adapt"].snapshot_links()
    cand = [i for i in range(N) if i != D.net.sink]
    if mode == "providers":
        prov = np.zeros(N)
        for i, o in links:
            prov[o] += 1
        dead = sorted(cand, key=lambda i: -prov[i])[:3]
    elif mode == "relays":
        load_ = D.net.betweenness_load()
        dead = sorted(cand, key=lambda i: -load_[i])[:3]
    else:
        dead = list(np.random.default_rng(d + 77).choice(cand, 3, replace=False))
    e_id = cfg["protocol"]["n_dev"]
    ep = Episode(D, e_id, cfg, dict(node_fail=3.0 / N, fail_nodes=[int(x) for x in dead]))
    T = ep.T
    out = []
    for name in names:
        st = st_a if name == "ADAPT" else A.prepare(name, sel[name]["prm"], D, cfg, dev)[0]
        s, dec, dd, V, L = A.run_episode(name, sel[name]["prm"], st, ep, cfg, seed=d * 131 + e_id)
        rec = dict(scores=s, dec=dec, dd=dd, arr={t: V.vis.arrival(dec[t], dd[t]) for t in TYPES})
        al = RN.alarms_for(rec, thr[name][str(N)], cfg)
        det, _, _, _, _ = match(al, ep.events, D.net.H, cfg)
        reform = None
        if name == "ADAPT":
            S = V.st["adapt_end"]
            g0 = S.clock - T
            reform = sum(1 for (g, k, a, i, o) in S.log if a == "form" and g >= g0 + T // 3)
        for w in range(3):
            lo, hi = w * T // 3, (w + 1) * T // 3
            for t in TYPES:
                m = np.array([e["type"] == t and e["observed"] and lo <= e["t0"] < hi for e in ep.events], bool)
                out.append(dict(mode=mode, arch=name, dep=d, window=w, type=t, n=int(m.sum()), det=int(det[m].sum()),
                                reformed=reform, dead=[int(x) for x in dead]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tune", default="g1b/results/tune")
    ap.add_argument("--out", default="g1b/results/C")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    sel = load_json(f"{a.tune}/selected.json")
    thr = load_json(f"{a.tune}/thresholds.json")
    split = "test" if a.quick else "eval"
    N = cfg["meta"]["base_size"]
    nd = 2 if a.quick else cfg["protocol"]["eval_deployments_e"]
    n_ab = 1 if a.quick else 4
    with Pool(nproc()) as pool:
        c1 = pool.map(c1_job, [(d, sel, N, split) for d in range(nd)], chunksize=1)
        c2 = pool.map(c2_job, [(n, sel[n]["prm"], thr[n][str(N)], d, N, split)
                               for n in ("ADAPT", "CDIR", "CET", "FLN") for d in range(n_ab)], chunksize=1)
        c3 = pool.map(c3_job, [(("ADAPT", "CDIR", "CET", "FLN"), sel, thr, d, N, split, m)
                               for m in ("providers", "relays", "random") for d in range(nd)], chunksize=1)
    save_json(f"{a.out}/roles.json", c1)
    write_csv(f"{a.out}/ablation.csv", [r for x in c2 for r in x])
    write_csv(f"{a.out}/removal.csv", [r for x in c3 for r in x])
    print("done", len(c1), sum(len(x) for x in c2), sum(len(x) for x in c3))


if __name__ == "__main__":
    main()
