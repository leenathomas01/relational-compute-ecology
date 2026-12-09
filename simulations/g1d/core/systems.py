"""Dynamical substrates for G1D.

Linear damped second-order substrates (dimensional, SI units):
  electrical series RLC:  L q'' + R q' + q / C = V(t)       state (q, i = q'), input V
  mechanical m-c-k:       m x'' + c x'  + k x   = F(t)       state (x, v = x'), input F
Nondimensionalization (both): tau = omega0 t, xi = state_1 / x_ref, w = input / u_ref with
  omega0 = 1/sqrt(LC) | sqrt(k/m),  zeta = (R/2) sqrt(C/L) | c / (2 sqrt(mk)),  static gain g = C | 1/k,
  x_ref = g u_ref  ->  xi'' + 2 zeta xi' + xi = w(tau)        (primes: d/dtau)
So two substrates with equal zeta are exactly equivalent after normalization (A1).
Observation coordinates differ by substrate (charge, current, capacitor voltage | position, velocity, spring
force): y = c_x x + c_v x'.

Nonlinear / incompatible substrates (A2, A3, E): damped pendulum (sin restoring force), Duffing, van der Pol,
first-order RC, a linear fourth-order system with a weakly observable fast mode, and a second-order system whose
input also enters the position equation (a different intervention response with the same free response).
Linear systems are simulated exactly (zero-order-hold input) with matrix exponentials; nonlinear ones with RK4
substeps (convergence checked in A).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import expm


@dataclass
class Substrate:
    kind: str                      # "elec", "mech", "pendulum", "duffing", "vdp", "rc", "fourth", "zero"
    omega0: float                  # rad/s
    zeta: float
    gain: float                    # static gain (state_1 per input unit)
    c: tuple                       # output (c_x, c_v)
    coord: str
    dt: float                      # sample period (a property of the substrate)
    u_ref: float = 1.0             # dimensional input scale
    noise: float = 0.02            # measurement noise SD relative to the output SD under the reference input
    extra: dict = field(default_factory=dict)
    phys: dict = field(default_factory=dict)  # physical parameters (L, R, C | m, c, k) for dimensional checks

    @property
    def linear(self):
        return self.kind in ("elec", "mech", "fourth", "zero")

    def AB(self):
        w, z, g = self.omega0, self.zeta, self.gain
        if self.kind == "fourth":  # weakly coupled fast mode (ratio r, damping zf, coupling eps)
            r, zf, eps = self.extra["r"], self.extra["zf"], self.extra["eps"]
            wf = r * w
            A = np.array([[0, 1, 0, 0], [-w * w, -2 * z * w, eps * w * w, 0], [0, 0, 0, 1], [0, 0, -wf * wf, -2 * zf * wf]])
            B = np.array([0, g * w * w, 0, wf * wf * self.extra.get("bf", 1.0) * g])
            return A, B
        A = np.array([[0, 1], [-w * w, -2 * z * w]])
        B = np.array([self.extra.get("bx", 0.0) * g * w, g * w * w])
        return A, B

    def C(self):
        if self.kind == "fourth":
            return np.array([self.c[0], self.c[1], self.extra.get("cf", 1.0) * self.c[0], 0.0])
        return np.array(self.c, float)


def discretize(A, B, dt):
    n = len(A)
    M = np.zeros((n + 1, n + 1))
    M[:n, :n] = A * dt
    M[:n, n] = B * dt
    E = expm(M)
    return E[:n, :n], E[:n, n]


def _rhs(sub, z, u):
    w, ze, g = sub.omega0, sub.zeta, sub.gain
    x, v = z
    if sub.kind == "pendulum":   # gain g maps input to an equivalent small-angle deflection
        return np.array([v, -w * w * np.sin(x) - 2 * ze * w * v + g * w * w * u])
    if sub.kind == "duffing":
        b = sub.extra.get("beta", 1.0)
        return np.array([v, -w * w * (x + b * x ** 3) - 2 * ze * w * v + g * w * w * u])
    if sub.kind == "vdp":
        mu = sub.extra.get("mu", 1.0)
        return np.array([v, -w * w * x + mu * w * (1 - x * x) * v + g * w * w * u])
    if sub.kind == "rc":         # first order: tau x' = -x + g u (second state unused)
        return np.array([(-x + g * u) * w, 0.0])
    raise ValueError(sub.kind)


def simulate(sub, u, z0=None, substeps=8, rng=None, noise=True, y_scale=None):
    """Returns (y_noisy, y_clean, states). u: input samples (held over each sample period).
    Measurement noise SD = sub.noise x y_scale (y_scale defaults to the SD of the clean output)."""
    u = np.asarray(u, float)
    N = len(u)
    if sub.linear:
        A, B = sub.AB()
        Ad, Bd = discretize(A, B, sub.dt)
        n = len(A)
        z = np.zeros(n) if z0 is None else np.array(z0, float)
        Z = np.empty((N, n))
        for k in range(N):
            Z[k] = z
            z = Ad @ z + Bd * u[k]
    else:
        z = np.zeros(2) if z0 is None else np.array(z0, float)
        Z = np.empty((N, 2))
        h = sub.dt / substeps
        for k in range(N):
            Z[k] = z
            for _ in range(substeps):
                k1 = _rhs(sub, z, u[k])
                k2 = _rhs(sub, z + 0.5 * h * k1, u[k])
                k3 = _rhs(sub, z + 0.5 * h * k2, u[k])
                k4 = _rhs(sub, z + h * k3, u[k])
                z = z + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    y = Z @ sub.C() if sub.linear else Z[:, :2] @ np.array(sub.c, float)
    sd = y_scale if y_scale is not None else max(np.std(y), 1e-300)
    yn = y + (sub.noise * sd * (rng or np.random.default_rng(0)).standard_normal(N) if noise else 0.0)
    return yn, y, Z


def bandlimited(rng, N, dt, omega_c, amp=1.0, order=2):
    """Gaussian noise low-pass filtered at omega_c (rad/s), sampled at dt, unit-SD scaled by amp."""
    from scipy.signal import butter, lfilter
    wn = min(0.99, omega_c * dt / np.pi)
    b, a = butter(order, wn)
    x = lfilter(b, a, rng.standard_normal(N + 200))[200:]
    return amp * x / max(np.std(x), 1e-12)


# ---------------------------------------------------------------- substrate generators
ELEC_COORDS = {"charge": lambda C: (1.0, 0.0), "current": lambda C: (0.0, 1.0), "cap_voltage": lambda C: (1.0 / C, 0.0)}
MECH_COORDS = {"position": lambda k: (1.0, 0.0), "velocity": lambda k: (0.0, 1.0), "spring_force": lambda k: (k, 0.0)}


def make_elec(rng, zeta, coord=None, noise=0.02, kappa=None):
    L = 10 ** rng.uniform(-4, -2)
    C = 10 ** rng.uniform(-8, -6)
    R = 2 * zeta * np.sqrt(L / C)
    w = 1 / np.sqrt(L * C)
    coord = coord or rng.choice(list(ELEC_COORDS))
    kappa = kappa if kappa is not None else rng.uniform(0.08, 0.35)
    return Substrate("elec", w, zeta, C, ELEC_COORDS[coord](C), coord, kappa / w, u_ref=10 ** rng.uniform(-1, 1),
                     noise=noise, phys=dict(L=L, R=R, C=C))


def make_mech(rng, zeta, coord=None, noise=0.02, kappa=None):
    m = 10 ** rng.uniform(-1, 1)
    k = 10 ** rng.uniform(1, 4)
    c = 2 * zeta * np.sqrt(m * k)
    w = np.sqrt(k / m)
    coord = coord or rng.choice(list(MECH_COORDS))
    kappa = kappa if kappa is not None else rng.uniform(0.08, 0.35)
    return Substrate("mech", w, zeta, 1.0 / k, MECH_COORDS[coord](k), coord, kappa / w, u_ref=10 ** rng.uniform(0, 2),
                     noise=noise, phys=dict(m=m, c=c, k=k))


def make(rng, kind, zeta, **kw):
    return make_elec(rng, zeta, **kw) if kind == "elec" else make_mech(rng, zeta, **kw)


def normalized(sub, Z, u):
    """Nondimensional state (xi, xi') and input w for a 2-state linear or pendulum substrate."""
    x_ref = sub.gain * sub.u_ref
    return np.c_[Z[:, 0] / x_ref, Z[:, 1] / (x_ref * sub.omega0)], np.asarray(u) / sub.u_ref
