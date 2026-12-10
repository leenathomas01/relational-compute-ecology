"""Experiment C — coupling, identification and release (delay line and thermal ladder)."""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, nproc, write_csv  # noqa: E402
from core import borrow as Bw  # noqa: E402
from core import structures as St  # noqa: E402
from core import tasks as Tk  # noqa: E402
from run_b import SPLIT, rng_for  # noqa: E402

N_CALS = (64, 256, 1024, 4096)


def library(task, cfg, s, K=8):
    """Decoders designed offline on K structures drawn from the parameter prior (with nominal disturbances)."""
    out = []
    for j in range(K):
        r = np.random.default_rng(1000 + j)
        S = Bw.make(task, r, cfg)
        d, _ = Bw.calibrate(task, S, s, cfg, r, 4096)
        out.append(d)
    return out


def short_cal(task, S, s, cfg, rng, N, fixed_P=16):
    """Calibration below the validation-window minimum: no decoder-length selection (declared fixed P)."""
    if N >= 400:
        return Bw.calibrate(task, S, s, cfg, rng, N)
    return Bw.calibrate(task, S, s, cfg, rng, N, Ps=(fixed_P,), _novalid=True)


def c1(cfg, task, idx, split, lib, s, fx):
    """Calibration budget: fresh identification, library selection, revisable prior, fixed nominal."""
    rng = rng_for(cfg, 3, SPLIT[split], ["DELAY", "FRAC"].index(task), idx)
    S = Bw.make(task, rng, cfg)
    T = 4096 + 16384
    x = Tk.task_input(task, rng_for(cfg, 3, SPLIT[split], 9, idx), T)
    tgt = Tk.target(task, x, cfg)
    rows = []
    ev = slice(4096, None)
    y, _, _ = Bw.use(task, S, fx, s, x, cfg, np.random.default_rng(idx))
    rows.append(dict(task=task, world=idx, cond="C1", method="FIXED", N_cal=0, nrmse=Bw.nrmse(y[ev], tgt[ev]), cal_samples=0))
    for N in N_CALS:
        r = rng_for(cfg, 3, SPLIT[split], 20, idx, N)
        dec, led = short_cal(task, S, s, cfg, r, N)
        y, _, _ = Bw.use(task, S, dec, s, x, cfg, np.random.default_rng(idx))
        rows.append(dict(task=task, world=idx, cond="C1", method="SYSID", N_cal=N, nrmse=Bw.nrmse(y[ev], tgt[ev]), cal_samples=N))
        # revisable prior: ridge toward the nominal decoder (weight equivalent to one calibration record)
        r = rng_for(cfg, 3, SPLIT[split], 20, idx, N)
        dec, led = Bw.calibrate(task, S, s, cfg, r, N, Ps=(fx["P"],), prior=fx["c"], prior_w=1.0, _novalid=N < 400)
        y, _, _ = Bw.use(task, S, dec, s, x, cfg, np.random.default_rng(idx))
        rows.append(dict(task=task, world=idx, cond="C1", method="REVPRIOR", N_cal=N, nrmse=Bw.nrmse(y[ev], tgt[ev]), cal_samples=N))
        # library: pick the stored decoder that best explains a short calibration record
        r = rng_for(cfg, 3, SPLIT[split], 20, idx, N)
        warm = cfg["delay"]["D_task"] + 64 if task == "DELAY" else 512
        xc = Tk.task_input(task, r, warm + N)
        yc, _ = Bw.observe(task, S, s * xc, r)
        tc = Tk.target(task, xc, cfg)
        errs = [Bw.nrmse(Bw.decode(yc, d["c"], d["P"], d["d"], xc, d.get("hp", False))[warm:], tc[warm:]) for d in lib]
        d = lib[int(np.argmin(errs))]
        y, _, _ = Bw.use(task, S, d, s, x, cfg, np.random.default_rng(idx))
        rows.append(dict(task=task, world=idx, cond="C1", method="LIBRARY", N_cal=N, nrmse=Bw.nrmse(y[ev], tgt[ev]), cal_samples=N))
    return rows


