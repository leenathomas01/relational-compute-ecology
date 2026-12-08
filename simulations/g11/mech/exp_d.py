"""Experiment D — make anticipation necessary.

Timing analysis and the (explicitly privileged) predictive oracle. All other arms are G1
controllers re-tuned on the D benchmark with the G1 protocol functions.
"""

from __future__ import annotations

import numpy as np

from rce_sim.controllers import PID
from rce_sim.plant import exact_plant
from rce_sim.scenarios import make_episode, raised_cosine


def timing_analysis(cfg: dict) -> dict:
    """Open-loop response of the plant to one unit-amplitude pulse, and the fraction of its
    peak that occurs before any feedback triggered by the pulse can act."""
    Ts = cfg["time"]["Ts"]
    tau = cfg["plant"]["tau_p"]
    D = int(cfg["plant"]["delay_samples"])
    W = cfg["events"]["spike_width"]
    L = cfg["events"]["cue_lead"]
    t = np.arange(int(2.0 / Ts)) * Ts
    d = raised_cosine(t, 0.0, W)
    y = np.zeros_like(t)
    for k in range(1, len(t)):
        y[k] = exact_plant(y[k - 1], d[k - 1], tau, Ts)
    k_pk = int(np.argmax(y))
    t_fb = (D + 1) * Ts  # earliest time a command computed from a post-onset sample acts
    return {"actuator_delay_s": D * Ts, "earliest_feedback_effect_s": t_fb, "pulse_width_s": W, "cue_lead_s": L,
            "plant_tau_s": tau, "open_loop_peak_per_unit_amp": float(y.max()), "open_loop_peak_time_s": float(t[k_pk]),
            "peak_before_feedback": bool(t[k_pk] <= t_fb), "pulse_over_before_feedback": bool(W <= t_fb),
            "intervention_margin_s": L - t_fb,
            "max_response_reachable_before_feedback": float(y[t <= t_fb].max() / y.max())}


def pulse_component(cfg: dict, stage: str, split: str, idx: int) -> np.ndarray:
    """The cue-triggered pulse part of the disturbance (stage minus the matched stationary episode)."""
    return make_episode(stage, cfg, split, idx)["d"] - make_episode("1_stationary", cfg, split, idx)["d"]


class OraclePID(PID):
    """PRIVILEGED diagnostic bound: tuned PID plus perfect feedforward of the true future pulse
    disturbance, u_ff[k] = -dpulse[k + D0] / g_nom. Not a deployable controller."""

    kind = "oracle"
    privileged = True

    def __init__(self, B, cfg, params, dpulse):
        super().__init__(B, cfg, params)
        self.D0 = int(cfg["plant"]["delay_samples"])
        self.g_nom = cfg["plant"]["g_nominal"]
        self.dpulse = dpulse

    def take(self, idx):
        new = super().take(idx)
        new.dpulse = self.dpulse[np.asarray(idx)]
        return new

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts = self.Ts
        eps = ref - y_obs
        dy = np.zeros(self.B) if self.first else (y_obs - self.y_prev)
        a = self.tau_d / (self.tau_d + Ts)
        self.Dt = a * self.Dt + (1 - a) * (-self.Kd * dy / Ts)
        kk = min(k + self.D0, self.dpulse.shape[1] - 1)
        ff = -self.dpulse[:, kk] / self.g_nom
        u_unsat = self.Kp * eps + self.I + self.Dt + ff
        u = np.clip(u_unsat, -self.u_max, self.u_max)
        self.I = self.I + Ts * (self.Ki * eps + (u - u_unsat) / self.Tt)
        self.y_prev = y_obs.copy()
        self.first = False
        self.n_samples += 1
        return u, u_unsat


def pulse_excess(rows_rec, cfg, window=0.5):
    """Pulse-attributable error: for every pulse onset, max |e_stage(t) - e_stationary(t)| over
    [onset, onset + window], where e_stationary is the same arm on the matched 1_stationary
    episode (same seed: identical base disturbance, noise and dither). Exact for linear
    time-invariant controllers; for adaptive controllers it also contains state divergence.

    rows_rec: (rows, rec, batch) from eval with keep_rec. Adds 'pulse_excess' to rows in place.
    """
    rows, rec, batch = rows_rec
    t = batch["t"]
    burn = cfg["time"]["burn_in"]
    e = rec["ref"] - rec["y"]
    stat = {m["idx"]: b for b, m in enumerate(batch["meta"]) if m["stage"] == "1_stationary"}
    for b, m in enumerate(batch["meta"]):
        rows[b]["pulse_excess"] = float("nan")
        ons = [o for o in m["events"]["pulses1"] if o >= burn]
        if m["stage"] == "1_stationary" or not ons or m["idx"] not in stat:
            continue
        diff = np.abs(e[b] - e[stat[m["idx"]]])
        rows[b]["pulse_excess"] = float(np.mean([diff[(t >= o) & (t < o + window)].max() for o in ons]))
    return rows


