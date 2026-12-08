"""Configuration loading, validation and parameter-space handling."""

from __future__ import annotations

import copy
import hashlib
import json
import tomllib
from pathlib import Path

import numpy as np


def deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, val in override.items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], val)
        else:
            out[key] = copy.deepcopy(val)
    return out


def load_config(path: str | Path) -> dict:
    """Load a TOML config. A top-level ``inherit = "file.toml"`` merges onto a base."""
    path = Path(path)
    with open(path, "rb") as fh:
        cfg = tomllib.load(fh)
    if "inherit" in cfg:
        base = load_config(path.parent / cfg.pop("inherit"))
        cfg = deep_merge(base, cfg)
    validate(cfg)
    return cfg


def config_hash(cfg: dict) -> str:
    blob = json.dumps(cfg, sort_keys=True, default=str).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


def validate(cfg: dict) -> None:
    t = cfg["time"]
    p = cfg["plant"]
    assert t["Ts"] > 0 and t["duration"] > t["burn_in"] >= 0
    assert int(t["substeps"]) >= 1
    assert p["tau_p"] > 0 and p["u_max"] > 0
    assert int(p["delay_samples"]) == p["delay_samples"] >= 0, "delay must be an integer number of samples"
    r = cfg["reservoir"]
    assert len(r["n_units"]) == 3 == len(r["tau_ranges"]), "exactly three reservoirs"
    lows = [lo for lo, _ in r["tau_ranges"]]
    highs = [hi for _, hi in r["tau_ranges"]]
    # Heterogeneous, ordered and non-overlapping intrinsic timescale bands.
    assert highs[0] < lows[1] and highs[1] < lows[2], "tau bands must satisfy fast < medium < slow"
    assert min(lows) > 0
    for arm, spec in cfg["arms"].items():
        for name, val in spec["params"].items():
            if isinstance(val, list):
                assert len(val) == 4 and val[3] in ("log", "lin"), f"{arm}.{name}: bad search spec"
                d, lo, hi, _ = val
                assert lo <= d <= hi, f"{arm}.{name}: default outside range"
                if val[3] == "log":
                    assert lo > 0
    assert cfg["tuning"]["n_candidates"] >= 1


def tunable_names(cfg: dict, arm: str) -> list[str]:
    return [k for k, v in cfg["arms"][arm]["params"].items() if isinstance(v, list)]


def default_params(cfg: dict, arm: str) -> dict:
    out = {}
    for k, v in cfg["arms"][arm]["params"].items():
        out[k] = float(v[0]) if isinstance(v, list) else float(v)
    return out


def sample_candidates(cfg: dict, arm: str, n: int, seed: int) -> list[dict]:
    """Candidate 0 = defaults; others sampled uniformly (log or linear) in range."""
    rng = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(abs(hash_str(arm)) % (2**31),)))
    base = default_params(cfg, arm)
    cands = [dict(base)]
    for _ in range(n - 1):
        c = dict(base)
        for k, v in cfg["arms"][arm]["params"].items():
            if isinstance(v, list):
                _, lo, hi, scale = v
                if scale == "log":
                    c[k] = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
                else:
                    c[k] = float(rng.uniform(lo, hi))
        cands.append(c)
    return cands


def hash_str(s: str) -> int:
    """Deterministic (process-independent) string hash."""
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def stack_params(cands: list[dict]) -> dict:
    """List of scalar-param dicts -> dict of (B,) arrays."""
    keys = cands[0].keys()
    return {k: np.array([c[k] for c in cands], dtype=float) for k in keys}
