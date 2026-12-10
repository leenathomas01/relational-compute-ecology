"""Identified predictive models, state estimation, rollouts and the physical-style shadow (G1F).

Deployable models see only logged observations y (both outputs or y1 only), logged inputs, the sensor-noise
specification and the decision loss. They never read the environment's state, parameters or future disturbances.

LagModel ("FULL" with both outputs, "ROM" with the task output only):
  Δ²p_{t+1} = dt² [θ · (1, p_t, (p_t − p_{t−1})/dt, [p_t³], [q_t], u_t, u_{t−1})] + dt² e_t
  (and the same form for q with (1, q_t, (q_t − q_{t−1})/dt, p_t, u_t, u_{t−1}) in FULL).
This map is exactly semi-implicit (symplectic) Euler with step dt applied to p'' = θ·φ: a shadow that integrates
with that rule *is* the ROM (tested); a shadow that evolves the ODE continuously is a different system.
"""
from __future__ import annotations

import numpy as np
from scipy.linalg import expm, logm

from .env import loss as env_loss


class Guard:
    """Stands in for the environment after disconnection: any access raises."""

    def __getattr__(self, k):
        raise RuntimeError("shadow attempted to access the disconnected environment")


def _feat_p(P, Pm, Q, u, um, dt, nl, full):
    cols = [np.ones_like(P), P, (P - Pm) / dt]
    if nl:
        cols.append(P ** 3)
    if full:
        cols.append(Q)
    cols += [u, um]
    return np.stack(cols, -1)


def _feat_q(Q, Qm, P, u, um, dt):
    return np.stack([np.ones_like(Q), Q, (Q - Qm) / dt, P, u, um], -1)


def lr_sd(r):
    """Disturbance scale for i.i.d. rollouts: long-run (low-frequency) standard deviation of the residual, summing
    autocovariances to lag 2. A held disturbance makes the second-difference residual MA(1); sensor noise adds an MA(2)
    term whose long-run variance is exactly zero, so no sensor correction is needed."""
    r = r - r.mean()
    g = [np.mean(r[k:] * r[: len(r) - k]) for k in range(3)]
    return float(np.sqrt(max(g[0] + 2 * g[1] + 2 * g[2], 0.05 * g[0])))


