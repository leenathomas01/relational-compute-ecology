"""Shared helpers for G1B scripts."""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

G1B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1B))

from core.env import load  # noqa: E402,F401


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    keys = list(rows[0].keys())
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
            try:
                r[k] = float(v) if any(c in v for c in ".eE") or v.lstrip("-").isdigit() else v
            except (ValueError, AttributeError):
                pass
            if isinstance(r[k], float) and r[k].is_integer() and k in ("N", "dep", "ep", "T"):
                r[k] = int(r[k])
    return rows


def save_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=lambda o: float(o) if hasattr(o, "__float__") else str(o))


def load_json(path):
    with open(path) as f:
        return json.load(f)


def nproc():
    return max(1, min(int(os.environ.get("G1B_PROCS", os.cpu_count() or 1)), 8))