class FeatureFFPID(PID):
    """EXPLORATORY diagnostic (post hoc): tuned PID plus a feedforward command read linearly
    from causal cue features, with the readout fitted OFFLINE (ridge) on development episodes
    to the ideal command -dpulse[k+D0]/g_nom. Features come either from an open-loop
    reservoir driven only by the cue (same equations as G1) or from a raised-cosine bank.
    Not privileged at run time: it sees only past cues."""

    kind = "featff"

    def __init__(self, B, cfg, params, readout, feature_fn_state):
        super().__init__(B, cfg, params)
        self.W, self.mu_, self.sd_, self.ymu = readout
        self.fs = feature_fn_state  # object with reset(B), features() -> (B,F), push(cue) , advance(Ts,m)
        self.reg("u_ff_last", np.zeros(B))

    def take(self, idx):
        new = super().take(idx)
        new.fs = self.fs.clone(len(np.asarray(idx)))
        return new

    def reset_episode(self):
        super().reset_episode()
        if hasattr(self, "fs"):
            self.fs.reset(self.B)

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts = self.Ts
        f = self.fs.features()
        ff = ((f - self.mu_) / self.sd_) @ self.W + self.ymu
        eps = ref - y_obs
        dy = np.zeros(self.B) if self.first else (y_obs - self.y_prev)
        a = self.tau_d / (self.tau_d + Ts)
        self.Dt = a * self.Dt + (1 - a) * (-self.Kd * dy / Ts)
        u_unsat = self.Kp * eps + self.I + self.Dt + ff
        u = np.clip(u_unsat, -self.u_max, self.u_max)
        self.I = self.I + Ts * (self.Ki * eps + (u - u_unsat) / self.Tt)
        self.y_prev, self.first = y_obs.copy(), False
        self.n_samples += 1
        self.fs.push(cue)
        return u, u_unsat

    def advance(self, Ts, m):
        self.fs.advance(Ts, m)


class ReservoirFeatures:
    def __init__(self, net, cfg, in_scale, coupling, rce_p, B=1):
        from .common import CH_C1, CH_C2, OpenLoopReservoir
        self.args = (net, cfg, in_scale, coupling, rce_p)
        self.net, self.in_scale = net, in_scale
        self.Bc = net.Bin[:, [CH_C1, CH_C2]].T
        self._OL = OpenLoopReservoir
        self.coupling, self.p = coupling, rce_p
        self.reset(B)

    def clone(self, B):
        return ReservoirFeatures(*self.args, B=B)

    def reset(self, B):
        p = self.p
        self.res = self._OL(self.net, B, self.coupling, p["fat_alpha"], p["fat_theta"], p["fat_max"], p["fat_trec"],
                            p["fatigue_on"])

    def features(self):
        return self.res.z()

    def push(self, cue):
        self.res.drive = self.in_scale * (cue @ self.Bc) + self.net.bias

    def advance(self, Ts, m):
        self.res.advance(Ts, m)


class RCBFeatures:
    def __init__(self, Ts, n_per_ch=30, max_lag=2.0, B=1):
        from .common import raised_cosine_basis
        L = int(round(max_lag / Ts))
        self.Bc = raised_cosine_basis(n_per_ch, (L - 1) * Ts, Ts)  # (n, L)
        self.L, self.Ts, self.n = L, Ts, n_per_ch
        self.reset(B)

    def clone(self, B):
        new = RCBFeatures(self.Ts, self.n, self.L * self.Ts, B)
        return new

    def reset(self, B):
        self.hist = np.zeros((B, self.L, 2))  # hist[:, 0] = most recent pushed cue (k-1)

    def features(self):
        return np.einsum("blc,nl->bcn", self.hist, self.Bc).reshape(self.hist.shape[0], -1)

    def push(self, cue):
        self.hist[:, 1:] = self.hist[:, :-1]
        self.hist[:, 0] = cue

    def advance(self, Ts, m):
        return None
