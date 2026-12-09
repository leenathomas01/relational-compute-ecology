"""Source/recipient realizations. Each pair: different substrates (electrical vs mechanical), different SI scales,
observation coordinates, time constants, sample rates, noise. Conditions:
  shared    recipient zeta = source zeta x (1 + N(0, 0.02))   (the relation is shared)
  mismatch  recipient zeta independent, |zeta_B - zeta_A| >= 0.1 (negative-transfer condition)
Seeds: SeedSequence(base_seed, spawn_key=(split, condition, index, component)).
"""

from __future__ import annotations

import numpy as np

from .systems import bandlimited, make, simulate

SPLIT = {"tune": 1, "eval": 2, "test": 9, "evalC": 3, "evalE": 4}
CONDS = {"shared": 0, "mismatch": 1}
POS = {"charge", "cap_voltage", "position", "spring_force"}


def rng(cfg, split, cond, idx, comp=0):
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=(SPLIT[split], CONDS.get(cond, 7), idx, comp)))


def make_pair(cfg, split, cond, idx):
    r = rng(cfg, split, cond, idx)
    kA = r.choice(["elec", "mech"])
    kB = "mech" if kA == "elec" else "elec"
    zA = r.uniform(0.05, 0.4)
    if cond == "mismatch":
        while True:
            zB = r.uniform(0.05, 0.6)
            if abs(zB - zA) >= 0.1:
                break
    else:
        zB = zA * (1 + 0.02 * r.standard_normal())
    A = make(r, kA, zA, noise=cfg["source"]["noise"])
    B = make(r, kB, zB, noise=r.uniform(*cfg["recipient"]["noise"]))
    return A, B


def coord_type(sub):
    return "position" if sub.coord in POS else "velocity"


def recipient_data(cfg, B, split, cond, idx, N_cal_max):
    """Calibration (nested prefixes are used for smaller budgets) and held-out test data."""
    r = rng(cfg, split, cond, idx, 1)
    uc = bandlimited(r, N_cal_max, B.dt, 2 * B.omega0)          # calibration starts from rest (known initial state)
    _, yc_clean, _ = simulate(B, uc, noise=False)
    scale = np.std(yc_clean)
    yc, _, _ = simulate(B, uc, rng=r, y_scale=scale)
    ut = bandlimited(r, cfg["task"]["test_len"], B.dt, 2 * B.omega0)
    yt, yt_clean, _ = simulate(B, ut, rng=r, y_scale=scale)
    return (yc, uc), (yt, yt_clean, ut), scale
