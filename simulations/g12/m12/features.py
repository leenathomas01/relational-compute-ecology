"""Representations: causal functions of the cue stream only.

Every representation maps a cue array c (B, K, 2) to features (B, K, F) such that the
features at sample k depend on c[:, :k] only (inputs up to k-1; the reservoir state z(t_k)
has integrated inputs up to k-1, and the conventional banks are given the same one-sample
latency). Because no representation sees anything but the cue, information access is
matched by construction.

Kinds (F = 60 unless stated):
  tdl         tapped delay line: 30 uniformly spaced taps per channel over [0, span]
  rcb         raised-cosine bank: 30 smooth bumps per channel over [0, span]
  efb         exponential filter bank: 30 first-order filters per channel, tau log-spaced [tmin, tmax]
  trb         thresholded raised-cosine bank: rcb applied to relu(c - theta)        (static nonlinearity first)
  refb        rectified exponential bank: efb applied to relu(c)                     (rectification only)
  sefb        saturating exponential bank: tanh(gain * efb(c))                       (nonlinearity after filtering)
  leaky_lin   60 leaky integrators with the reservoir's time constants and input weights, no recurrence, linear
  leaky_lin_1tau  leaky_lin with every time constant set to the median reservoir time constant
              (removes temporal diversity)
  leaky_tanh  same, with tanh:  tau_i dx_i/dt = -x_i + tanh(s * (B c)_i + b_i)
  lres        linear recurrent reservoir:     tau_i dx/dt = -x + (kappa W x + s B c + b)
  nres        nonlinear recurrent reservoir:  tau_i dx/dt = -x + tanh(kappa W x + s B c + b)   (no fatigue)
  nres_fat    nres with the G1 fatigue term (z = (1 - f) x feeds recurrence and features)
Reservoir-type kinds use the G1 network of a given seed with cue access to all units
(G1.1 ``direct_all``); time constants, W, input weights and biases come from that network.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np

SIM = Path(__file__).resolve().parents[2]
for p in (SIM, SIM / "g11"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from rce_sim.plant import rk4  # noqa: E402
from rce_sim.reservoir import CH_C1, CH_C2, Network  # noqa: E402
from mech.common import causal_features as _g11_causal_features  # noqa: E402  (g11/mech)
from mech.common import network_variant  # noqa: E402

CONV = ("tdl", "rcb", "efb", "trb", "refb", "sefb")
RES = ("leaky_lin", "leaky_lin_1tau", "leaky_tanh", "lres", "nres", "nres_fat")
ALL = CONV + RES

# default hyperparameters (candidate 0 in tuning) and search spaces: name -> (default, lo, hi, scale)
SPACE = {
    "tdl": {"span": (2.0, 0.5, 2.5, "lin")},
    "rcb": {"span": (2.0, 0.5, 2.5, "lin")},
    "efb": {"tmin": (0.01, 0.005, 0.05, "log"), "tmax": (2.0, 0.3, 3.0, "log")},
    "trb": {"span": (2.0, 0.5, 2.5, "lin"), "theta": (0.3, 0.05, 0.6, "lin")},
    "refb": {"tmin": (0.01, 0.005, 0.05, "log"), "tmax": (2.0, 0.3, 3.0, "log")},
    "sefb": {"tmax": (2.0, 0.3, 3.0, "log"), "gain": (3.0, 0.3, 30.0, "log")},
    "leaky_lin": {"in_scale": (1.0, 0.1, 10.0, "log")},
    "leaky_lin_1tau": {"in_scale": (1.0, 0.1, 10.0, "log")},
    "leaky_tanh": {"in_scale": (1.0, 0.1, 10.0, "log")},
    "lres": {"in_scale": (1.0, 0.1, 10.0, "log"), "coupling": (0.8, 0.3, 0.95, "lin")},
    "nres": {"in_scale": (1.0, 0.1, 10.0, "log"), "coupling": (0.8, 0.3, 1.0, "lin")},
    "nres_fat": {"in_scale": (1.0, 0.1, 10.0, "log"), "coupling": (0.8, 0.3, 1.0, "lin")},
}
FATIGUE = dict(fat_alpha=7.7, fat_theta=0.7, fat_max=0.5, fat_trec=1.0)  # G1.1 D-tuned RCE fatigue rate, G1 constants


def default_hp(kind):
    return {k: v[0] for k, v in SPACE[kind].items()}


def sample_hp(kind, n, seed):
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(ALL.index(kind),)))
    out = [default_hp(kind)]
    for _ in range(n - 1):
        c = {}
        for k, (_, lo, hi, sc) in SPACE[kind].items():
            c[k] = float(np.exp(rng.uniform(np.log(lo), np.log(hi)))) if sc == "log" else float(rng.uniform(lo, hi))
        out.append(c)
    return out


def _prev(c):
    return np.concatenate([np.zeros_like(c[:, :1]), c[:, :-1]], axis=1)


def _efb(x, taus, Ts):
    """Exponential filters of x (B, K, C) with time constants taus; output at k uses x[:, :k]."""
    B, K, C = x.shape
    a = np.exp(-Ts / np.asarray(taus))
    prev = _prev(x)
    out = np.zeros((B, K, C * len(a)), np.float32)
    st = np.zeros((B, C, len(a)))
    for k in range(K):
        st = a * st + (1 - a) * prev[:, k, :, None]
        out[:, k] = st.reshape(B, -1)
    return out


def conventional(kind, c, hp, Ts, n_per_ch=30):
    if kind == "tdl":
        return _g11_causal_features(c, "tdl", n_per_ch, hp["span"], Ts).astype(np.float32)
    if kind == "rcb":
        return _g11_causal_features(c, "rcb", n_per_ch, hp["span"], Ts).astype(np.float32)
    if kind == "trb":
        return _g11_causal_features(np.maximum(c - hp["theta"], 0.0), "rcb", n_per_ch, hp["span"], Ts).astype(np.float32)
    taus = np.exp(np.linspace(np.log(hp.get("tmin", 0.01)), np.log(hp["tmax"]), n_per_ch))
    if kind == "efb":
        return _efb(c, taus, Ts)
    if kind == "refb":
        return _efb(np.maximum(c, 0.0), taus, Ts)
    if kind == "sefb":
        return np.tanh(hp["gain"] * _efb(c, taus, Ts)).astype(np.float32)
    raise ValueError(kind)


class LeakyNet:
    """Batched leaky network on a G1 network realization with cue access to every unit.

    tau_i dx_i/dt = -x_i + f(kappa * sum_j W_ij z_j + s * (B c)_i + b_i),  z = (1 - fat) x
    f = tanh or identity; kappa = 0 removes recurrence; fatigue as in G1 (MODEL.md 4.1).
    Optional per-sample input gating for experiment D (``gate_in`` (B, n) multiplies the input
    of each unit; the cue term only).

    Instrumentation (complete trajectory, at every sample): running max |x|, mean |x|,
    pre-activation a = kappa W z + s B c + b (mean |a|, fraction |a| > 1 and > 2),
    local derivative f'(a) (1 - tanh^2 for tanh, 1 for identity), saturation fraction
    (|tanh(a)| > 0.9).
    """

    def __init__(self, net: Network, B, in_scale, coupling, nonlin=True, recurrent=True, fatigue=False,
                 access="direct_all", taus=None):
        self.net = network_variant(net, access) if access != "custom" else net
        self.B, self.n = B, self.net.n
        self.s = np.broadcast_to(np.asarray(in_scale, float), (B,)).copy()
        self.kappa = np.broadcast_to(np.asarray(coupling, float), (B,)).copy() * (1.0 if recurrent else 0.0)
        self.nonlin, self.fatigue = nonlin, fatigue
        self.tau = self.net.tau if taus is None else np.asarray(taus)
        self.WT = self.net.W.T.copy()
        self.Bc = self.net.Bin[:, [CH_C1, CH_C2]].T.copy()  # (2, n)
        self.bias = self.net.bias.copy()
        self.x = np.zeros((B, self.n))
        self.fat = np.zeros((B, self.n))
        self.inp = np.zeros((B, self.n))
        self.diag = {k: 0.0 for k in ("n", "abs_x", "abs_a", "a_gt1", "a_gt2", "deriv", "sat")}
        self.max_abs_x = 0.0

    def _f(self, a):
        return np.tanh(a) if self.nonlin else a

    def _rhs(self, st):
        x, fat = st
        z = (1 - fat) * x
        a = self.kappa[:, None] * (z @ self.WT) + self.inp
        dx = (-x + self._f(a)) / self.tau
        if self.fatigue:
            over = np.maximum(np.abs(x) - FATIGUE["fat_theta"], 0.0)
            dfat = FATIGUE["fat_alpha"] * over * (FATIGUE["fat_max"] - fat) - fat / FATIGUE["fat_trec"]
        else:
            dfat = np.zeros_like(fat)
        return dx, dfat

    def z(self):
        return (1 - self.fat) * self.x

    def set_input(self, c, gate=None):
        cin = c @ self.Bc
        if gate is not None:
            cin = cin * gate
        self.inp = self.s[:, None] * cin + self.bias

    def instrument(self):
        z = self.z()
        a = self.kappa[:, None] * (z @ self.WT) + self.inp
        d = self.diag
        d["n"] += a.size
        d["abs_x"] += np.abs(self.x).sum()
        d["abs_a"] += np.abs(a).sum()
        d["a_gt1"] += (np.abs(a) > 1).sum()
        d["a_gt2"] += (np.abs(a) > 2).sum()
        if self.nonlin:
            t = np.tanh(a)
            d["deriv"] += (1 - t * t).sum()
            d["sat"] += (np.abs(t) > 0.9).sum()
        else:
            d["deriv"] += a.size
        self.max_abs_x = max(self.max_abs_x, float(np.abs(self.x).max()))

    def advance(self, Ts, m):
        self.x, self.fat = rk4(self._rhs, (self.x, self.fat), Ts, m)
        self.max_abs_x = max(self.max_abs_x, float(np.abs(self.x).max()))

    def summary(self):
        d = self.diag
        n = max(d["n"], 1)
        return {"traj_max_abs_x": self.max_abs_x, "mean_abs_x": d["abs_x"] / n, "mean_abs_preact": d["abs_a"] / n,
                "frac_preact_gt1": d["a_gt1"] / n, "frac_preact_gt2": d["a_gt2"] / n,
                "mean_local_derivative": d["deriv"] / n, "saturation_frac": d["sat"] / n}


RES_FLAGS = {  # kind -> (nonlin, recurrent, fatigue)
    "leaky_lin": (False, False, False), "leaky_lin_1tau": (False, False, False), "leaky_tanh": (True, False, False), "lres": (False, True, False),
    "nres": (True, True, False), "nres_fat": (True, True, True)}


def reservoir(kind, c, hp, net, Ts, m, instrument=False):
    nonlin, rec, fat = RES_FLAGS[kind]
    B, K, _ = c.shape
    taus = np.full(net.n, float(np.median(net.tau))) if kind == "leaky_lin_1tau" else None
    ln = LeakyNet(net, B, hp["in_scale"], hp.get("coupling", 0.0), nonlin, rec, fat, taus=taus)
    Z = np.zeros((B, K, ln.n), np.float32)
    for k in range(K):
        Z[:, k] = ln.z()
        ln.set_input(c[:, k])
        if instrument:
            ln.instrument()
        ln.advance(Ts, m)
    return Z, ln.summary()


def features(kind, c, hp, cfg, net=None, instrument=False):
    """Dispatch. Returns (features float32 (B,K,F), diagnostics dict)."""
    Ts, m = cfg["time"]["Ts"], int(cfg["time"]["substeps"])
    if kind in CONV:
        return conventional(kind, c, hp, Ts), {}
    if net is None:
        raise ValueError("reservoir-type representation needs a network")
    return reservoir(kind, c, hp, net, Ts, m, instrument)


def effective_rank(Fm):
    """Participation ratio and entropy effective rank of the feature covariance. Fm: (N, F)."""
    X = Fm - Fm.mean(0)
    sd = X.std(0)
    X = X[:, sd > 1e-12] / sd[sd > 1e-12]
    ev = np.clip(np.linalg.eigvalsh(np.cov(X, rowvar=False)), 0, None)
    pr = ev.sum() ** 2 / (ev**2).sum()
    p = ev / ev.sum()
    p = p[p > 0]
    er = float(np.exp(-(p * np.log(p)).sum()))
    C = np.corrcoef(X, rowvar=False)
    off = np.abs(C[~np.eye(len(C), dtype=bool)])
    return {"participation_ratio": float(pr), "entropy_rank": er, "mean_abs_corr": float(off.mean()),
            "n_nonconstant": int(X.shape[1])}


def networks(cfg):
    base = copy.deepcopy(cfg)
    return {s: Network(base, seed=s) for s in cfg["g12"]["network_seeds"]}
