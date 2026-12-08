"""Synthetic multi-channel sensor environments (G1A).

Channels: 0 and 1 are partially redundant primary sensors, 2 carries weak precursors, 3 is a slow
channel. Components: AR(1) (optionally heavy-tailed) noise with a common mode on ch0/ch1, Markov
noise bursts, piecewise background regimes (noise scale and offset steps), frequent single-channel
nuisance transients, rare coincident events of type A (positive, with optional precursors on ch2)
and B (negative, slower), slow accumulations S on ch3, ch1 dropouts, and an objective schedule
saying which event types are consequential at each time.

Every random draw comes from SeedSequence(base_seed, spawn_key=(split, condition, idx, component)),
so splits and conditions are disjoint and each component is independent of the others.
"""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[1]
TYPES = ("A", "B", "S")
SPLIT_ID = {"dev": 1, "tune": 2, "eval": 3, "test": 9}


def load(name="base"):
    with open(ROOT / "configs" / f"{name}.toml", "rb") as f:
        return tomllib.load(f)


def deep_update(d, u):
    for k, v in u.items():
        if isinstance(v, dict) and isinstance(d.get(k), dict):
            deep_update(d[k], v)
        else:
            d[k] = v
    return d


def cond_cfg(cfg, cond):
    c = copy.deepcopy(cfg)
    over = {k: v for k, v in cfg["conditions"][cond].items() if k != "objective"}
    deep_update(c, over)
    c["objective"] = cfg["conditions"][cond]["objective"]
    c["cond"] = cond
    return c


def rng_for(cfg, split, cond, idx, comp):
    cid = sum((i + 1) * ord(ch) for i, ch in enumerate(cond)) % 100003
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(SPLIT_ID[split], cid, idx, comp)))


def bump(n):
    """Raised-cosine bump of n samples (peak 1)."""
    if n <= 1:
        return np.ones(max(n, 1))
    k = np.arange(n)
    return 0.5 * (1 - np.cos(2 * np.pi * (k + 0.5) / n))


def ar1(e, tau, Ts):
    a = np.exp(-Ts / tau)
    return lfilter([np.sqrt(1 - a * a)], [1, -a], e, axis=0)


def poisson_times(rng, rate, T, t0=0.0):
    n = rng.poisson(rate * (T - t0))
    return np.sort(rng.uniform(t0, T, n))


def loguniform(rng, lo, hi, n=None):
    return np.exp(rng.uniform(np.log(lo), np.log(hi), n))


def add(x, k0, shape):
    K = len(x)
    if k0 >= K:
        return
    a, b = max(k0, 0), min(k0 + len(shape), K)
    if b > a:
        x[a:b] += shape[a - k0:b - k0]


