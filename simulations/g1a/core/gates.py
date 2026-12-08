"""Experiment B: statistical recruitment saturation of activation gates.

Analytic result (independent samples, independent channels, retriggerable hold of N samples):
    p_c = P(|x_c| > theta)              per channel and sample
    q   = prod_c (1 - p_c)              P(no crossing on any channel in one sample)
    P(open) = 1 - q^N

Departures: temporally correlated noise (crossings cluster, so 1 - q^N over-predicts; a first-order
Markov approximation on the 'below threshold' indicator is provided), heavy tails (different p_c),
nonstationary scale (P(open) = E_sigma[1 - q(sigma)^N]).
"""

from __future__ import annotations

import numpy as np
from scipy.signal import lfilter
from scipy.stats import multivariate_normal, norm, t as tdist


# ------------------------------------------------------------------ analytic
def p_cross(theta, sigma, tail="gauss"):
    z = theta / sigma
    if tail == "t3":
        return 2 * tdist.sf(z * np.sqrt(3.0), 3)  # unit-variance t3
    return 2 * norm.sf(z)


def p_open_iid(theta, sigmas, N, tail="gauss"):
    q = np.prod([1 - p_cross(theta, s, tail) for s in np.atleast_1d(sigmas)])
    return 1 - q ** N


def p_open_markov(theta, sigma, C, N, rho):
    """Approximation for AR(1) noise with lag-1 correlation rho on each of C independent channels:
    P(no crossing over N samples) ~= P(below) * P(below_k | below_{k-1})^(N-1), per channel."""
    z = theta / sigma
    pb = 1 - 2 * norm.sf(z)
    if rho <= 0:
        pbb = pb * pb
    else:
        cov = [[1, rho], [rho, 1]]
        mvn = multivariate_normal(mean=[0, 0], cov=cov)
        # P(|x1|<z, |x2|<z) by inclusion-exclusion of the bivariate CDF
        F = lambda a, b: mvn.cdf([a, b])  # noqa: E731
        pbb = F(z, z) - F(-z, z) - F(z, -z) + F(-z, -z)
    cond = pbb / pb
    return 1 - (pb * cond ** (N - 1)) ** C


# ------------------------------------------------------------------ noise and streams
def ar1_noise(rng, K, C, tau, tail="gauss"):
    e = rng.standard_t(3, (K, C)) / np.sqrt(3.0) if tail == "t3" else rng.standard_normal((K, C))
    if tau <= 0:
        return e
    a = np.exp(-1.0 / tau)
    return lfilter([np.sqrt(1 - a * a)], [1, -a], e, axis=0)


def stream(rng, K, C, sigma, tau=0.0, tail="gauss", snr=4.0, rate=0.002, width=5, bandwidth=1, nonstat=None):
    """Noise (+ optional regime scale) plus rare pulses of amplitude snr*sigma on one random channel.
    bandwidth b: causal moving average over b samples applied to the observation (lowpass front end)."""
    x = sigma * ar1_noise(rng, K, C, tau, tail)
    scale = np.ones(K)
    if nonstat is not None:  # piecewise scale: dwell (samples), set of scales
        dwell, scales = nonstat
        k = 0
        while k < K:
            d = int(rng.exponential(dwell)) + 1
            scale[k:k + d] = rng.choice(scales)
            k += d
        x *= scale[:, None]
    n = rng.poisson(rate * K)
    ons = np.sort(rng.integers(50, K - width - 50, n))
    keep = [o for i, o in enumerate(ons) if i == 0 or o - ons[i - 1] > 4 * width]
    ons = np.asarray(keep, int)
    chs = rng.integers(0, C, len(ons))
    shape = 0.5 * (1 - np.cos(2 * np.pi * (np.arange(width) + 0.5) / width))
    for o, c in zip(ons, chs):
        x[o:o + width, c] += snr * sigma * shape
    if bandwidth > 1:
        x = lfilter(np.ones(bandwidth) / bandwidth, [1.0], x, axis=0)
    return x, ons, scale


# ------------------------------------------------------------------ policies
def gate_fixed(x, theta, N):
    trig = (np.abs(x) > theta).any(1)
    return _hold(trig, N), trig


def _hold(trig, N):
    c = np.concatenate([[0], np.cumsum(trig)])
    k = np.arange(len(trig))
    return (c[k + 1] - c[np.maximum(k - N + 1, 0)]) > 0


def gate_persistence(x, theta, N, m):
    above = (np.abs(x) > theta).any(1).astype(int)
    c = np.concatenate([[0], np.cumsum(above)])
    k = np.arange(len(above))
    trig = (k >= m - 1) & ((c[k + 1] - c[np.maximum(k - m + 1, 0)]) == m)
    return _hold(trig, N), trig


def gate_hysteresis(x, th_on, th_off, N):
    """Open when any |x| > th_on; close after N consecutive samples with all |x| < th_off."""
    a = np.abs(x).max(1)
    K = len(a)
    o = np.zeros(K, bool)
    st, below = False, 0
    on, off = a > th_on, a < th_off
    for k in range(K):
        if not st:
            if on[k]:
                st, below = True, 0
        else:
            below = below + 1 if off[k] else 0
            if below >= N:
                st = False
        o[k] = st
    return o, on


