"""Cluster (episode-level) bootstrap for pooled ratios and paired differences."""

from __future__ import annotations

import numpy as np


def pooled_ci(num, den, n_boot=2000, seed=0, scale=1.0):
    """num, den: per-episode arrays. Returns (ratio, lo, hi) with episodes resampled."""
    num, den = np.asarray(num, float), np.asarray(den, float)
    if den.sum() <= 0:
        return np.nan, np.nan, np.nan
    r = num.sum() / den.sum() * scale
    rng = np.random.default_rng(seed)
    E = len(num)
    idx = rng.integers(0, E, (n_boot, E))
    d = den[idx].sum(1)
    b = np.where(d > 0, num[idx].sum(1) / np.maximum(d, 1e-12), np.nan) * scale
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return float(r), float(lo), float(hi)


def paired_diff(numA, denA, numB, denB, n_boot=2000, seed=0, scale=1.0):
    """Difference of pooled ratios A - B with the same episodes resampled for both."""
    numA, denA, numB, denB = (np.asarray(v, float) for v in (numA, denA, numB, denB))
    f = lambda nA, dA, nB, dB: nA.sum(-1) / np.maximum(dA.sum(-1), 1e-12) - nB.sum(-1) / np.maximum(dB.sum(-1), 1e-12)  # noqa: E731
    r = float(f(numA, denA, numB, denB)) * scale
    rng = np.random.default_rng(seed)
    E = len(numA)
    idx = rng.integers(0, E, (n_boot, E))
    b = f(numA[idx], denA[idx], numB[idx], denB[idx]) * scale
    lo, hi = np.percentile(b, [2.5, 97.5])
    return r, float(lo), float(hi)


def mean_ci(x, n_boot=2000, seed=0):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    b = x[rng.integers(0, len(x), (n_boot, len(x)))].mean(1)
    lo, hi = np.percentile(b, [2.5, 97.5])
    return float(x.mean()), float(lo), float(hi)


def fmt(m, lo, hi, d=2, pct=False):
    if m != m:
        return "–"
    if pct:
        return f"{100 * m:+.0f}% [{100 * lo:+.0f}, {100 * hi:+.0f}]"
    return f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"
