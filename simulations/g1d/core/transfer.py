"""Experiment B methods: what must be transferred from a trained source to a different recipient?

Source side (before transfer). The source learns an ARX(2,2) model of itself from N_src samples of its own
development data and derives representations from that model only (never from hidden true parameters):
  raw waveforms, normalized waveforms, ARX coefficients, the dimensionless pole (zeta), phase lags of its own
  frequency response at frequency ratios r in {0.5, 1, 2}, an impulse-response template, and its full
  dimensional model.
Recipient side (after transfer). Every method returns an ARX predictor in the recipient's own samples, fitted with
the same N_cal recipient calibration samples (probe input known to the recipient). The recipient never reads the
source's or its own true parameters (ORACLE excepted, labelled privileged).

Methods
  NT4     no transfer, generic learner: ARX(4,4) ridge on calibration data (no order prior)
  SYSID   conventional system identification with the correct order: output-error fit of a second-order model
          (order = prior knowledge); the relational methods use the same output-error estimator
  RAW     raw source waveforms pooled with calibration data (weight tuned)
  NORM    amplitude-normalized source waveforms pooled with amplitude-normalized calibration data
  PHASE   relative-phase / frequency-ratio observables (3 phase lags): recipient fits (w dt, zeta, numerator) with a
          penalty on disagreement between its own model's phase lags and the transmitted ones (weight tuned)
  LDO     low-dimensional dynamical observable: the dimensionless pole (zeta); recipient fits w dt and numerator
  LRM     learned relational map: while connected, the source is replayed on the recipient's probe at candidate
          time scales; the time-scale ratio is learned from paired source/recipient responses; then zeta (from the
          source model) and the recipient's own numerator fit; the source is disconnected afterwards
  CPT     conventional parameter transfer: source ARX coefficients as a ridge prior (lambda tuned)
  TOT     compact task-output transfer: impulse-response template; recipient fits time scale and gain only
  FULLFT  full dimensional source model as a prior on (omega0, zeta) (lambda tuned) with free numerator
  ORACLE  the recipient's true ARX (privileged upper bound)
"""

from __future__ import annotations

import numpy as np

from . import arx as X
from .systems import bandlimited, simulate

METHODS = ("NT4", "SYSID", "RAW", "NORM", "PHASE", "LDO", "LRM", "CPT", "TOT", "FULLFT", "ORACLE")
RELATIONAL = ("PHASE", "LDO", "LRM")
RATIOS = (0.5, 1.0, 2.0)
WGRID = np.exp(np.linspace(np.log(0.01), np.log(1.5), 240))
ZGRID = np.linspace(0.02, 0.9, 45)


def grid(name):
    if name in ("RAW", "NORM"):
        return [dict(w=w) for w in (0.03, 0.3, 1.0)]
    if name == "PHASE":
        return [dict(w=w) for w in (1.0, 10.0, 100.0)]
    if name in ("CPT", "FULLFT"):
        return [dict(lam=l) for l in (0.01, 1.0, 100.0, 1e4)]
    return [dict()]


class Ledger(dict):
    KEYS = ("tx_values", "tx_bits", "metadata", "map_params", "cal_obs", "src_samples", "src_ops", "rec_ops",
            "learn_updates", "persist_values", "reinit", "decode_ops", "connected")

    def __init__(self, **kw):
        super().__init__({k: 0.0 for k in self.KEYS})
        for k, v in kw.items():
            self[k] += v


# ---------------------------------------------------------------- source side
def source_learn(sub, rng, N_src):
    u = bandlimited(rng, N_src, sub.dt, 2 * sub.omega0)
    y, _, _ = simulate(sub, u, rng=rng)
    th, _, _, _ = transfer("SYSID", {}, None, (y, u), sub.dt)   # the source identifies itself (output error)
    pc = X.poles_to_cont(th[0], th[1])
    wdt, zeta = pc if pc is not None else (np.nan, np.nan)
    imp = np.zeros(64)
    imp[0] = 1.0
    yy = np.zeros(64)
    for t in range(64):
        yy[t] = (-th[0] * (yy[t - 1] if t >= 1 else 0) - th[1] * (yy[t - 2] if t >= 2 else 0)
                 + th[2] * (imp[t - 1] if t >= 1 else 0) + th[3] * (imp[t - 2] if t >= 2 else 0))
    M = int(min(64, max(16, np.ceil(3 * 2 * np.pi / max(wdt, 1e-3)))))
    phases = [float(np.angle(X.freq_response(th, r * wdt))) for r in RATIOS]
    rep = dict(theta=th, wdt=wdt, zeta=zeta, template=yy[:M] / max(np.abs(yy[:M]).max(), 1e-300), dt=sub.dt,
               omega0=wdt / sub.dt, phases=phases, raw=(y, u), sub=sub, N_src=N_src)
    rep["src_ops"] = float((len(ZGRID) * len(WGRID[::3]) + 99) * N_src * 8 + 64 * 8)
    return rep


