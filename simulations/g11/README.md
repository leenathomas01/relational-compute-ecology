# G1.1 — mechanism isolation

A separate research module that diagnoses *why* the G1 model failed, by testing representation,
residual routing, boundary gain estimation, anticipation and computational recruitment one at a
time. It imports the frozen G1 package (`../rce_sim`) without modifying it; G1 code, configs and
results are unchanged.

| Path | Contents |
| --- | --- |
| [`PREREGISTRATION.md`](PREREGISTRATION.md) | G1 hypothesis audit; every comparison, criterion and tuning objective, frozen before held-out runs |
| [`docs/DESIGN.md`](docs/DESIGN.md) | Definitions and reasoning for each experiment |
| `mech/` | `common.py` (probes, open-loop reservoir, network variants), `exp_a.py` … `exp_e.py` |
| `scripts/run_a.py` … `run_e.py` | One executable script per experiment |
| `configs/` | `base.toml` (G1 parameters, new seeds), `d_benchmark.toml`, `e_rare.toml` |
| `tests/` | Causality, residual algebra, matched access, activation counts, boundedness, convergence |
| `results/` | [`REPORT.md`](results/REPORT.md) (scientific report), [`CRITERIA.md`](results/CRITERIA.md) (mechanical criterion verdicts), `A/` … `E/` outputs, `figures/` |

## Reproduce

From `simulations/` (Python ≥ 3.11, NumPy):

```bash
(cd g11 && python -m pytest)               # G1.1 tests
python g11/scripts/run_a.py --out g11/results/A
python g11/scripts/run_b.py --out g11/results/B
python g11/scripts/run_c.py --out g11/results/C
python g11/scripts/run_d.py --out g11/results/D
python g11/scripts/run_e.py --out g11/results/E
python g11/scripts/explore_d_offline_readout.py --out g11/results/D   # post-hoc exploratory
python g11/scripts/criteria.py --results g11/results
python g11/scripts/plot_g11.py --results g11/results                 # optional, matplotlib
```

Every script also has `--quick`, which runs a tiny version on the `test` split for debugging; quick
outputs are never reported. Nothing computed here is energy.
