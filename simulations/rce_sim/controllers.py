"""Controllers: fixed PID, competent adaptive/predictive controller and RCE.

All controllers are *batched*: every state and parameter array has a leading
batch dimension B, so many episodes (or many tuning candidates) run in one
vectorized loop. ``take(idx)`` replicates/selects batch rows, which is how a
dev-trained controller state is copied into every evaluation episode.

Common interface
----------------
reset_episode()          reset transient (episode) state, keep learned state
set_phase("dev"|"eval")  learning is always enabled in "dev"; in "eval" only
                         where ``learn_eval`` is 1 (PID never learns)
step(k, y_obs, ref, cue, prbs, disc) -> (u_cmd, u_unsat)
                         called at sample t_k; u_cmd is held over [t_k, t_{k+1})
advance(Ts, m)           integrate internal continuous dynamics over the interval
diag()                   per-sample diagnostics for logging
episode_stats()          per-episode counters (adaptation, activity proxies, bounds)

Activity proxies (operation counts, state-change rates) are analytic counts
for a *digital emulation* of each controller. They are not energy.
"""

from __future__ import annotations

import copy

import numpy as np

from .plant import rk4
from .reservoir import CH_C1, CH_C2, CH_RHO0, CH_RHO1, CH_RHO2, N_CHANNELS, Network


def _b(params: dict, name: str, B: int) -> np.ndarray:
    return np.broadcast_to(np.asarray(params[name], dtype=float), (B,)).copy()


class BatchModule:
    def _init(self, B: int) -> None:
        self.B = B
        self._bnames: list[str] = []

    def reg(self, name: str, value) -> None:
        setattr(self, name, value)
        if name not in self._bnames:
            self._bnames.append(name)

    def take(self, idx) -> "BatchModule":
        idx = np.asarray(idx)
        new = copy.copy(self)
        new._bnames = list(self._bnames)
        for name in self._bnames:
            setattr(new, name, np.array(getattr(self, name))[idx].copy())
        for name, val in list(vars(self).items()):
            if isinstance(val, BatchModule):
                setattr(new, name, val.take(idx))
        new.B = len(idx)
        return new


# --------------------------------------------------------------------------- PID
class PID(BatchModule):
    """Discrete PID, derivative on measurement with first-order filter,
    back-calculation anti-windup. No cue pathway (fixed controller)."""

    kind = "pid"

    def __init__(self, B: int, cfg: dict, params: dict):
        self._init(B)
        self.Ts = cfg["time"]["Ts"]
        self.u_max = cfg["plant"]["u_max"]
        for n in ("Kp", "Ki", "Kd", "Tt", "tau_d"):
            self.reg(n, _b(params, n, B))
        self.reset_episode()

    def reset_episode(self) -> None:
        B = self.B
        self.reg("I", np.zeros(B))
        self.reg("Dt", np.zeros(B))
        self.reg("y_prev", np.zeros(B))
        self.first = True
        self.reg("n_samples", np.zeros(B))
        self.reg("u_prev", np.zeros(B))

    def set_phase(self, phase: str) -> None:
        self.phase = phase

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts = self.Ts
        eps = ref - y_obs
        dy = np.zeros(self.B) if self.first else (y_obs - self.y_prev)
        a = self.tau_d / (self.tau_d + Ts)
        self.Dt = a * self.Dt + (1 - a) * (-self.Kd * dy / Ts)
        u_unsat = self.Kp * eps + self.I + self.Dt
        u = np.clip(u_unsat, -self.u_max, self.u_max)
        self.I = self.I + Ts * (self.Ki * eps + (u - u_unsat) / self.Tt)
        self.y_prev = y_obs.copy()
        self.first = False
        self.n_samples += 1
        return u, u_unsat

    def advance(self, Ts, m) -> None:
        return None

    def diag(self) -> dict:
        return {}

    def episode_stats(self) -> dict:
        z = np.zeros(self.B)
        return {
            "n_updates": z.copy(),
            "n_samples": self.n_samples.copy(),
            "ops_emulation": z.copy(),
            "ops_readout_adapt": 12.0 * self.n_samples,
            "state_activity": z.copy(),
            "max_abs_state": z.copy(),
            "max_fatigue": z.copy(),
            "max_w_l1_ratio": z.copy(),
        }


