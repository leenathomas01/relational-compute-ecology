"""Experiment C — boundary gain estimation in isolation.

``PolicyEstimator`` extends the G1 instrumental-variable gain estimator (MODEL.md 4.5; the
estimate itself is computed identically) with per-episode *policies* that decide the
normalizing gain g_eff actually used by the controller:

  ORACLE     g_eff = true g at the time the command takes effect (k + D0) — diagnostic bound only
  PASSIVE    estimator runs (for statistics) but g_eff = g_nom
  E0         G1 policy: g_eff = sign(ghat) * max(|ghat|, g_min)
  EB         bounded + rate-limited magnitude: m <- m + (1-exp(-Ts/tau_m))(|ghat| - m),
             m clipped to [0.25, 4] |g_nom|; instantaneous sign
  EC         confidence-aware magnitude: precision-weighted shrinkage of |ghat| toward |g_nom|
             with prior sd 0.5 |g_nom| and the estimator's own standard error; instantaneous sign
  EH         hysteretic sign: the held sign s flips only when s*ghat < 0 and |ghat|/se > z_flip;
             magnitude max(|ghat|, g_min)
  EF         EH + safe fallback: while s*ghat < 0 but not yet confidently, |g_eff| >= g_fb
             (authority reduced by g_fb/|g_nom|)
  EFULL      EC magnitude -> EB rate limit and bounds -> EH sign -> EF fallback

Standard error (IV, exponentially weighted): se = sqrt(V * S_xixi) / S_uxi with
V <- lam V + (1-lam)(dz - ghat du)^2 and S_xixi <- lam S_xixi + dxi^2.
"""

from __future__ import annotations

import numpy as np

from rce_sim.controllers import BatchModule, GainEstimator, _b

POLICIES = ("ORACLE_ND", "ORACLE", "PASSIVE", "E0", "EB", "EC", "EH", "EF", "EFULL")
CONST = dict(b_lo=0.25, b_hi=4.0, tau_m=1.0, prior_sd=0.5, z_flip=3.0, g_fb=3.0)
FLAG_OF = {  # policy -> (oracle, passive, bounded, confidence, hysteresis, fallback)
    "ORACLE_ND": (1, 0, 0, 0, 0, 0), "ORACLE": (1, 0, 0, 0, 0, 0), "PASSIVE": (0, 1, 0, 0, 0, 0),
    "E0": (0, 0, 0, 0, 0, 0), "EB": (0, 0, 1, 0, 0, 0), "EC": (0, 0, 0, 1, 0, 0), "EH": (0, 0, 0, 0, 1, 0),
    "EF": (0, 0, 0, 0, 1, 1), "EFULL": (0, 0, 1, 1, 1, 1)}


