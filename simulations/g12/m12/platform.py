"""Feature preparation, closed-loop evaluation of feedforward branches, and online closed-loop
(filtered-x) training on the common PID backbone."""

from __future__ import annotations

import numpy as np

from rce_sim.scenarios import stack
from rce_sim.simulate import simulate

from .common import Standardizer, cue_gate
from .control import PIDFF, PIDFX
from .features import features
from .metrics import episode_metrics


def feats_for(kind, hp, eps, cfg, net=None, chunk=40):
    """Features for a list of episodes (cue only), float32 (E, K, F)."""
    out = []
    for i in range(0, len(eps), chunk):
        c = np.stack([e["cue"] for e in eps[i:i + chunk]])
        out.append(features(kind, c, hp, cfg, net)[0])
    return np.concatenate(out)


class RepInstance:
    """One representation instance (kind, hyperparameters, network realization) with standardized
    features for the development, validation and evaluation episode sets."""

    def __init__(self, kind, hp, net_seed, net, sets, cfg):
        self.kind, self.hp, self.net_seed = kind, hp, net_seed
        raw = {k: feats_for(kind, hp, eps, cfg, net) for k, eps in sets.items()}
        self.std = Standardizer(raw["dev"])
        self.Phi = {k: self.std(v) for k, v in raw.items()}

    @property
    def name(self):
        return self.kind if self.net_seed is None else f"{self.kind}@{self.net_seed}"


def eval_ff(cfg, pid, eps, ff_sets, chunk_eps=None):
    """Closed-loop evaluation of many feedforward sequences on the same evaluation episodes.

    ff_sets: dict key -> (E, K) feedforward arrays aligned with ``eps``. Every key gets the same
    episodes (stages x seeds, incl. the matched 1_stationary episodes). Returns metric rows."""
    keys = list(ff_sets)
    E = len(eps)
    rows = []
    batch1 = stack(eps)
    per = max(1, (chunk_eps or 3000) // E)
    for i in range(0, len(keys), per):
        ks = keys[i:i + per]
        ff = np.concatenate([ff_sets[k] for k in ks])
        bt = stack(eps * len(ks))
        rec = simulate(PIDFF(len(ff), cfg, pid, ff), bt, cfg, "eval")
        rows += _rows(cfg, rec, bt, eps, ks)
    return rows


def _rows(cfg, rec, bt, eps, ks):
    t = bt["t"]
    E = len(eps)
    out = []
    for ki, key in enumerate(ks):
        e_all = rec["ref"][ki * E:(ki + 1) * E] - rec["y"][ki * E:(ki + 1) * E]
        u_all = rec["u_a"][ki * E:(ki + 1) * E]
        stat = {ep["idx"]: j for j, ep in enumerate(eps) if ep["stage"] == "1_stationary"}
        for j, ep in enumerate(eps):
            # without a matched stationary episode (validation sets) only rms/effort are meaningful
            e_stat = e_all[stat[ep["idx"]]] if ep["idx"] in stat else np.zeros_like(e_all[j])
            m = episode_metrics(t, e_all[j], e_stat, u_all[j], ep["events"], cfg, ep["stage"])
            out.append({"key": key, "stage": ep["stage"], "seed": ep["idx"], **m})
    return out


def rows_from_rec(cfg, rec, bt, eps, key):
    return _rows(cfg, rec, bt, eps, [key])


def train_fx(cfg, pid, Phi_dev_list, cue_dev_list, eps_dev, lp_list, mode, gate):
    """Closed-loop online training on the development episodes (sequential), batched over
    configurations. Phi_dev_list[c]: (E, K, F) for configuration c; lp_list[c]: learner params.
    Returns final weights (C, F)."""
    C = len(lp_list)
    F = Phi_dev_list[0].shape[2]
    w = np.zeros((C, F))
    mu = np.array([lp["mu"] for lp in lp_list])
    lp0 = dict(lp_list[0])
    for ei, ep in enumerate(eps_dev):
        Phi = np.stack([P[ei] for P in Phi_dev_list])
        g = np.repeat(cue_gate(ep["cue"][None], cfg), C, axis=0) if gate == "cue" else None
        lp = {**lp0, "mu": mu, "gate": gate if gate != "none" else "none"}
        ctrl = PIDFX(C, cfg, pid, Phi, mode=mode, gate=g, lp=lp)
        ctrl.w = w.copy()
        simulate(ctrl, stack([ep] * C), cfg, "dev")
        w = ctrl.w.copy()
    return w
