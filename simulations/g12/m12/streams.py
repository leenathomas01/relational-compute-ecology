"""Long learning streams for experiment B and their event-level metrics.

A stream is built from the G1 generator (stage 3_cue and the matched 1_stationary episode of the
same seed) and then edited event by event:
  dropout   each cue pulse removed with probability p (its disturbance pulse is kept)
  misleading  after t_switch the disturbance pulses are removed, cues continue
  quiet     both cue and pulse removed for cues in [q0, q1)
  weak      each cue pulse scaled by a factor ~ U(lo, hi) (experiment D)
Every stream also has a 'stationary' twin (same base disturbance and noise, no cue pulses, no
disturbance pulses) used as the counterfactual for event-level errors.
"""

from __future__ import annotations

import copy

import numpy as np

from rce_sim.scenarios import make_episode
from rce_sim.seeds import SPLIT_IDS


def _cfg_for(cfg, cond):
    c = copy.deepcopy(cfg)
    c["time"]["duration"] = cond.get("duration", c["time"]["duration"])
    ev = c["events"]
    for k in ("cue_lead", "min_gap", "rate", "cue_noise_std"):
        if k in cond:
            ev[k] = cond[k]
    if "amp" in cond:
        ev["spike_amp"] = list(cond["amp"])
    ev["min_gap"] = max(ev["min_gap"], ev["cue_lead"] + ev["spike_width"] + 0.3)
    return c


def make_stream(cfg, cond, split, idx):
    c = _cfg_for(cfg, cond)
    Ts = c["time"]["Ts"]
    ep = make_episode("3_cue", c, split, idx)
    st = make_episode("1_stationary", c, split, idx)
    c0 = copy.deepcopy(c)
    c0["events"]["cue_noise_std"] = 0.0
    clean = make_episode("3_cue", c0, split, idx)["cue"]
    t = ep["t"]
    dp = ep["d"] - st["d"]
    noise_cue = ep["cue"] - clean
    ev = ep["events"]
    W, wc, lead = c["events"]["spike_width"], c["events"]["cue_width"], c["events"]["cue_lead"]
    rng = np.random.default_rng(np.random.SeedSequence(c["meta"]["base_seed"], spawn_key=(SPLIT_IDS[split], idx, 77)))
    keep_p, keep_c, scale = [], [], []
    tsw = cond.get("switch_t")
    q = cond.get("quiet")
    for ci, (tc, on) in enumerate(zip(ev["cue1_times"], ev["pulses1"])):
        u = rng.uniform()
        a = rng.uniform(*cond.get("weak", (1.0, 1.0)))
        kp, kc = True, True
        if u < cond.get("dropout", 0.0):
            kc = False
        if tsw is not None and on >= tsw:
            kp = False
        if q is not None and q[0] <= tc < q[1]:
            kp, kc = False, False
        keep_p.append(kp)
        keep_c.append(kc)
        scale.append(a)
    d = st["d"].copy()
    cue = noise_cue.copy()
    for (tc, on), kp, kc, a in zip(zip(ev["cue1_times"], ev["pulses1"]), keep_p, keep_c, scale):
        if kp:
            m = (t >= on) & (t < on + W + Ts)
            d[m] += dp[m]
        if kc:
            m = (t >= tc) & (t < tc + wc + Ts)
            cue[m, 0] += a * clean[m, 0]
    out = dict(ep)
    out["d"], out["cue"] = d, cue
    out["events"] = {"t_switch": tsw, "pulses1": [o for o, k in zip(ev["pulses1"], keep_p) if k],
                     "cue1_times": [c_ for c_, k in zip(ev["cue1_times"], keep_c) if k],
                     "cue_scale": [a for a, k in zip(scale, keep_c) if k], "pulses2": [], "cue2_times": [],
                     "expected_pulse_after_cue": [], "types": []}
    stat = dict(st)
    stat["cue"] = noise_cue.copy()
    stat["events"] = {**out["events"], "pulses1": [], "cue1_times": []}
    out["cfg"] = c
    return out, stat


