"""Experiment A architectures: same sensor access, objectives, deadlines and development data.

Each architecture produces, per episode, a score array (K, 3) for event types A, B, S (-inf where
the score is not computed) and a resource Ledger. Scores for A and B use channels 0-2; scores for S
use channel 3 (S manifests only there). Alarm thresholds are chosen afterwards on the tune split.

    CSD  continuous sampled digital detection: windowed raw taps + linear scorer, every sample
    ETD  optimized event-triggered digital detection: front-end comparator wakes the CSD scorer
         (with a pre-trigger buffer); slow path decimated to block rate
    TPD  threshold + persistence detectors (no learning)
    MLB  multi-timescale linear exponential-filter bank + linear scorer
    TMB  thresholded/rectified multi-timescale bank + linear scorer
    SRB  selective retention: short rectified bank + bounded precursor-item memory + coarse slow summary
    AHR  adaptive hierarchy: SRB representation recruited by a cheap front-end detector; the slow path
         runs only while S is consequential (avoidance)
"""

from __future__ import annotations

import numpy as np

from .learn import Standardizer, labels, ridge_balanced
from .ledger import Ledger
from .sig import ema, ema_runs, hold, run_true

TAUS = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0)
SHORT = (0.3, 1.0, 3.0)
WIN = {0: (-0.5, 2.0), 1: (0.0, 4.0), 2: (-10.0, 30.0)}  # training label windows
BASE_TAU, SLOW_BASE_TAU = 60.0, 600.0
CSD_LAGS = tuple(range(0, 100, 4))         # 25 taps over 10 s per fast channel
SLOW_BLOCK, SLOW_TAPS = 20, 60             # CSD/ETD slow path: 2 s blocks, 120 s history
SUM_BLOCK, SUM_SLOTS = 100, 60             # SRB/AHR slow summary: 10 s blocks, 10 min ring
MEM_SLOTS, MEM_BINS = 8, ((1.0, 3.0), (3.0, 5.0), (5.0, 8.0))
PRE_W = 60                                 # pre-trigger buffer (6 s)
STRIDE = 3                                 # training subsampling


# ------------------------------------------------------------------ preprocessing
def pre(ep):
    X = ep["X"].astype(float)
    Ts = ep["cfg"]["time"]["Ts"]
    d = X[:, :3] - ema(X[:, :3], BASE_TAU, Ts)
    d3 = X[:, 3] - ema(X[:, 3], SLOW_BASE_TAU, Ts)
    return d, d3, X[:, 3], Ts


def block_means(x, B, start=0):
    """Causal block means: value at k is the mean of the last completed block (blocks start at `start`)."""
    K = len(x)
    out = np.full(K, np.nan)
    n = (K - start) // B
    if n <= 0:
        return out, np.zeros(K, bool), np.zeros(0), np.zeros(0, int)
    m = x[start:start + n * B].reshape(n, B).mean(1)
    upd = np.zeros(K, bool)
    ends = start + (np.arange(n) + 1) * B - 1
    upd[ends] = True
    idx = np.cumsum(upd) - 1  # index of last completed block at k
    ok = idx >= 0
    out[ok] = m[idx[ok]]
    return out, upd, m, ends


def coinc(d):
    """Fast inputs: the three baseline-removed channels plus two cross-channel coincidence inputs
    (min(d0, d1) and min(-d0, -d1)), given to every architecture that uses learned scorers."""
    return np.concatenate([d, np.min(d[:, :2], 1, keepdims=True), np.min(-d[:, :2], 1, keepdims=True)], 1)


def rect_fast(d, th):
    c = coinc(d)
    return np.concatenate([np.maximum(d - th, 0), np.maximum(-d - th, 0), np.maximum(c[:, 3:] - th, 0)], 1)


N_FAST_IN = 5   # inputs of linear fast banks
N_RECT_IN = 8   # inputs of rectified fast banks


def csd_fast(d):
    u = coinc(d)
    return np.concatenate([np.stack([np.concatenate([np.zeros(l), u[:len(u) - l, c]]) if l else u[:, c] for l in CSD_LAGS], 1)
                           for c in range(u.shape[1])], 1)


