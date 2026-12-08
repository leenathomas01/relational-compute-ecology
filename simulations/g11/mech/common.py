"""Shared utilities: paths, network variants, open-loop reservoir integration,
causal feature banks, ridge probes and bootstrap statistics."""

from __future__ import annotations

import copy
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

SIM = Path(__file__).resolve().parents[2]  # simulations/
G11 = Path(__file__).resolve().parents[1]  # simulations/g11/
if str(SIM) not in sys.path:
    sys.path.insert(0, str(SIM))

from rce_sim.config import load_config  # noqa: E402
from rce_sim.plant import rk4  # noqa: E402
from rce_sim.reservoir import CH_C1, CH_C2, Network  # noqa: E402

G1_TUNED = SIM / "results" / "tuned_params.json"


def load(name: str = "base.toml") -> dict:
    return load_config(G11 / "configs" / name)


def g1_tuned() -> dict:
    with open(G1_TUNED) as fh:
        return json.load(fh)


# ------------------------------------------------------------------ networks
def network_variant(net: Network, access: str, seed: int = 991) -> Network:
    """Copy of ``net`` with a different cue-access pattern (never mutates ``net``).

    fast_only  : cue -> fast reservoir only (G1 default)
    direct_all : cue -> every unit (extra M/S cue weights drawn from a separate stream)
    The fixed sparse bypass (G1 ``Bbp``) is untouched and enabled by a flag elsewhere.
    """
    out = copy.deepcopy(net)
    if access == "fast_only":
        return out
    if access != "direct_all":
        raise ValueError(access)
    rng = np.random.default_rng(np.random.SeedSequence(seed))
    for sl in out.slices[1:]:
        n = sl.stop - sl.start
        out.Bin[sl, CH_C1] = rng.uniform(-1, 1, n)
        out.Bin[sl, CH_C2] = rng.uniform(-1, 1, n)
    return out


# --------------------------------------------------------- open-loop reservoir
class OpenLoopReservoir:
    """Batched leaky-tanh reservoir with fatigue, identical equations to G1 (MODEL.md 4.1),
    driven by an externally computed held drive. ``active`` (B, n) freezes units (dx = 0)."""

    def __init__(self, net: Network, B: int, coupling, fat_alpha, fat_theta=0.7, fat_max=0.5, fat_trec=1.0,
                 fatigue_on=1.0):
        self.net, self.B, self.n = net, B, net.n
        bc = lambda v: np.broadcast_to(np.asarray(v, float), (B,)).copy()  # noqa: E731
        self.coupling, self.fat_alpha = bc(coupling), bc(fat_alpha)
        self.fat_theta, self.fat_max, self.fat_trec = bc(fat_theta), bc(fat_max), bc(fat_trec)
        self.fatigue_on = bc(fatigue_on)
        self.WT = net.W.T.copy()
        self.x = np.zeros((B, self.n))
        self.fat = np.zeros((B, self.n))
        self.drive = np.zeros((B, self.n)) + net.bias
        self.active = np.ones((B, self.n))
        self.unit_substeps = np.zeros(B)

    def z(self) -> np.ndarray:
        return (1 - self.fat) * self.x

    def _rhs(self, st):
        x, fat = st
        z = (1 - fat) * x
        dx = (-x + np.tanh(self.coupling[:, None] * (z @ self.WT) + self.drive)) / self.net.tau
        over = np.maximum(np.abs(x) - self.fat_theta[:, None], 0.0)
        dfat = self.fatigue_on[:, None] * self.fat_alpha[:, None] * over * (self.fat_max[:, None] - fat) \
            - fat / self.fat_trec[:, None]
        return dx * self.active, dfat * self.active

    def advance(self, Ts: float, m: int) -> None:
        self.x, self.fat = rk4(self._rhs, (self.x, self.fat), Ts, m)
        self.unit_substeps += self.active.sum(1) * m


# -------------------------------------------------------- conventional features
def raised_cosine_basis(n_basis: int, max_lag_s: float, Ts: float) -> np.ndarray:
    Lc = int(round(max_lag_s / Ts)) + 1
    lags = np.arange(Lc) * Ts
    centers = np.linspace(0, max_lag_s, n_basis)
    width = centers[1] - centers[0]
    arg = (lags[None, :] - centers[:, None]) / width
    Bc = 0.5 * (1 + np.cos(np.pi * arg))
    Bc[np.abs(arg) >= 1] = 0.0
    return Bc