# ------------------------------------------------------------- gain estimator
class GainEstimator(BatchModule):
    """Boundary gain/polarity estimator (instrumental-variable correlation).

    With a = exp(-Ts/tau_p_nom) and nominal delay D0, the exact discretization
    of the plant gives  z_{k-1} := (y_obs[k] - a*y_obs[k-1])/(1-a)
                                 = g*u[k-1-D0] + d_{k-1} + noise.
    Differencing and correlating with the controller's own dither xi (which is
    independent of disturbance and noise) gives an estimate consistent in
    closed loop:
        S_zx <- lam*S_zx + dz*dxi,   S_ux <- lam*S_ux + du*dxi,   g_hat = S_zx/S_ux.
    Prior: S_ux(0) = prior * 2*sigma^2/(1-lam), S_zx(0) = g_nom*S_ux(0).
    Biased if the true delay or time constant differ from nominal (by design:
    both arms that use it share the same nominal knowledge).
    """

    def __init__(self, B: int, cfg: dict, on, lam, prior, g_min, g_max, dither):
        self._init(B)
        pl = cfg["plant"]
        self.Ts = cfg["time"]["Ts"]
        self.a = float(np.exp(-self.Ts / pl["tau_p"]))
        self.D0 = int(pl["delay_samples"])
        self.R = self.D0 + 3
        self.g_nom = float(pl["g_nominal"])
        self.reg("on", np.asarray(on, float) * (np.asarray(dither, float) > 0))
        self.reg("lam", np.asarray(lam, float))
        self.reg("g_min", np.asarray(g_min, float))
        self.reg("g_max", np.asarray(g_max, float))
        s0 = np.asarray(prior, float) * 2 * np.asarray(dither, float) ** 2 / (1 - self.lam)
        self.reg("S0", s0)
        self.reg("S_ux", s0.copy())
        self.reg("S_zx", self.g_nom * s0)
        self.reg("ghat", np.full(B, self.g_nom))
        self.learn_mask = np.ones(B)
        self.reset_episode()

    def reset_episode(self) -> None:
        B = self.B
        self.reg("Uring", np.zeros((B, self.R)))
        self.reg("Xring", np.zeros((B, self.R)))
        self.reg("y1", np.zeros(B))
        self.reg("z1", np.zeros(B))
        self.reg("z_last", np.zeros(B))
        self.cnt = 0
        self.z_valid = False

    def U(self, j: int) -> np.ndarray:
        return self.Uring[:, j % self.R] if j >= 0 else np.zeros(self.B)

    def X(self, j: int) -> np.ndarray:
        return self.Xring[:, j % self.R] if j >= 0 else np.zeros(self.B)

    def observe(self, k: int, y_obs: np.ndarray) -> None:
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
                lam_eff = np.where(on > 0, self.lam, 1.0)
                self.S_zx = lam_eff * self.S_zx + on * dz * dxi
                self.S_ux = lam_eff * self.S_ux + on * du * dxi
                ok = (on > 0) & (self.S_ux > 0.1 * self.S0)
                est = np.clip(self.S_zx / np.where(ok, self.S_ux, 1.0), -self.g_max, self.g_max)
                self.ghat = np.where(ok, est, self.ghat)
            self.z1 = z
        self.y1 = y_obs.copy()
        self.cnt += 1

    def record(self, k: int, u_cmd: np.ndarray, xi: np.ndarray) -> None:
        self.Uring[:, k % self.R] = u_cmd
        self.Xring[:, k % self.R] = xi

    def g_eff(self) -> np.ndarray:
        s = np.where(self.ghat >= 0, 1.0, -1.0)
        return s * np.maximum(np.abs(self.ghat), self.g_min)


