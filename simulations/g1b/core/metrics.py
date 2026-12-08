"""Alarm extraction, event matching and quality metrics (audit side of the boundary).

An alarm is (type, location, t_obs, t_arr): t_obs is the block of the newest observation it used,
t_arr the block at which it reaches the operator at the sink (inf if undeliverable). Observation and
arrival timestamps are kept separately throughout.

* An alarm is *true* if an event of the same type lies within `radius` hops of its location and its
  t_obs is inside the event's active window [t0 - 1, t0 + active]. Unmatched alarms are clustered
  (same type, <= dedup_hops, <= dedup_blocks) and each cluster is one false alarm.
* An event is *detected (delivered)* if a true alarm for it has t_arr <= t0 + deadline, and
  *detected locally* if a true alarm has t_obs + its decision-side data delay <= t0 + deadline
  (regardless of whether it reached the sink).
"""

from __future__ import annotations

import numpy as np

ACTIVE = {"L": 2, "CN": 2, "CF": 2, "P": 10, "W": 100, "X": 2}


def crossings(s, thr, refractory):
    """Upward crossings of thr per row with a refractory period. Returns list of (i, t, value)."""
    out = []
    above = s > thr
    up = above.copy()
    up[:, 1:] &= ~above[:, :-1]
    for i in np.flatnonzero(up.any(1)):
        last = -10**9
        for t in np.flatnonzero(up[i]):
            if t - last >= refractory:
                out.append((int(i), int(t), float(s[i, t])))
                last = t
    return out


def make_alarms(typ, s, thr, refractory, t_arr_fn, data_delay):
    al = []
    for i, t, v in crossings(s, thr, refractory):
        al.append(dict(type=typ, loc=i, t_obs=t, t_arr=t_arr_fn(i, t), t_loc=t + data_delay[i], v=v))
    return al


def match(alarms, events, H, cfg, types=None):
    """Returns per-event detection flags and per-alarm truth; false-alarm clusters per type."""
    ev_cfg = cfg["events"]
    dh, db = cfg["detect"]["dedup_hops"], cfg["detect"]["dedup_blocks"]
    by_type, t0s = {}, {}
    for k, e in enumerate(events):
        by_type.setdefault(e["type"], []).append(k)
    for typ, ks in by_type.items():
        ks.sort(key=lambda k: events[k]["t0"])
        t0s[typ] = np.array([events[k]["t0"] for k in ks])
    det = np.zeros(len(events), bool)
    det_loc = np.zeros(len(events), bool)
    lat = np.full(len(events), np.nan)
    truth = np.zeros(len(alarms), bool)
    for a_i, a in enumerate(alarms):
        typ = a["type"]
        if typ not in by_type:
            continue
        rad = ev_cfg[typ]["radius"]
        lo = np.searchsorted(t0s[typ], a["t_obs"] - ACTIVE[typ], "left")
        hi = np.searchsorted(t0s[typ], a["t_obs"] + 1, "right")
        for k in by_type[typ][lo:hi]:
            e = events[k]
            ref = [e["loc"]] if typ == "W" else e["nodes"]
            if H[a["loc"], ref].min() > rad:
                continue
            truth[a_i] = True
            dl = e["t0"] + ev_cfg[typ]["deadline"]
            if a["t_arr"] <= dl:
                if not det[k] or a["t_arr"] - e["t0"] < lat[k]:
                    lat[k] = a["t_arr"] - e["t0"]
                det[k] = True
            if a["t_loc"] <= dl:
                det_loc[k] = True
    fa = {}
    for typ in (types or ev_cfg.keys()):
        fl = sorted([a for a, tr in zip(alarms, truth) if not tr and a["type"] == typ], key=lambda a: a["t_obs"])
        n, reps = 0, []
        for a in fl:
            if any(abs(a["t_obs"] - r["t_obs"]) <= db and H[a["loc"], r["loc"]] <= dh for r in reps[-20:]):
                continue
            reps.append(a)
            n += 1
        fa[typ] = n
    return det, det_loc, lat, truth, fa


def fa_rate(n_fa, N, T):
    """False alarms per node per 100 000 blocks."""
    return n_fa / (N * T) * 1e5
