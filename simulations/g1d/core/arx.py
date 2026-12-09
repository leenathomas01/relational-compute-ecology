"""Second-order (and general-order) ARX models: fitting, conversion to and from continuous parameters, multi-step
prediction and recursive least squares. Every recipient predictor in B-E is expressed as ARX in the recipient's own
samples, so methods differ only in how the parameters are obtained.

ARX(na, nb):  y[t] = -sum_i d_i y[t-i] + sum_j n_j u[t-j]   (j >= 1; no direct feedthrough)
"""

from __future__ import annotations

import numpy as np

from .systems import discretize


def regress(y, u, na, nb):
    k0 = max(na, nb)
    X = np.c_[[-y[k0 - i:len(y) - i] for i in range(1, na + 1)] + [u[k0 - j:len(u) - j] for j in range(1, nb + 1)]].T
    return X, y[k0:]


def fit(y, u, na=2, nb=2, ridge=1e-8, prior=None, lam=0.0, w=None):
    """Least squares on amplitude-standardized data (scale invariant); ridge / prior act in standardized units.
    prior: parameters in standardized units (see standardize)."""
    sy, su = max(np.std(y), 1e-300), max(np.std(u), 1e-300)
    X, t = regress(y / sy, u / su, na, nb)
    if w is not None:
        X, t = X * w[:, None], t * w
    p = X.shape[1]
    A = X.T @ X + ridge * np.eye(p) + lam * np.eye(p)
    b = X.T @ t + (lam * prior if prior is not None else 0.0)
    th = np.linalg.solve(A, b)
    return unstandardize(th, sy, su, na), X.shape[0]


def standardize(theta, sy, su, na=2):
    return np.r_[theta[:na], theta[na:] * su / sy]


def unstandardize(theta, sy, su, na=2):
    return np.r_[theta[:na], theta[na:] * sy / su]


def fit_pooled(blocks, na=2, nb=2, ridge=1e-8):
    """blocks: list of (y, u, weight). All blocks share one scaling (that of the last block, the recipient)."""
    sy, su = max(np.std(blocks[-1][0]), 1e-300), max(np.std(blocks[-1][1]), 1e-300)
    Xs, ts = [], []
    for y, u, w in blocks:
        X, t = regress(y / sy, u / su, na, nb)
        Xs.append(X * np.sqrt(w))
        ts.append(t * np.sqrt(w))
    X, t = np.vstack(Xs), np.concatenate(ts)
    th = np.linalg.lstsq(X.T @ X + ridge * np.eye(X.shape[1]), X.T @ t, rcond=None)[0]
    return unstandardize(th, sy, su, na)


def cont_to_arx(omega0, zeta, cx, cv, g, dt, bx=0.0):
    """Exact ZOH discretization of xi'' + 2 zeta w xi' + w^2 xi = g w^2 u, y = cx x + cv v -> ARX(2,2)."""
    A = np.array([[0, 1], [-omega0 ** 2, -2 * zeta * omega0]])
    B = np.array([bx * g * omega0, g * omega0 ** 2])
    Ad, Bd = discretize(A, B, dt)
    C = np.array([cx, cv])
    d1, d2 = -np.trace(Ad), np.linalg.det(Ad)
    M = np.array([[-Ad[1, 1], Ad[0, 1]], [Ad[1, 0], -Ad[0, 0]]])
    return np.array([d1, d2, C @ Bd, C @ M @ Bd])


def den_from_poles(wdt, zeta):
    """Denominator (d1, d2) of the discrete second-order system with normalized frequency w dt and damping zeta."""
    s = wdt * np.array([-zeta + np.sqrt(complex(zeta * zeta - 1)), -zeta - np.sqrt(complex(zeta * zeta - 1))])
    z = np.exp(s)
    return np.array([-(z[0] + z[1]).real, (z[0] * z[1]).real])