class PolicyEstimator(GainEstimator):
    def __init__(self, B, cfg, on, lam, prior, g_min, g_max, dither, policies, oracle_g=None, const=CONST):
        super().__init__(B, cfg, on, lam, prior, g_min, g_max, dither)
        flags = np.array([FLAG_OF[p] for p in policies], float)
        for i, n in enumerate(("oracle", "passive", "bounded", "confidence", "hysteresis", "fallback")):
            self.reg("f_" + n, flags[:, i].copy())
        self.const = dict(const)
        self.reg("S_xx", self.S0 / np.maximum(np.asarray(prior, float), 1e-9))  # = 2 sigma^2/(1-lam)
        self.reg("V", np.full(B, 0.04))
        self.reg("sgn", np.full(B, 1.0 if self.g_nom >= 0 else -1.0))
        self.reg("m_lp", np.full(B, abs(self.g_nom)))
        self.oracle_g = oracle_g
        self.policies = list(policies)
        self.hist_ghat, self.hist_geff, self.hist_se = [], [], []
        self.k = 0

    @classmethod
    def from_learned(cls, src: GainEstimator, cfg, policies, lam, prior, g_min, g_max, dither, oracle_g=None):
        """New policy estimator carrying over the learned statistics of ``src`` (same batch size)."""
        est = cls(src.B, cfg, 1.0, lam, prior, g_min, g_max, dither, policies, oracle_g)
        est.on = np.asarray(src.on, float).copy() * (np.asarray(dither) > 0)
        est.S_ux, est.S_zx, est.ghat = src.S_ux.copy(), src.S_zx.copy(), src.ghat.copy()
        return est

    def reset_episode(self):
        super().reset_episode()
        self.hist_ghat, self.hist_geff, self.hist_se = [], [], []
        if hasattr(self, "sgn"):
            self.sgn = np.full(self.B, 1.0 if self.g_nom >= 0 else -1.0)
            self.m_lp = np.full(self.B, abs(self.g_nom))

    def observe(self, k, y_obs):
        self.k = k
        if self.cnt >= 1:
            z = (y_obs - self.a * self.y1) / (1 - self.a)
            self.z_last = z
            self.z_valid = True
            if self.cnt >= 2:
                D0 = self.D0
                du = self.U(k - 1 - D0) - self.U(k - 2 - D0)
                dxi = self.X(k - 1 - D0) - self.X(k - 2 - D0)
                dz = z - self.z1
                on = self.on * self.learn_mask
                lam = np.where(on > 0, self.lam, 1.0)
                self.V = np.where(on > 0, lam * self.V + (1 - lam) * (dz - self.ghat * du) ** 2, self.V)
                self.S_xx = lam * self.S_xx + on * dxi**2
                self.S_zx = lam * self.S_zx + on * dz * dxi
                self.S_ux = lam * self.S_ux + on * du * dxi
                ok = (on > 0) & (self.S_ux > 0.1 * self.S0)
                est = np.clip(self.S_zx / np.where(ok, self.S_ux, 1.0), -self.g_max, self.g_max)
                self.ghat = np.where(ok, est, self.ghat)
            self.z1 = z
        self.y1 = y_obs.copy()
        self.cnt += 1
        se = self.se()
        # hysteretic sign update (only matters where the hysteresis flag is set)
        contra = self.sgn * self.ghat < 0
        flip = contra & (np.abs(self.ghat) / se > self.const["z_flip"])
        self.sgn = np.where(flip, -self.sgn, self.sgn)
        self.hist_ghat.append(self.ghat.copy())
        self.hist_se.append(se)

    def se(self):
        return np.sqrt(np.maximum(self.V * self.S_xx, 1e-12)) / np.maximum(self.S_ux, 1e-9)

    def g_eff(self):
        c = self.const
        gn = abs(self.g_nom)
        mag = np.abs(self.ghat)
        se = self.se()
        # confidence-aware shrinkage toward the nominal magnitude
        w = (1 / se**2) / (1 / se**2 + 1 / (c["prior_sd"] * gn) ** 2)
        mag_c = np.where(self.f_confidence > 0, w * mag + (1 - w) * gn, mag)
        # bounded, rate-limited magnitude (state updated every call; used only where flagged)
        a = 1 - np.exp(-self.Ts / c["tau_m"])
        self.m_lp = self.m_lp + a * (mag_c - self.m_lp)
        mag_b = np.clip(self.m_lp, c["b_lo"] * gn, c["b_hi"] * gn)
        m = np.where(self.f_bounded > 0, mag_b, np.maximum(mag_c, self.g_min))
        s_inst = np.where(self.ghat >= 0, 1.0, -1.0)
        s = np.where(self.f_hysteresis > 0, self.sgn, s_inst)
        contra = (self.f_hysteresis > 0) & (self.sgn * self.ghat < 0)
        m = np.where((self.f_fallback > 0) & contra, np.maximum(m, c["g_fb"] * gn), m)
        g = s * m
        g = np.where(self.f_passive > 0, self.g_nom, g)
        if self.oracle_g is not None:
            kk = min(self.k + self.D0, self.oracle_g.shape[1] - 1)
            g = np.where(self.f_oracle > 0, self.oracle_g[:, kk], g)
        self.hist_geff.append(g.copy())
        return g

    def take(self, idx):
        new = super().take(idx)
        if self.oracle_g is not None:
            new.oracle_g = self.oracle_g[np.asarray(idx)]
        new.policies = [self.policies[i] for i in np.asarray(idx)]
        return new