def run_line_tv(L, u, rng, a_t, D_t, avail=None):
    """Delay line with time-varying attenuation and length; `avail` False means no access (no drive reaches the line)."""
    T = len(u)
    if avail is not None:
        u = np.where(avail, u, 0.0)
    from scipy.signal import lfilter
    lp = lfilter([1 - L.rho], [1, -L.rho], u)
    y = np.zeros(T)
    for t in range(T):
        k = t - D_t[t]
        if k >= 0:
            y[t] = a_t[t] * lp[k]
    tr = St.bandnoise(rng, T, 0.15, 0.35, L.traffic_sd)
    return y + tr + rng.normal(size=T) * L.noise


def c2_drift(cfg, idx, split, s):
    """Delay line drifts (attenuation to 0.6×, +2 samples of length at mid-run). Verification by sparse stored samples
    (every 16th input kept until its delayed output is due), recalibration or fallback to internal on an alarm."""
    task = "DELAY"
    rng = rng_for(cfg, 3, SPLIT[split], 30, idx)
    L = Bw.make(task, rng, cfg)
    T = 4096 + 65536
    x = Tk.task_input(task, rng_for(cfg, 3, SPLIT[split], 31, idx), T)
    tgt = Tk.target(task, x, cfg)
    a_t = L.a * np.linspace(1.0, 0.6, T)
    D_t = np.where(np.arange(T) < T // 2, L.D, L.D + 2)
    y = run_line_tv(L, s * x, rng, a_t, D_t)
    dec0, led0 = Bw.calibrate(task, L, s, cfg, rng_for(cfg, 3, SPLIT[split], 32, idx), cfg["run"]["N_cal"])
    V, W, floor = 4096, 256, cfg["run"]["floor"]
    rows = []
    out = {}
    for strat in ("CAL_ONCE", "VERIFY_RECAL", "VERIFY_FALLBACK", "VERIFY_REVPRIOR"):
        dec = dict(dec0)
        yhat = np.zeros(T)
        mode = "ext"
        alarms, recals, ver_ops, ver_store, fb_t = [], 0, 0, 0, None
        for b0 in range(0, T, V):
            b1 = min(T, b0 + V)
            if mode == "ext":
                yhat[b0:b1] = Bw.decode(y, dec["c"], dec["P"], dec["d"], x)[b0:b1]
            else:
                yhat[b0:b1] = tgt[b0:b1] if (b0 - fb_t) >= cfg["delay"]["D_task"] else np.where(np.arange(b0, b1) - fb_t >= cfg["delay"]["D_task"], tgt[b0:b1], 0.0)
            if strat == "CAL_ONCE" or mode != "ext" or b1 < 4096 + W:
                continue
            # spot check on every 16th sample of the last W outputs (inputs stored sparsely: W/16 values)
            idxs = np.arange(b1 - W, b1, 16)
            est = np.sqrt(np.mean((yhat[idxs] - tgt[idxs]) ** 2) / np.var(x[4096:4096 + 8192]))   # target = stored inputs
            ver_ops += len(idxs) * 3
            ver_store = max(ver_store, cfg["delay"]["D_task"] // 16 + len(idxs))
            if est > 0.8 * floor:
                alarms.append(b1)
                if strat == "VERIFY_FALLBACK":
                    mode, fb_t = "int", b1
                else:
                    # recalibrate on the drifted line (the most recent conditions), revisable or fresh
                    Lc = Bw.make(task, np.random.default_rng(0), cfg, nominal=True)
                    Lc.D, Lc.a, Lc.rho, Lc.traffic_sd, Lc.noise = int(D_t[b1 - 1]), float(a_t[b1 - 1]), L.rho, L.traffic_sd, L.noise
                    kw = dict(prior=dec["c"], prior_w=1.0, Ps=(dec["P"],)) if strat == "VERIFY_REVPRIOR" else {}
                    dec, _ = Bw.calibrate(task, Lc, s, cfg, rng_for(cfg, 3, SPLIT[split], 33, idx, b1), cfg["run"]["N_cal"], **kw)
                    recals += 1
        ev = slice(4096, None)
        first_bad = next((b for b in range(4096 + V, T, V) if np.sqrt(np.mean((Bw.decode(y, dec0["c"], dec0["P"], dec0["d"], x)[b - V:b] - tgt[b - V:b]) ** 2) / np.var(tgt[b - V:b])) > floor), None)
        rows.append(dict(task=task, world=idx, cond="C2_drift", method=strat, nrmse=Bw.nrmse(yhat[ev], tgt[ev]),
                         late_nrmse=Bw.nrmse(yhat[-16384:], tgt[-16384:]), alarms=len(alarms), recals=recals,
                         first_alarm=alarms[0] if alarms else None, first_bad=first_bad, ver_ops_per_sample=ver_ops / (T - 4096),
                         ver_storage=ver_store, cal_samples=cfg["run"]["N_cal"] * (1 + recals),
                         int_storage=(cfg["delay"]["D_task"] if strat == "VERIFY_FALLBACK" and alarms else 0) + dec["d"] + dec["P"] + ver_store))
    return rows


def c3_access(cfg, idx, split, s):
    """Loss of access (20 % of the time in 2048-sample blocks), reconnection, and switching to a second line.
    Fallbacks: NONE (output zero), COLD (internal buffer started at the outage: invalid for D samples), WARM (internal
    buffer maintained all the time: the storage saving disappears)."""
    task = "DELAY"
    rng = rng_for(cfg, 3, SPLIT[split], 40, idx)
    L = Bw.make(task, rng, cfg)
    T = 4096 + 65536
    x = Tk.task_input(task, rng_for(cfg, 3, SPLIT[split], 41, idx), T)
    tgt = Tk.target(task, x, cfg)
    Dt = cfg["delay"]["D_task"]
    blocks = (T - 4096) // 2048
    off = np.zeros(T, bool)
    for b in rng.choice(blocks, int(0.2 * blocks), replace=False):
        off[4096 + b * 2048: 4096 + (b + 1) * 2048] = True
    dec, _ = Bw.calibrate(task, L, s, cfg, rng_for(cfg, 3, SPLIT[split], 42, idx), cfg["run"]["N_cal"])
    y = run_line_tv(L, s * x, rng, np.full(T, L.a), np.full(T, L.D), avail=~off)
    ext = Bw.decode(y, dec["c"], dec["P"], dec["d"], x)
    # after reconnection the line still holds the outage (no drive) for D samples: treat as unreliable
    bad_ext = off.copy()
    for t in np.where(np.diff(off.astype(int)) == -1)[0]:
        bad_ext[t + 1: t + 1 + L.D + dec["P"]] = True
    rows = []
    ev = slice(4096, None)
    for strat in ("NONE", "COLD", "WARM", "INTERNAL"):
        yh = ext.copy()
        if strat == "INTERNAL":
            yh = tgt.copy()
        elif strat == "WARM":
            yh[bad_ext] = tgt[bad_ext]
        elif strat == "COLD":
            yh[bad_ext] = 0.0
            start = None
            for t in range(T):
                if bad_ext[t] and start is None:
                    start = t
                if not bad_ext[t]:
                    start = None
                if bad_ext[t] and t - start >= Dt:
                    yh[t] = tgt[t]
        else:
            yh[bad_ext] = 0.0
        store = dict(NONE=dec["d"] + dec["P"], COLD=Dt, WARM=Dt + dec["d"] + dec["P"], INTERNAL=Dt)[strat]
        rows.append(dict(task=task, world=idx, cond="C3_access", method=strat, nrmse=Bw.nrmse(yh[ev], tgt[ev]), int_storage=store,
                         unreliable_frac=float(bad_ext[ev].mean())))
    # switching between two lines mid-run: cold switch vs pre-driving the second line for D samples
    L2 = Bw.make(task, rng, cfg)
    dec2, _ = Bw.calibrate(task, L2, s, cfg, rng_for(cfg, 3, SPLIT[split], 43, idx), cfg["run"]["N_cal"])
    sw = T // 2
    for strat in ("SWITCH_COLD", "SWITCH_PREDRIVE"):
        u2 = s * x.copy()
        start = sw if strat == "SWITCH_COLD" else sw - L2.D - dec2["P"]
        u2[:start] = 0.0
        y2 = L2.run(u2, rng)["y"]
        e2 = Bw.decode(y2, dec2["c"], dec2["P"], dec2["d"], x)
        yh = np.r_[Bw.decode(y, dec["c"], dec["P"], dec["d"], x)[:sw], e2[sw:]]
        lo, hi = sw, sw + 2048
        rows.append(dict(task=task, world=idx, cond="C3_switch", method=strat, nrmse=Bw.nrmse(yh[lo:hi], tgt[lo:hi]),
                         extra_drive_samples=sw - start))
    return rows


def c4_loading_release(cfg, idx, split, s_frac):
    """Thermal ladder: sensor loading (fixed nominal decoder vs calibrated with the sensor attached), and release —
    samples for the occupied node and the sensor node to return within 1 % of the in-use excursion after the drive stops."""
    task = "FRAC"
    rows = []
    fx = Bw.design_nominal(task, cfg, s_frac)
    for gs in (0.0, 0.1, 0.3):
        rng = rng_for(cfg, 3, SPLIT[split], 50, idx)
        S = Bw.make(task, rng, cfg)
        S.g_s = gs
        S._cache.clear()
        T = 4096 + 16384
        x = Tk.task_input(task, rng_for(cfg, 3, SPLIT[split], 51, idx), T)
        tgt = Tk.target(task, x, cfg)
        ev = slice(4096, None)
        y, _, _ = Bw.use(task, S, fx, s_frac, x, cfg, np.random.default_rng(idx))
        rows.append(dict(task=task, world=idx, cond="C4_loading", method="FIXED", g_s=gs, nrmse=Bw.nrmse(y[ev], tgt[ev])))
        dec, _ = Bw.calibrate(task, S, s_frac, cfg, rng_for(cfg, 3, SPLIT[split], 52, idx), cfg["run"]["N_cal"])
        y, _, _ = Bw.use(task, S, dec, s_frac, x, cfg, np.random.default_rng(idx))
        rows.append(dict(task=task, world=idx, cond="C4_loading", method="CAL", g_s=gs, nrmse=Bw.nrmse(y[ev], tgt[ev])))
    # release: use for 8192 samples, stop, measure decay of the occupied-node excursion caused by the use
    rng = rng_for(cfg, 3, SPLIT[split], 53, idx)
    S = Bw.make(task, rng, cfg)
    T = 8192 + 8192
    x = Tk.task_input(task, rng, T)
    u = s_frac * x
    u[8192:] = 0.0
    r = S.run(u, np.zeros(T))
    pu = np.abs(r["p_u"])
    lvl = np.sqrt(np.mean(r["p_u"][4096:8192] ** 2))
    after = pu[8192:]
    rel = next((k for k in range(len(after)) if np.all(after[k:] < 0.01 * lvl)), None)
    resid = float(np.sqrt(np.mean(r["p_u"][8192:] ** 2)) / S.band)
    rows.append(dict(task=task, world=idx, cond="C4_release", method="PASSIVE", release_samples=rel, residual_impairment=resid,
                     settle_model=S.settle_time()))
    return rows


def _job(a):
    kind = a[0]
    return dict(c1=c1, c2=c2_drift, c3=c3_access, c4=c4_loading_release)[kind](*a[1:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1g/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    split, n = ("dev", 2) if a.quick else ("eval", 20)
    s = {t: Bw.drive_scale(t, cfg) for t in ("DELAY", "FRAC")}
    fx = {t: Bw.design_nominal(t, cfg, s[t]) for t in ("DELAY", "FRAC")}
    lib = {t: library(t, cfg, s[t]) for t in ("DELAY", "FRAC")}
    jobs = [("c1", cfg, t, i, split, lib[t], s[t], fx[t]) for t in ("DELAY", "FRAC") for i in range(n)]
    jobs += [("c2", cfg, i, split, s["DELAY"]) for i in range(n)] + [("c3", cfg, i, split, s["DELAY"]) for i in range(n)]
    jobs += [("c4", cfg, i, split, s["FRAC"]) for i in range(n)]
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/C/eval.csv", rows)
    for cond in dict.fromkeys(r["cond"] for r in rows):
        rr = [r for r in rows if r["cond"] == cond]
        keys = sorted({(r["method"], r.get("N_cal"), r.get("g_s")) for r in rr}, key=str)
        print(cond, {k: round(float(np.median([r.get("nrmse", np.nan) if r.get("nrmse") is not None else np.nan for r in rr if (r["method"], r.get("N_cal"), r.get("g_s")) == k])), 3) for k in keys})


if __name__ == "__main__":
    main()