def add_targets(ep, stat, cfg):
    """S1/S2 targets as in common.episode, from an edited stream and its stationary twin."""
    D = int(cfg["plant"]["delay_samples"])
    g = cfg["plant"]["g_nominal"]
    a = np.exp(-cfg["time"]["Ts"] / cfg["plant"]["tau_p"])
    K = len(ep["d"])
    dp = ep["d"] - stat["d"]
    n = ep["obs_noise"]
    dhat = ep["d"].copy()
    dhat[:-1] += (n[1:] - a * n[:-1]) / (1 - a)
    ep["t1"], ep["t2"] = np.zeros(K), np.zeros(K)
    ep["t1"][: K - D] = -dp[D:] / g
    ep["t2"][: K - D] = -dhat[D:] / g
    v = np.zeros(K, bool)
    v[int(round(cfg["time"]["burn_in"] / cfg["time"]["Ts"])):K - D - 1] = True
    ep["label_valid"] = v
    return ep


def stream_metrics(t, e_arm, e_pid, e_base, ev, cfg, crit=0.75):
    """Event-level metrics. e_base: PID-only on the stationary twin (counterfactual without events)."""
    burn = cfg["time"]["burn_in"]
    lead, W = cfg["events"]["cue_lead"], cfg["events"]["spike_width"]
    da, dp = np.abs(e_arm - e_base), np.abs(e_pid - e_base)
    ons = [o for o in ev["pulses1"] if o >= burn]
    err = np.array([da[(t >= o) & (t < o + 0.5)].max() for o in ons])
    err_pid = np.array([dp[(t >= o) & (t < o + 0.5)].max() for o in ons])
    r = err / err_pid
    tsw = ev.get("t_switch")
    pre = np.array([o < tsw for o in ons]) if tsw is not None else np.ones(len(ons), bool)
    out = {"n_pulses": int(len(ons))}
    rp = r[pre]
    n_acq = next((n for n in range(len(rp) - 4) if rp[n:n + 5].mean() <= crit), None)
    out["acq_events"] = float(n_acq) if n_acq is not None else np.nan
    out["acq_time_s"] = float(np.array(ons)[pre][n_acq]) if n_acq is not None else np.nan
    out["retained_r"] = float(rp[-10:].mean()) if len(rp) >= 10 else np.nan
    out["learned"] = float(np.isfinite(out["retained_r"]) and out["retained_r"] <= crit)
    out["mean_pulse_err"] = float(err[pre].mean()) if pre.any() else np.nan
    # false responses: cues not followed by a pulse
    fcs, fps, ts = [], [], []
    for c in ev["cue1_times"]:
        if c < burn or any(abs((o - c) - lead) < 0.05 for o in ev["pulses1"]):
            continue
        w = (t >= c) & (t < c + 0.8)
        fcs.append(da[w].max())
        fps.append(dp[w].max())
        ts.append(c)
    fcs, fps = np.array(fcs), np.array(fps)
    out["n_false_cues"] = int(len(fcs))
    out["false_resp_mean"] = float(fcs.mean()) if len(fcs) else np.nan
    out["false_resp_pid"] = float(fps.mean()) if len(fps) else np.nan
    if tsw is not None and len(fcs) >= 6:
        post = np.array(ts) >= tsw - lead
        f = fcs[post]
        base = fps[post].mean()
        init = f[:3].mean()
        out["false_initial"] = float(init)
        out["false_final"] = float(f[-5:].mean())
        out["false_excess_initial"] = float(init - base)
        ok = out["learned"] == 1.0 and init - base > 0.02
        if ok:
            thr = base + 0.25 * (init - base)
            m = next((i for i in range(len(f) - 2) if f[i:i + 3].mean() <= thr), None)
            out["unlearn_cues"] = float(m) if m is not None else np.nan
            out["unlearned"] = float(m is not None)
        else:
            out["unlearn_cues"], out["unlearned"] = np.nan, np.nan  # not applicable: never learned / no false action
    q = ev.get("quiet")
    if q is not None:
        before = r[np.array(ons) < q[0]][-5:]
        after = r[np.array(ons) >= q[1]][:5]
        out["quiet_r_before"] = float(before.mean()) if len(before) else np.nan
        out["quiet_r_after"] = float(after.mean()) if len(after) else np.nan
    return out
