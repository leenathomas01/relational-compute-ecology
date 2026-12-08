"""Experiment harness: development phase, scored episodes, threshold calibration, evaluation records."""

from __future__ import annotations

import numpy as np

from . import arch as A
from .env import TYPES, Deployment, Episode
from .ledger import Ledger
from .metrics import fa_rate, make_alarms, match


def episode_ids(cfg):
    p = cfg["protocol"]
    return list(range(p["n_dev"])), list(range(p["n_dev"], p["n_dev"] + p["n_scored"]))


def collect(name, prm, cfg, split, N, deps, cond=None, keep_view=False, prepared=None):
    """Run development + scored episodes for each deployment. Returns a list of per-episode records."""
    dev_ids, sc_ids = episode_ids(cfg)
    recs = []
    for d in deps:
        D = Deployment(cfg, split, N, d)
        if prepared is not None and d in prepared:
            st, Ls = prepared[d]
        else:
            dev = [Episode(D, e, cfg) for e in dev_ids]   # development data never carry the test condition
            st, Ls = A.prepare(name, prm, D, cfg, dev)
        for e in sc_ids:
            ep = Episode(D, e, cfg, cond)
            s, dec, dd, V, L = A.run_episode(name, prm, st, ep, cfg, seed=d * 131 + e)
            rec = dict(dep=d, ep=e, N=N, T=ep.T, scores=s, dec=dec, dd=dd, events=ep.events, H=D.net.H,
                       net=D.net, arr={t: V.vis.arrival(dec[t], dd[t]) for t in TYPES}, ledger=L, setup=Ls,
                       acc=V.accessible(ep.events), st=st if keep_view else None,
                       view=V if keep_view else None, episode=ep if keep_view else None)
            recs.append(rec)
    return recs


def alarms_for(rec, thr, cfg, types=TYPES):
    R = cfg["detect"]["refractory"]
    out = []
    for t in types:
        if not np.isfinite(thr.get(t, np.inf)):
            continue
        ref = max(R, cfg["events"][t]["deadline"]) if t == "W" else R
        out += make_alarms(t, rec["scores"][t], thr[t], ref, rec["arr"][t], rec["dd"][t])
    return out


def evaluate(recs, thr, cfg, types=TYPES):
    """Per-episode metrics with fixed thresholds."""
    rows = []
    for r in recs:
        al = alarms_for(r, thr, cfg, types)
        det, det_loc, lat, truth, fa = match(al, r["events"], r["H"], cfg, types)
        L = Ledger().merge(r["ledger"])
        A.add_alarm_costs(al, r["dec"], r["net"], L)
        rows.append(dict(rec=r, alarms=al, det=det, det_loc=det_loc, lat=lat, truth=truth, fa=fa, ledger=L))
    return rows


def type_counts(rows, typ, observed_only=True, field="det"):
    """Per-episode (detected, total) arrays for one type."""
    d, n = [], []
    for x in rows:
        ev = x["rec"]["events"]
        m = np.array([e["type"] == typ and (e["observed"] or not observed_only) for e in ev], bool)
        d.append(float(x[field][m].sum()) if m.any() else 0.0)
        n.append(float(m.sum()))
    return np.array(d), np.array(n)


def fa_counts(rows, typ):
    return np.array([float(x["fa"].get(typ, 0)) for x in rows]), np.array([x["rec"]["N"] * x["rec"]["T"] / 1e5 for x in rows])


def tune_thresholds(recs, cfg, types=TYPES, iters=14):
    """Lowest threshold per type whose pooled false-alarm rate is <= fa_target on these episodes (bisection)."""
    tgt = cfg["protocol"]["fa_target"]
    thr = {}
    for t in types:
        hi = max(float(np.max(r["scores"][t])) for r in recs) + 1e-6
        if hi <= 0:
            thr[t] = np.inf
            continue
        lo = 1e-3
        if _fa_at(recs, t, lo, cfg) <= tgt:
            thr[t] = lo
            continue
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if _fa_at(recs, t, mid, cfg) <= tgt:
                hi = mid
            else:
                lo = mid
        thr[t] = hi
    return thr


def _fa_at(recs, t, th, cfg):
    n, den = 0.0, 0.0
    for r in recs:
        al = alarms_for(r, {t: th}, cfg, (t,))
        _, _, _, _, fa = match(al, r["events"], r["H"], cfg, (t,))
        n += fa[t]
        den += r["N"] * r["T"]
    return n / den * 1e5


def summarize(rows, cfg, types=TYPES):
    out = {}
    for t in types:
        d, n = type_counts(rows, t)
        f, fd = fa_counts(rows, t)
        out[t] = dict(recall=d.sum() / max(n.sum(), 1), n=n.sum(), fa=f.sum() / max(fd.sum(), 1e-9))
    return out


def macro(summary, types=TYPES):
    v = [summary[t]["recall"] for t in types if summary[t]["n"] > 0]
    return float(np.mean(v)) if v else np.nan


def per_block(rows, key):
    tot = sum(x["ledger"][key] if key in x["ledger"] else getattr(x["ledger"], key) for x in rows)
    blocks = sum(x["rec"]["T"] for x in rows)
    return tot / blocks


def tx_per_block(rows):
    return sum(x["ledger"].tx for x in rows) / sum(x["rec"]["T"] for x in rows)