def poles_to_cont(d1, d2):
    """(w dt, zeta) of the continuous second-order system matching denominator z^2 + d1 z + d2; None if invalid."""
    r = np.roots([1.0, d1, d2])
    if np.any(np.abs(r) <= 1e-12) or np.any(np.abs(r) >= 1.0):
        return None
    s = np.log(r.astype(complex))
    if np.any(np.abs(s.imag) >= np.pi - 1e-9) and np.all(np.isreal(r)) and np.any(r.real < 0):
        return None
    w2 = (s[0] * s[1]).real
    if w2 <= 0:
        return None
    wdt = np.sqrt(w2)
    zeta = -(s[0] + s[1]).real / (2 * wdt)
    return float(wdt), float(zeta)


def oe_fit(y, u, den):
    """Output-error fit of the numerator for a fixed denominator: y is regressed on the noise-free responses of
    the candidate model to the known input plus two free-response components (unknown initial state).
    Unbiased under measurement noise (unlike equation error). Returns (theta, residual SS)."""
    from scipy.signal import lfilter
    a = [1.0, den[0], den[1]]
    s1 = lfilter([0.0, 1.0], a, u)
    s2 = lfilter([0.0, 0.0, 1.0], a, u)
    imp = np.zeros(len(u))
    imp[0] = 1.0
    f1 = lfilter([1.0], a, imp)
    f2 = np.r_[0.0, f1[:-1]]
    F = np.c_[s1, s2, f1, f2]
    c, *_ = np.linalg.lstsq(F, y, rcond=None)
    r = y - F @ c
    return np.r_[den, c[:2]], float(r @ r)


def numerator_ls(y, u, den):
    """Least-squares numerator (n1, n2) for a fixed denominator."""
    t = y[2:] + den[0] * y[1:-1] + den[1] * y[:-2]
    X = np.c_[u[1:-1], u[:-2]]
    n, *_ = np.linalg.lstsq(X, t, rcond=None)
    res = t - X @ n
    return n, float(res @ res)


def predict_h(theta, y, u, h, starts, na=2, nb=2):
    """h-step-ahead predictions: start from measured y before each start index, iterate with true inputs."""
    d, n = theta[:na], theta[na:na + nb]
    k0 = max(na, nb)
    starts = np.asarray(starts)
    starts = starts[(starts >= k0) & (starts + h <= len(y))]
    yb = np.stack([y[starts - i] for i in range(1, na + 1)], 1)      # yb[:, 0] = y[t-1]
    for s in range(h):
        t = starts + s
        ub = np.stack([u[t - j] for j in range(1, nb + 1)], 1)
        ynew = -(yb * d).sum(1) + (ub * n).sum(1)
        yb = np.c_[ynew, yb[:, :-1]]
    return starts + h - 1, yb[:, 0]


def nrmse(theta, y_noisy, y_clean, u, h, stride=5, na=2, nb=2, events=None):
    """events: sample indices of unmodelled state jumps; prediction windows that contain one are excluded."""
    starts = np.arange(max(na, nb), len(y_clean) - h, stride)
    if events is not None and len(events):
        ev = np.asarray(events)
        starts = np.array([s for s in starts if not np.any((ev >= s - 1) & (ev < s + h))])
    idx, yh = predict_h(theta, y_noisy, u, h, starts, na, nb)
    if not np.all(np.isfinite(yh)):
        return float("inf")
    return float(np.sqrt(np.mean((yh - y_clean[idx]) ** 2)) / max(np.std(y_clean), 1e-300))


def rls(theta, P, y, u, lam=0.995, na=2, nb=2):
    """Recursive least squares with forgetting over a data block; returns updated (theta, P) and update count."""
    X, t = regress(y, u, na, nb)
    th = theta.copy()
    for x, tt in zip(X, t):
        Px = P @ x
        k = Px / (lam + x @ Px)
        th = th + k * (tt - x @ th)
        P = (P - np.outer(k, Px)) / lam
    return th, P, len(t)


def freq_response(theta, wdt):
    """Discrete-time frequency response at normalized frequency w dt (rad/sample)."""
    z = np.exp(1j * wdt)
    d1, d2, n1, n2 = theta[:4]
    return (n1 * z + n2) / (z * z + d1 * z + d2)
