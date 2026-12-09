"""Experiment A: analytically tractable configurations and correctness diagnostics.

Vector field (K = SHIL strength, W = S + a A):
    f_i(theta) = sum_j W_ij sin(theta_i - theta_j) - K sin(2 theta_i)
Jacobian:
    df_i/dtheta_j = -W_ij cos(theta_i - theta_j)                      (j != i)
    df_i/dtheta_i =  sum_j W_ij cos(theta_i - theta_j) - 2K cos(2 theta_i)
For W = S symmetric the Jacobian is minus the Hessian of E_K and is symmetric; with a != 0 it is not.
At any binary configuration (theta in {0, pi}^n) every sin term vanishes, so all 2^n binary states are
equilibria for every W; non-reciprocal coupling can move a locked binary state only by destabilizing it.
"""

from __future__ import annotations

import numpy as np

from .problems import continuous_energy


def field(theta, W, K=0.0):
    c, s = np.cos(theta), np.sin(theta)
    return s * (c @ W.T) - c * (s @ W.T) - K * np.sin(2 * theta)


def jacobian(theta, W, K=0.0):
    D = theta[:, None] - theta[None, :]
    M = -W * np.cos(D)
    np.fill_diagonal(M, 0.0)
    M[np.diag_indices_from(M)] = (W * np.cos(D)).sum(1) - np.diag(W) - 2 * K * np.cos(2 * theta)
    return M


def num_jacobian(theta, W, K=0.0, h=1e-6):
    n = len(theta)
    M = np.zeros((n, n))
    for j in range(n):
        e = np.zeros(n)
        e[j] = h
        M[:, j] = (field(theta + e, W, K) - field(theta - e, W, K)) / (2 * h)
    return M


def integrate(theta0, W, K=0.0, dt=0.01, T=50.0, method="rk4", noise=0.0, seed=0):
    th = np.array(theta0, float)
    r = np.random.default_rng(seed)
    for _ in range(int(round(T / dt))):
        if method == "rk4":
            k1 = field(th, W, K)
            k2 = field(th + 0.5 * dt * k1, W, K)
            k3 = field(th + 0.5 * dt * k2, W, K)
            k4 = field(th + dt * k3, W, K)
            th = th + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        else:
            th = th + dt * field(th, W, K) + noise * np.sqrt(dt) * r.standard_normal(th.shape)
    return th


def wrap(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def ring(n, J=1.0):
    W = np.zeros((n, n))
    for i in range(n):
        W[i, (i + 1) % n] = W[(i + 1) % n, i] = J
    return W


def complete(n, J=1.0):
    W = np.full((n, n), J)
    np.fill_diagonal(W, 0.0)
    return W


def brute_force(J):
    """Independent exhaustive check (both global orientations enumerated)."""
    n = len(J)
    k = np.arange(1 << n)
    S = 1 - 2 * ((k[:, None] >> np.arange(n)) & 1)
    E = 0.5 * np.einsum("ki,ij,kj->k", S, J, S)
    return float(E.min()), S[E <= E.min() + 1e-9]


def shil_threshold(s, W):
    """Smallest K making the binary state s a stable equilibrium of the symmetric flow (K > lambda_max(M0)/2),
    where M0 is the Jacobian at s with K = 0 (excluding nothing: no rotation symmetry once K > 0)."""
    th = np.where(s > 0, 0.0, np.pi)
    M0 = jacobian(th, W, 0.0)
    return float(np.linalg.eigvalsh(0.5 * (M0 + M0.T)).max() / 2)


def descent_rates(theta, W, K):
    """dE_K/dt along the flow and -|grad E_K|^2 (equal for symmetric W)."""
    f = field(theta, W, K)
    h = 1e-6
    e1 = continuous_energy(theta + h * f, W, K)
    e0 = continuous_energy(theta - h * f, W, K)
    return float((e1 - e0) / (2 * h)), float(-(f ** 2).sum())
