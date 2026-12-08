import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from rce_sim.metrics import bootstrap_ci, recovery_time

ROOT = Path(__file__).resolve().parents[1]


def test_recovery_time_synthetic():
    Ts = 0.01
    mc = dict(recovery_window=0.5, recovery_hold=1.0, recovery_rel=1.5, recovery_abs=0.02)
    e = np.full(2000, 0.01)
    e[1000:1300] = 0.5  # 3 s disturbance after event at sample 1000
    rt = recovery_time(e, Ts, 1000, 0.01, mc)
    assert 2.9 <= rt <= 3.1
    e2 = e.copy()
    e2[1000:] = 0.5
    assert np.isnan(recovery_time(e2, Ts, 1000, 0.01, mc))
    assert recovery_time(np.full(2000, 0.01), Ts, 1000, 0.01, mc) == 0.0


def test_bootstrap_ci_contains_mean():
    x = np.random.default_rng(0).normal(1.0, 0.1, 50)
    lo, hi = bootstrap_ci(x)
    assert lo < x.mean() < hi


def test_smoke_pipeline_end_to_end(tmp_path):
    """Runs the full protocol on the smoke config and checks the outputs."""
    out = tmp_path / "res"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_experiment.py"), "--config",
                        str(ROOT / "configs" / "smoke.toml"), "--out", str(out)], capture_output=True, text=True,
                       cwd=ROOT)
    assert r.returncode == 0, r.stderr
    for f in ("episodes.csv", "summary.csv", "summary.md", "tuning.csv", "manifest.json", "tuned_params.json",
              "traces_seed0.npz"):
        assert (out / f).exists(), f
    man = json.loads((out / "manifest.json").read_text())
    assert man["eval_seeds_per_stage"] == 2
    lines = (out / "episodes.csv").read_text().strip().splitlines()
    n_arms = 4 + 6
    assert len(lines) - 1 == n_arms * 5 * 2
    md = (out / "summary.md").read_text()
    assert "not energy" in md.lower() or "no quantity below is energy" in md.lower()