def causal_features(sig: np.ndarray, kind: str, n_per_ch: int, max_lag_s: float, Ts: float) -> np.ndarray:
    """Features at time k computed from sig[..., :k] only (one-sample latency, matching the
    reservoir state z(t_k), which has integrated inputs up to k-1).

    sig: (B, K, C). Returns (B, K, C*n_per_ch).
      tdl : uniformly spaced taps over lags 1..max_lag
      rcb : raised-cosine bumps over lags 1..max_lag (smooth tapped delay line)
      efb : exponential filters, time constants log-spaced 10 ms..max_lag
    """
    B, K, C = sig.shape
    prev = np.concatenate([np.zeros((B, 1, C)), sig[:, :-1, :]], axis=1)  # value at k is sig[k-1]
    L = int(round(max_lag_s / Ts))
    if kind == "tdl":
        lags = np.unique(np.round(np.linspace(0, L - 1, n_per_ch)).astype(int))
        feats = []
        for c in range(C):
            for l_ in lags:
                f = np.zeros((B, K))
                f[:, l_:] = prev[:, : K - l_, c]
                feats.append(f)
        return np.stack(feats, axis=2)
    if kind == "rcb":
        Bc = raised_cosine_basis(n_per_ch, (L - 1) * Ts, Ts)  # (n, L)
        out = np.zeros((B, K, C * n_per_ch))
        for c in range(C):
            x = prev[:, :, c]
            for j in range(n_per_ch):
                w = Bc[j]
                # causal FIR: sum_l w[l] x[k-l]
                acc = np.zeros((B, K))
                nz = np.nonzero(w)[0]
                for l_ in nz:
                    acc[:, l_:] += w[l_] * x[:, : K - l_]
                out[:, :, c * n_per_ch + j] = acc
        return out
    if kind == "efb":
        taus = np.exp(np.linspace(np.log(0.01), np.log(max_lag_s), n_per_ch))
        a = np.exp(-Ts / taus)
        out = np.zeros((B, K, C * n_per_ch))
        state = np.zeros((B, C, n_per_ch))
        for k in range(K):
            state = a * state + (1 - a) * prev[:, k, :, None]
            out[:, k, :] = state.reshape(B, -1)
        return out
    raise ValueError(kind)


# --------------------------------------------------------------- ridge probes
class Ridge:
    """Multi-output ridge regression on standardized features (statistics from training
    data only). Intercept unpenalized."""

    def __init__(self, alpha: float):
        self.alpha = alpha

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "Ridge":
        self.mu = X.mean(0)
        sd = X.std(0)
        self.sd = np.where(sd > 1e-9, sd, 1.0)
        Xs = (X - self.mu) / self.sd
        self.ymu = Y.mean(0)
        A = Xs.T @ Xs + self.alpha * len(X) * np.eye(X.shape[1])
        self.W = np.linalg.solve(A, Xs.T @ (Y - self.ymu))
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return ((X - self.mu) / self.sd) @ self.W + self.ymu


def r2(y: np.ndarray, yhat: np.ndarray) -> np.ndarray:
    """Column-wise coefficient of determination."""
    ss = ((y - y.mean(0)) ** 2).sum(0)
    return 1 - ((y - yhat) ** 2).sum(0) / np.where(ss > 0, ss, np.nan)


def select_alpha(Xtr, Ytr, Xva, Yva, alphas, score="r2"):
    best, best_s = None, -np.inf
    for a in alphas:
        m = Ridge(a).fit(Xtr, Ytr)
        s = np.nanmean(r2(Yva, m.predict(Xva))) if score == "r2" else score(Yva, m.predict(Xva))
        if s > best_s:
            best, best_s = a, s
    return best


def flatten(arr: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """(B, K, F) with time mask (K,) or (B, K) -> (N, F)."""
    if mask.ndim == 1:
        mask = np.broadcast_to(mask, arr.shape[:2])
    return arr[mask]


def episode_bootstrap(stat_fn, n_ep: int, n_boot: int = 2000, seed: int = 0):
    """Percentile CI of a statistic recomputed on episode-level resamples."""
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n_ep, n_ep)
        vals.append(stat_fn(idx))
    vals = np.array(vals, float)
    return float(np.nanquantile(vals, 0.025)), float(np.nanquantile(vals, 0.975))


def boot_mean_ci(x, n_boot=2000, seed=0):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), (n_boot, len(x)))].mean(1)
    return float(x.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


# ------------------------------------------------------------------- output
def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) and not math.isnan(v) else v) for k, v in r.items()})


def md_table(header, body):
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines)


def fmt_ci(m, lo, hi, d=3):
    if not np.isfinite(m):
        return "–"
    return f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"
