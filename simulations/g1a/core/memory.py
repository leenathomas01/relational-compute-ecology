"""Experiment C: selective memory under changing relevance.

A long 1 Hz stream with six cue channels (noise SD 1; cues are single-sample pulses, half weak) and
an observable outcome event E. Which cue types predict E, and at which lag, changes across phases:

  P1   [0, 6000)       cue0 -> E after 30 s, cue1 -> E after 600 s, rare cue3 -> E after 300 s
  gap  [6000, 9000)    quiet: no cues, no events
  P2   [9000, 15000)   same relations; cue2 (previously irrelevant) -> E after 100 s;
                       from 12000 cue0 is misleading (still appears, no E follows)
  P3   [15000, 21000)  cue3 becomes common (rate x25) and non-predictive; cue1 relation continues

Cue rates (per s): cue0 1/300, cue1 1/600, cue2 1/300, cue3 1/1500 (1/40 in P3), cue4-5 1/150 (never
predictive); relations hold with probability 0.9 (rare cue3: 1.0); spontaneous outcomes 1/5000 s.

Memory (bounded state, explicit deletion) is separated from fading state (traces) and from
persistent learned parameters (an online RLS risk model trained on delayed labels). The audit log
(ground truth of every cue and outcome) is outside the system boundary and used only for scoring.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

NT = 6
T_END = 21000
PHASES = dict(P1=(0, 6000), gap=(6000, 9000), P2=(9000, 15000), P3=(15000, 21000))
SWITCH_MISLEAD = 12000
BINS = np.array([0, 10, 20, 40, 70, 120, 200, 350, 600, 1000, 1700, 3000])  # age bins (s)
H = 60  # prediction horizon: target(t) = E in (t, t+H]


def rates_at(t):
    """Cue rates (per s) by type at time t."""
    r = np.array([1 / 300, 1 / 600, 1 / 300, 1 / 1500, 1 / 150, 1 / 150])
    if PHASES["gap"][0] <= t < PHASES["gap"][1]:
        return np.zeros(NT)
    if t >= PHASES["P3"][0]:
        r = r.copy()
        r[3] = 1 / 40
    return r


def relations_at(t):
    """{type: (lag, prob)} of predictive cues at cue time t."""
    rel = {}
    if PHASES["gap"][0] <= t < PHASES["gap"][1]:
        return rel
    if t < SWITCH_MISLEAD:
        rel[0] = (30, 0.9)
    rel[1] = (600, 0.9)
    if t < PHASES["P3"][0]:
        rel[3] = (300, 1.0)
    if PHASES["P2"][0] <= t < PHASES["P3"][0]:
        rel[2] = (100, 0.9)
    return rel


def generate(seed_seq):
    r = np.random.default_rng(seed_seq)
    obs = r.standard_normal((T_END, NT))
    cues, events = [], []
    for t in range(T_END):
        rt = rates_at(t)
        hit = r.random(NT) < rt
        for j in np.flatnonzero(hit):
            weak = r.random() < 0.5
            a = r.uniform(1.5, 2.5) if weak else r.uniform(4.0, 6.0)
            obs[t, j] += a
            rel = relations_at(t)
            pred, out = False, None
            if j in rel and r.random() < rel[j][1]:
                pred, out = True, t + rel[j][0]
                if out < T_END:
                    events.append((out, j, rel[j][0], t))
            cues.append(dict(t=t, type=int(j), amp=a, weak=weak, predictive=j in rel, lag=rel[j][0] if j in rel else None,
                             outcome=out))
    for t in np.flatnonzero(r.random(T_END) < 1 / 5000):
        if not (PHASES["gap"][0] <= t < PHASES["gap"][1]):
            events.append((int(t), -1, None, None))
    events.sort()
    e = np.zeros(T_END, bool)
    for ev in events:
        e[ev[0]] = True
    return dict(obs=obs, cues=cues, events=events, e=e)


# ------------------------------------------------------------------ memory policies
def detect(obs, th):
    k, j = np.nonzero(obs > th)
    return [(int(t), int(c), float(obs[t, c])) for t, c in zip(k, j)]


def item_features(items, intervals, T):
    """Type x age-bin max amplitude of items present in memory. intervals[i] = (store, evict)."""
    F = np.zeros((T, NT * (len(BINS) - 1)))
    for (t, j, a), (s, ev) in zip(items, intervals):
        for b in range(len(BINS) - 1):
            lo, hi = max(s, t + BINS[b]), min(ev, t + BINS[b + 1], T)
            if hi > lo:
                col = j * (len(BINS) - 1) + b
                F[lo:hi, col] = np.maximum(F[lo:hi, col], a)
    return F


def store_fifo(items, slots, T):
    iv = []
    for i, it in enumerate(items):
        ev = items[i + slots][0] if i + slots < len(items) else T
        iv.append((it[0], ev))
    return iv


def store_reservoir(items, slots, T, rng):
    """Vitter's algorithm R: uniform sample of all items seen so far."""
    slot_item = [-1] * slots
    ev = [T] * len(items)
    for i, it in enumerate(items):
        if i < slots:
            slot_item[i] = i
        else:
            k = rng.integers(0, i + 1)
            if k < slots:
                ev[slot_item[k]] = it[0]
                slot_item[k] = i
            else:
                ev[i] = it[0]  # never stored
    return [(it[0], e) for it, e in zip(items, ev)]


