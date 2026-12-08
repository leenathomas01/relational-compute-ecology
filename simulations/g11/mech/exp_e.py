"""Experiment E — computational recruitment (activation gating, not just learning gating).

RecruitRCE: the G1 RCE controller in which the medium (M) and slow (S) regions can be DORMANT.
A dormant region is a low-cost modeled state: its units are not integrated (state and fatigue
frozen), it receives no residual message, its outputs are removed from the readout and from the
cascade (rho2 = rho1 when M is dormant), and its readout weights receive no updates (their
features are zero). The fast region F is always active (boundary-facing).

Recruitment is driven by independently grounded signals measured at the boundary:
    r_M <- r_M + (1-exp(-Ts/0.1)) (|eps| - r_M)      r_S <- r_S + (1-exp(-Ts/1.0)) (|eps| - r_S)
    M wakes if r_M > th_M_on, or (cue_recruit and max|c_k| > cue_th)
    S wakes if r_S > th_S_on
    a region sleeps again after its signal has stayed below th_off (and, for M, no salient cue)
    for dwell seconds. Recruitable regions start each episode dormant. A removed region (disconnection) is dormant permanently.

ETPID: conventional event-triggered (send-on-delta) PID: recompute only when
|eps_k - eps_last| > delta or the last update is older than T_max; otherwise hold u.
"""

from __future__ import annotations

import numpy as np

from rce_sim.controllers import PID, RCEController, _b, _scale_to_budget
from rce_sim.reservoir import CH_C1, CH_C2, CH_RHO0, CH_RHO1, CH_RHO2, N_CHANNELS

RECRUIT = dict(th_M_on=0.04, th_M_off=0.025, tau_M=0.1, th_S_on=0.03, th_S_off=0.02, tau_S=1.0, dwell=1.0,
               cue_th=0.5)


class RecruitRCE(RCEController):
    def __init__(self, B, cfg, params, net, recruit_on=1.0, cue_recruit=1.0, force_dormant=0.0, const=RECRUIT):
        self.const = dict(const)
        self._rflags = (recruit_on, cue_recruit, force_dormant)
        super().__init__(B, cfg, params, net)
        self.reg("recruit_on", np.broadcast_to(np.asarray(recruit_on, float), (B,)).copy())
        self.reg("cue_recruit", np.broadcast_to(np.asarray(cue_recruit, float), (B,)).copy())
        self.reg("force_dormant", np.broadcast_to(np.asarray(force_dormant, float), (B,)).copy())

    def reset_episode(self):
        super().reset_episode()
        B = self.B
        for n in ("rM", "rS", "quietM", "quietS", "unit_samples", "unit_substeps", "wakeM", "wakeS", "comm"):
            self.reg(n, np.zeros(B))
        # recruitable regions start dormant; non-recruiting variants start (and stay) active
        rec = getattr(self, "recruit_on", np.zeros(B)) > 0
        self.reg("actM", ~rec)
        self.reg("actS", ~rec)
        self.reg("removedM", np.zeros(B, bool))
        self.hist_act = []

    def _update_activity(self, eps, cue, disc):
        c = self.const
        Ts = self.Ts
        self.rM = self.rM + (1 - np.exp(-Ts / c["tau_M"])) * (np.abs(eps) - self.rM)
        self.rS = self.rS + (1 - np.exp(-Ts / c["tau_S"])) * (np.abs(eps) - self.rS)
        sal = (self.cue_recruit > 0) & (np.abs(cue).max(1) > c["cue_th"])
        wantM = (self.rM > c["th_M_on"]) | sal
        wantS = self.rS > c["th_S_on"]
        self.quietM = np.where((self.rM < c["th_M_off"]) & ~sal, self.quietM + Ts, 0.0)
        self.quietS = np.where(self.rS < c["th_S_off"], self.quietS + Ts, 0.0)
        newM = np.where(self.actM, self.quietM < c["dwell"], wantM)
        newS = np.where(self.actS, self.quietS < c["dwell"], wantS)
        rec = self.recruit_on > 0
        newM = np.where(rec, newM, True)
        newS = np.where(rec, newS, True)
        self.removedM = self.removedM | np.asarray(disc, bool)
        fd = self.force_dormant > 0
        newM = newM & ~self.removedM & ~fd
        newS = newS & ~fd
        self.wakeM += newM & ~self.actM
        self.wakeS += newS & ~self.actS
        self.actM, self.actS = newM, newS

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts, B = self.Ts, self.B
        F, M, S = self.F, self.M, self.S
        eps = ref - y_obs
        self._update_activity(eps, cue, disc)
        aM, aS = self.actM.astype(float), self.actS.astype(float)
        self.hist_act.append(np.stack([aM, aS], 1))
        self.bge.observe(k, y_obs)
        ar = 1 - np.exp(-Ts / self.tau_r)
        self.rbar = self.rbar + ar * (np.abs(eps) - self.rbar)
        th_off = self.th_on * self.th_off_ratio
        self.gate = np.where(self.gate, self.rbar > th_off, self.rbar > self.th_on)
        gate_eff = np.where(self.gate_on > 0, self.gate, True)
        L = self.learn_mask * gate_eff
        z = (1 - self.fat) * self.x
        z[:, M] *= aM[:, None]
        z[:, S] *= aS[:, None]
        ones = np.ones((B, 1))
        rho0 = eps / self.eps_scale
        hF = np.concatenate([z[:, F], ones], 1)
        hM = np.concatenate([z[:, M], ones], 1)
        hS = np.concatenate([z[:, S], ones], 1)
        c_on = self.cascade_on
        rho1 = rho0 - c_on * (self.vF * hF).sum(1)
        rho2 = np.where(aM > 0, rho1 - c_on * (self.vM * hM).sum(1), rho1)
        rho3 = rho2 - c_on * (self.vS * hS).sum(1)
        self.rho_last = np.stack([rho0, rho1, rho2, rho3], 1)
        Lc = L * c_on
        mu = self.mu * Ts
        self.vF = _scale_to_budget(self.vF + (Lc * mu * rho1 / (self.DELTA + (hF**2).sum(1)))[:, None] * hF, self.C_v)
        self.vM = _scale_to_budget(self.vM + (Lc * aM * mu * rho2 / (self.DELTA + (hM**2).sum(1)))[:, None] * hM, self.C_v)
        self.vS = _scale_to_budget(self.vS + (Lc * aS * mu * rho3 / (self.DELTA + (hS**2).sum(1)))[:, None] * hS, self.C_v)
        e = self.e
        dw = (L * self.eta * Ts * eps / (self.DELTA + (e**2).sum(1)))[:, None] * e - (L * self.lam * Ts)[:, None] * self.w
        self.w = _scale_to_budget(self.w + dw, self.C_w)
        self.n_updates += L
        phi = np.concatenate([z, ones], 1)
        g_eff = np.where(self.gain_est_on > 0, self.bge.g_eff(), self.g_nom)
        self.g_last = g_eff
        xi = self.dither * prbs
        un_unsat = (self.w * phi).sum(1) / g_eff
        lim = self.u_max - self.dither
        un = np.clip(un_unsat, -lim, lim)
        u = un + xi
        nsat = (np.abs(un_unsat) < lim).astype(float)
        self.bge.record(k, u, xi)
        self.feat_ring[:, k % self.R1] = phi * nsat[:, None]
        jd = k - self.D0
        self.trace_in = self.feat_ring[:, jd % self.R1].copy() if jd >= 0 else np.zeros((B, self.nphi))
        s = np.zeros((B, N_CHANNELS))
        s[:, CH_RHO0], s[:, CH_C1], s[:, CH_C2] = rho0, cue[:, 0], cue[:, 1]
        s[:, CH_RHO1], s[:, CH_RHO2] = rho1 * aM, rho2 * aS  # messages only to active regions
        self.drive = self.in_scale[:, None] * (s @ self.BinT + self.bypass[:, None] * (s @ self.BbpT)) + self.net.bias
        self.comm += aM + aS
        nF = F.stop - F.start
        self.unit_samples += nF + aM * (M.stop - M.start) + aS * (S.stop - S.start)
        self.n_samples += 1
        self.act += np.abs(self.x - self.x_prev).sum(1) / Ts
        self.x_prev = self.x.copy()
        self.max_x = np.maximum(self.max_x, np.abs(self.x).max(1))
        self.max_fat = np.maximum(self.max_fat, self.fat.max(1))
        self.max_wr = np.maximum(self.max_wr, np.abs(self.w).sum(1) / self.C_w)
        return u, un_unsat + xi

    def _active_units(self):
        a = np.ones((self.B, self.n))
        a[:, self.M] = self.actM[:, None]
        a[:, self.S] = self.actS[:, None]
        return a

    def _rhs(self, st):
        dx, dfat, de = super()._rhs(st)
        a = self._active_units()
        return dx * a, dfat * a, de

    def advance(self, Ts, m):
        super().advance(Ts, m)
        self.unit_substeps += self._active_units().sum(1) * m

    def episode_stats(self):
        st = super().episode_stats()
        st.update({"unit_samples": self.unit_samples.copy(), "unit_substeps": self.unit_substeps.copy(),
                   "wakeM": self.wakeM.copy(), "wakeS": self.wakeS.copy(), "comm": self.comm.copy()})
        return st


