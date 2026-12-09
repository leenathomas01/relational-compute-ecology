"""Shared helpers for G1F scripts."""

from __future__ import annotations

import csv
import json
import os
import sys
import tomllib
from pathlib import Path

G1F = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1F))


def load(name="base"):
    with open(G1F / "configs" / f"{name}.toml", "rb") as f:
        return tomllib.load(f)


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v) if isinstance(v, (dict, list, tuple)) else v) for k, v in r.items()})


def read_csv(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            if v == "":
                r[k] = float("nan")
                continue
            if v in ("True", "False"):
                r[k] = v == "True"
                continue
            try:
                r[k] = float(v)
                if r[k].is_integer() and k in ("n", "inst", "rep", "run", "seq", "step"):
                    r[k] = int(r[k])
            except (ValueError, TypeError):
                pass
    return rows


def save_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else (o.tolist() if hasattr(o, "tolist") else str(o)))


def load_json(path):
    with open(path) as f:
        return json.load(f)


def nproc():
    return max(1, min(int(os.environ.get("G1F_PROCS", os.cpu_count() or 1)), 8))


def boot(d, seed=0, B=2000):
    """Median of paired differences with a pair-bootstrap 95 % CI."""
    import numpy as np
    d = np.asarray([x for x in d if x == x and abs(x) != float("inf")], float)
    if len(d) == 0:
        return dict(n=0, median=float("nan"), lo=float("nan"), hi=float("nan"))
    r = np.random.default_rng(seed)
    bs = np.median(d[r.integers(0, len(d), (B, len(d)))], axis=1)
    return dict(n=int(len(d)), median=float(np.median(d)), lo=float(np.quantile(bs, 0.025)), hi=float(np.quantile(bs, 0.975)))
