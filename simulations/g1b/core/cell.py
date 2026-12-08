"""Evaluation of one (architecture, setting, size, condition) cell into flat per-episode rows."""

from __future__ import annotations

import numpy as np

from . import run as RN
from .env import TYPES
from .ledger import FIELDS


def rows_from(evals, arch, N, cond, thr_kind):
    out = []
    for x in evals:
        r = x["rec"]
        ev = r["events"]
        row = dict(arch=arch, N=N, cond=cond, dep=r["dep"], ep=r["ep"], T=r["T"], thr=thr_kind,
                   n_alarms=len(x["alarms"]))
        for t in TYPES:
            m = np.array([e["type"] == t for e in ev], bool)
            ob = np.array([e["observed"] for e in ev], bool)
            mo = m & ob
            row[f"{t}_n"] = int(mo.sum())
            row[f"{t}_det"] = int(x["det"][mo].sum())
            row[f"{t}_detloc"] = int(x["det_loc"][mo].sum())
            row[f"{t}_acc"] = int(r["acc"][mo].sum())
            row[f"{t}_accdet"] = int((x["det"] & r["acc"])[mo].sum())
            row[f"{t}_nun"] = int((m & ~ob).sum())
            row[f"{t}_detun"] = int(x["det"][m & ~ob].sum())
            row[f"{t}_fa"] = int(x["fa"].get(t, 0))
            lat = x["lat"][mo & x["det"]]
            row[f"{t}_latsum"] = float(lat.sum())
            row[f"{t}_alarms"] = int(sum(a["type"] == t for a in x["alarms"]))
            late = mo & np.array([e["t0"] >= r["T"] // 2 for e in ev], bool)
            row[f"{t}_n2"] = int(late.sum())
            row[f"{t}_det2"] = int(x["det"][late].sum())
        L = x["ledger"]
        for f in FIELDS:
            row[f] = float(L[f])
        row["tx"] = float(L.tx)
        for f in ("tx_data", "tx_adapt", "learned"):
            row["setup_" + f] = float(r["setup"][f])
        out.append(row)
    return out


def eval_cell(arch, prm, thr, cfg, split, N, deps, cond=None, cond_name="base", prepared=None, matched=True):
    recs = RN.collect(arch, prm, cfg, split, N, deps, cond, prepared=prepared)
    rows = rows_from(RN.evaluate(recs, thr, cfg), arch, N, cond_name, "tune")
    if matched:
        thr_m = RN.tune_thresholds(recs, cfg)
        rows += rows_from(RN.evaluate(recs, thr_m, cfg), arch, N, cond_name, "matched")
    return rows
