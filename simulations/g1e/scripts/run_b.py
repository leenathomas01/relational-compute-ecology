"""Experiment B — compositional generalization (held-out combinations)."""
import argparse
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, save_json, write_csv  # noqa: E402
from core import models as M  # noqa: E402
from core.worlds import FAMILIES, build, public  # noqa: E402


def ctx_for(cfg, w, dev):
    K, L = w.K, w.L
    H, seen, sig2 = M.fit_modules(dev, K, L)
    return dict(K=K, L=L, H=H, seen=seen, sig2=sig2, seed=w.seed)


def evaluate(cfg, fam, split, idx, methods, prms):
    w, edges, dev, test, groups = build(cfg, fam, split, idx)
    pdev = [public(s) for s in dev]
    ctx = ctx_for(cfg, w, pdev)
    rows = []
    for g, scs in test.items():
        rows.append(dict(fam=fam, world=idx, method="ORACLE", setting="", group=g,
                         nrmse=M.nrmse_pool([s["yc"] for s in scs], [s["y"] for s in scs])))
    for m in methods:
        for prm in prms[m]:
            t0 = time.time()
            mdl = M.FIT[m](pdev, ctx, prm)
            for g, scs in test.items():
                pr = [mdl.predict(public(s, keep_active=False)) for s in scs]
                r = dict(fam=fam, world=idx, method=m, setting=prm, group=g, nrmse=M.nrmse_pool(pr, [s["y"] for s in scs]),
                         params=mdl.info.get("params"), ops=mdl.info.get("ops"), mixers=mdl.info.get("mixers"),
                         selected=mdl.info.get("selected"), sec=round(time.time() - t0, 2))
                if m == "CMP":
                    idf = mdl.info["ident"]
                    ps = groups[g]
                    r["ident_frac"] = float(np.mean([idf.get(p, True) for p in ps])) if ps and len(ps[0]) == 2 else 1.0
                rows.append(r)
    return rows


def _job(a):
    return evaluate(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1e/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    B = cfg["B"]
    tsplit, esplit = ("dev", "dev") if a.quick else ("tune", "eval")
    nt, ne = (3, 4) if a.quick else (B["tune_worlds"], B["eval_worlds"])
    meths = M.B_METHODS
    # tuning on B2 and B3 held-out combinations, median NRMSE
    jobs = [(cfg, f, tsplit, i, [m for m in meths if len(M.SETTINGS[m]) > 1], M.SETTINGS) for f in ("B2", "B3") for i in range(nt)]
    with Pool(nproc()) as p:
        trows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/B/tuning.csv", trows)
    sel = {}
    for m in meths:
        if len(M.SETTINGS[m]) == 1:
            sel[m] = M.SETTINGS[m][0]
            continue
        sc = {str(s): np.median([r["nrmse"] for r in trows if r["method"] == m and str(r["setting"]) == str(s) and r["group"] == "heldout"])
              for s in M.SETTINGS[m]}
        best = min(sc, key=sc.get)
        sel[m] = next(s for s in M.SETTINGS[m] if str(s) == best)
    save_json(f"{a.out}/B/selected.json", sel)
    print("selected", sel)
    prms = {m: [sel[m]] for m in meths}
    jobs = [(cfg, f, esplit, i, meths, prms) for f in FAMILIES for i in range(ne)]
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/B/eval.csv", rows)
    for f in FAMILIES:
        for g in ("heldout", "disjoint", "within", "familiar", "single"):
            rr = [r for r in rows if r["fam"] == f and r["group"] == g]
            if rr:
                print(f, g, {m: round(float(np.median([r["nrmse"] for r in rr if r["method"] == m])), 3) for m in ["ORACLE"] + meths})


if __name__ == "__main__":
    main()