def csd_slow(d3):
    """60 taps of 2 s block means of the baseline-removed slow channel (updates every block)."""
    K = len(d3)
    _, upd, m, ends = block_means(d3, SLOW_BLOCK)
    F = np.zeros((K, SLOW_TAPS))
    nb = np.cumsum(upd)  # number of completed blocks at k
    for j in range(SLOW_TAPS):
        i = nb - 1 - j
        ok = i >= 0
        F[ok, j] = m[i[ok]]
    return F


def bank(u, taus, Ts):
    return np.concatenate([ema(u, t, Ts, x0=0.0) for t in taus], 1)


def rect(d, th):
    return np.concatenate([np.maximum(d - th, 0), np.maximum(-d - th, 0)], 1)


def precursor_items(d2, th):
    """Bounded precursor memory: runs of d2 > th become items (start, store time = run end, peak)."""
    s, n = run_true(d2 > th)
    return [(int(a), int(a + l), float(d2[a:a + l].max())) for a, l in zip(s, n)]


def memory_features(items, K, Ts, slots=MEM_SLOTS):
    F = np.zeros((K, len(MEM_BINS)))
    for i, (st, store, amp) in enumerate(items):
        evict = items[i + slots][1] if i + slots < len(items) else K  # FIFO: evicted when `slots` newer stored
        for b, (lo, hi) in enumerate(MEM_BINS):
            a = max(store, st + int(round(lo / Ts)))
            e = min(evict, st + int(round(hi / Ts)), K)
            if e > a:
                F[a:e, b] = np.maximum(F[a:e, b], amp)
    return F


def slow_summary(x3, active=None):
    """SRB/AHR slow features from a 60-slot ring of 10 s block means of the raw slow channel.
    If `active` is given, blocks are only formed while active (history before resumption is lost).
    Returns features (held between block updates), update mask, and validity mask (a block exists
    in the current active run)."""
    K = len(x3)
    if active is None:
        active = np.ones(K, bool)
    F = np.zeros((K, 4))
    upd = np.zeros(K, bool)
    valid = np.zeros(K, bool)
    s, n = run_true(active)
    for a, l in zip(s, n):
        nb = l // SUM_BLOCK
        if nb == 0:
            continue
        m = x3[a:a + nb * SUM_BLOCK].reshape(nb, SUM_BLOCK).mean(1)
        for j in range(nb):
            ring = m[max(0, j - SUM_SLOTS + 1):j + 1][::-1]  # newest first, only blocks of this run
            g = lambda lo, hi: ring[min(lo, len(ring) - 1):min(hi, len(ring))].mean() if len(ring) > lo else ring[-1]  # noqa: E731
            now = ring[:2].mean()
            f = [now - g(30, 60), now - g(6, 12), now - g(12, 30), ring[0] - ring[:6].mean()]
            k = a + (j + 1) * SUM_BLOCK - 1
            e = a + l if j == nb - 1 else k + SUM_BLOCK
            F[k:e] = f
            upd[k] = True
            valid[k:e] = True
    return F, upd, valid


# ------------------------------------------------------------------ scorers
class Scorer:
    def __init__(self, alpha):
        self.alpha = alpha

    def fit(self, Fs, ys, uses):
        F = np.concatenate([f[u][::STRIDE] for f, u in zip(Fs, uses)])
        y = np.concatenate([yy[u][::STRIDE] for yy, u in zip(ys, uses)])
        self.st = Standardizer(F)
        self.w = ridge_balanced(self.st(F), y, self.alpha)
        return self

    def __call__(self, F):
        return self.st(F) @ self.w

    @property
    def n(self):
        return len(self.w)


# ------------------------------------------------------------------ architectures
class Arch:
    name = "?"
    grid = [{}]

    def __init__(self, **hp):
        self.hp = hp

    # features(ep) -> {"fast": (K,F), "slow": (K,G)} computed as if always active (for training)
    def fit(self, eps):
        feats = [self.features(e) for e in eps]
        self.sc = {}
        for typ in (0, 1, 2):
            key = "slow" if typ == 2 else "fast"
            ys, us = zip(*[labels(e, typ, WIN[typ]) for e in eps])
            self.sc[typ] = Scorer(self.hp.get("alpha", 10.0)).fit([f[key] for f in feats], ys, us)
        return self


