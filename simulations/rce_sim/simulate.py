"""Closed-loop sampled-data simulation loop (batched).

At each sample k:
  1. y_obs[k] = y(t_k) + n_k
  2. controller computes u_cmd[k] from (y_obs[k], ref[k], cue[k]) and its state
  3. the plant receives u_a = u_cmd[k - D_k] (zero before the episode start)
  4. plant and controller internal ODEs are integrated over [t_k, t_{k+1})
     with all inputs held, by classical RK4 with m substeps.
"""

from __future__ import annotations

import numpy as np

from .plant import advance_plant, sat


def simulate(ctrl, batch: dict, cfg: dict, phase: str, m: int | None = None) -> dict:
    Ts = cfg["time"]["Ts"]
    pl = cfg["plant"]
    m = int(cfg["time"]["substeps"] if m is None else m)
    B, K = batch["d"].shape
    if ctrl.B != B:
        raise ValueError(f"controller batch {ctrl.B} != episode batch {B}")
    rows = np.arange(B)
    y = np.full(B, float(pl["y0"]))
    U = np.zeros((B, K))
    rec = {n: np.zeros((B, K)) for n in ("y", "y_obs", "u_cmd", "u_unsat", "u_a")}
    ctrl.reset_episode()
    ctrl.set_phase(phase)
    diag_keys = None
    for k in range(K):
        y_obs = y + batch["obs_noise"][:, k]
        u, uu = ctrl.step(k, y_obs, batch["ref"][:, k], batch["cue"][:, k, :], batch["prbs"][:, k],
                          batch["disconnect"][:, k])
        U[:, k] = u
        kd = k - batch["D"][:, k]
        ua = np.where(kd >= 0, U[rows, np.maximum(kd, 0)], 0.0)
        drive = batch["g"][:, k] * sat(ua, pl["u_max"]) + batch["d"][:, k]
        rec["y"][:, k] = y
        rec["y_obs"][:, k] = y_obs
        rec["u_cmd"][:, k] = u
        rec["u_unsat"][:, k] = uu
        rec["u_a"][:, k] = ua
        dg = ctrl.diag()
        if diag_keys is None:
            diag_keys = list(dg)
            for n in diag_keys:
                rec["diag_" + n] = np.zeros((B, K))
        for n in diag_keys:
            rec["diag_" + n][:, k] = dg[n]
        y = advance_plant(y, drive, pl["tau_p"], Ts, m)
        ctrl.advance(Ts, m)
    rec["stats"] = ctrl.episode_stats()
    rec["finite"] = np.all(np.isfinite(rec["y"]), axis=1) & np.all(np.isfinite(rec["u_cmd"]), axis=1)
    rec["ref"] = batch["ref"]
    rec["g"] = batch["g"]
    rec["d"] = batch["d"]
    rec["t"] = batch["t"]
    return rec
