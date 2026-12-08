"""Experiment protocol: tuning -> development training -> held-out evaluation.

Protocol (frozen in code, parameters in the config):
1. Every tuned arm gets the same random-search budget (``tuning.n_candidates``).
   Candidate 0 is the designer default. For learning arms each candidate is
   first trained on the development curriculum, then scored on the tuning
   split. Objective: geometric mean of per-episode true-error RMS over the
   tuning episodes (each stage's *relative* performance counts equally, so a
   stage where every controller saturates cannot dominate the choice);
   candidates that violate a boundedness monitor or produce non-finite values
   score +inf.
2. The selected parameters are frozen. Each evaluated arm is trained once on
   the development curriculum (learning arms only) and that learned state is
   copied into every evaluation episode.
3. Evaluation uses disjoint seeds (split "eval") and additional stage types
   never used for tuning (3_cue_shuffled, 3_no_cue, 5_disconnect,
   6_misleading_cue, 7a_additive, 7b_interaction).
4. Ablations reuse the tuned RCE parameters and change only the named flags.
"""

from __future__ import annotations

import time

import numpy as np

from .config import default_params, sample_candidates, stack_params
from .controllers import build_controller
from .metrics import episode_metrics
from .reservoir import Network
from .scenarios import make_episode, stack
from .simulate import simulate


def arm_kind(cfg: dict, arm: str) -> str:
    return cfg["arms"][arm]["kind"]


def dev_curriculum(cfg: dict) -> list[tuple[str, int]]:
    out = []
    idx = 0
    for _ in range(int(cfg["splits"]["dev_rounds"])):
        for st in cfg["splits"]["dev_curriculum"]:
            out.append((st, idx))
            idx += 1
    return out


def dev_train(ctrl, cfg: dict, m: int | None = None):
    """Sequential training on development episodes (learning on). The plant and
    transient controller state reset every episode; learned state persists."""
    if ctrl.kind == "pid":
        return ctrl
    for st, idx in dev_curriculum(cfg):
        ep = make_episode(st, cfg, "dev", idx)
        simulate(ctrl, stack([ep] * ctrl.B), cfg, "dev", m=m)
    return ctrl


def tune_arm(cfg: dict, arm: str, net: Network, log=print) -> tuple[dict, list[dict]]:
    kind = arm_kind(cfg, arm)
    n = int(cfg["tuning"]["n_candidates"])
    cands = sample_candidates(cfg, arm, n, cfg["meta"]["tuning_seed"])
    P = stack_params(cands)
    t0 = time.time()
    ctrl = build_controller(kind, n, cfg, P, net)
    dev_train(ctrl, cfg)
    stages = cfg["splits"]["tune_stages"]
    ns = int(cfg["splits"]["tune_seeds_per_stage"])
    eps = [make_episode(st, cfg, "tune", i) for st in stages for i in range(ns)]
    ne = len(eps)
    idx = np.repeat(np.arange(n), ne)
    rep = ctrl.take(idx)
    batch = stack(eps * n)
    rec = simulate(rep, batch, cfg, "eval")
    rows = []
    for c in range(n):
        rms, ok = [], True
        for j in range(ne):
            b = c * ne + j
            mt = episode_metrics(rec, b, batch["meta"][b], cfg)
            rms.append(mt["rms"])
            ok &= bool(mt["bounded"]) and np.isfinite(mt["rms"])
        obj = float(np.exp(np.mean(np.log(rms)))) if ok else float("inf")
        rows.append({"arm": arm, "candidate": c, "objective_geomean_rms": obj, "bounded_all": int(ok), **cands[c]})
    best = int(np.argmin([r["objective_geomean_rms"] for r in rows]))
    for r in rows:
        r["selected"] = int(r["candidate"] == best)
    log(f"  tuned {arm}: best candidate {best} objective {rows[best]['objective_geomean_rms']:.4f} "
        f"(default {rows[0]['objective_geomean_rms']:.4f}) in {time.time() - t0:.1f}s")
    return cands[best], rows


def eval_arm(cfg: dict, name: str, kind: str, params: dict, net: Network, stages: list[str], n_seeds: int,
             split: str = "eval", m: int | None = None, keep_rec: bool = False, trained=None):
    """Dev-train (unless ``trained`` is given) and evaluate on stages x seeds."""
    if trained is None:
        ctrl = build_controller(kind, 1, cfg, params, net)
        dev_train(ctrl, cfg, m=m)
    else:
        ctrl = trained
    eps = [make_episode(st, cfg, split, i) for st in stages for i in range(n_seeds)]
    rep = ctrl.take(np.zeros(len(eps), dtype=int))
    batch = stack(eps)
    rec = simulate(rep, batch, cfg, "eval", m=m)
    rows = []
    for b, ep in enumerate(eps):
        mt = episode_metrics(rec, b, batch["meta"][b], cfg)
        rows.append({"arm": name, "stage": ep["stage"], "seed_idx": ep["idx"], **mt})
    return rows, (rec, batch, ctrl) if keep_rec else (None, None, ctrl)


def arm_specs(cfg: dict, tuned: dict) -> list[tuple[str, str, dict]]:
    """(name, kind, params) for every evaluated arm, comparators first."""
    specs = [
        ("PID", "pid", tuned["pid"]),
        ("STATIC", "rce", tuned["static"]),
        ("ADAPT", "adaptive", tuned["adaptive"]),
        ("RCE", "rce", tuned["rce"]),
    ]
    for ab, over in cfg.get("ablations", {}).items():
        p = dict(tuned["rce"])
        p.update({k: float(v) for k, v in over.items()})
        specs.append((ab.upper(), "rce", p))
    return specs


def default_tuned(cfg: dict) -> dict:
    return {a: default_params(cfg, a) for a in ("pid", "static", "adaptive", "rce")}
