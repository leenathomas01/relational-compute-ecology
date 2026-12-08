"""Common feedback backbone (fixed PID) with an interchangeable predictive feedforward branch.

PIDFF   u = sat(PID(eps) + ff_k) with a precomputed feedforward sequence (frozen readout, or a
        readout trained by an open-loop learner whose predictions were recorded causally).
PIDFX   u = sat(PID(eps) + w_k . phi_k) with the readout learned ONLINE in closed loop from the
        observed tracking error (supervision S2, filtered-x / eligibility-trace credit assignment):
            w <- w + mu * gate_k * eps_k * E_k / (delta + |E_k|^2)
        E_k = model sensitivity of y_k to each weight:
          'open'   plant-only model:  E_{k+1} = a_e E_k + (1 - a_e) phi_{k - D_e}       (G1-style)
          'closed' nominal closed loop (plant model + the PID backbone): each feature drives a copy of
                   the nominal loop; E = its output. Accounts for the PID's reaction to feedforward.
        a_e = exp(-Ts / tau_e); tau_e, D_e default to the nominal plant (delay-matched).
        gate: 'none', 'cue' (observable cue window), or 'relevance' (G1 gate on low-passed |eps|).
Both controllers see only y_obs[k], ref[k] and features built from cues up to k - 1.
"""

from __future__ import annotations

import numpy as np

from rce_sim.controllers import PID, _b


class PIDFF(PID):
    kind = "pidff"

    def __init__(self, B, cfg, params, ff):
        super().__init__(B, cfg, params)
        self.ff = np.asarray(ff, float)

    def take(self, idx):
        new = super().take(idx)
        new.ff = self.ff[np.asarray(idx)]
        return new

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts = self.Ts
        eps = ref - y_obs
        dy = np.zeros(self.B) if self.first else (y_obs - self.y_prev)
        a = self.tau_d / (self.tau_d + Ts)
        self.Dt = a * self.Dt + (1 - a) * (-self.Kd * dy / Ts)
        u_unsat = self.Kp * eps + self.I + self.Dt + self.ff[:, k]
        u = np.clip(u_unsat, -self.u_max, self.u_max)
        self.I = self.I + Ts * (self.Ki * eps + (u - u_unsat) / self.Tt)
        self.y_prev, self.first = y_obs.copy(), False
        self.n_samples += 1
        return u, u_unsat


class PIDFX(PID):
    kind = "pidfx"

    def __init__(self, B, cfg, params, Phi, mode="closed", gate=None, lp=None):
        """Phi (B, K, F) standardized features with bias for the current episode (set_episode)."""
        super().__init__(B, cfg, params)
        lp = lp or {}
        self.mode = mode
        self.D = int(cfg["plant"]["delay_samples"])
        self.g = cfg["plant"]["g_nominal"]
        self.reg("mu", _b(lp, "mu", B))
        self.reg("tau_e", _b({"tau_e": lp.get("tau_e", cfg["plant"]["tau_p"])}, "tau_e", B))
        self.De = int(lp.get("D_e", self.D))
        self.delta = lp.get("delta", 0.1)
        self.gate_mode = lp.get("gate", "none")
        self.th_on = lp.get("th_on", 0.04)
        self.th_off = lp.get("th_off", 0.025)
        self.learning = True
        self.snapshot_k = lp.get("snapshot_k")
        self.w_snapshot = None
        self.F = Phi.shape[2]
        self.reg("w", np.zeros((B, self.F)))
        self.set_episode(Phi, gate)

    def set_episode(self, Phi, gate=None):
        self.Phi = Phi
        self.cgate = gate

    def take(self, idx):
        new = super().take(idx)
        i = np.asarray(idx)
        new.Phi = self.Phi[i]
        new.cgate = None if self.cgate is None else self.cgate[i]
        return new

    def reset_episode(self):
        super().reset_episode()
        if not hasattr(self, "F"):
            return
        B, F = self.B, self.F
        self.E = np.zeros((B, F))
        self.yf = np.zeros((B, F))
        self.If = np.zeros((B, F))
        self.Df = np.zeros((B, F))
        self.yf_prev = np.zeros((B, F))
        self.ubuf = np.zeros((self.De + 1, B, F))
        self.phibuf = np.zeros((self.De + 1, B, F))
        self.rbar = np.zeros(B)
        self.rgate = np.zeros(B, bool)
        self.n_upd = np.zeros(B)

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts = self.Ts
        eps = ref - y_obs
        # gate
        if self.gate_mode == "cue":
            G = self.cgate[:, k].astype(float)
        elif self.gate_mode == "relevance":
            self.rbar = self.rbar + (1 - np.exp(-Ts / 0.1)) * (np.abs(eps) - self.rbar)
            self.rgate = np.where(self.rgate, self.rbar > self.th_off, self.rbar > self.th_on)
            G = self.rgate.astype(float)
        else:
            G = np.ones(self.B)
        if self.snapshot_k is not None and k == self.snapshot_k:
            self.w_snapshot = self.w.copy()
        # learning with the eligibility at k (sensitivity of y_k to w)
        if self.learning:
            E = self.yf if self.mode == "closed" else self.E
            L = self.mu * G
            self.w = self.w + (L * eps / (self.delta + (E * E).sum(1)))[:, None] * E
            self.n_upd += G
        phi = self.Phi[:, k].astype(float)
        ff = np.einsum("bf,bf->b", self.w, phi)
        dy = np.zeros(self.B) if self.first else (y_obs - self.y_prev)
        a = self.tau_d / (self.tau_d + Ts)
        self.Dt = a * self.Dt + (1 - a) * (-self.Kd * dy / Ts)
        u_unsat = self.Kp * eps + self.I + self.Dt + ff
        u = np.clip(u_unsat, -self.u_max, self.u_max)
        self.I = self.I + Ts * (self.Ki * eps + (u - u_unsat) / self.Tt)
        self.y_prev, self.first = y_obs.copy(), False
        self.n_samples += 1
        self._advance_eligibility(phi)
        return u, u_unsat

    def _advance_eligibility(self, phi):
        Ts, De = self.Ts, self.De
        ae = np.exp(-Ts / self.tau_e)[:, None]
        if self.mode == "open":
            self.phibuf = np.roll(self.phibuf, 1, axis=0)
            self.phibuf[0] = phi
            self.E = ae * self.E + (1 - ae) * self.phibuf[De]
            return
        # nominal closed loop per feature (no noise, no saturation): e_f = -y_f
        y = self.yf
        a = (self.tau_d / (self.tau_d + Ts))[:, None]
        Kp, Ki, Kd = self.Kp[:, None], self.Ki[:, None], self.Kd[:, None]
        self.Df = a * self.Df + (1 - a) * (-Kd * (y - self.yf_prev) / Ts)
        u = phi + Kp * (-y) + self.If + self.Df
        self.If = self.If + Ts * Ki * (-y)
        self.yf_prev = y.copy()
        self.ubuf = np.roll(self.ubuf, 1, axis=0)
        self.ubuf[0] = u
        self.yf = ae * y + (1 - ae) * self.g * self.ubuf[De]

    def diag(self):
        return {}