# ------------------------------------------------------------ adaptive / predictive
def cue_basis(cfg: dict) -> np.ndarray:
    """Raised-cosine basis over cue lags 0..max_lag (partition of unity)."""
    Ts = cfg["time"]["Ts"]
    K = int(cfg["cue_basis"]["n_basis"])
    Lmax = cfg["cue_basis"]["max_lag"]
    Lc = int(round(Lmax / Ts)) + 1
    lags = np.arange(Lc) * Ts
    centers = np.linspace(0, Lmax, K)
    width = centers[1] - centers[0]
    arg = (lags[None, :] - centers[:, None]) / width
    Bc = 0.5 * (1 + np.cos(np.pi * arg))
    Bc[np.abs(arg) >= 1] = 0.0
    return Bc


def mf_rls_update(theta, P, psi, target, lam_vec, L, trace_max):
    """Batched RLS with multiple forgetting factors (one per parameter).

    Forgetting step P <- Lambda^-1/2 P Lambda^-1/2, then the standard update
    K = P psi / (1 + psi' P psi), theta += K (target - theta' psi), P -= K psi' P.
    Reduces exactly to scalar-forgetting RLS when all factors are equal.
    Rows with L == 0 are left unchanged; trace(P) is capped at trace_max.
    """
    isq = 1.0 / np.sqrt(lam_vec)
    Pf = P * isq[:, :, None] * isq[:, None, :]
    Pp = np.einsum("bij,bj->bi", Pf, psi)
    den = 1.0 + np.einsum("bi,bi->b", psi, Pp)
    Kg = Pp / den[:, None]
    err = target - np.einsum("bi,bi->b", theta, psi)
    theta_n = theta + (L * err)[:, None] * Kg
    Pn = Pf - Kg[:, :, None] * Pp[:, None, :]
    Pn = 0.5 * (Pn + np.transpose(Pn, (0, 2, 1)))
    tr = np.einsum("bii->b", Pn)
    Pn = Pn * np.minimum(1.0, trace_max / np.maximum(tr, 1e-12))[:, None, None]
    return theta_n, np.where(L[:, None, None] > 0, Pn, P)


