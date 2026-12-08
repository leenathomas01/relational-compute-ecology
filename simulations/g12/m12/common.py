"""Paths, config, episode data and supervision targets.

Supervision regimes (both indexed by the feature sample j they label):

  S1 ideal     t1_j = -dpulse_{j+D} / g_nom
               (the corrective command that exactly cancels the cue-triggered pulse when it
               reaches the plant; requires the true pulse component; development training only)
  S2 observed  t2_j = -dhat_{j+D} / g_nom,
               dhat_i = z_i - g_nom * u_a[i],  z_i = (y_obs[i+1] - a y_obs[i]) / (1 - a)
               With the nominal model exact this equals d_i + (n_{i+1} - a n_i)/(1 - a): the WHOLE
               disturbance (unpredictable base part included) plus amplified sensor noise. It is
               observable at sample j + D + 1 from the learner's own commands and observations.
Online learners receive the label for features j at sample j + D + 1 in BOTH regimes, so the
regimes differ only in label quality.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

SIM = Path(__file__).resolve().parents[2]
G12 = Path(__file__).resolve().parents[1]
for p in (SIM, SIM / "g11"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from rce_sim.config import load_config  # noqa: E402
from rce_sim.scenarios import make_episode  # noqa: E402

G11_D_TUNED = SIM / "g11" / "results" / "D" / "tuned_params.json"


def load(name="base.toml"):
    return load_config(G12 / "configs" / name)


def g11_d_tuned():
    with open(G11_D_TUNED) as fh:
        return json.load(fh)


def backbone_pid():
    """The common stable feedback backbone: the PID tuned for this benchmark in G1.1 (not re-tuned)."""
    return dict(g11_d_tuned()["pid"])


def episode(cfg, stage, split, idx, mods=None):
    """G1 scenario episode plus pulse component, ideal (S1) and observable (S2) targets."""
    ep = make_episode(stage, cfg, split, idx)
    base = make_episode("1_stationary", cfg, split, idx)
    if mods:
        ep = mods(ep, base, cfg)
    D = int(cfg["plant"]["delay_samples"])
    g = cfg["plant"]["g_nominal"]
    a = np.exp(-cfg["time"]["Ts"] / cfg["plant"]["tau_p"])
    K = len(ep["d"])
    dp = ep["d"] - base["d"]
    n = ep["obs_noise"]
    dhat = ep["d"].copy()
    dhat[:-1] += (n[1:] - a * n[:-1]) / (1 - a)
    t1, t2 = np.zeros(K), np.zeros(K)
    t1[: K - D] = -dp[D:] / g
    t2[: K - D] = -dhat[D:] / g
    valid = np.zeros(K, bool)
    valid[int(round(cfg["time"]["burn_in"] / cfg["time"]["Ts"])):K - D - 1] = True
    ep.update(dpulse=dp, dhat=dhat, t1=t1, t2=t2, label_valid=valid)
    return ep


def cue_gate(cue, cfg):
    """Observable event gate: open at sample j if some |c_i| > threshold for i in (j - W, j]."""
    th = cfg["g12"]["cue_gate_threshold"]
    W = int(round(cfg["g12"]["cue_gate_window"] / cfg["time"]["Ts"]))
    det = (np.abs(cue) > th).any(-1).astype(float)  # (..., K)
    c = np.cumsum(det, axis=-1)
    lag = np.concatenate([np.zeros(det.shape[:-1] + (W,)), c[..., :-W]], axis=-1)
    return (c - lag) > 0


class Standardizer:
    """Feature standardization from development statistics; appends a bias column."""

    def __init__(self, F_dev):
        X = F_dev.reshape(-1, F_dev.shape[-1]).astype(float)
        self.mu = X.mean(0)
        sd = X.std(0)
        self.sd = np.where(sd > 1e-9, sd, 1.0)

    def __call__(self, F):
        Z = (F - self.mu) / self.sd
        return np.concatenate([Z, np.ones(Z.shape[:-1] + (1,))], axis=-1).astype(np.float32)
