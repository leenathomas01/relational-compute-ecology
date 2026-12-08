#!/usr/bin/env python3
"""G1B Experiment D: recruitment versus observation, waiting, escalation and abstention.

Streams: one per hidden bottleneck class (T, O, W, E, N: matched problems in which more computation, more
observation, more time, more experience, or nothing helps) and a mixed stream (uniform over classes).
For every stream a posterior model is fitted on 2 labelled development streams of the same mix; policy
parameters are chosen per resource price on 4 tune streams; 16 held-out streams are evaluated. A shifted
condition doubles... (noise x 1.5 after tuning) tests statistical recruitment saturation.

Policies: none (decide or abstain on cheap evidence), always_<action>, band_<action> (act when the expected
loss of the best immediate decision exceeds b), cascade (wait -> request -> recruit -> escalate while the
expected loss exceeds b), learned (contextual epsilon-greedy over actions using observable context flags and
delayed partial labels; exploration and bookkeeping charged), oracle_class (privileged: knows the hidden class
and uses the best (action, band) for that class, chosen on tune streams), counterfactual (privileged bound).

    python g1b/scripts/run_d.py --out g1b/results/D
"""

from __future__ import annotations

import argparse
from multiprocessing import Pool

import numpy as np

from common import load, nproc, save_json, write_csv

from core import decide as Dm

LAMS = (0.02, 0.1, 0.3)
BANDS = (0.3, 0.6, 0.9, 1.2, 1.4)
EPS = (0.05, 0.1, 0.2)
STREAMS = {c: {c: 1.0} for c in Dm.CLASSES}
STREAMS["mixed"] = {c: 0.2 for c in Dm.CLASSES}
SIMPLE = ["none"] + [f"always_{a}" for a in Dm.ACTIONS[1:]] + [f"band_{a}" for a in Dm.ACTIONS[1:]] + ["cascade"]


def rng(seed, *k):
    return np.random.default_rng(np.random.SeedSequence(seed, spawn_key=k))


def params_for(pol):
    if pol.startswith("band_") or pol == "cascade":
        return BANDS
    if pol == "learned":
        return EPS
    return (None,)


def stream_job(args):
    sname, mix, seed, quick = args
    dc = Dm.default_cfg()
    n_t, n_e = (2, 3) if quick else (4, 16)
    si = list(STREAMS).index(sname)
    post = Dm.Posterior(Dm.generate(rng(seed, 1, si, 0), 2 * dc["n_items"], mix, dc))
    tune = [Dm.generate(rng(seed, 2, si, k), dc["n_items"], mix, dc) for k in range(n_t)]
    ev = [Dm.generate(rng(seed, 3, si, k), dc["n_items"], mix, dc) for k in range(n_e)]
    shifted = [Dm.generate(rng(seed, 4, si, k), dc["n_items"], mix, dc, noise=1.5) for k in range(n_e)] \
        if sname == "mixed" else []
    rows, forced = [], []
    # forced actions per class (D-1): every item gets the same action, lambda = 0 (pure decision loss)
    for k, it in enumerate(ev):
        for a in Dm.ACTIONS:
            r = Dm.run_policy("always_" + a if a != "none" else "none", it, post, 0.0, dc)
            for ci, c in enumerate(Dm.CLASSES):
                m = it["cls"] == ci
                if m.any():
                    forced.append(dict(stream=sname, rep=k, cls=c, action=a, n=int(m.sum()), loss=float(r["loss"][m].sum())))
    for lam in LAMS:
        chosen = {}
        for pol in SIMPLE + ["learned"]:
            best = None
            for p in params_for(pol):
                o = np.mean([Dm.run_policy(pol, it, post, lam, dc, p, rng(seed, 5, si, j))["obj"].mean()
                             for j, it in enumerate(tune)])
                if best is None or o < best[0]:
                    best = (o, p)
            chosen[pol] = best[1]
        # privileged class oracle: best (action, band) per class on tune streams
        orc = {}
        for ci in range(len(Dm.CLASSES)):
            best = None
            for a in Dm.ACTIONS:
                for b in ((None,) if a == "none" else (0.0,) + BANDS):
                    par = {cj: ("none", 0.0) for cj in range(len(Dm.CLASSES))}
                    par[ci] = (a, b if b is not None else 0.0)
                    vals = []
                    for it in tune:
                        m = it["cls"] == ci
                        if m.any():
                            vals.append(Dm.run_policy("oracle_class", it, post, lam, dc, par)["obj"][m].mean())
                    o = np.mean(vals) if vals else 0.0
                    if best is None or o < best[0]:
                        best = (o, (a, b if b is not None else 0.0))
            orc[ci] = best[1]
        chosen["oracle_class"] = orc
        for cond, items in (("base", ev), ("noise_x1.5", shifted)):
            for k, it in enumerate(items):
                for pol in SIMPLE + ["learned", "oracle_class"]:
                    r = Dm.run_policy(pol, it, post, lam, dc, chosen[pol], rng(seed, 6, si, k))
                    rows.append(dict(stream=sname, cond=cond, lam=lam, policy=pol, rep=k, param=str(chosen[pol]),
                                     obj=float(r["obj"].mean()), loss=float(r["loss"].mean()),
                                     res=float(r["res"].mean()), delay=float(r["dly"].mean()), over=float(r["over"].mean()),
                                     abstain=float((r["choice"] == 2).mean()),
                                     **{f"act_{a}": float(r["acts"][:, j].mean()) for j, a in enumerate(Dm.ACTIONS)},
                                     **{f"loss_{c}": float(r["loss"][it["cls"] == ci].mean()) if (it["cls"] == ci).any() else float("nan")
                                        for ci, c in enumerate(Dm.CLASSES)}))
                cf, _ = Dm.counterfactual(it, post, lam, dc)
                rows.append(dict(stream=sname, cond=cond, lam=lam, policy="counterfactual", rep=k, param="",
                                 obj=float(cf.mean())))
    return rows, forced


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1b/results/D")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    seed = load()["meta"]["base_seed"] + (900 if a.quick else 0)
    with Pool(nproc()) as pool:
        res = pool.map(stream_job, [(s, m, seed, a.quick) for s, m in STREAMS.items()], chunksize=1)
    write_csv(f"{a.out}/policies.csv", [r for x in res for r in x[0]])
    write_csv(f"{a.out}/forced.csv", [r for x in res for r in x[1]])
    save_json(f"{a.out}/manifest.json", dict(lams=LAMS, bands=BANDS, eps=EPS, streams=STREAMS, costs=Dm.COST,
                                             delay=Dm.DELAY, loss=Dm.LOSS, cfg=Dm.default_cfg()))
    print("rows", sum(len(x[0]) for x in res))


if __name__ == "__main__":
    main()