# ---------------------------------------------------------------- helpers on the recipient side
def _fit_given_den(y, u, den):
    return X.oe_fit(y, u, den)


def _search_w(y, u, zeta, wgrid=WGRID):
    best = (np.inf, None, None)
    for w in wgrid:
        th, res = _fit_given_den(y, u, X.den_from_poles(w, zeta))
        if res < best[0]:
            best = (res, th, w)
    w0 = best[2]
    for w in w0 * np.exp(np.linspace(-0.03, 0.03, 13)):  # local refinement
        th, res = _fit_given_den(y, u, X.den_from_poles(w, zeta))
        if res < best[0]:
            best = (res, th, w)
    return best


def _output_mix(th_src, wdt):
    """Normalized output mix (alpha_x, alpha_v) reproducing the source numerator at its own normalized step."""
    pc = X.poles_to_cont(th_src[0], th_src[1])
    if pc is None:
        return None
    w, z = pc
    bx = X.cont_to_arx(1.0, z, 1.0, 0.0, 1.0, w)[2:]
    bv = X.cont_to_arx(1.0, z, 0.0, 1.0, 1.0, w)[2:]
    a, *_ = np.linalg.lstsq(np.c_[bx, bv], th_src[2:], rcond=None)
    return a, z


def transfer(name, prm, rep, cal, dt_rec, rec_true=None, rng=None):
    """Returns (theta, na, nb, ledger). cal = (y_cal, u_cal) noisy recipient calibration data; dt_rec = the
    recipient's own sample period (known to it). rec_true is read only by ORACLE (privileged)."""
    y, u = cal
    N = len(y)
    L = Ledger(cal_obs=N, persist_values=4, metadata=0)
    if name == "ORACLE":
        s = rec_true
        return X.cont_to_arx(s.omega0, s.zeta, *s.c, s.gain, s.dt, s.extra.get("bx", 0.0)), 2, 2, L
    if name == "NT4":
        th, n = X.fit(y, u, 4, 4, ridge=1e-6)
        L["rec_ops"] += N * 64
        L["persist_values"] = 8
        return th, 4, 4, L
    if name == "SYSID":
        best = (np.inf, None)
        for z in ZGRID:
            for w in WGRID[::3]:
                th, res = _fit_given_den(y, u, X.den_from_poles(w, z))
                if res < best[0]:
                    best = (res, th, w, z)
        w0, z0 = best[2], best[3]
        for z in z0 + np.linspace(-0.02, 0.02, 9):     # local refinement
            for w in w0 * np.exp(np.linspace(-0.05, 0.05, 11)):
                if z > 0:
                    th, res = _fit_given_den(y, u, X.den_from_poles(w, z))
                    if res < best[0]:
                        best = (res, th, w, z)
        L["rec_ops"] += (len(ZGRID) * len(WGRID[::3]) + 99) * N * 8
        return best[1], 2, 2, L
    if name in ("RAW", "NORM"):
        ys, us = rep["raw"]
        if name == "NORM":
            sy, su, sys_, sus = np.std(y), np.std(u), np.std(ys), np.std(us)
            th = X.fit_pooled([(ys / sys_ * sy, us / sus * su, prm["w"]), (y, u, 1.0)])
            L["metadata"] += 2
        else:
            th = X.fit_pooled([(ys, us, prm["w"]), (y, u, 1.0)])
        L["tx_values"] += 2 * len(ys)
        L["metadata"] += 3              # sample period, units, coordinate label
        L["rec_ops"] += (N + len(ys)) * 16
        return th, 2, 2, L
    if name == "CPT":
        ys, us = rep["raw"]  # source coefficients expressed in the source's standardized amplitude units
        prior = X.standardize(rep["theta"], np.std(ys), np.std(us))
        th, _ = X.fit(y, u, prior=prior, lam=prm["lam"])
        L["tx_values"] += 4
        L["metadata"] += 2              # coefficient order convention, amplitude standardization
        L["rec_ops"] += N * 16
        return th, 2, 2, L
    if name in RELATIONAL + ("TOT", "FULLFT") and not np.isfinite(rep["zeta"]):
        th, _ = X.fit(y, u)                # representation unavailable: fall back to SYSID (flagged)
        L["fallback"] = 1.0
        return th, 2, 2, L
    if name == "LDO":
        res, th, w = _search_w(y, u, rep["zeta"])
        L["tx_values"] += 1
        L["metadata"] += 1
        L["map_params"] += 3
        L["rec_ops"] += (len(WGRID) + 13) * N * 6
        return th, 2, 2, L
    if name == "PHASE":
        sig2 = None
        best = (np.inf, None)
        cands = []
        for z in ZGRID:
            for w in WGRID[::3]:
                th, res = _fit_given_den(y, u, X.den_from_poles(w, z))
                ph = [np.angle(X.freq_response(th, r * w)) for r in RATIOS]
                dph = np.angle(np.exp(1j * (np.array(ph) - np.array(rep["phases"]))))
                cands.append((res, float(dph @ dph), th))
        sig2 = min(c[0] for c in cands) / max(N - 6, 1)
        for res, pen, th in cands:
            o = res / sig2 + prm["w"] * pen
            if o < best[0]:
                best = (o, th)
        L["tx_values"] += 3
        L["metadata"] += 2              # ratio set, phase convention
        L["map_params"] += 4
        L["rec_ops"] += len(cands) * N * 6
        return best[1], 2, 2, L
    if name == "LRM":
        # connected calibration: replay the source on the recipient's probe at candidate normalized-time ratios
        src = rep["sub"]
        wA = rep["wdt"]
        best = (np.inf, None)
        rr = rng or np.random.default_rng(0)
        tgrid = np.exp(np.linspace(np.log(0.05), np.log(20), 16))
        for stage in range(2):
            for sr in tgrid:
                M = int(np.ceil(N * sr)) + 4
                tA = np.arange(M) / sr                       # source sample k sits at recipient time k / sr
                uA = np.interp(tA, np.arange(N), u)
                yA, _, _ = simulate(src, uA, rng=rr)
                yA_on_B = np.interp(np.arange(N), tA, yA)
                F = np.c_[yA_on_B, np.gradient(yA_on_B), np.ones(N)]
                coef, *_ = np.linalg.lstsq(F, y, rcond=None)
                res = float(np.sum((y - F @ coef) ** 2))
                if res < best[0]:
                    best_coef = coef
                L["src_samples"] += M
                L["tx_values"] += M
                L["src_ops"] += M * 8
                L["rec_ops"] += N * 9
                if res < best[0]:
                    best = (res, sr)
            tgrid = best[1] * np.exp(np.linspace(-0.4, 0.4, 9))
        wB = wA * best[1]                                    # recipient normalized step = source step x ratio
        th, res = _fit_given_den(y, u, X.den_from_poles(wB, rep["zeta"]))
        L["tx_values"] += 1                                  # zeta of the source model
        L["metadata"] += 2
        L["map_params"] += 3
        L["connected"] = 1.0
        L["lrm_ratio"] = float(best[1])
        L["lrm_coef"] = [float(c) for c in best_coef]
        return th, 2, 2, L
    if name == "TOT":
        tmpl = rep["template"]
        imp = np.zeros(len(tmpl))
        imp[0] = 1.0
        th_t, _ = X.fit(tmpl, np.r_[imp], ridge=1e-12)
        mix = _output_mix(th_t, None)
        L["tx_values"] += len(tmpl)
        L["metadata"] += 2
        L["map_params"] += 2
        if mix is None:
            th, _ = X.fit(y, u)
            return th, 2, 2, L
        a, z = mix
        best = (np.inf, None)
        from scipy.signal import lfilter
        imp_ = np.zeros(N)
        imp_[0] = 1.0
        for w in WGRID:
            den = X.den_from_poles(w, z)
            shape = a[0] * X.cont_to_arx(1.0, z, 1.0, 0.0, 1.0, w)[2:] + a[1] * X.cont_to_arx(1.0, z, 0.0, 1.0, 1.0, w)[2:]
            aa = [1.0, den[0], den[1]]
            f = lfilter([0.0, shape[0], shape[1]], aa, u)
            f1 = lfilter([1.0], aa, imp_)
            F = np.c_[f, f1, np.r_[0.0, f1[:-1]]]
            c, *_ = np.linalg.lstsq(F, y, rcond=None)
            res = float(np.sum((y - F @ c) ** 2))
            if res < best[0]:
                best = (res, np.r_[den, c[0] * shape])
        L["rec_ops"] += len(WGRID) * N * 8
        return best[1], 2, 2, L
    if name == "FULLFT":
        wA_dim = rep["omega0"]
        best = (np.inf, None)
        cands = []
        for z in ZGRID:
            for w in WGRID[::3]:
                th, res = _fit_given_den(y, u, X.den_from_poles(w, z))
                cands.append((res, w, z, th))
        sig2 = min(c[0] for c in cands) / max(N - 4, 1)
        dtB = dt_rec
        for res, w, z, th in cands:
            pen = (np.log(w / dtB) - np.log(wA_dim)) ** 2 + ((z - rep["zeta"]) / 0.05) ** 2
            o = res / sig2 + prm["lam"] * pen
            if o < best[0]:
                best = (o, th)
        L["tx_values"] += 4
        L["metadata"] += 4              # units of omega0, coordinate, input units, sample period
        L["map_params"] += 4
        L["rec_ops"] += len(cands) * N * 6
        return best[1], 2, 2, L
    raise ValueError(name)