class AdaptivePredictive(BatchModule):
    """Disturbance observer + RLS multi-step disturbance predictor (AR on the
    observed disturbance, raised-cosine cue-history features, optional cue
    interaction features) + gain-normalized PI feedback with anti-windup +
    boundary gain/polarity estimator (shared algorithm with RCE).

        dhat_{k-1} = z_{k-1} - g_eff * u[k-1-D0]            (disturbance observer)
        dtil       <- dtil + (1 - exp(-Ts/tau_q)) (dhat - dtil)
        psi[k]     = [dtil lags, cue1 basis, cue2 basis, cue1*cue2 basis, 1]
        RLS:  theta fits  dhat_{k-1} ~ theta . psi[k-1-D0]   (horizon D0+1);
              multiple forgetting factors: lam_theta for AR/bias, lam_cue for cue terms
        dpred      = theta . psi[k]                         (predicts d over [t_{k+D0}, t_{k+D0+1}))
        v          = ref - ff*dpred + Kp*eps + I
        u          = sat(v / g_eff + dither*prbs)
    """

    kind = "adaptive"

    def __init__(self, B: int, cfg: dict, params: dict):
        self._init(B)
        self.cfg = cfg
        self.Ts = cfg["time"]["Ts"]
        self.u_max = cfg["plant"]["u_max"]
        self.D0 = int(cfg["plant"]["delay_samples"])
        for n in ("Kp", "Ki", "Tt", "ff", "lam_theta", "lam_cue", "tau_q", "P0", "P_max", "dither"):
            self.reg(n, _b(params, n, B))
        p0 = {k: params[k] for k in ("ar_order", "ar_spacing", "interaction_features")}
        for k, v in p0.items():
            if np.ndim(v) and not np.all(np.asarray(v) == np.asarray(v).flat[0]):
                raise ValueError(f"structural parameter {k} must be identical across the batch")
        self.p = int(np.asarray(p0["ar_order"]).flat[0])
        self.s = int(np.asarray(p0["ar_spacing"]).flat[0])
        self.inter = int(np.asarray(p0["interaction_features"]).flat[0])
        self.Bc = cue_basis(cfg)
        self.Kb, self.Lc = self.Bc.shape
        self.n = self.p + 2 * self.Kb + (self.Kb if self.inter else 0) + 1
        # multiple-forgetting-factor RLS: AR lags and bias forget with lam_theta,
        # cue (and interaction) coefficients with lam_cue
        is_cue = np.zeros(self.n, dtype=bool)
        is_cue[self.p:self.n - 1] = True
        self.reg("lam_vec", np.where(is_cue[None, :], self.lam_cue[:, None], self.lam_theta[:, None]))
        self.reg("theta", np.zeros((B, self.n)))
        self.reg("P", self.P0[:, None, None] * np.eye(self.n)[None])
        self.bge = GainEstimator(B, cfg, 1.0, _b(params, "lam_g", B), _b(params, "gain_prior", B),
                                 _b(params, "g_min", B), _b(params, "g_max", B), self.dither)
        self.learn_mask = np.ones(B)
        self.reset_episode()

    def reset_episode(self) -> None:
        B = self.B
        self.bge.reset_episode()
        self.reg("I", np.zeros(B))
        self.reg("dtil", np.zeros(B))
        self.reg("dhist", np.zeros((B, self.p * self.s)))
        self.reg("chist", np.zeros((B, self.Lc, 2)))
        self.R = self.D0 + 2
        self.reg("psi_ring", np.zeros((B, self.R, self.n)))
        self.reg("n_updates", np.zeros(B))
        self.reg("n_samples", np.zeros(B))
        self.reg("dpred_last", np.zeros(B))

    def set_phase(self, phase: str) -> None:
        self.phase = phase
        self.learn_mask = np.ones(self.B)  # adaptive comparator always adapts
        self.bge.learn_mask = self.learn_mask

    def features(self) -> np.ndarray:
        ar = self.dhist[:, :: self.s][:, : self.p]
        cf = np.einsum("blc,kl->bck", self.chist, self.Bc)
        parts = [ar, cf[:, 0, :], cf[:, 1, :]]
        if self.inter:
            parts.append(cf[:, 0, :] * cf[:, 1, :])
        parts.append(np.ones((self.B, 1)))
        return np.concatenate(parts, axis=1)

    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts, D0 = self.Ts, self.D0
        bge = self.bge
        bge.observe(k, y_obs)
        geff = bge.g_eff()
        if bge.z_valid:
            dhat = bge.z_last - geff * bge.U(k - 1 - D0)
            aq = 1 - np.exp(-Ts / self.tau_q)
            self.dtil = self.dtil + aq * (dhat - self.dtil)
            j = k - 1 - D0
            if j >= 0:
                psi_o = self.psi_ring[:, j % self.R]
                L = self.learn_mask
                self.theta, self.P = mf_rls_update(self.theta, self.P, psi_o, dhat, self.lam_vec, L,
                                                   self.P_max * self.n)
                self.n_updates += L
            self.dhist[:, 1:] = self.dhist[:, :-1]
            self.dhist[:, 0] = self.dtil
        self.chist[:, 1:] = self.chist[:, :-1]
        self.chist[:, 0] = cue
        psi = self.features()
        self.psi_ring[:, k % self.R] = psi
        # bound the prediction to the range the actuator could ever compensate
        dlim = self.u_max * self.bge.g_max
        dpred = np.clip(np.einsum("bi,bi->b", self.theta, psi), -dlim, dlim)
        self.dpred_last = dpred
        eps = ref - y_obs
        v = ref - self.ff * dpred + self.Kp * eps + self.I
        xi = self.dither * prbs
        u_nom_unsat = v / geff
        u_nom = np.clip(u_nom_unsat, -(self.u_max - self.dither), self.u_max - self.dither)
        u = u_nom + xi  # dither headroom: |u| <= u_max and the dither is never clipped
        u_unsat = u_nom_unsat + xi
        self.I = self.I + Ts * (self.Ki * eps + (u_nom - u_nom_unsat) * geff / self.Tt)
        bge.record(k, u, xi)
        self.n_samples += 1
        return u, u_unsat

    def advance(self, Ts, m) -> None:
        return None

    def diag(self) -> dict:
        return {"ghat": self.bge.ghat.copy(), "dpred": self.dpred_last.copy()}

    def ops_per_sample(self) -> tuple[float, float]:
        n = self.n
        base = 2 * self.Kb * self.Lc + self.Kb + self.p + n + 30
        rls = 3 * n * n + 4 * n
        return float(base), float(rls)

    def episode_stats(self) -> dict:
        z = np.zeros(self.B)
        base, rls = self.ops_per_sample()
        return {
            "n_updates": self.n_updates.copy(),
            "n_samples": self.n_samples.copy(),
            "ops_emulation": z.copy(),
            "ops_readout_adapt": base * self.n_samples + rls * self.n_updates,
            "state_activity": z.copy(),
            "max_abs_state": z.copy(),
            "max_fatigue": z.copy(),
            "max_w_l1_ratio": z.copy(),
        }