def gate_refractory(x, theta, N, R):
    """Retriggerable hold, but after a closing the gate cannot reopen for R samples."""
    trig = (np.abs(x) > theta).any(1)
    K = len(trig)
    o = np.zeros(K, bool)
    left, ref = 0, 0
    for k in range(K):
        if left > 0:
            left = N if trig[k] else left - 1
            if left == 0:
                ref = R
        elif ref > 0:
            ref -= 1
        elif trig[k]:
            left = N
        o[k] = left > 0
    return o, trig


def noise_floor(x, tau_est, mode, open_mask=None):
    """Causal noise-floor estimate per channel (sd). mode 'ema2': sqrt(EMA(x^2)) (contaminated by
    events); 'frozen': EMA(|x|)*sqrt(pi/2), updated only while the gate is closed (requires the gate's
    own state, computed sequentially in gate_normalized)."""
    a = np.exp(-1.0 / tau_est)
    if mode == "ema2":
        zi = (a * np.full(x.shape[1], x[:200].var(0).mean()))[None]
        v, _ = lfilter([1 - a], [1, -a], x ** 2, axis=0, zi=zi)
        return np.sqrt(np.maximum(v, 1e-12))
    raise ValueError(mode)


def gate_normalized(x, k_sig, N, tau_est=500.0, mode="ema2", warm=200):
    """Threshold = k_sig * sigma_hat (causal, per channel). 'ema2' uses all samples; 'frozen' stops
    updating the estimate while the gate is open (protects against contamination by events but can
    lock if the noise rises while open)."""
    K, C = x.shape
    if mode == "ema2":
        sh = noise_floor(x, tau_est, "ema2")
        sh = np.concatenate([np.repeat(sh[:1], 1, 0), sh[:-1]])  # estimate from samples <= k-1
        trig = (np.abs(x) > k_sig * sh).any(1)
        trig[:warm] = False
        return _hold(trig, N), trig, sh
    a = np.exp(-1.0 / tau_est)
    m = np.abs(x[:warm]).mean(0)
    o = np.zeros(K, bool)
    trig = np.zeros(K, bool)
    sh = np.zeros((K, C))
    left = 0
    c0 = np.sqrt(np.pi / 2)
    for k in range(K):
        s = m * c0
        sh[k] = s
        t = k >= warm and bool((np.abs(x[k]) > k_sig * s).any())
        trig[k] = t
        left = N if t else max(left - 1, 0)
        o[k] = left > 0
        if not o[k]:
            m = a * m + (1 - a) * np.abs(x[k])
    return o, trig, sh


def send_on_delta(x, delta, heartbeat=None):
    """Per channel: send when |x - last_sent| > delta (or heartbeat). Returns (any-send mask, values sent)."""
    K, C = x.shape
    last = x[0].copy()
    since = np.zeros(C, int)
    sent = np.zeros((K, C), bool)
    sent[0] = True
    for k in range(1, K):
        s = np.abs(x[k] - last) > delta
        if heartbeat:
            s |= since >= heartbeat
        last = np.where(s, x[k], last)
        since = np.where(s, 0, since + 1)
        sent[k] = s
    return sent.any(1), sent


def event_window_tx(trig, W):
    """Simple event-triggered transmission: on a trigger (outside an ongoing window), send a window of
    W samples (pre-trigger buffer W//2 + post W - W//2). Returns transmitted-sample mask and window count."""
    K = len(trig)
    tx = np.zeros(K, bool)
    n, k = 0, 0
    idx = np.flatnonzero(trig)
    end = -1
    for k in idx:
        if k <= end:
            continue
        a, b = max(k - W // 2, 0), min(k + W - W // 2, K)
        tx[a:b] = True
        end = b - 1
        n += 1
    return tx, n


# ------------------------------------------------------------------ scoring
def score_gate(open_mask, ons, width, K, hours=None, Ts=0.01):
    """Event passed if the gate is open (or the sample is transmitted) at any sample of the pulse.
    False activation: an opening run that overlaps no pulse. Latency in samples from onset."""
    det, lat = [], []
    for o in ons:
        w = open_mask[o:o + width]
        det.append(bool(w.any()))
        lat.append(int(np.argmax(w)) if w.any() else np.nan)
    m = np.concatenate([[False], open_mask, [False]]).astype(np.int8)
    d = np.diff(m)
    st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    pulse = np.zeros(K + 1, int)
    for o in ons:
        pulse[o] += 1
        pulse[min(o + width, K)] -= 1
    cov = np.concatenate([[0], np.cumsum(pulse[:K])])
    false_runs = int(sum((cov[e] - cov[s]) == 0 for s, e in zip(st, en)))
    H = K * Ts / 3600 if hours is None else hours
    return dict(p_det=float(np.mean(det)) if len(det) else np.nan, n_events=len(ons), open_frac=float(open_mask.mean()),
                false_per_h=false_runs / H, openings_per_h=len(st) / H, latency=float(np.nanmean(lat)) if lat else np.nan)