class LagModel:
    def __init__(self, dt, nl, full, sv):
        self.dt, self.nl, self.full, self.sv = dt, nl, full, sv

    @property
    def n(self):
        return 4 if self.full else 2

    def fit(self, y, u, a=1e-8):
        dt = self.dt
        p, q = y[:, 0], y[:, 1]
        um = np.r_[0.0, u[:-1]]
        sl = slice(1, len(u))
        Xp = _feat_p(p[sl], p[:-1][: len(u) - 1], q[sl], u[sl], um[sl], dt, self.nl, self.full)
        tp = (p[2:len(u) + 1] - 2 * p[sl] + p[:-1][: len(u) - 1]) / dt ** 2
        self.th = np.linalg.solve(Xp.T @ Xp + a * np.eye(Xp.shape[1]), Xp.T @ tp)
        rp = tp - Xp @ self.th
        self.se = lr_sd(rp)
        self.ops_fit = Xp.shape[0] * Xp.shape[1] ** 2
        if self.full:
            Xq = _feat_q(q[sl], q[:-1][: len(u) - 1], p[sl], u[sl], um[sl], dt)
            tq = (q[2:len(u) + 1] - 2 * q[sl] + q[:-1][: len(u) - 1]) / dt ** 2
            self.ps = np.linalg.solve(Xq.T @ Xq + a * np.eye(Xq.shape[1]), Xq.T @ tq)
            rq = tq - Xq @ self.ps
            self.sq = lr_sd(rq)
            self.ops_fit += Xq.shape[0] * Xq.shape[1] ** 2
        self.n_par = len(self.th) + (len(self.ps) if self.full else 0)
        return self

    def step(self, X, u, um, e=None):
        """X (..., n) = (p_t, p_{t-1}[, q_t, q_{t-1}]) -> next."""
        dt = self.dt
        P, Pm = X[..., 0], X[..., 1]
        Q, Qm = (X[..., 2], X[..., 3]) if self.full else (P * 0, P * 0)
        acc = _feat_p(P, Pm, Q, u, um, dt, self.nl, self.full) @ self.th
        if e is not None:
            acc = acc + e[..., 0]
        Pn = 2 * P - Pm + dt ** 2 * acc
        if not self.full:
            return np.stack([Pn, P], -1)
        accq = _feat_q(Q, Qm, P, u, um, dt) @ self.ps
        if e is not None:
            accq = accq + e[..., 1]
        return np.stack([Pn, P, 2 * Q - Qm + dt ** 2 * accq, Q], -1)

    def noise_sd(self):
        return np.array([self.se, self.sq]) if self.full else np.array([self.se])

    # ---------------------------------------------------------------- state estimation (EKF on the lag state)
    def ekf(self, y, u, t_end, W, x0=None, P0=None):
        """Estimate the lag state at sample t_end from observations y[t_end-W .. t_end] and inputs. Diffuse prior unless
        x0/P0 given (then the window starts at t_end-W with that prior). Returns mean, covariance, operations."""
        dt, n = self.dt, self.n
        t0 = max(t_end - W, 1)
        obs_idx = [0, 2] if self.full else [0]
        if x0 is None:
            x = np.array([y[t0, 0], y[t0 - 1, 0]] + ([y[t0, 1], y[t0 - 1, 1]] if self.full else []))
            Pc = np.eye(n) * 1.0
        else:
            x, Pc = np.array(x0, float), np.array(P0, float)
        Qd = np.zeros((n, n))
        Qd[0, 0] = (dt ** 2 * self.se) ** 2
        if self.full:
            Qd[2, 2] = (dt ** 2 * self.sq) ** 2
        Hm = np.zeros((len(obs_idx), n))
        for i, j in enumerate(obs_idx):
            Hm[i, j] = 1.0
        R = np.eye(len(obs_idx)) * self.sv ** 2
        ops = 0
        for t in range(t0, t_end):
            um = u[t - 1] if t >= 1 else 0.0
            fx = self.step(x, np.float64(u[t]), np.float64(um))
            F = np.empty((n, n))
            for k in range(n):
                d = np.zeros(n)
                d[k] = 1e-6
                F[:, k] = (self.step(x + d, np.float64(u[t]), np.float64(um)) - fx) / 1e-6
            x, Pc = fx, F @ Pc @ F.T + Qd
            yo = y[t + 1, [0, 1][: len(obs_idx)]]
            S = Hm @ Pc @ Hm.T + R
            K = Pc @ Hm.T @ np.linalg.inv(S)
            x = x + K @ (yo - Hm @ x)
            Pc = (np.eye(n) - K @ Hm) @ Pc
            ops += 4 * n ** 3 + (n + 1) * 10 * n
        if not np.all(np.isfinite(x)):
            raise ValueError("non-finite state estimate")
        return x, 0.5 * (Pc + Pc.T), ops

    def propagate(self, x, Pc, u, t_from, t_to, use_inputs=True):
        """Open-loop mean/covariance propagation (no observations) from t_from to t_to."""
        n = self.n
        Qd = np.zeros((n, n))
        Qd[0, 0] = (self.dt ** 2 * self.se) ** 2
        if self.full:
            Qd[2, 2] = (self.dt ** 2 * self.sq) ** 2
        for t in range(t_from, t_to):
            ut = np.float64(u[t] if use_inputs else 0.0)
            um = np.float64(u[t - 1] if (use_inputs and t >= 1) else 0.0)
            fx = self.step(x, ut, um)
            F = np.empty((n, n))
            for k in range(n):
                d = np.zeros(n)
                d[k] = 1e-6
                F[:, k] = (self.step(x + d, ut, um) - fx) / 1e-6
            x, Pc = fx, F @ Pc @ F.T + Qd
            if not (np.all(np.isfinite(x)) and np.all(np.isfinite(Pc))):
                raise ValueError("non-finite propagated state")       # G1F audit: diverging open-loop propagation
        return x, Pc

    # ---------------------------------------------------------------- rollouts
    def rollout(self, x, Pc, seqs, u_prev, M, H, rng, E_loss):
        """Monte Carlo rollouts with common random numbers across actions. Returns estimated expected loss and violation
        probability per sequence, the standard error of each loss difference to the best, and mean passive trajectory."""
        n = self.n
        L = np.linalg.cholesky(Pc + 1e-12 * np.eye(n))
        X0 = x + rng.normal(size=(M, n)) @ L.T
        e = rng.normal(size=(M, H, len(self.noise_sd()))) * self.noise_sd()
        out = []
        for s in seqs:
            X = X0.copy()
            P = [X[:, 0]]
            for t in range(H):
                X = self.step(X, np.full(M, s[t]), np.full(M, s[t - 1] if t else u_prev), e[:, t])
                P.append(X[:, 0])
            out.append(np.stack(P, 1))
        return summarize(out, seqs, E_loss), 3 * M * H * (len(self.th) + 4 + (len(self.ps) + 4 if self.full else 0))