class CSD(Arch):
    name = "CSD"
    grid = [{"alpha": a} for a in (0.1, 1.0, 10.0, 100.0)]

    def features(self, ep):
        d, d3, x3, Ts = pre(ep)
        return {"fast": csd_fast(d), "slow": csd_slow(d3)}

    def run(self, ep):
        f = self.features(ep)
        K = len(ep["t"])
        S = np.stack([self.sc[0](f["fast"]), self.sc[1](f["fast"]), self.sc[2](f["slow"])], 1)
        nf, ns = self.sc[0].n, self.sc[2].n
        L = Ledger(fe_adc=4 * K, comm_events=K, payload=4 * K, ov_monitor=4 * K,
                   ds_feature_updates=3 * K, ds_scorer_evals=3 * K, ds_macs=(2 * nf + ns) * K, ds_active_samples=K,
                   ds_storage_persistent=2 * nf + ns, ds_storage_temp_peak=N_FAST_IN * 100 + SLOW_TAPS + SLOW_BLOCK)
        return S, L


class ETD(CSD):
    """Front end: baselines + |d| comparator on ch0/ch1, 6 s pre-trigger ring buffer of ch0-2 (needs
    continuous ADC), slow channel averaged into 2 s blocks at the front end and sent per block."""
    name = "ETD"
    grid = [{"theta_w": t, "hold": h} for t in (1.0, 1.5, 2.0, 2.5, 3.0) for h in (3.0, 6.0)]

    def __init__(self, ref=None, **hp):
        super().__init__(**hp)
        self.ref = ref

    def fit(self, eps):
        if self.ref is not None:  # share the CSD scorers (same features, same training)
            self.sc = self.ref.sc
            return self
        return super().fit(eps)

    def awake(self, ep):
        d, _, _, Ts = pre(ep)
        trig = (np.abs(d[:, :2]) > self.hp["theta_w"]).any(1)
        return hold(trig, int(round(self.hp["hold"] / Ts))), trig

    def run(self, ep):
        f = self.features(ep)
        K = len(ep["t"])
        aw, trig = self.awake(ep)
        S = np.full((K, 3), -np.inf)
        S[aw, 0] = self.sc[0](f["fast"][aw])
        S[aw, 1] = self.sc[1](f["fast"][aw])
        _, upd, _, _ = block_means(np.zeros(K), SLOW_BLOCK)
        s2 = np.full(K, -np.inf)
        s2[upd] = self.sc[2](f["slow"][upd])
        idx = np.maximum.accumulate(np.where(upd, np.arange(K), -1))
        S[idx >= 0, 2] = s2[idx[idx >= 0]]
        nf, ns = self.sc[0].n, self.sc[2].n
        wakes = len(run_true(aw)[0])
        na, nb = int(aw.sum()), int(upd.sum())
        L = Ledger(fe_adc=4 * K, fe_state=4 * K, fe_compare=2 * K, fe_buffer_peak=3 * PRE_W + SLOW_BLOCK,
                   comm_events=wakes + na + nb, payload=wakes * 3 * PRE_W + 3 * na + nb,
                   ov_monitor=nb, ov_gate=K,
                   ds_scorer_evals=2 * na + nb, ds_macs=2 * nf * na + ns * nb, ds_active_samples=na + nb,
                   ds_storage_persistent=2 * nf + ns, ds_storage_temp_peak=3 * 100 + SLOW_TAPS)
        return S, L


