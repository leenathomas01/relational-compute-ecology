"""Open-loop learners for the feedforward readout (labels do not depend on the controller).

All learners see the same standardized features Phi (with bias column) and the same label
stream. Online learners process episodes in order and receive the label of features j at
sample j + D + 1 (never crossing an episode boundary). ``gate`` (bool, per sample j) restricts
updates to observable event windows.
"""

from __future__ import annotations

import numpy as np


def ridge(Phi, T, valid, alpha):
    """Offline ridge on all valid samples. Phi (E,K,F) with bias column last (unpenalized)."""
    X = Phi[valid].astype(float)
    y = T[valid].astype(float)
    F = X.shape[1]
    A = X.T @ X + alpha * len(X) * np.diag(np.r_[np.ones(F - 1), 0.0])
    return np.linalg.solve(A, X.T @ y)


def online(Phi_list, T_list, valid_list, D, method, params, gate_list=None, record_pred=False, w0=None,
           snapshot_k=None):
    """Batched online learning over configurations.

    Phi_list: list over episodes of arrays (B, K, F); T_list, valid_list: (B, K).
    method: 'nlms' (params mu, delta) or 'rls' (params lam, P0).
    Returns final weights (B, F) and, if record_pred, per-episode predictions w_k . phi_k (B, K)
    made with the weights available at sample k (for streams evaluated in closed loop).
    """
    B, _, F = Phi_list[0].shape
    w = np.zeros((B, F)) if w0 is None else w0.copy()
    if method == "rls":
        lam = np.broadcast_to(np.asarray(params["lam"], float), (B,))
        P = np.repeat((params.get("P0", 10.0) * np.eye(F))[None], B, axis=0)
    else:
        mu = np.broadcast_to(np.asarray(params["mu"], float), (B,))
        delta = params.get("delta", 0.1)
    preds = []
    snap = None
    for ei, (Phi, T, V) in enumerate(zip(Phi_list, T_list, valid_list)):
        K = Phi.shape[1]
        G = gate_list[ei] if gate_list is not None else np.ones((B, K), bool)
        pr = np.zeros((B, K)) if record_pred else None
        for k in range(K):
            if snapshot_k is not None and k == snapshot_k and ei == 0:
                snap = w.copy()
            if record_pred:
                pr[:, k] = np.einsum("bf,bf->b", w, Phi[:, k])
            j = k - D - 1
            if j < 0:
                continue
            m = (V[:, j] & G[:, j]).astype(float)
            if not m.any():
                continue
            x = Phi[:, j].astype(float)
            err = T[:, j] - np.einsum("bf,bf->b", w, x)
            if method == "nlms":
                w += (m * mu * err / (delta + (x * x).sum(1)))[:, None] * x
            else:
                Px = np.einsum("bij,bj->bi", P, x)
                den = lam + np.einsum("bi,bi->b", x, Px)
                Kg = Px / den[:, None]
                w += (m * err)[:, None] * Kg
                Pn = (P - Kg[:, :, None] * Px[:, None, :]) / lam[:, None, None]
                Pn = 0.5 * (Pn + Pn.transpose(0, 2, 1))
                tr = np.einsum("bii->b", Pn)
                Pn *= np.minimum(1.0, 1e4 * F / np.maximum(tr, 1e-12))[:, None, None]  # covariance windup cap
                P = np.where(m[:, None, None] > 0, Pn, P)
        if record_pred:
            preds.append(pr)
    if snapshot_k is not None:
        return w, preds, (snap if snap is not None else w.copy())
    return w, preds


def r2(y, yhat):
    ss = ((y - y.mean()) ** 2).sum()
    return 1 - ((y - yhat) ** 2).sum() / ss if ss > 0 else np.nan