def summarize(trajs, seqs, E_loss):
    Ls, Vs = [], []
    for P, s in zip(trajs, seqs):
        Lk, Vk = env_loss(E_loss, P, int(np.any(s != 0)))
        Ls.append(Lk)
        Vs.append(Vk)
    Ls, Vs = np.array(Ls), np.array(Vs)
    EL = Ls.mean(1)
    if not np.all(np.isfinite(EL)):
        raise ValueError("non-finite rollout")                          # G1F audit: never argmin over NaN/inf
    b = int(np.argmin(EL))
    se = np.array([np.std(Ls[k] - Ls[b]) / np.sqrt(Ls.shape[1]) for k in range(len(seqs))])
    return dict(EL=EL, V=Vs.mean(1), se=se, mean_passive=trajs[0].mean(0))


class LossSpec:
    """Only what the decision loss needs (target, bound, costs): no environment dynamics."""

    def __init__(self, E):
        self.kind, self.xmax, self.c_act, self.P_viol, self._t = E.kind, E.xmax, E.c_act, E.P_viol, E.target()

    def target(self):
        return self._t


# -------------------------------------------------------------------- physical-style shadow
class Shadow:
    """A decoupled continuous-time surrogate configured from the ROM.

    integrator="map": semi-implicit Euler with step dt on p'' = θ·φ in (p, v = (p - p_prev)/dt) coordinates — this is
    the ROM, written as a physical integrator (equivalence tested). integrator="rk4": the ODE evolves continuously
    (n_s RK4 substeps per sample). config="converted": the linear part of the sampled map is converted to continuous
    time (matrix logarithm) and the input/constant gains matched; the cubic term is kept as is. config="naive": the
    ROM coefficients are used directly as ODE coefficients. Device imperfections: coefficient tolerance, a first-order
    lag tau_p (device time) on the acceleration channel, time compression alpha (device runs alpha times faster), and
    the scaling of injected disturbances ("correct", or "unscaled": white-noise intensity not rescaled, effective gain
    1/sqrt(alpha)). After initialization the shadow holds no reference to the environment (Guard).
    """

    def __init__(self, rom, config="converted", integrator="rk4", n_s=8, tol=0.0, tau_p=0.0, alpha=1.0,
                 noise_scaling="correct", seed=0):
        assert not rom.full
        self.rom, self.dt, self.integ, self.n_s = rom, rom.dt, integrator, n_s
        th = np.array(rom.th, float)
        if tol:
            th = th * (1 + tol * np.random.default_rng(seed).normal(size=th.shape))
        self.th, self.nl = th, rom.nl
        dt = self.dt
        a1, a2 = th[1], th[2]
        self.bu, self.c3 = th[-2] + th[-1], (th[3] if rom.nl else 0.0)
        if config == "converted":
            Ad = np.array([[1 + dt ** 2 * a1, dt + dt ** 2 * a2], [dt * a1, 1 + dt * a2]])
            Ac = np.real(logm(Ad)) / dt
            g = np.linalg.solve(Ad - np.eye(2), Ac) @ np.array([dt ** 2, dt])   # continuous forcing vector (ZOH match)
            self.Ac, self.bc = Ac, g
        else:
            self.Ac, self.bc = np.array([[0.0, 1.0], [a1, a2]]), np.array([0.0, 1.0])
        self.tau_p, self.alpha = tau_p, alpha
        self.gain = 1.0 if noise_scaling == "correct" else 1.0 / np.sqrt(alpha)
        self.env = Guard()
        self.ops_init = 0

    def g(self, Z, u, w):
        """Env-time derivative of (p, v)."""
        force = self.th[0] + self.bu * u + self.c3 * Z[..., 0] ** 3 + w
        return Z @ self.Ac.T + np.multiply.outer(force, self.bc)

    def evolve(self, Z, s, u_prev, e):
        """Z (M, 2): (p, (p - p_prev)/dt); s (H,) inputs; e (M, H) disturbances (acceleration units) -> p (M, H+1)."""
        M, dt = Z.shape[0], self.dt
        out = [Z[:, 0].copy()]
        if self.integ == "map":
            p, v = Z[:, 0].copy(), Z[:, 1].copy()
            th = self.th
            for t in range(len(s)):
                um = s[t - 1] if t else u_prev
                cols = [np.ones(M), p, v] + ([p ** 3] if self.nl else []) + [np.full(M, s[t]), np.full(M, um)]
                v = v + dt * (np.stack(cols, -1) @ th + e[:, t])
                p = p + dt * v
                out.append(p.copy())
            return np.stack(out, 1)
        a = self.alpha
        n_s = self.n_s if self.tau_p <= 0 else max(self.n_s, int(np.ceil(dt / a / (0.5 * self.tau_p))))   # resolve the device lag
        h = dt / a / n_s
        Zc = Z.copy()
        F = a * self.g(Zc, np.full(M, s[0] if len(s) else 0.0), self.gain * e[:, 0])[:, 1]
        for t in range(len(s)):
            ut, wt = np.full(M, s[t]), self.gain * e[:, t]

            def f(Z_, F_):
                G = self.g(Z_, ut, wt)
                if self.tau_p > 0:
                    return np.stack([a * G[:, 0], F_], -1), (a * G[:, 1] - F_) / self.tau_p
                return a * G, np.zeros(M)
            for _ in range(n_s):
                k1 = f(Zc, F)
                k2 = f(Zc + 0.5 * h * k1[0], F + 0.5 * h * k1[1])
                k3 = f(Zc + 0.5 * h * k2[0], F + 0.5 * h * k2[1])
                k4 = f(Zc + h * k3[0], F + h * k3[1])
                Zc = Zc + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
                F = F + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            out.append(Zc[:, 0].copy())
        return np.stack(out, 1)

    def rollout(self, x, Pc, seqs, u_prev, M, H, rng, E_loss):
        L = np.linalg.cholesky(Pc + 1e-12 * np.eye(2))
        X0 = x + rng.normal(size=(M, 2)) @ L.T
        e = rng.normal(size=(M, H)) * self.rom.se
        Z0 = np.stack([X0[:, 0], (X0[:, 0] - X0[:, 1]) / self.dt], -1)
        trajs = [self.evolve(Z0, s, u_prev, e) for s in seqs]
        steps = len(seqs) * M * H * (1 if self.integ == "map" else 4 * self.n_s)
        return summarize(trajs, seqs, E_loss), steps * 12