class TPD(Arch):
    name = "TPD"
    grid = [{"comb": c, "m": m, "tau": t} for c in ("mean", "min") for m in (1, 5, 10) for t in (0.3, 1.0)]

    def fit(self, eps):
        return self  # no learning; thresholds and slow time constant tuned on the tune split

    def raw(self, ep):
        d, d3, _, Ts = pre(ep)
        if self.hp["comb"] == "mean":
            gA = gB = ema(d[:, :2].mean(1), self.hp["tau"], Ts, x0=0.0)
            gB = -gB
        else:
            gA = ema(np.min(d[:, :2], 1), self.hp["tau"], Ts, x0=0.0)
            gB = ema(np.min(-d[:, :2], 1), self.hp["tau"], Ts, x0=0.0)
        m = self.hp["m"]
        pA = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(m - 1, -np.inf), gA]), m).min(1)
        pB = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(m - 1, -np.inf), gB]), m).min(1)
        return pA, pB, d3, Ts

    def run(self, ep):
        pA, pB, d3, Ts = self.raw(ep)
        K = len(pA)
        sS = ema(d3, self.hp.get("tau_s", 30.0), Ts, x0=0.0)
        S = np.stack([pA, pB, sS], 1)
        L = Ledger(fe_adc=4 * K, comm_events=K, payload=4 * K, ov_monitor=4 * K,
                   ds_feature_updates=(3 + 2 * self.hp["m"]) * K, ds_scorer_evals=3 * K, ds_active_samples=K,
                   ds_storage_persistent=3, ds_storage_temp_peak=2 * self.hp["m"])
        return S, L


class MLB(Arch):
    name = "MLB"
    grid = [{"alpha": a} for a in (0.1, 1.0, 10.0, 100.0)]

    def features(self, ep):
        d, d3, _, Ts = pre(ep)
        return {"fast": bank(coinc(d), TAUS, Ts), "slow": bank(d3[:, None], TAUS, Ts)}

    def run(self, ep):
        f = self.features(ep)
        K = len(ep["t"])
        S = np.stack([self.sc[0](f["fast"]), self.sc[1](f["fast"]), self.sc[2](f["slow"])], 1)
        nf, ns = self.sc[0].n, self.sc[2].n
        L = Ledger(fe_adc=4 * K, comm_events=K, payload=4 * K, ov_monitor=4 * K,
                   ds_feature_updates=(N_FAST_IN + 1) * len(TAUS) * K + 2 * K, ds_scorer_evals=3 * K, ds_macs=(2 * nf + ns) * K,
                   ds_active_samples=K, ds_storage_persistent=2 * nf + ns, ds_storage_temp_peak=(N_FAST_IN + 1) * len(TAUS))
        return S, L


class TMB(MLB):
    name = "TMB"
    grid = [{"theta_r": t, "alpha": a} for t in (0.0, 0.5, 1.0, 1.5) for a in (1.0, 10.0)]

    def features(self, ep):
        d, d3, _, Ts = pre(ep)
        return {"fast": bank(rect_fast(d, self.hp["theta_r"]), TAUS, Ts), "slow": bank(rect(d3[:, None], 0.0), TAUS, Ts)}

    def run(self, ep):
        S, _ = super().run(ep)
        K = len(ep["t"])
        nf, ns = self.sc[0].n, self.sc[2].n
        L = Ledger(fe_adc=4 * K, comm_events=K, payload=4 * K, ov_monitor=4 * K,
                   ds_feature_updates=((N_RECT_IN + 2) * len(TAUS) + N_RECT_IN + 2 + 2) * K, ds_scorer_evals=3 * K, ds_macs=(2 * nf + ns) * K,
                   ds_active_samples=K, ds_storage_persistent=2 * nf + ns, ds_storage_temp_peak=(N_RECT_IN + 2) * len(TAUS))
        return S, L


class SRB(Arch):
    name = "SRB"
    grid = [{"theta_r": t, "theta_p": p, "alpha": a} for t in (0.5, 1.0) for p in (0.6, 1.0, 1.4) for a in (1.0, 10.0)]

    def fast(self, ep, d, Ts):
        items = precursor_items(d[:, 2], self.hp["theta_p"])
        return np.concatenate([bank(rect_fast(d, self.hp["theta_r"]), SHORT, Ts), memory_features(items, len(d), Ts)], 1), items

    def features(self, ep):
        d, _, x3, Ts = pre(ep)
        F, _ = self.fast(ep, d, Ts)
        return {"fast": F, "slow": slow_summary(x3)[0]}

    def run(self, ep):
        d, _, x3, Ts = pre(ep)
        K = len(d)
        F, items = self.fast(ep, d, Ts)
        G, upd, valid = slow_summary(x3)
        S = np.stack([self.sc[0](F), self.sc[1](F), np.where(valid, self.sc[2](G), -np.inf)], 1)
        nf, ns = self.sc[0].n, self.sc[2].n
        nb = int(upd.sum())
        L = Ledger(fe_adc=4 * K, fe_compare=K, comm_events=K, payload=4 * K, ov_monitor=3 * K,
                   ds_feature_updates=(N_RECT_IN * len(SHORT) + N_RECT_IN + 2 + 3) * K + 1 * K + 4 * nb,
                   ds_scorer_evals=2 * K + nb, ds_macs=2 * nf * K + ns * nb, ds_active_samples=K,
                   ds_storage_persistent=2 * nf + ns + 3 * MEM_SLOTS + SUM_SLOTS, ds_storage_temp_peak=N_RECT_IN * len(SHORT) + SUM_BLOCK)
        return S, L


