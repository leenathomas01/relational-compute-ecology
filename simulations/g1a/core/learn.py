"""Linear scorers: standardization and class-balanced weighted ridge (a linear discriminant)."""

from __future__ import annotations

import numpy as np


class Standardizer:
    def __init__(self, F):
        F = np.asarray(F, float)
        self.mu = F.mean(0)
        self.sd = F.std(0) + 1e-9

    def __call__(self, F):
        Z = (np.asarray(F, float) - self.mu) / self.sd
        return np.concatenate([Z, np.ones((len(Z), 1))], 1)


def ridge_balanced(Z, y, alpha=1.0):
    """Weighted least squares on {0,1} labels, positives and negatives weighted equally in total."""
    y = np.asarray(y, float)
    npos = max(y.sum(), 1.0)
    nneg = max(len(y) - y.sum(), 1.0)
    w = np.where(y > 0.5, 0.5 / npos, 0.5 / nneg)
    Zw = Z * w[:, None]
    A = Z.T @ Zw
    pen = alpha * np.eye(Z.shape[1]) / len(y)
    pen[-1, -1] = 0.0
    return np.linalg.solve(A + pen + 1e-12 * np.eye(Z.shape[1]), Zw.T @ y)


def labels(ep, typ, win, K=None):
    """Positive samples: [onset + win[0], onset + win[1]] of every event of type typ (regardless of
    relevance: event identity is labelled in development data). Guard: samples within 2x of the window
    of such events but outside it are excluded (mask False)."""
    Ts = ep["cfg"]["time"]["Ts"]
    K = len(ep["t"]) if K is None else K
    y = np.zeros(K, bool)
    use = np.ones(K, bool)
    span = win[1] - win[0]
    for ev in ep["events"]:
        if ev["type"] != typ:
            continue
        a = int(round((ev["onset"] + win[0]) / Ts))
        b = int(round((ev["onset"] + win[1]) / Ts)) + 1
        ga = int(round((ev["onset"] + win[0] - span) / Ts))
        gb = int(round((ev["onset"] + win[1] + span) / Ts)) + 1
        use[max(ga, 0):min(gb, K)] = False
        y[max(a, 0):min(b, K)] = True
    use |= y
    return y, use
