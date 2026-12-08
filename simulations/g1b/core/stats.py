"""Deployment-level (cluster) bootstrap for pooled ratios and paired differences."""

from __future__ import annotations

import numpy as np


def by_dep(rows, key):
    deps = sorted(set(r["dep"] for r in rows))
    return np.array([sum(r[key] for r in rows if r["dep"] == d) for d in deps], float), deps


def ratio_ci(num, den, n_boot=2000, seed=0):
    num, den = np.asarray(num, float), np.asarray(den, float)
    if den.sum() <= 0:
        return np.nan, np.nan, np.nan
    r = num.sum() / den.sum()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), (n_boot, len(num)))
    d = den[idx].sum(1)
    b = np.where(d > 0, num[idx].sum(1) / np.maximum(d, 1e-12), np.nan)
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
    return float(r), float(lo), float(hi)


def paired_ci(f, arrays, n_boot=2000, seed=0):
    """f(*arrays resampled along axis 0) -> scalar; arrays share deployments (paired)."""
    arrays = [np.asarray(a, float) for a in arrays]
    r = float(f(*arrays))
    rng = np.random.default_rng(seed)
    n = len(arrays[0])
    b = np.array([f(*[a[ix] for a in arrays]) for ix in rng.integers(0, n, (n_boot, n))])
    lo, hi = np.nanpercentile(b, [2.5, 97.5])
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


def fmt(m, lo, hi, d=2):
    if m != m:
        return "–"
    return f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"
