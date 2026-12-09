# G1C — physical constraint solving, frustration and adaptive reciprocity

Independent module; G1–G1B are untouched. It tests a branch of the original architecture that earlier gates did
not: whether continuous physical-style dynamics (coupled phase oscillators) can directly resolve competing
constraints, and whether bounded **non-reciprocal** exploration, W(t) = S + a(t)A, contributes useful
optimization behaviour beyond reciprocal relaxation and competent conventional optimizers.

* Protocol and criteria: [`PREREGISTRATION.md`](PREREGISTRATION.md) (committed before held-out runs)
* Design notes: [`docs/DESIGN.md`](docs/DESIGN.md)
* Report: [`results/REPORT.md`](results/REPORT.md); verdicts: [`results/CRITERIA.md`](results/CRITERIA.md)

```
cd simulations
python -m pytest g1c/tests                       # requires numpy, scipy, numba
python g1c/scripts/run_a.py --out g1c/results/A  # correctness: analytic systems, relaxation gap, convergence
python g1c/scripts/run_b.py --out g1c/results    # tuning + reciprocity vs exploration vs SA / local search
python g1c/scripts/run_c.py --out g1c/results    # local vs global vs periodic vs random exploration
python g1c/scripts/run_d.py --out g1c/results    # reuse across related problems
python g1c/scripts/run_e.py --out g1c/results    # non-idealities and size scaling
python g1c/scripts/criteria.py --root g1c/results
```

`--quick` uses the `test` split only. `G1C_PROCS` sets worker processes. Every count is modeled (coupling
interactions, steps, evaluations, monitoring, decoding, switching, initialization, readout) — never energy, never
hardware time.

| file | contents |
| --- | --- |
| `core/problems.py` | Ising / Max-Cut encoding, instance families, exhaustive enumeration, decoding, continuous objective |
| `core/dynamics.py` | batched oscillator dynamics, reciprocal and non-reciprocal coupling, exploration controllers, accounting |
| `core/analytic.py` | Jacobians, analytic configurations, independent brute force |
| `core/discrete.py` | simulated annealing and multistart local search (numba) |
| `core/methods.py` | method registry, tuning grids, TTS |
