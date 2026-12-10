"""Tasks (temporal transformations) and their internal digital implementations, with resource counts.

Resource units: ops = multiply-accumulates per output sample; storage = values held between samples.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

from .structures import bandnoise

TASKS = ("DELAY", "FRAC", "BAND")


def gl_weights(L, order=0.5):
    """Grünwald–Letnikov weights of the fractional integral of the given order: w_0 = 1, w_n = w_{n-1} (n-1+α)/n."""
    w = np.ones(L)
    for n in range(1, L):
        w[n] = w[n - 1] * (n - 1 + order) / n
    return w


def frac_kernel(L):
    """Half-order integration over a finite memory: Grünwald–Letnikov weights truncated at L with a raised-cosine taper
    over the last quarter (a smooth window, so a sum of exponentials can represent it)."""
    w = gl_weights(L)
    m = L // 4
    w[L - m:] *= 0.5 * (1 + np.cos(np.pi * np.arange(1, m + 1) / m))
    return w


def biquad_bp(f, Q):
    w = 2 * np.pi * f
    al = np.sin(w) / (2 * Q)
    b = np.array([al, 0, -al])
    a = np.array([1 + al, -2 * np.cos(w), 1 - al])
    return b / a[0], a / a[0]


def task_input(task, rng, T):
    if task == "DELAY":
        return bandnoise(rng, T, 0, 0.05)
    if task == "FRAC":
        return bandnoise(rng, T, 0.008, 0.04)
    return bandnoise(rng, T, 0, 0.25)


def target(task, x, cfg):
    if task == "DELAY":
        D = cfg["delay"]["D_task"]
        y = np.zeros_like(x)
        y[D:] = x[:-D]
        return y
    if task == "FRAC":
        return lfilter(frac_kernel(cfg["ladder"]["L_task"]), [1.0], x)
    b, a = biquad_bp(cfg["res"]["f_task"], cfg["res"]["Q_task"])
    return lfilter(b, a, x)


def target_ops(task, cfg):
    """Cost of computing the exact target internally (used for calibration and verification)."""
    return dict(DELAY=2, FRAC=cfg["ladder"]["L_task"], BAND=5)[task]


# ------------------------------------------------------------------ sum-of-exponentials realization of the GL kernel
def soe_fit(L, r, horizon=None):
    """Fit w_n ≈ Σ_j c_j λ_j^n on n < horizon (the windowed kernel is zero beyond L) with log-spaced time constants."""
    H = horizon or 2 * L
    w = np.r_[frac_kernel(L), np.zeros(H - L)]
    taus = np.logspace(np.log10(0.3), np.log10(1.5 * L), r)
    lam = np.exp(-1.0 / taus)
    n = np.arange(H)
    X = lam[None, :] ** n[:, None]
    from scipy.optimize import nnls
    c = nnls(X, w)[0]                      # non-negative weights: numerically stable realization
    return lam, c


def soe_apply(x, lam, c):
    y = np.zeros_like(x)
    for lj, cj in zip(lam, c):
        y += cj * lfilter([1.0], [1.0, -lj], x)
    return y


def internal(task, method, x, cfg):
    """Internal digital implementations. Returns (output, ledger)."""
    if task == "DELAY":
        D = cfg["delay"]["D_task"]
        if method == "INT_OPT":
            return target(task, x, cfg), dict(int_ops=2, int_storage=D)
        if method == "INT_ROM":                      # keep every 4th sample, interpolate linearly
            k = 4
            y = np.zeros_like(x)
            t = np.arange(len(x)) - D
            ok = t >= k
            tt = t[ok]
            lo = (tt // k) * k
            fr = (tt - lo) / k
            y[ok] = (1 - fr) * x[lo] + fr * x[np.minimum(lo + k, len(x) - 1)]
            return y, dict(int_ops=4, int_storage=D // k + 2)
    if task == "FRAC":
        L = cfg["ladder"]["L_task"]
        if method in ("INT_FIR", "INT_OPT"):           # exact direct convolution (zero added latency)
            return target(task, x, cfg), dict(int_ops=L, int_storage=L)
        if method == "INT_ROM":                        # reduced order: 8 non-negative exponentials (2 ops each)
            lam, c = soe_fit(L, 8)
            return soe_apply(x, lam, c), dict(int_ops=16, int_storage=8)
    if task == "BAND":
        if method in ("INT_OPT", "INT_ROM"):
            return target(task, x, cfg), dict(int_ops=5, int_storage=2)
    raise KeyError((task, method))
