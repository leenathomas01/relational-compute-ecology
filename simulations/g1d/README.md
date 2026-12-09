# G1D — Relational representation and cross-substrate capability transfer

Can a task-relevant relationship learned in one dynamical substrate (an RLC circuit or a mass-spring-damper) be moved
to a substantially different one, so that the recipient keeps a useful predictive capability after the source is
disconnected — and does that need less information or calibration than conventional system identification or
model transfer?

Digital simulation only. All resources are modeled counts; no energy or hardware-speed claims; no functor is claimed.

* `PREREGISTRATION.md` — design, tuning budgets, primary comparisons, criteria, held-out splits (committed before runs).
* `docs/DESIGN.md` — substrates, normalization, methods, ledgers, guards.
* `core/` — substrates and simulation (`systems.py`), ARX/OE identification (`arx.py`), transfer methods and ledgers
  (`transfer.py`), pair generation (`pairs.py`), dimensional algebra (`dims.py`).
* `scripts/` — `run_a.py` (ground truth), `run_b.py` (what must be transferred), `run_c.py` (disconnect the teacher),
  `run_d.py` (economics), `run_e.py` (limits of correspondence), `criteria.py` (mechanical verdicts).
* `results/` — CSVs, `CRITERIA.md`, `REPORT.md`.

Reproduce (from `simulations/`; ≈ 1–2 h on 2 cores):

```
python3 -m pytest g1d/tests -q
python3 g1d/scripts/run_a.py --out g1d/results/A --pairs 20
python3 g1d/scripts/run_b.py --out g1d/results
python3 g1d/scripts/run_c.py --out g1d/results
python3 g1d/scripts/run_d.py --out g1d/results
python3 g1d/scripts/run_e.py --out g1d/results
python3 g1d/scripts/criteria.py --res g1d/results
```
`--quick` (B–E) runs a few pairs on the development `test` split. `G1D_PROCS` caps worker processes.

Erratum: the REJ validation check in `run_e.py` was inoperative in the preregistered run (empty validation windows);
see `results/ERRATUM_rej.md`. Reproduce the corrected Experiment E with
`python3 g1d/scripts/run_e.py --out g1d/results/rejfix` (copy `results/B/selected.json` to `results/rejfix/B/` first),
the preregistered one with `--superseded-rej`.
