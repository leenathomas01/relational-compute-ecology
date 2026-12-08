"""Closed-loop metrics and hierarchical paired statistics.

For an arm, e_stage(t) = y* - y on a stage episode and e_stat(t) on the matched 1_stationary
episode of the same seed (identical base disturbance, sensor noise and cue noise; same arm and
feedforward branch). Their difference isolates the response to the cue pulses and disturbance
pulses (exact for the linear backbone when the actuator does not saturate).

  pulse_err      mean over pulse onsets of max |e_stage - e_stat| on [onset, onset + 0.5 s)  (absolute, n.u.)
  pre_event_err  mean over pulse onsets of max |e_stage - e_stat| on [cue time, onset)       (intervention
                 effects that appear BEFORE the pulse arrives: early or excessive anticipatory action)
  false_cue      mean over cues that announce no pulse of max |e_stage - e_stat| on [cue, cue + 0.8 s)
                 (shuffled cues; stage-6 cues after the switch). Cues whose window overlaps a real pulse
                 window are excluded.
  rms            whole-episode RMS of e_stage after burn-in
  effort         mean |u_applied|
  AI             1 - pulse_err(3_cue) / pulse_err(3_no_cue), per seed, same arm
"""

from __future__ import annotations

import numpy as np


def episode_metrics(t, e, e_stat, u, events, cfg, stage):
    burn = cfg["time"]["burn_in"]
    lead = cfg["events"]["cue_lead"]
    W = cfg["events"]["spike_width"]
    d = np.abs(e - e_stat)
    m = t >= burn
    out = {"rms": float(np.sqrt(np.mean(e[m] ** 2))), "effort": float(np.mean(np.abs(u[m])))}
    ons = [o for o in events["pulses1"] if o >= burn]
    pe, pre = [], []
    for o in ons:
        pe.append(d[(t >= o) & (t < o + 0.5)].max())
        w = (t >= o - lead) & (t < o)
        pre.append(d[w].max() if w.any() else np.nan)
    out["pulse_err"] = float(np.mean(pe)) if pe else np.nan
    out["pre_event_err"] = float(np.nanmean(pre)) if pre else np.nan
    cues = [c for c in events["cue1_times"] if c >= burn]
    if stage == "6_misleading_cue":
        cues = [c for c in cues if c + lead >= events["t_switch"]]
    elif stage != "3_cue_shuffled":
        cues = []
    fc = []
    for c in cues:
        if any((o < c + 0.8) and (o + W > c) for o in events["pulses1"]):
            continue
        fc.append(d[(t >= c) & (t < c + 0.8)].max())
    out["false_cue"] = float(np.mean(fc)) if fc else np.nan
    return out


def hier_boot(A, n_boot=2000, seed=0):
    """A: (R, S) values (R realizations x S seeds; R = 1 for deterministic representations).
    Returns mean and percentile CI resampling realizations and seeds."""
    A = np.asarray(A, float)
    rng = np.random.default_rng(seed)
    R, S = A.shape
    bs = np.empty(n_boot)
    for i in range(n_boot):
        r = rng.integers(0, R, R)
        s = rng.integers(0, S, S)
        bs[i] = np.nanmean(A[np.ix_(r, s)])
    return float(np.nanmean(A)), float(np.nanquantile(bs, 0.025)), float(np.nanquantile(bs, 0.975))


def hier_diff(A, Bm, n_boot=2000, seed=0, relative=False):
    """Paired (over seeds) difference mean(A) - mean(B) with independent realization resampling.
    A: (Ra, S), Bm: (Rb, S). relative=True divides by mean(B) in every resample."""
    A, Bm = np.asarray(A, float), np.asarray(Bm, float)
    rng = np.random.default_rng(seed)
    Ra, S = A.shape
    Rb = Bm.shape[0]

    def stat(ra, rb, s):
        a = np.nanmean(A[np.ix_(ra, s)])
        b = np.nanmean(Bm[np.ix_(rb, s)])
        return (a - b) / b if relative else a - b
    est = stat(np.arange(Ra), np.arange(Rb), np.arange(S))
    bs = np.array([stat(rng.integers(0, Ra, Ra), rng.integers(0, Rb, Rb), rng.integers(0, S, S))
                   for _ in range(n_boot)])
    return float(est), float(np.nanquantile(bs, 0.025)), float(np.nanquantile(bs, 0.975))


def fmt(m, lo, hi, d=3, pct=False):
    if not np.isfinite(m):
        return "–"
    if pct:
        return f"{m:+.0%} [{lo:+.0%}, {hi:+.0%}]"
    return f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"
