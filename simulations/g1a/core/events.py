"""Alarms, event-level matching, FROC and event-window AUC."""

from __future__ import annotations

import numpy as np


def alarms(score, allowed, theta, refractory):
    """Upward crossings of theta by the score while the type is relevant, with a refractory period
    (samples). A score of -inf means 'not computed' (suspended processing) and never alarms."""
    s = np.where(allowed, score, -np.inf)
    above = s > theta
    up = np.flatnonzero(above & ~np.concatenate([[False], above[:-1]]))
    keep, last = [], -10**12
    for k in up:
        if k - last >= refractory:
            keep.append(k)
            last = k
    return np.asarray(keep, int)


def match(al, events, typ, Ts, pre, deadline, weak_amp=None):
    """Event-level scoring for one type. Returns dict of counts and per-event latencies."""
    tim = al * Ts
    used = np.zeros(len(al), bool)
    ignore = np.zeros(len(al), bool)
    tp, n, lat, weak_n, weak_tp, det = 0, 0, [], 0, 0, []
    for ev in events:
        if ev["type"] != typ:
            continue
        lo, hi = ev["onset"] - pre, ev["onset"] + deadline
        inw = (tim >= lo) & (tim <= hi)
        if not ev["consequential"]:
            ignore |= inw
            continue
        n += 1
        w = weak_amp is not None and ev["amp"] < weak_amp
        weak_n += w
        cand = np.flatnonzero(inw & ~used)
        hit = len(cand) > 0
        if hit:
            used[cand[0]] = True
            used |= inw  # further alarms in the same window are duplicates, not false alarms
            tp += 1
            weak_tp += w
            lat.append(tim[cand[0]] - ev["onset"])
        det.append(hit)
    fa = int((~used & ~ignore).sum())
    return dict(n_events=n, tp=tp, fa=fa, n_alarms=len(al), latency=lat, weak_n=weak_n, weak_tp=weak_tp, detected=det)


def episode_eval(score, ep, typ, theta, sc):
    Ts = ep["cfg"]["time"]["Ts"]
    allowed = ep["obj"][:, typ]
    al = alarms(score, allowed, theta, int(round(sc["refractory"][typ] / Ts)))
    m = match(al, ep["events"], typ, Ts, sc["pre"][typ], sc["deadline"][typ], sc["weak_amp"] if typ == 0 else None)
    m["hours"] = allowed.sum() * Ts / 3600.0
    return m


def thresholds_from(scores, n=60):
    v = np.concatenate([s[np.isfinite(s)] for s in scores])
    if len(v) == 0:
        return np.array([np.inf])
    q = np.quantile(v, np.concatenate([np.linspace(0.5, 0.99, n // 2), 1 - np.logspace(-2, -5.5, n // 2)]))
    return np.unique(q)


def froc(scores, eps, typ, sc, thetas):
    """Pooled recall and false alarms per hour for each threshold."""
    out = []
    for th in thetas:
        tp = n = fa = 0
        h = 0.0
        for s, ep in zip(scores, eps):
            m = episode_eval(s, ep, typ, th, sc)
            tp += m["tp"]
            n += m["n_events"]
            fa += m["fa"]
            h += m["hours"]
        out.append((th, tp / max(n, 1), fa / max(h, 1e-9), n))
    return np.array(out)


def theta_for_fa(curve, target):
    """Lowest threshold whose pooled FA/h does not exceed the target (most sensitive admissible)."""
    ok = curve[curve[:, 2] <= target]
    if len(ok) == 0:
        return float(curve[:, 0].max())
    return float(ok[:, 0].min())


def recall_at_fa(curve, target):
    """Interpolated recall at a given FA/h on a FROC curve (step: best recall with FA <= target)."""
    ok = curve[curve[:, 2] <= target]
    return float(ok[:, 1].max()) if len(ok) else 0.0


def event_auc(scores, eps, typ, sc):
    """P(max score in a consequential event window > max score in an event-free block of equal
    length), pooled. A threshold-free measure of retained decision-relevant information."""
    pos, neg = [], []
    for s, ep in zip(scores, eps):
        Ts = ep["cfg"]["time"]["Ts"]
        K = len(s)
        allowed = ep["obj"][:, typ]
        L = int(round((sc["pre"][typ] + sc["deadline"][typ]) / Ts))
        busy = np.zeros(K, bool)
        for ev in ep["events"]:
            if ev["type"] != typ:
                continue
            a = int(round((ev["onset"] - sc["pre"][typ]) / Ts))
            b = int(round((ev["onset"] + sc["deadline"][typ]) / Ts)) + 1
            busy[max(a - L, 0):min(b + L, K)] = True
            if ev["consequential"] and a >= 0 and b <= K and allowed[a:b].all():
                v = s[a:b]
                pos.append(np.max(v) if np.isfinite(v).any() else -np.inf)
        free = allowed & ~busy
        for k0 in range(0, K - L, L):
            if free[k0:k0 + L].all():
                v = s[k0:k0 + L]
                neg.append(np.max(v) if np.isfinite(v).any() else -np.inf)
    if not pos or not neg:
        return np.nan, len(pos)
    pos, neg = np.asarray(pos), np.asarray(neg)
    allv = np.concatenate([pos, neg])
    finite_min = np.nanmin(allv[np.isfinite(allv)]) if np.isfinite(allv).any() else 0.0
    pos = np.where(np.isfinite(pos), pos, finite_min - 1)
    neg = np.where(np.isfinite(neg), neg, finite_min - 1)
    order = np.argsort(np.concatenate([pos, neg]), kind="mergesort")
    ranks = np.empty(len(order))
    vals = np.concatenate([pos, neg])[order]
    # average ranks for ties
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1] == vals[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    rp = ranks[:len(pos)].sum()
    auc = (rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))
    return float(auc), len(pos)
