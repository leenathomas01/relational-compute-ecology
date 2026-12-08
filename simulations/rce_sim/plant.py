"""First-order plant with saturation, gain/polarity, transport delay and noise.

Continuous-time model on each sample interval [t_k, t_{k+1}):

    tau_p * dy/dt = -y + g_k * sat(u_cmd[k - D_k]) + d_k

with g_k, D_k, d_k and the delayed command held constant over the interval.
Observation: y_obs[k] = y(t_k) + n_k,  n_k ~ N(0, sigma_n^2) i.i.d.
"""

from __future__ import annotations

import numpy as np


def sat(u, u_max):
    return np.clip(u, -u_max, u_max)


def rk4(f, state, h, m):
    """Classical fixed-step RK4: m steps of size h/m applied to a tuple of arrays.

    ``f(state) -> tuple of derivatives`` must not depend on time explicitly
    (all inputs are held over the interval).
    """
    dt = h / m
    s = tuple(state)
    for _ in range(m):
        k1 = f(s)
        k2 = f(tuple(a + 0.5 * dt * b for a, b in zip(s, k1)))
        k3 = f(tuple(a + 0.5 * dt * b for a, b in zip(s, k2)))
        k4 = f(tuple(a + dt * b for a, b in zip(s, k3)))
        s = tuple(a + dt / 6.0 * (b1 + 2 * b2 + 2 * b3 + b4) for a, b1, b2, b3, b4 in zip(s, k1, k2, k3, k4))
    return s


def advance_plant(y, drive, tau_p, Ts, m):
    """Integrate tau_p*dy/dt = -y + drive over one sample with RK4 (m substeps)."""
    (y1,) = rk4(lambda s: ((drive - s[0]) / tau_p,), (y,), Ts, m)
    return y1


def exact_plant(y, drive, tau_p, Ts):
    """Exact solution for held drive (used only for verification)."""
    return drive + (y - drive) * np.exp(-Ts / tau_p)
