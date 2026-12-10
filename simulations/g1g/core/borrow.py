"""Borrowing an external structure: bounded encoding, observation, decoding, calibration, offloading (G1G).

A deployable method sees: the task input x, its own drive u, the structure's sensor reading y, the nominal (datasheet)
model of the structure, and — only during calibration or verification — the exact target it computes internally at a
counted cost. It never reads the structure's true parameters, its internal state, the traffic or the ambient.
"""
from __future__ import annotations

import numpy as np

from .structures import make_ladder, make_line, make_res
from .tasks import target, target_ops

STRUCT = dict(DELAY="line", FRAC="ladder", BAND="res")
P_GRID = (1, 4, 16, 64)
MARGIN = 0.8        # choose the shortest decoder whose validation error is ≤ MARGIN × floor


def nrmse(yhat, y):
    v = np.var(y)
    out = float(np.sqrt(np.mean((yhat - y) ** 2) / v)) if v > 0 else float("nan")
    if not np.isfinite(out):
        raise ValueError("non-finite task error")
    return out


def make(task, rng, cfg, nominal=False, **kw):
    return dict(DELAY=make_line, FRAC=make_ladder, BAND=make_res)[task](rng, cfg, nominal=nominal, **kw)


def drive_scale(task, cfg, target_imp=0.5):
    """Largest drive gain s (u = s·x) whose impairment of the primary function is `target_imp` on the *nominal* model
    (a design-time choice; the true impairment is measured)."""
    rng = np.random.default_rng(0)
    from .tasks import task_input
    x = task_input(task, rng, 8192)
    S = make(task, rng, cfg, nominal=True)
    if task == "DELAY":
        return float(np.sqrt(target_imp * S.power_budget / np.mean(x ** 2)))
    if task == "FRAC":
        r = S.run(x, np.zeros_like(x))
        return float(target_imp * cfg["ladder"]["band"] / np.sqrt(np.mean(r["p_u"][2048:] ** 2)))
    r = S.run(x, rng)
    return float(target_imp * S.x_allow / np.sqrt(np.mean(r["y_u"][2048:] ** 2)))


def observe(task, S, u, rng, amb=None, traffic=None):
    """Drive the structure with u and read its sensor. Returns sensor reading and the primary-function impairment."""
    if task == "DELAY":
        r = S.run(u, rng, traffic)
        return r["y"], S.impairment(u)
    if task == "FRAC":
        r = S.run(u, amb if amb is not None else _amb(S, rng, len(u)), rng)
        return r["y"], float(np.sqrt(np.mean(r["p_u"] ** 2)) / S.band)
    r = S.run(u, rng)
    return r["y"], S.impairment(r["y_u"])


def _amb(S, rng, T):
    from .structures import ou
    return ou(rng, T, S.amb_tau, S.amb_sd)


# ------------------------------------------------------------------ decoders
HP_POLE = float(np.exp(-2 * np.pi * 3e-4))   # one-pole high-pass on the observation (removes slow environmental drift)
Q_X = 2                                       # input feed-through taps (the encoder already holds x)


def highpass(y):
    from scipy.signal import lfilter
    return lfilter([1, -1], [1, -HP_POLE], y)