class AHR(SRB):
    """L0 at the front end: EMA of mean(d0,d1) and the precursor comparator; recruits L1 (SRB fast
    representation rebuilt from the 6 s pre-trigger buffer + precursor-item memory). L2 (slow summary)
    is maintained only while S is consequential; when S is irrelevant the slow channel is not sampled."""
    name = "AHR"
    grid = [{"theta0": t, "hold": h} for t in (0.5, 0.75, 1.0, 1.5, 2.0) for h in (3.0, 6.0)]

    def __init__(self, ref=None, **hp):
        super().__init__(**hp)
        self.ref = ref
        if ref is not None:
            self.hp = {**ref.hp, **hp}

    def fit(self, eps):
        self.sc = self.ref.sc
        return self

    def awake(self, ep, d, Ts):
        g0 = ema(d[:, :2].mean(1), 0.3, Ts, x0=0.0)
        trig = (np.abs(g0) > self.hp["theta0"]) | (d[:, 2] > self.hp["theta_p"])
        return hold(trig, int(round(self.hp["hold"] / Ts)))

    def run(self, ep):
        d, _, x3, Ts = pre(ep)
        K = len(d)
        aw = self.awake(ep, d, Ts)
        st, ln = run_true(aw)
        R = rect_fast(d, self.hp["theta_r"])
        F1 = np.concatenate([ema_runs(R, t, Ts, st, ln, PRE_W) for t in SHORT], 1)
        items = precursor_items(d[:, 2], self.hp["theta_p"])
        F = np.concatenate([F1, memory_features(items, K, Ts)], 1)
        relB = ep["obj"][:, 1]
        relS = ep["obj"][:, 2]
        S = np.full((K, 3), -np.inf)
        S[aw, 0] = self.sc[0](F[aw])
        mB = aw & relB
        S[mB, 1] = self.sc[1](F[mB])
        G, upd, okS = slow_summary(x3, active=relS)
        S[okS, 2] = self.sc[2](G[okS])  # G is held between block updates: equal to scoring at updates
        nf, ns = self.sc[0].n, self.sc[2].n
        na, nB, nS, nb = int(aw.sum()), int(mB.sum()), int(relS.sum()), int(upd.sum())
        wakes = len(st)
        warm = int(np.minimum(st, PRE_W).sum())  # buffered samples replayed at each wake
        L = Ledger(fe_adc=3 * K + nS, fe_state=4 * K + nS, fe_compare=2 * K, fe_buffer_peak=3 * PRE_W + 2 * MEM_SLOTS,
                   comm_events=wakes + na + nb, payload=wakes * (3 * PRE_W + 2 * MEM_SLOTS) + 3 * na + nb,
                   ov_gate=K, ov_recruit=K + nS,
                   ds_feature_updates=(N_RECT_IN * len(SHORT) + N_RECT_IN + 2 + 3) * (na + warm) + 4 * nb,
                   ds_scorer_evals=na + nB + nb, ds_macs=nf * (na + nB) + ns * nb, ds_active_samples=na + nb,
                   ds_storage_persistent=2 * nf + ns + SUM_SLOTS, ds_storage_temp_peak=N_RECT_IN * len(SHORT) + 3 * PRE_W)
        return S, L


ARCHS = {"CSD": CSD, "ETD": ETD, "TPD": TPD, "MLB": MLB, "TMB": TMB, "SRB": SRB, "AHR": AHR}