class ETPID(PID):
    """Send-on-delta event-triggered PID (conventional event-triggered processing)."""

    def __init__(self, B, cfg, params):
        super().__init__(B, cfg, params)
        self.reg("delta", _b(params, "delta", B))
        self.reg("T_max", _b(params, "T_max", B))

    def reset_episode(self):
        super().reset_episode()
        for n in ("eps_last", "t_last", "u_hold", "y_last", "events"):
            self.reg(n, np.zeros(self.B))
        self.k_now = 0

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts = self.Ts
        t = k * Ts
        eps = ref - y_obs
        trig = self.first | (np.abs(eps - self.eps_last) > self.delta) | (t - self.t_last >= self.T_max - 1e-12)
        dt = np.where(self.first, Ts, np.maximum(t - self.t_last, Ts))
        dy = np.where(self.first, 0.0, y_obs - self.y_last)
        a = self.tau_d / (self.tau_d + dt)
        Dn = a * self.Dt + (1 - a) * (-self.Kd * dy / dt)
        In = self.I + dt * self.Ki * self.eps_last
        u_unsat = self.Kp * eps + In + Dn
        u = np.clip(u_unsat, -self.u_max, self.u_max)
        In = In + dt * (u - u_unsat) / self.Tt
        self.I = np.where(trig, In, self.I)
        self.Dt = np.where(trig, Dn, self.Dt)
        self.u_hold = np.where(trig, u, self.u_hold)
        self.eps_last = np.where(trig, eps, self.eps_last)
        self.y_last = np.where(trig, y_obs, self.y_last)
        self.t_last = np.where(trig, t, self.t_last)
        self.events += trig
        self.first = False
        self.n_samples += 1
        return self.u_hold.copy(), np.where(trig, u_unsat, self.u_hold)

    def episode_stats(self):
        st = super().episode_stats()
        st["n_updates"] = self.events.copy()
        st["events"] = self.events.copy()
        return st