def lagmat(y, P, d=0, x=None, hp=False):
    """Decoder regressors: P lags of the observation (high-passed for the thermal ladder, whose datasheet lists slow
    ambient drift) after an alignment shift d, Q_X lags of the input, and a constant."""
    T = len(y)
    yh = highpass(y) if hp else y
    X = np.zeros((T, P + Q_X + 1))
    k0 = max(0, d - P // 2)                  # centre the decoder on the aligned sample where the slack allows
    for j in range(P):
        k = k0 + j
        X[k:, j] = yh[: T - k]
    if x is not None:
        for j in range(Q_X):
            X[j:, P + j] = x[: T - j]
    X[:, -1] = 1.0
    return X


def fit_decoder(y, tgt, P, d=0, lo=0, ridge=1e-6, x=None, hp=False):
    X = lagmat(y, P, d, x, hp)[lo:]
    t = tgt[lo:]
    A = X.T @ X
    return np.linalg.solve(A + ridge * np.trace(A) / len(A) * np.eye(len(A)), X.T @ t)


def decode(y, c, P, d=0, x=None, hp=False):
    return lagmat(y, P, d, x, hp) @ c


def align_delay(x, y, cfg, lo, hi):
    """Integer delay of the line by cross-correlation of drive and observation over lags lo..hi (counted ops)."""
    best, bd = -np.inf, lo
    for D in range(lo, hi + 1):
        v = float(np.dot(x[: len(x) - D], y[D:]))
        if v > best:
            best, bd = v, D
    return bd, (hi - lo + 1) * len(x)


# ------------------------------------------------------------------ calibration and use
def calibrate(task, S, s, cfg, rng, N_cal, nominal=None, prior=None, prior_w=0.0, Ps=P_GRID, amb=None, _novalid=False, clip=None):
    """Drive N_cal calibration samples (task-like input), observe, compute the exact target internally, fit a decoder.
    The decoder length P is chosen on the last 25 % of the calibration record (≥ 100 samples). With `prior`, the fit is
    ridge-regularized toward a prior decoder (revisable prior)."""
    from .tasks import task_input
    warm = cfg["delay"]["D_task"] + 64 if task == "DELAY" else 512
    T = warm + N_cal
    x = task_input(task, rng, T)
    u = s * x if clip is None else np.clip(s * x, -clip, clip)     # calibrate through the same (saturating) actuator
    y, imp = observe(task, S, u, rng, amb=amb)
    tgt = target(task, x, cfg)
    led = dict(cal_samples=N_cal, cal_act=T, cal_ops=N_cal * target_ops(task, cfg))
    d = 0
    if task == "DELAY":
        Dn = cfg["delay"]["D_nom"]
        dD = cfg["delay"]["dD"]
        Dhat, ops = align_delay(u[warm - cfg["delay"]["D_task"]:], y[warm - cfg["delay"]["D_task"]:], cfg, Dn - 2 * dD, min(Dn + 2 * dD, cfg["delay"]["D_task"]))
        d = cfg["delay"]["D_task"] - Dhat
        led["cal_ops"] += ops
    hp = task == "FRAC"
    if _novalid:                                  # below the validation-window minimum: a single declared length, no selection
        P = Ps[0]
        c = _fit(y, tgt, P, d, warm, prior, prior_w, x, hp)
        led["cal_ops"] += N_cal * (P + Q_X + 1) ** 2
        return dict(c=c, P=P, d=d, val_err=float("nan"), hp=hp), led
    nv = max(100, N_cal // 4)
    if N_cal - nv < 8:
        raise ValueError("calibration record too short for its validation window")
    fit_lo, val_lo = warm, T - nv
    # smallest P meeting the floor on validation, otherwise the best
    errs = {}
    for P in Ps:
        c = _fit(y[:val_lo], tgt[:val_lo], P, d, fit_lo, prior, prior_w, x[:val_lo], hp)
        errs[P] = nrmse(decode(y, c, P, d, x, hp)[val_lo:], tgt[val_lo:])
        led["cal_ops"] += (val_lo - fit_lo) * (P + Q_X + 1) ** 2
    ok = [P for P in Ps if errs[P] <= MARGIN * cfg["run"]["floor"]]
    P = min(ok) if ok else min(errs, key=errs.get)
    c = _fit(y, tgt, P, d, fit_lo, prior, prior_w, x, hp)
    return dict(c=c, P=P, d=d, val_err=errs[P], hp=hp), led


def _fit(y, tgt, P, d, lo, prior, prior_w, x, hp=False):
    if prior is None or prior_w == 0 or len(prior) != P + Q_X + 1:
        return fit_decoder(y, tgt, P, d, lo, x=x, hp=hp)
    X = lagmat(y, P, d, x, hp)[lo:]
    A = X.T @ X
    lam = prior_w * np.trace(A) / len(A)
    return np.linalg.solve(A + lam * np.eye(len(A)), X.T @ tgt[lo:] + lam * prior)


def design_nominal(task, cfg, s, P=16):
    """FIXED: decoder designed offline on the nominal (datasheet) model including its nominal disturbance and noise
    specifications; no access to the real structure."""
    rng = np.random.default_rng(1)
    from .tasks import task_input
    S = make(task, rng, cfg, nominal=True)
    T = 8192
    x = task_input(task, rng, T)
    y, _ = observe(task, S, s * x, rng)
    d = cfg["delay"]["D_task"] - S.D if task == "DELAY" else 0
    tgt = target(task, x, cfg)
    return dict(c=fit_decoder(y, tgt, P, d, 1024, x=x, hp=task == "FRAC"), P=P, d=d, hp=task == "FRAC")


def use(task, S, dec, s, x, cfg, rng, amb=None, traffic=None):
    """Incorporate the structure for the task: encode, drive, observe, decode."""
    u = s * x
    y, imp = observe(task, S, u, rng, amb=amb, traffic=traffic)
    yhat = decode(y, dec["c"], dec["P"], dec["d"], x, dec.get("hp", False))
    led = dict(int_ops=1 + (2 if dec.get("hp") else 0) + dec["P"] + Q_X + 1, int_storage=dec["d"] + dec["P"] + Q_X + 1, ext_act=1.0, drive_power=float(np.mean(u ** 2)), ext_obs=1.0, impairment=imp)
    return yhat, led, y


def offload(task, x, cfg, rng, relaxed=False):
    """Ordinary offloading: send each input sample (quantized) to another processor that computes the exact target and
    returns it; round-trip latency, quantization and packet loss (hold last value)."""
    o = cfg["offload"]
    q = 2.0 ** (1 - o["bits"]) * 4                     # full scale ±4 sd
    xq = np.round(x / q) * q
    y = target(task, xq, cfg)
    y = np.round(y / (q * 4)) * (q * 4)
    lost = rng.random(len(y)) < o["loss"]
    for t in np.where(lost)[0]:
        y[t] = y[t - 1] if t else 0.0
    lat = o["latency"]
    hidden = task == "DELAY" and lat <= cfg["delay"]["D_task"]
    if not (hidden or relaxed):
        y = np.r_[np.zeros(lat), y[:-lat]]
    remote_store = dict(DELAY=cfg["delay"]["D_task"], FRAC=cfg["ladder"]["L_task"], BAND=2)[task]
    return y, dict(int_ops=2, int_storage=0, comm=2.0, remote_ops=target_ops(task, cfg), remote_storage=remote_store,
                   latency=0 if (hidden or relaxed) else lat)