class PIDGS(BatchModule):
    """Gain-scheduled PID: the G1 PID law divided by g_eff, with the same dither-headroom output
    stage as ADAPT and RCE. A conventional arm for isolating estimator effects."""

    kind = "pidgs"

    def __init__(self, B, cfg, params):
        self._init(B)
        self.Ts, self.u_max = cfg["time"]["Ts"], cfg["plant"]["u_max"]
        for n in ("Kp", "Ki", "Kd", "Tt", "tau_d", "dither"):
            self.reg(n, _b(params, n, B))
        self.bge = GainEstimator(B, cfg, 1.0, _b(params, "lam_g", B), _b(params, "gain_prior", B),
                                 _b(params, "g_min", B), _b(params, "g_max", B), self.dither)
        self.learn_mask = np.ones(B)
        self.reset_episode()

    def reset_episode(self):
        self.bge.reset_episode()
        for n in ("I", "Dt", "y_prev", "n_samples"):
            self.reg(n, np.zeros(self.B))
        self.first = True

    def set_phase(self, phase):
        self.phase = phase
        self.bge.learn_mask = np.ones(self.B)

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts = self.Ts
        self.bge.observe(k, y_obs)
        g = self.bge.g_eff()
        eps = ref - y_obs
        dy = np.zeros(self.B) if self.first else y_obs - self.y_prev
        a = self.tau_d / (self.tau_d + Ts)
        self.Dt = a * self.Dt + (1 - a) * (-self.Kd * dy / Ts)
        v = self.Kp * eps + self.I + self.Dt
        un_unsat = v / g
        lim = self.u_max - self.dither
        un = np.clip(un_unsat, -lim, lim)
        xi = self.dither * prbs
        u = un + xi
        self.I = self.I + Ts * (self.Ki * eps + (un - un_unsat) * g / self.Tt)
        self.bge.record(k, u, xi)
        self.y_prev, self.first = y_obs.copy(), False
        self.n_samples += 1
        return u, un_unsat + xi

    def advance(self, Ts, m):
        return None

    def diag(self):
        return {}

    def episode_stats(self):
        z = np.zeros(self.B)
        return {"n_updates": self.n_samples.copy(), "n_samples": self.n_samples.copy(), "ops_emulation": z.copy(),
                "ops_readout_adapt": 20.0 * self.n_samples, "state_activity": z.copy(), "max_abs_state": z.copy(),
                "max_fatigue": z.copy(), "max_w_l1_ratio": z.copy()}


def gain_scenarios(cfg, split, n):
    """(name, episode) list. Known/unknown constant gains reuse 1_stationary sequences."""
    from rce_sim.scenarios import make_episode
    out = []
    for name, stage, gconst in (("known", "1_stationary", None), ("unknown_low", "1_stationary", 0.5),
                                ("unknown_high", "1_stationary", 2.0), ("gain_up", "4_gain_up", None),
                                ("gain_down", "4_gain_down", None), ("polarity", "4_polarity", None),
                                ("delay", "4_delay", None)):
        for i in range(n):
            ep = make_episode(stage, cfg, split, i)
            if gconst is not None:
                ep["g"] = np.full_like(ep["g"], gconst)
            ep["scenario"] = name
            out.append(ep)
    return out


def estimator_metrics(est_hist_ghat, est_hist_geff, est_hist_se, g_true, t, t_sw, burn, settle=10.0):
    """Per-episode gain-estimate and sign statistics for one batch row."""
    gh, ge, se = est_hist_ghat, est_hist_geff, est_hist_se
    m = t >= burn
    if t_sw is None:
        pre, post = m, np.zeros_like(m)
    else:
        pre = m & (t < t_sw)
        post = t >= t_sw + settle
    out = {}
    for nm, w in (("pre", pre), ("post", post)):
        if w.sum() > 10:
            out[f"ghat_bias_{nm}"] = float(np.mean(gh[w] - g_true[w]))
            out[f"ghat_sd_{nm}"] = float(np.std(gh[w]))
            out[f"geff_ratio_mean_{nm}"] = float(np.mean(np.abs(ge[w]) / np.abs(g_true[w])))
            out[f"geff_ratio_sd_{nm}"] = float(np.std(np.abs(ge[w]) / np.abs(g_true[w])))
            out[f"se_mean_{nm}"] = float(np.mean(se[w]))
        else:
            for k_ in ("ghat_bias", "ghat_sd", "geff_ratio_mean", "geff_ratio_sd", "se_mean"):
                out[f"{k_}_{nm}"] = float("nan")
    out["sign_error_frac"] = float(np.mean(np.sign(ge[m]) != np.sign(g_true[m])))
    if t_sw is not None and np.any(np.sign(g_true) != np.sign(g_true[0])):
        i_sw = int(np.searchsorted(t, t_sw))
        wrong = np.sign(ge) != np.sign(g_true)
        tail_ok = np.concatenate([np.cumsum(wrong[::-1])[::-1], [0]])  # wrong count from i to end
        idx = [i for i in range(i_sw, len(t)) if tail_ok[i] == 0]
        out["sign_recovery_s"] = float(t[idx[0]] - t_sw) if idx else float("nan")
    else:
        out["sign_recovery_s"] = float("nan")
    return out
