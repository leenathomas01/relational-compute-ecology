# G1A — computational avoidance, selective retention and utility-sensitive recruitment

Independent module. It does not use or modify the G1 reservoir family (`../rce_sim`, `../g11`,
`../g12`); RCE is treated as substrate-agnostic, so conventional filters, thresholds and digital
controllers are admissible components.

**Question.** What is the minimum observation, memory, communication and processing needed to keep a
specified capability under changing conditions?

* Protocol and falsification criteria: [`PREREGISTRATION.md`](PREREGISTRATION.md) (committed before
  held-out runs)
* Design notes and cost model: [`docs/DESIGN.md`](docs/DESIGN.md)
* Report: [`results/REPORT.md`](results/REPORT.md); verdicts: [`results/CRITERIA.md`](results/CRITERIA.md); frontiers: [`results/E/frontiers.md`](results/E/frontiers.md)

```
cd simulations
python -m pytest g1a/tests                   # requires numpy, scipy
python g1a/scripts/run_a.py --out g1a/results/A    # detection architectures
python g1a/scripts/run_b.py --out g1a/results/B    # gate saturation (analytic + policies)
python g1a/scripts/run_c.py --out g1a/results/C    # selective memory
python g1a/scripts/run_d.py --out g1a/results/D    # utility-sensitive recruitment
python g1a/scripts/run_e.py --root g1a/results     # frontiers and break-even conditions
python g1a/scripts/criteria.py                     # mechanical verdicts
python g1a/scripts/plot_g1a.py                     # figure (matplotlib)
```

`--quick` runs use only the `test` split (debugging). Every count in this module is a modeled
operation, message, value or storage count — never energy.

| file | contents |
| --- | --- |
| `core/env.py` | multi-channel environments (nuisances, rare events, precursors, slow accumulation, bursts, regimes, dropouts, objective schedule) |
| `core/arch_a.py` | seven detection architectures with resource ledgers |
| `core/gates.py` | analytic gate probabilities and gate/transmission policies |
| `core/memory.py` | changing-relevance memory stream, memory policies, association and RLS learners |
| `core/recruit.py` | item stream, cheap/specialist processors, recruitment policies |
| `core/ledger.py` | resource ledger and system boundary |
| `core/events.py`, `core/stats.py` | event matching, FROC, event AUC; episode bootstrap |