def generate(cfg, cond, split, idx):
    c = cond_cfg(cfg, cond)
    Ts, T = c["time"]["Ts"], c["time"]["duration"]
    K = int(round(T / Ts))
    t = np.arange(K) * Ts
    nz = c["noise"]
    R = lambda comp: rng_for(c, split, cond, idx, comp)  # noqa: E731

    # ---- noise: AR(1), heavy tails optional, common mode on ch0/ch1
    r = R(1)
    if nz["tail"] == "t3":
        e = r.standard_t(3, size=(K, 5)) / np.sqrt(3.0)
    else:
        e = r.standard_normal((K, 5))
    w = ar1(e, nz["tau"], Ts)
    cm = np.sqrt(nz["common"])
    noise = np.empty((K, 4))
    noise[:, 0] = cm * w[:, 4] + np.sqrt(1 - nz["common"]) * w[:, 0]
    noise[:, 1] = cm * w[:, 4] + np.sqrt(1 - nz["common"]) * w[:, 1]
    noise[:, 2:] = w[:, 2:4]
    # ---- regimes: piecewise noise scale and offset steps (ch0-2)
    r = R(2)
    scale = np.ones(K)
    offset = np.zeros((K, 4))
    edges, tt = [0.0], 0.0
    while True:
        tt += r.exponential(c["regime"]["mean_dwell"])
        if tt >= T:
            break
        edges.append(tt)
    edges.append(T)
    regimes = []
    for a, b in zip(edges[:-1], edges[1:]):
        s = float(r.choice(c["regime"]["scales"]))
        o = r.normal(0, c["regime"]["offset_sd"], 3) if a > 0 else np.zeros(3)
        m = (t >= a) & (t < b)
        scale[m] = s
        offset[m, :3] = o
        regimes.append((a, b, s))
    # ---- bursts (Markov on/off), per primary channel pair
    r = R(3)
    burst = np.ones(K)
    for t0 in poisson_times(r, nz["burst_rate"], T):
        d = r.exponential(nz["burst_mean"])
        burst[(t >= t0) & (t < t0 + d)] = nz["burst_gain"]
    sig = np.asarray(nz["sigma"], float)
    X = noise * sig[None] * scale[:, None]
    X[:, :2] *= burst[:, None]
    # slow wander on ch3
    r = R(4)
    X[:, 3] += nz["slow_wander_sd"] * ar1(r.standard_normal(K), nz["slow_wander_tau"], Ts)
    X += offset

    sigA = np.zeros((K, 4))  # signal parts (for tests and diagnostics)
    events = []
    # ---- nuisance transients (single channel)
    r = R(5)
    for t0 in poisson_times(r, c["nuisance"]["rate"], T):
        ch = int(r.integers(0, 2))
        n = int(round(r.uniform(*c["nuisance"]["dur"]) / Ts))
        a = r.uniform(*c["nuisance"]["amp"]) * r.choice([-1.0, 1.0])
        add(sigA[:, ch], int(t0 / Ts), a * bump(n))
    # ---- dropout of ch1
    r = R(6)
    drop = np.zeros(K, bool)
    for t0 in poisson_times(r, c["dropout"]["rate"], T):
        drop[(t >= t0) & (t < t0 + r.uniform(*c["dropout"]["dur"]))] = True
    # ---- events A and B
    for typ, comp in ((0, 7), (1, 8)):
        ec = c["event_A" if typ == 0 else "event_B"]
        r = R(comp)
        for t0 in poisson_times(r, ec["rate"], T - 10.0, 10.0):
            n = int(round(r.uniform(*ec["dur"]) / Ts))
            a = float(loguniform(r, *ec["amp"]))
            g1 = r.uniform(*ec["gain1"])
            sh = (1.0 if typ == 0 else -1.0) * a * bump(n)
            k0 = int(round(t0 / Ts))
            add(sigA[:, 0], k0, sh)
            ev = dict(type=typ, onset=k0 * Ts, dur=n * Ts, amp=a, gain1=g1, prec=None)
            sh1 = g1 * sh
            if drop[min(k0, K - 1)]:
                sh1 = 0 * sh1
            add(sigA[:, 1], k0, sh1)
            if typ == 0 and r.random() < ec["p_precursor"]:
                L = r.uniform(*ec["precursor_lead"])
                pa = r.uniform(*ec["precursor_amp"])
                kp = int(round((t0 - L) / Ts))
                add(sigA[:, 2], kp, pa * bump(int(round(ec["precursor_dur"] / Ts))))
                ev["prec"] = kp * Ts
                ev["prec_amp"] = pa
            events.append(ev)
    r = R(9)
    ecA = c["event_A"]
    for t0 in poisson_times(r, ecA["spurious_precursor_rate"], T):
        add(sigA[:, 2], int(t0 / Ts), r.uniform(*ecA["precursor_amp"]) * bump(int(round(ecA["precursor_dur"] / Ts))))
    # ---- slow accumulations S on ch3
    r = R(10)
    es = c["event_S"]
    for t0 in poisson_times(r, es["rate"], T - 200.0, 20.0):
        h = r.uniform(*es["height"])
        Rr = r.uniform(*es["ramp"])
        prof = np.interp(t, [t0, t0 + Rr, t0 + Rr + es["plateau"], t0 + Rr + es["plateau"] + es["decay"]], [0, h, h, 0], left=0, right=0)
        sigA[:, 3] += prof  # absolute units: SNR falls when noise rises
        on = t0 + Rr / 2
        events.append(dict(type=2, onset=round(on / Ts) * Ts, dur=Rr, amp=h, prec=None, start=t0))
    X += sigA
    X[drop, 1] = (noise[drop, 1] * sig[1] * scale[drop]) + offset[drop, 1]  # failed sensor: noise only
    # ---- objective schedule
    obj = np.zeros((K, 3), bool)
    for ts, types in c["objective"]:
        obj[t >= ts] = False
        for ty in types:
            obj[t >= ts, ty] = True
    events.sort(key=lambda e: e["onset"])
    for ev in events:
        ev["consequential"] = bool(obj[min(int(round(ev["onset"] / Ts)), K - 1), ev["type"]])
    return dict(t=t, X=X.astype(np.float32), obj=obj, events=events, drop=drop, scale=scale, burst=burst,
                signal=sigA.astype(np.float32), regimes=regimes, cfg=c, split=split, idx=idx, cond=cond)


def batch(cfg, cond, split, idxs):
    return [generate(cfg, cond, split, i) for i in idxs]
