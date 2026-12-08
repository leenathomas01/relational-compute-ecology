"""Causal signal primitives. Every function's output at sample k depends on inputs at samples <= k."""

from __future__ import annotations

import numpy as np
from scipy.signal import lfilter


def ema(x, tau, Ts, x0=None):
    """y_k = a y_{k-1} + (1-a) x_k along axis 0; y_{-1} = x0 (default: x[0], i.e. warm start)."""
    a = np.exp(-Ts / tau)
    x = np.asarray(x, float)
    init = x[0] if x0 is None else np.broadcast_to(np.asarray(x0, float), x.shape[1:])
    zi = (a * init)[None]
    y, _ = lfilter([1 - a], [1, -a], x, axis=0, zi=zi)
    return y


def ema_trunc(x, tau, Ts, starts):
    """EMA restarted from zero at each index in `starts` (exact windowed filter).

    For a filter that is (re)started on a buffered window: y_k = sum_{j=s..k} (1-a) a^{k-j} x_j,
    where s is the most recent start <= k. Samples before the first start return 0.
    """
    a = np.exp(-Ts / tau)
    x = np.asarray(x, float)
    y = np.zeros_like(x)
    starts = sorted(set(int(s) for s in starts))
    bounds = starts + [len(x)]
    for s, e in zip(bounds[:-1], bounds[1:]):
        if e > s:
            y[s:e] = lfilter([1 - a], [1, -a], x[s:e], axis=0)
    return y


def ema_runs(x, tau, Ts, starts, lengths, pre):
    """Per awake run [s, s+l): EMA restarted from zero at max(s - pre, 0) (replay of a pre-trigger buffer)
    and written only into the run itself. Samples outside runs are 0. Each run depends only on samples
    up to its own end, so the result is causal."""
    a = np.exp(-Ts / tau)
    x = np.asarray(x, float)
    y = np.zeros_like(x)
    for s, l in zip(starts, lengths):
        b = max(s - pre, 0)
        y[s:s + l] = lfilter([1 - a], [1, -a], x[b:s + l], axis=0)[s - b:]
    return y


def baseline(x, tau, Ts):
    """Causal baseline used by every architecture: EMA with warm start (counted as monitoring cost)."""
    return ema(x, tau, Ts)


def lagged(x, lags):
    """Stack x_{k-l} for each lag l (zero before the start). x: (K,) -> (K, len(lags))."""
    K = len(x)
    out = np.zeros((K, len(lags)), x.dtype)
    for i, l in enumerate(lags):
        out[l:, i] = x[:K - l] if l > 0 else x
    return out


def run_true(mask):
    """Start indices and lengths of runs of True."""
    m = np.concatenate([[False], mask, [False]]).astype(np.int8)
    d = np.diff(m)
    s = np.flatnonzero(d == 1)
    e = np.flatnonzero(d == -1)
    return s, e - s


def hold(trigger, n):
    """Retriggerable hold: open at k if a trigger occurred at any of samples k-n+1..k."""
    trig = np.asarray(trigger, bool)
    c = np.concatenate([[0], np.cumsum(trig)])
    K = len(trig)
    k = np.arange(K)
    lo = np.maximum(k - n + 1, 0)
    return (c[k + 1] - c[lo]) > 0
