# G1.2 — representation, supervision and learning, isolated

Separate module; does not modify G1 (`../rce_sim`) or G1.1 (`../g11`), whose code it imports
unchanged for the historical arms, the replication and the `max_abs_x` audit.

* Protocol and criteria: [`PREREGISTRATION.md`](PREREGISTRATION.md) (committed before held-out runs)
* Design notes: [`docs/DESIGN.md`](docs/DESIGN.md)
* Report: [`results/REPORT.md`](results/REPORT.md); mechanical verdicts: [`results/CRITERIA.md`](results/CRITERIA.md); exploratory analyses (post hoc, labelled): `results/exploratory/`

```
cd simulations
python -m pytest g12/tests                       # 31 tests
python g12/scripts/run_a.py --out g12/results/A  # A must run first (B and D use its selections)
python g12/scripts/run_b.py --a g12/results/A --out g12/results/B
python g12/scripts/run_c.py --out g12/results/C
python g12/scripts/run_d.py --a g12/results/A --out g12/results/D
python g12/scripts/criteria.py                   # mechanical verdicts
python g12/scripts/plot_g12.py                   # figure (matplotlib)
python g12/scripts/explore_a_stationary_rms.py   # exploratory
python g12/scripts/explore_a_tuning.py           # exploratory
```

`--quick` runs use only the `test` split and are for debugging.

Package `m12/`: `features` (12 representations, instrumented leaky network), `common` (episodes,
S1/S2 targets, cue gate), `learn` (ridge, batched NLMS/RLS with delayed labels), `control` (PID +
feedforward, PID + filtered-x with open/closed-loop eligibility), `platform` (batched evaluation),
`streams` (long learning streams and event metrics), `metrics` (episode metrics, hierarchical
bootstrap). No quantity in this module is energy.