def store_reinforced(items, slots, T, e_times, window=1000):
    """Slots with strength; each observed outcome E adds 1 to every stored item aged <= window.
    Eviction: lowest strength, then oldest. Returns intervals and the final usefulness statistic."""
    ev = [T] * len(items)
    mem = []  # list of [item index, strength]
    ei = 0
    e_times = list(e_times)
    reinforced_ever = np.zeros(len(items), bool)
    for i, it in enumerate(items):
        while ei < len(e_times) and e_times[ei] <= it[0]:
            te = e_times[ei]
            for m in mem:
                if te - items[m[0]][0] <= window:
                    m[1] += 1
                    reinforced_ever[m[0]] = True
            ei += 1
        if len(mem) >= slots:
            k = min(range(len(mem)), key=lambda q: (mem[q][1], items[mem[q][0]][0]))
            ev[mem[k][0]] = it[0]
            mem.pop(k)
        mem.append([i, 0.0])
    return [(it[0], e) for it, e in zip(items, ev)], reinforced_ever


def store_protected(items, slots, reserved, T, rare_rate=1 / 1000, warm=500):
    """Event store with `reserved` protected slots for items of currently rare types (type frequency,
    estimated causally from counts, below rare_rate); other items use FIFO common slots."""
    counts = np.zeros(NT)
    ev = [T] * len(items)
    common, prot = [], []
    for i, (t, j, a) in enumerate(items):
        rate = counts[j] / max(t, warm)
        counts[j] += 1
        q, cap = (prot, reserved) if rate < rare_rate else (common, slots - reserved)
        if len(q) >= cap:
            ev[q.pop(0)] = t
        q.append(i)
    return [(it[0], e) for it, e in zip(items, ev)]


def traces(obs, taus, th):
    u = np.maximum(obs - th, 0.0)
    out = []
    for tau in taus:
        a = np.exp(-1.0 / tau)
        out.append(lfilter([1 - a], [1, -a], u, axis=0))
    return np.concatenate(out, 1)


def trailing_max(x, L):
    """max(x[t-L+1..t]) along axis 0 (-inf padding before the start)."""
    from scipy.ndimage import maximum_filter1d
    return maximum_filter1d(x, size=L, axis=0, mode="constant", cval=-np.inf, origin=(L - 1) // 2)


def raw_buffer_features(obs, B, th=0.0):
    """Type x age-bin max of raw samples still inside a FIFO buffer of the last B samples (ages < B),
    thresholded at th when read (relu(max - th)) so that the features are sparse."""
    T = len(obs)
    nb = len(BINS) - 1
    F = np.zeros((T, NT * nb))
    for b in range(nb):
        lo, hi = BINS[b], min(BINS[b + 1], B)
        if hi <= lo:
            continue
        m = trailing_max(obs, hi - lo)
        sh = np.full_like(m, -np.inf)
        sh[lo:] = m[:T - lo] if lo else m
        for j in range(NT):
            F[:, j * nb + b] = np.maximum(sh[:, j] - th, 0.0)
    return F


# ------------------------------------------------------------------ learner
def rls_online(F, y_obs, lam=0.9995, delta=10.0, stats=None):
    """Online RLS on scaled (not centred) features; the label for time t becomes available at t + H.
    Features are only scaled so that 'no memory content' is the zero vector: during quiet periods the
    learner then only adjusts its bias instead of re-fitting every weight to an artificial pattern.
    Returns predictions made with weights available at each t."""
    T, nf = F.shape
    _, sd = stats if stats is not None else (None, F.std(0) + 1e-9)
    Z = np.concatenate([F / sd, np.ones((T, 1))], 1)
    w = np.zeros(nf + 1)
    P = np.eye(nf + 1) * delta
    pred = np.empty(T)
    for t in range(T):
        pred[t] = Z[t] @ w
        s = t - H
        if s >= 0:
            z = Z[s]
            Pz = P @ z
            g = Pz / (lam + z @ Pz)
            w = w + g * (y_obs[s] - z @ w)
            P = (P - np.outer(g, Pz)) / lam
            if np.trace(P) > 1e6:
                P *= 1e6 / np.trace(P)
    return pred, w


def target(e):
    """y(t) = 1 if an outcome occurs in (t, t+H]."""
    T = len(e)
    c = np.concatenate([[0], np.cumsum(e)])
    t = np.arange(T)
    return (c[np.minimum(t + H + 1, T)] - c[t + 1]) > 0


def assoc_online(F, y_obs, lam=0.9999, stats=None, prior=5.0):
    """Count-based association learner (persistent parameters: 2 per feature + 2 for the base rate).
    For each feature f, with forgetting lam and labels delayed by H:
        w_f = (sum y*z_f + prior*base) / (sum z_f + prior) - base,   base = forgotten mean of y
    Risk(t) = sum_f w_f z_f(t), z = features scaled by their development SD. Each feature is learned
    independently, which makes the learner sample-efficient and identical for every memory policy."""
    T, nf = F.shape
    _, sd = stats if stats is not None else (None, F.std(0) + 1e-9)
    Z = np.maximum(F / sd, 0.0)
    num = np.zeros(nf)
    den = np.zeros(nf)
    ys, n = 0.0, 0.0
    pred = np.empty(T)
    w = np.zeros(nf)
    for t in range(T):
        pred[t] = Z[t] @ w
        s = t - H
        if s >= 0:
            z, yy = Z[s], y_obs[s]
            num = lam * num + yy * z
            den = lam * den + z
            ys, n = lam * ys + yy, lam * n + 1.0
            base = ys / max(n, 1e-9)
            w = (num + prior * base) / (den + prior) - base
    return pred, w