# ----------------------------------------------------------------------- RCE
def _scale_to_budget(v: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Rescale rows of v so that ||v_b||_1 <= C_b (bounded coupling budget)."""
    l1 = np.abs(v).sum(axis=1)
    return v * np.minimum(1.0, C / np.maximum(l1, 1e-12))[:, None]


class RCEController(BatchModule):
    """Three-timescale reservoir controller with residual propagation, local
    readouts, three-factor (eligibility x residual x relevance) adaptation,
    bounded couplings, fatigue, optional raw bypass and boundary gain
    normalization. With learn_eval=0, gain_est_on=0 and dither=0 it is the
    static-reservoir comparator. See docs/MODEL.md for the equations.
    """

    kind = "rce"
    FLAGS = ("bypass", "fatigue_on", "cascade_on", "gain_est_on", "gate_on", "learn_eval")
    REAL = ("eta", "mu", "lam", "th_on", "th_off_ratio", "tau_r", "C_w", "C_v", "coupling", "in_scale",
            "fat_alpha", "fat_theta", "fat_max", "fat_trec", "tau_e", "dither")
    DELTA = 0.1  # NLMS regularizer

    def __init__(self, B: int, cfg: dict, params: dict, net: Network):
        self._init(B)
        self.cfg = cfg
        self.net = net
        self.Ts = cfg["time"]["Ts"]
        self.u_max = cfg["plant"]["u_max"]
        self.g_nom = cfg["plant"]["g_nominal"]
        self.D0 = int(cfg["plant"]["delay_samples"])
        self.eps_scale = cfg["reservoir"]["eps_scale"]
        for n_ in self.REAL + self.FLAGS:
            self.reg(n_, _b(params, n_, B))
        self.n = net.n
        self.nphi = net.n + 1
        F, M, S = net.slices
        self.F, self.M, self.S = F, M, S
        self.reg("w", np.zeros((B, self.nphi)))
        self.reg("vF", np.zeros((B, net.sizes[0] + 1)))
        self.reg("vM", np.zeros((B, net.sizes[1] + 1)))
        self.reg("vS", np.zeros((B, net.sizes[2] + 1)))
        self.bge = GainEstimator(B, cfg, self.gain_est_on, _b(params, "lam_g", B), _b(params, "gain_prior", B),
                                 _b(params, "g_min", B), _b(params, "g_max", B), self.dither)
        self.WT = net.W.T.copy()
        self.BinT = net.Bin.T.copy()
        self.BbpT = net.Bbp.T.copy()
        self.nnz_W = int(np.count_nonzero(net.W))
        self.nnz_in = int(np.count_nonzero(net.Bin)) + int(np.count_nonzero(net.Bbp))
        self.learn_mask = np.ones(B)
        self.reset_episode()

    # -- state management
    def reset_episode(self) -> None:
        B, n = self.B, self.n
        self.bge.reset_episode()
        self.reg("x", np.zeros((B, n)))
        self.reg("fat", np.zeros((B, n)))
        self.reg("e", np.zeros((B, self.nphi)))
        self.R1 = self.D0 + 1
        self.reg("feat_ring", np.zeros((B, self.R1, self.nphi)))
        self.reg("trace_in", np.zeros((B, self.nphi)))
        self.reg("drive", np.zeros((B, n)) + self.net.bias[None, :])
        self.reg("rbar", np.zeros(B))
        self.reg("gate", np.zeros(B, dtype=bool))
        self.reg("x_prev", np.zeros((B, n)))
        for name in ("n_updates", "n_samples", "act", "ops_emul", "ops_ra", "max_x", "max_fat", "max_wr"):
            self.reg(name, np.zeros(B))
        self.reg("g_last", np.zeros(B))
        self.reg("rho_last", np.zeros((B, 4)))

    def set_phase(self, phase: str) -> None:
        self.phase = phase
        self.learn_mask = np.ones(self.B) if phase == "dev" else self.learn_eval.copy()
        self.bge.learn_mask = self.learn_mask

    # -- sampled-data step at t_k
    def step(self, k, y_obs, ref, cue, prbs, disc):
        Ts, B = self.Ts, self.B
        F, M, S = self.F, self.M, self.S
        eps = ref - y_obs
        self.bge.observe(k, y_obs)

        # relevance gate (third factor): hysteretic threshold on low-passed |eps|
        ar = 1 - np.exp(-Ts / self.tau_r)
        self.rbar = self.rbar + ar * (np.abs(eps) - self.rbar)
        th_off = self.th_on * self.th_off_ratio
        self.gate = np.where(self.gate, self.rbar > th_off, self.rbar > self.th_on)
        gate_eff = np.where(self.gate_on > 0, self.gate, True)
        L = self.learn_mask * gate_eff  # (B,) in {0,1}

        # sampled outputs; disconnection removes M's outputs (readout and cascade)
        z = (1 - self.fat) * self.x
        dmask = np.asarray(disc, dtype=bool)
        z[:, M] = z[:, M] * (~dmask)[:, None]

        # residual propagation with local readouts (one-step predictors)
        ones = np.ones((B, 1))
        rho0 = eps / self.eps_scale
        hF = np.concatenate([z[:, F], ones], axis=1)
        hM = np.concatenate([z[:, M], ones], axis=1)
        hS = np.concatenate([z[:, S], ones], axis=1)
        c_on = self.cascade_on
        qF = c_on * np.einsum("bi,bi->b", self.vF, hF)
        rho1 = rho0 - qF
        qM = c_on * np.einsum("bi,bi->b", self.vM, hM)
        rho2 = np.where(dmask, rho1, rho1 - qM)
        qS = c_on * np.einsum("bi,bi->b", self.vS, hS)
        rho3 = rho2 - qS
        self.rho_last = np.stack([rho0, rho1, rho2, rho3], axis=1)

        # local readout adaptation: NLMS minimizing each stage's own residual
        Lc = L * c_on
        mu = self.mu * Ts
        self.vF = _scale_to_budget(self.vF + (Lc * mu * rho1 / (self.DELTA + (hF**2).sum(1)))[:, None] * hF, self.C_v)
        LM = Lc * (~dmask)
        self.vM = _scale_to_budget(self.vM + (LM * mu * rho2 / (self.DELTA + (hM**2).sum(1)))[:, None] * hM, self.C_v)
        self.vS = _scale_to_budget(self.vS + (Lc * mu * rho3 / (self.DELTA + (hS**2).sum(1)))[:, None] * hS, self.C_v)

        # control readout adaptation: filtered-x NLMS with eligibility trace e
        e = self.e
        en = (e**2).sum(1)
        dw = (L * self.eta * Ts * eps / (self.DELTA + en))[:, None] * e - (L * self.lam * Ts)[:, None] * self.w
        self.w = _scale_to_budget(self.w + dw, self.C_w)
        self.n_updates += L

        # control output with boundary gain normalization
        phi = np.concatenate([z, ones], axis=1)
        g_eff = np.where(self.gain_est_on > 0, self.bge.g_eff(), self.g_nom)
        self.g_last = g_eff
        xi = self.dither * prbs
        u_nom_unsat = np.einsum("bi,bi->b", self.w, phi) / g_eff
        u_lim = self.u_max - self.dither
        u_nom = np.clip(u_nom_unsat, -u_lim, u_lim)
        u = u_nom + xi  # dither headroom (same output stage as the adaptive comparator)
        u_unsat = u_nom_unsat + xi
        nsat = (np.abs(u_nom_unsat) < u_lim).astype(float)
        self.bge.record(k, u, xi)

        # eligibility-trace input: features whose command acts during [t_k, t_{k+1})
        self.feat_ring[:, k % self.R1] = phi * nsat[:, None]
        jd = k - self.D0
        self.trace_in = self.feat_ring[:, jd % self.R1].copy() if jd >= 0 else np.zeros((B, self.nphi))

        # held reservoir drive for the next interval
        s = np.zeros((B, N_CHANNELS))
        s[:, CH_RHO0] = rho0
        s[:, CH_C1] = cue[:, 0]
        s[:, CH_C2] = cue[:, 1]
        s[:, CH_RHO1] = rho1
        s[:, CH_RHO2] = rho2
        self.drive = self.in_scale[:, None] * (s @ self.BinT + self.bypass[:, None] * (s @ self.BbpT)) + self.net.bias

        # counters / proxies / bound monitors
        self.n_samples += 1
        self.act += np.abs(self.x - self.x_prev).sum(1) / Ts
        self.x_prev = self.x.copy()
        ro = self.nphi + hF.shape[1] + hM.shape[1] + hS.shape[1] + 20
        self.ops_ra += ro + L * 4 * (self.nphi + hF.shape[1] + hM.shape[1] + hS.shape[1])
        self.max_x = np.maximum(self.max_x, np.abs(self.x).max(1))
        self.max_fat = np.maximum(self.max_fat, self.fat.max(1))
        self.max_wr = np.maximum(self.max_wr, np.abs(self.w).sum(1) / self.C_w)
        return u, u_unsat

    def _rhs(self, st):
        x, fat, e = st
        z = (1 - fat) * x
        dx = (-x + np.tanh(self.coupling[:, None] * (z @ self.WT) + self.drive)) / self.net.tau
        over = np.maximum(np.abs(x) - self.fat_theta[:, None], 0.0)
        dfat = self.fatigue_on[:, None] * self.fat_alpha[:, None] * over * (self.fat_max[:, None] - fat) \
            - fat / self.fat_trec[:, None]
        de = (-e + self.trace_in) / self.tau_e[:, None]
        return dx, dfat, de

    def advance(self, Ts, m) -> None:
        self.x, self.fat, self.e = rk4(self._rhs, (self.x, self.fat, self.e), Ts, m)
        per_eval = self.nnz_W + 8 * self.n + 3 * self.nphi
        self.ops_emul += 4 * m * per_eval + self.nnz_in

    def diag(self) -> dict:
        return {"ghat": self.g_last.copy(), "gate": self.gate.astype(float)}

    def episode_stats(self) -> dict:
        return {
            "n_updates": self.n_updates.copy(),
            "n_samples": self.n_samples.copy(),
            "ops_emulation": self.ops_emul.copy(),
            "ops_readout_adapt": self.ops_ra.copy(),
            "state_activity": self.act.copy(),
            "max_abs_state": self.max_x.copy(),
            "max_fatigue": self.max_fat.copy(),
            "max_w_l1_ratio": self.max_wr.copy(),
        }


def build_controller(kind: str, B: int, cfg: dict, params: dict, net: Network | None = None):
    if kind == "pid":
        return PID(B, cfg, params)
    if kind == "adaptive":
        return AdaptivePredictive(B, cfg, params)
    if kind == "rce":
        if net is None:
            net = Network(cfg)
        return RCEController(B, cfg, params, net)
    raise ValueError(kind)
