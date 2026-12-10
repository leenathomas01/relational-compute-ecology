"""External passive structures with known (to the experimenter) dynamics, ports, noise, loading and a primary function.

All three are linear and exactly discretized (zero-order hold, one sample = one time unit). They are *pre-existing*:
the computational system may couple to an input port with a bounded drive and read an output sensor, nothing else.
None of them is free: driving costs actuation effort and impairs the structure's primary function, observing costs
sensor samples (and loads the structure), and using it leaves state that must decay before release.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import expm
from scipy.signal import butter, fftconvolve, lfilter, sosfilt


def bandnoise(rng, T, lo, hi, sd=1.0):
    if lo <= 0:
        sos = butter(4, hi * 2, "low", output="sos")
    else:
        sos = butter(4, [lo * 2, hi * 2], "band", output="sos")
    x = sosfilt(sos, rng.normal(size=T + 2000))[2000:]
    return sd * x / x.std()


def ou(rng, T, tau, sd):
    a = np.exp(-1.0 / tau)
    return sd * np.sqrt(1 - a * a) * lfilter([1.0], [1.0, -a], rng.normal(size=T))


# ------------------------------------------------------------------ distributed RC (thermal) ladder
@dataclass
class Ladder:
    """N nodes, C_i dθ_i/dt = Σ (θ_j − θ_i)/R_ij + q_i. Node 0: heat-flux actuator (κ u) and temperature sensor
    (conductance g_s to ambient = sensor loading). Node N−1: conductance g_b to ambient θ_amb(t). Primary function: the
    occupied node p must stay within an admissible deviation."""
    N: int
    R: np.ndarray
    C: np.ndarray
    kappa: float
    g_s: float
    g_b: float = 1.0
    p: int = 15
    noise: float = 0.01
    amb_sd: float = 0.5
    amb_tau: float = 3000.0
    band: float = 0.5
    _cache: dict = field(default_factory=dict, repr=False)

    def continuous(self):
        N = self.N
        G = np.zeros((N, N))
        for i in range(N - 1):
            g = 1.0 / self.R[i]
            G[i, i] += g
            G[i + 1, i + 1] += g
            G[i, i + 1] -= g
            G[i + 1, i] -= g
        G[0, 0] += self.g_s
        G[N - 1, N - 1] += self.g_b
        Ci = 1.0 / self.C
        A = -Ci[:, None] * G
        Bu = np.zeros(N)
        Bu[0] = self.kappa * Ci[0]
        Ba = np.zeros(N)
        Ba[0] += self.g_s * Ci[0]
        Ba[N - 1] += self.g_b * Ci[N - 1]
        return A, Bu, Ba

    def discrete(self):
        if "d" not in self._cache:
            A, Bu, Ba = self.continuous()
            N = self.N
            M = np.zeros((N + 2, N + 2))
            M[:N, :N], M[:N, N], M[:N, N + 1] = A, Bu, Ba
            E = expm(M)
            self._cache["d"] = (E[:N, :N], E[:N, N], E[:N, N + 1])
        return self._cache["d"]

    def impulse(self, n=8192):
        if ("h", n) not in self._cache:
            Ad, Bu, Ba = self.discrete()
            hu, ha = np.zeros((n, 2)), np.zeros((n, 2))
            xu, xa = Bu.copy(), Ba.copy()
            for k in range(1, n):
                hu[k] = xu[[0, self.p]]
                ha[k] = xa[[0, self.p]]
                xu, xa = Ad @ xu, Ad @ xa
            self._cache[("h", n)] = (hu, ha)
        return self._cache[("h", n)]

    def run(self, u, amb, rng=None):
        """Response from rest (LTI, by convolution). Returns sensor reading at node 0 (with noise), the noise-free
        node-0 temperature and the occupied-node temperature, each split into (input part, ambient part)."""
        hu, ha = self.impulse()
        T = len(u)
        y0u = fftconvolve(u, hu[:, 0])[:T]
        ypu = fftconvolve(u, hu[:, 1])[:T]
        y0a = fftconvolve(amb, ha[:, 0])[:T]
        ypa = fftconvolve(amb, ha[:, 1])[:T]
        n = (rng.normal(size=T) * self.noise) if rng is not None else 0.0
        return dict(y=y0u + y0a + n, y_u=y0u, p_u=ypu, p_a=ypa)

    def run_tv(self, u, amb, scale_R, rng):
        """Time-varying run (drift): R multiplied by scale_R[t] (piecewise constant in blocks of 512)."""
        T, N = len(u), self.N
        x = np.zeros(N)
        y, yp = np.zeros(T), np.zeros(T)
        R0 = self.R.copy()
        for b0 in range(0, T, 512):
            self.R = R0 * scale_R[b0]
            self._cache.pop("d", None)
            Ad, Bu, Ba = self.discrete()
            for t in range(b0, min(T, b0 + 512)):
                y[t], yp[t] = x[0], x[self.p]
                x = Ad @ x + Bu * u[t] + Ba * amb[t]
        self.R = R0
        self._cache.pop("d", None)
        return dict(y=y + rng.normal(size=T) * self.noise, p=yp)

    def settle_time(self, tol=0.01):
        """Samples for the slowest mode to decay to `tol` of its value (release/restoration time)."""
        Ad = self.discrete()[0]
        lam = np.max(np.abs(np.linalg.eigvals(Ad)))
        return int(np.ceil(np.log(tol) / np.log(lam)))


def make_ladder(rng, cfg, nominal=False):
    c = cfg["ladder"]
    N = c["N"]
    if nominal:
        return Ladder(N=N, R=np.ones(N - 1), C=np.ones(N), kappa=1.0, g_s=0.0, p=c["p_node"], noise=c["noise"], amb_sd=c["amb_sd"], amb_tau=c["amb_tau"], band=c["band"])
    return Ladder(N=N, R=1 + c["het"] * rng.normal(size=N - 1).clip(-2.5, 2.5), C=1 + c["het"] * rng.normal(size=N).clip(-2.5, 2.5),
                  kappa=float(rng.uniform(*c["kappa"])), g_s=float(rng.uniform(*c["g_s"])), p=c["p_node"], noise=c["noise"],
                  amb_sd=c["amb_sd"], amb_tau=c["amb_tau"], band=c["band"])


# ------------------------------------------------------------------ passive transmission (delay) line
@dataclass
class DelayLine:
    """y(t) = a · LP_ρ(u)(t − D) + traffic(t) + noise. The line's primary function is carrying traffic (band 0.15–0.35
    cycles/sample); computational signals consume its power budget."""
    D: int
    a: float
    rho: float
    traffic_sd: float = 0.3
    noise: float = 0.005
    power_budget: float = 0.05

    def run(self, u, rng, traffic=None):
        T = len(u)
        lp = lfilter([1 - self.rho], [1, -self.rho], u)
        y = np.zeros(T)
        y[self.D:] = self.a * lp[: T - self.D]
        tr = bandnoise(rng, T, 0.15, 0.35, self.traffic_sd) if traffic is None else traffic
        return dict(y=y + tr + rng.normal(size=T) * self.noise, y_u=y, traffic=tr)

    def impairment(self, u):
        return float(np.mean(u ** 2) / self.power_budget)


def make_line(rng, cfg, nominal=False, D_nom=None):
    c = cfg["delay"]
    Dn = D_nom or c["D_nom"]
    if nominal:
        return DelayLine(D=Dn, a=float(np.mean(c["a"])), rho=float(np.mean(c["rho"])), traffic_sd=c["traffic_sd"], noise=c["noise"], power_budget=c["power_budget"])
    return DelayLine(D=int(Dn + rng.integers(-c["dD"], c["dD"] + 1)), a=float(rng.uniform(*c["a"])), rho=float(rng.uniform(*c["rho"])),
                     traffic_sd=c["traffic_sd"], noise=c["noise"], power_budget=c["power_budget"])


# ------------------------------------------------------------------ damped mechanical resonator (structural member)
@dataclass
class Resonator:
    """x'' + 2ζω₀x' + ω₀²x = κ u + wind; sensor reads velocity (a bandpass of the force). Primary function: the member's
    added vibration must stay below x_allow (RMS)."""
    f0: float
    zeta: float
    kappa: float = 1.0
    wind_sd: float = 0.2
    noise: float = 0.005
    x_allow: float = 0.5

    def tf(self):
        w0 = 2 * np.pi * self.f0
        A = np.array([[0, 1.0], [-w0 ** 2, -2 * self.zeta * w0]])
        M = np.zeros((4, 4))
        M[:2, :2], M[:2, 2], M[:2, 3] = A, [0, self.kappa], [0, 1.0]
        E = expm(M)
        return E[:2, :2], E[:2, 2], E[:2, 3]

    def run(self, u, rng):
        Ad, Bu, Bw = self.tf()
        T = len(u)
        wind = bandnoise(rng, T, 0, 0.01, self.wind_sd)
        x = np.zeros(2)
        vu, vw = np.zeros(T), np.zeros(T)
        xu, xw = np.zeros(2), np.zeros(2)
        for t in range(T):
            vu[t], vw[t] = xu[1], xw[1]
            xu = Ad @ xu + Bu * u[t]
            xw = Ad @ xw + Bw * wind[t]
        return dict(y=vu + vw + rng.normal(size=T) * self.noise, y_u=vu)

    def impairment(self, y_u):
        return float(np.sqrt(np.mean(y_u ** 2)) / self.x_allow)

    def settle_time(self, tol=0.01):
        return int(np.ceil(np.log(1 / tol) / (self.zeta * 2 * np.pi * self.f0)))


def make_res(rng, cfg, nominal=False):
    c = cfg["res"]
    if nominal:
        return Resonator(f0=c["f_task"], zeta=float(np.mean(c["zeta"])), wind_sd=c["wind_sd"], noise=c["noise"], x_allow=c["x_allow"])
    return Resonator(f0=float(c["f_task"] * (1 + rng.uniform(-c["df"], c["df"]))), zeta=float(rng.uniform(*c["zeta"])),
                     kappa=float(rng.uniform(0.8, 1.2)), wind_sd=c["wind_sd"], noise=c["noise"], x_allow=c["x_allow"])
