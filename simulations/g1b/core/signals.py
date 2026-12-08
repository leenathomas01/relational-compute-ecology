"""Node-local front-end signals shared by all architectures (G1A survivors):
a transient stream (block value minus the previous K-block mean), threshold exceedances of it
(send-on-threshold), the rolling K-block level mean sent on delta, a context state with hysteresis sent
on change, and trigger flags. Everything here is causal and computable at the node; every architecture
gets the same front end (it is charged as continuously active monitoring: 3 updates per node per block).
"""

from __future__ import annotations

import numpy as np


def rolling_mean(z, K):
    """Causal mean of valid values over the last K blocks (NaN ignored); NaN if none valid."""
    v = ~np.isnan(z)
    x = np.where(v, z, 0.0)
    cs = np.cumsum(x, 1)
    cn = np.cumsum(v, 1)
    s = cs.copy()
    n = cn.copy().astype(float)
    s[:, K:] -= cs[:, :-K]
    n[:, K:] -= cn[:, :-K]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, s / np.maximum(n, 1), np.nan)


def send_on_delta(m, delta, every=1):
    """Held value at receivers and a boolean send mask. Every `every` blocks a node sends when
    |m - last_sent| > delta (or when it becomes valid again after a gap). Receivers hold the last value."""
    N, T = m.shape
    held = np.full((N, T), np.nan)
    send = np.zeros((N, T), bool)
    last = np.full(N, np.nan)
    for t in range(T):
        x = m[:, t]
        ok = ~np.isnan(x) & (t % every == 0)
        s = ok & (np.isnan(last) | (np.abs(x - np.nan_to_num(last)) > delta))
        last = np.where(s, x, last)
        send[:, t] = s
        held[:, t] = last
    return held, send


def ctx_state(z, Kc, on, off):
    """Hysteresis state from the Kc-block mean (local); returns state (bool) and change mask."""
    m = rolling_mean(z, Kc)
    N, T = z.shape
    S = np.zeros((N, T), bool)
    ch = np.zeros((N, T), bool)
    cur = np.zeros(N, bool)
    for t in range(T):
        x = np.nan_to_num(m[:, t], nan=0.0)
        new = np.where(cur, x > off, x > on)
        ch[:, t] = new != cur
        cur = new
        S[:, t] = cur
    return S, ch


class Front:
    """Per-episode, per-setting front-end products."""

    def __init__(self, ep, theta_s, delta, cfg):
        d = cfg["detect"]
        z = ep.z
        self.valid = ~np.isnan(z)
        # level stream: causal K-block mean (used for W and as the transient baseline)
        self.m = rolling_mean(z, d["K"])
        base = np.zeros_like(self.m)
        base[:, 1:] = np.nan_to_num(self.m[:, :-1], nan=0.0)
        # transient stream: deviation from the previous-K baseline (removes sustained levels and drift)
        x = np.where(self.valid, z - base, np.nan)
        self.Zf = np.nan_to_num(x, nan=0.0)
        self.theta_s = theta_s
        self.exc = self.valid & (self.Zf > theta_s)
        self.Zc = np.where(self.exc, self.Zf, 0.0)
        self.learn = self.valid & (self.Zf > d["theta_learn"])
        self.trig = self.valid & (self.Zf >= d["trig"])
        self.mh, self.msend = send_on_delta(self.m, delta, d["level_every"])
        self.S, self.Sch = ctx_state(z, d["Kc"], d["ctx_on"], d["ctx_off"])
        self.pon = self.S.mean(1)
