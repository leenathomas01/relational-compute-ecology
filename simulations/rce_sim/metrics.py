"""Per-episode metrics and summary statistics.

All tracking metrics use the TRUE plant output y(t_k) (independent observer),
not the noisy observation the controllers see. Every metric is reported
separately; none of them is energy. Actuator effort is a property of the
command signal; operation counts and state-change rates are activity proxies
for a digital emulation.
"""

from __future__ import annotations

import numpy as np

METRIC_DOC = {
    "rms": "RMS of true tracking error y*-y after burn-in [n.u.]",
    "ise": "integrated squared true tracking error after burn-in [n.u.^2 s]",
    "peak": "max |y*-y| after burn-in [n.u.]",
    "rms_obs": "RMS of observed error (includes sensor noise) [n.u.]",
    "rms_pre": "RMS true error in the baseline window before the switch event [n.u.]",
    "rms_post": "RMS true error after the switch event [n.u.]",
    "recovery_time": "time from switch until rolling RMS stays below threshold [s]; NaN if never",
    "recovered": "1 if recovery criterion met before episode end",
    "spike_peak": "mean over disturbance pulses of max |error| within spike_window after onset [n.u.]",
    "cue_locked_err": "mean |error| in windows around the pulse onset expected from each cue [n.u.]",
    "cue_locked_err_post": "as cue_locked_err, only for cues after the switch (stage 6: misleading cues)",
    "effort_l1": "mean |u_applied| (actuator effort proxy; NOT energy) [n.u.]",
    "effort_l2": "mean u_applied^2 (NOT energy) [n.u.^2]",
    "slew": "total variation of command per second [n.u./s]",
    "sat_frac": "fraction of samples with |u_unsaturated| >= u_max",
    "adapt_frac": "fraction of samples on which an adaptive parameter update was applied",
    "ops_emulation_per_s": "analytic op count of digitally emulating reservoir ODEs per simulated second (depends on integrator)",
    "ops_readout_adapt_per_s": "analytic op count of readout/estimation/adaptation per simulated second",
    "state_activity": "mean sum_i |x_i(t_k)-x_i(t_{k-1})|/Ts (dynamical activity proxy) [1/s]",
    "bounded": "1 if all boundedness monitors passed",
}


def _rolling_rms(e: np.ndarray, W: int) -> np.ndarray:
    c = np.concatenate([[0.0], np.cumsum(e**2)])
    n = len(e) - W + 1
    if n <= 0:
        return np.array([])
    return np.sqrt((c[W:] - c[:-W]) / W)


def recovery_time(e: np.ndarray, Ts: float, i_ev: int, rms_pre: float, mc: dict) -> float:
    W = max(1, int(round(mc["recovery_window"] / Ts)))
    H = int(round(mc["recovery_hold"] / Ts))
    thr = max(mc["recovery_rel"] * rms_pre, rms_pre + mc["recovery_abs"])
    r = _rolling_rms(e, W)
    ok = r <= thr
    n = len(r)
    # first i >= i_ev with ok[i..i+H] all true and fully inside the record
    bad = np.concatenate([[0], np.cumsum(~ok)])
    for i in range(i_ev, n - H):
        if bad[i + H + 1] - bad[i] == 0:
            return (i - i_ev) * Ts
    return float("nan")


def episode_metrics(rec: dict, b: int, meta: dict, cfg: dict) -> dict:
    Ts = cfg["time"]["Ts"]
    burn = cfg["time"]["burn_in"]
    mc = cfg["metrics"]
    ev = cfg["events"]
    pl = cfg["plant"]
    t = rec["t"]
    y = rec["y"][b]
    ref = rec["ref"][b]
    e = ref - y
    eo = ref - rec["y_obs"][b]
    ua = rec["u_a"][b]
    uc = rec["u_cmd"][b]
    uu = rec["u_unsat"][b]
    msk = t >= burn
    T_eff = msk.sum() * Ts
    out = {
        "rms": float(np.sqrt(np.mean(e[msk] ** 2))),
        "ise": float(np.sum(e[msk] ** 2) * Ts),
        "peak": float(np.max(np.abs(e[msk]))),
        "rms_obs": float(np.sqrt(np.mean(eo[msk] ** 2))),
        "effort_l1": float(np.mean(np.abs(ua[msk]))),
        "effort_l2": float(np.mean(ua[msk] ** 2)),
        "slew": float(np.sum(np.abs(np.diff(uc[msk]))) / T_eff),
        "sat_frac": float(np.mean(np.abs(uu[msk]) >= pl["u_max"])),
    }
    evs = meta["events"]
    t_sw = evs.get("t_switch")
    for key in ("rms_pre", "rms_post", "recovery_time", "recovered", "spike_peak", "cue_locked_err",
                "cue_locked_err_post"):
        out[key] = float("nan")
    if t_sw is not None:
        i_sw = int(np.searchsorted(t, t_sw))
        pre = (t >= max(burn, t_sw - mc["baseline_window"])) & (t < t_sw)
        out["rms_pre"] = float(np.sqrt(np.mean(e[pre] ** 2)))
        out["rms_post"] = float(np.sqrt(np.mean(e[t >= t_sw] ** 2)))
        rt = recovery_time(e, Ts, i_sw, out["rms_pre"], mc)
        out["recovery_time"] = rt
        out["recovered"] = float(np.isfinite(rt))
    onsets = [o for o in evs["pulses1"] + evs["pulses2"] if o >= burn]
    if onsets:
        pk = []
        for o in onsets:
            w = (t >= o) & (t < o + mc["spike_window"])
            pk.append(np.max(np.abs(e[w])))
        out["spike_peak"] = float(np.mean(pk))
    exp_on = [o for o in evs["expected_pulse_after_cue"] if o >= burn]
    if exp_on:
        w0, w1 = mc["cue_window"]
        vals = [np.mean(np.abs(e[(t >= o + w0) & (t < o + w1)])) for o in exp_on]
        out["cue_locked_err"] = float(np.mean(vals))
        if t_sw is not None:
            post = [v for o, v in zip(exp_on, vals) if o >= t_sw]
            if post:
                out["cue_locked_err_post"] = float(np.mean(post))
    st = {k: v[b] for k, v in rec["stats"].items()}
    T_all = st["n_samples"] * Ts if st["n_samples"] > 0 else np.nan
    out["adapt_frac"] = float(st["n_updates"] / max(st["n_samples"], 1))
    out["ops_emulation_per_s"] = float(st["ops_emulation"] / T_all)
    out["ops_readout_adapt_per_s"] = float(st["ops_readout_adapt"] / T_all)
    out["state_activity"] = float(st["state_activity"] / max(st["n_samples"], 1))
    # boundedness monitors
    plant_bound = max(abs(pl["y0"]), float(np.max(np.abs(rec["g"][b]) * pl["u_max"] + np.abs(rec["d"][b]))))
    ok = bool(rec["finite"][b])
    ok &= float(np.max(np.abs(y))) <= plant_bound + 1e-9
    ok &= st["max_abs_state"] <= 1.0 + 1e-9
    ok &= st["max_w_l1_ratio"] <= 1.0 + 1e-9
    out["max_abs_state"] = float(st["max_abs_state"])
    out["max_fatigue"] = float(st["max_fatigue"])
    out["max_w_l1_ratio"] = float(st["max_w_l1_ratio"])
    out["bounded"] = float(ok)
    if "diag_ghat" in rec:
        out["ghat_final"] = float(rec["diag_ghat"][b, -1])
    return out


def bootstrap_ci(x: np.ndarray, n_boot: int = 2000, seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    means = x[idx].mean(axis=1)
    return float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))
