# G1B — emergent coordination, information locality and adaptive computational topology

Independent module. It does not use or modify G1, G1.1, G1.2 or G1A code or results. It reuses, as plain
conventional components, the G1A survivors: threshold + persistence detectors, send-on-delta links, bounded
tables and confidence-based escalation.

**Question.** Can a network of individually simple nodes discover useful coordination patterns, reduce
unnecessary communication and reorganize after disruption without a costly central coordinator — after
information access, communication and coordination costs are counted?

* Protocol and falsification criteria: [`PREREGISTRATION.md`](PREREGISTRATION.md) (committed before held-out runs)
* Design notes: [`docs/DESIGN.md`](docs/DESIGN.md)
* Report: [`results/REPORT.md`](results/REPORT.md); verdicts: [`results/CRITERIA.md`](results/CRITERIA.md); exploratory: [`results/exploratory/`](results/exploratory/README.md)

```
cd simulations
python -m pytest g1b/tests                            # requires numpy, scipy
python g1b/scripts/run_tune.py --out g1b/results/tune # settings + thresholds (tune deployments)
python g1b/scripts/run_ab.py   --out g1b/results      # A information map + B architectures, N = 8..64
python g1b/scripts/run_c.py    --out g1b/results/C    # specialization, ablation, removal
python g1b/scripts/run_d.py    --out g1b/results/D    # recruitment vs observation
python g1b/scripts/run_e.py    --out g1b/results/E    # scaling and failure conditions
python g1b/scripts/criteria.py                        # mechanical verdicts (committed with the preregistration)
python g1b/scripts/bounds_conditions.py               # A-1 bounds under correlated / common-mode noise (added post run)
python g1b/scripts/plot_g1b.py                        # figure (matplotlib)
python g1b/scripts/explore_adapt_burnin.py            # exploratory: ADAPT/CDIR vs development length
```

`--quick` runs use only the `test` split (debugging). `G1B_PROCS` sets the number of worker processes.
Every count is a modeled transmission, value, operation or stored value — never energy.

| file | contents |
| --- | --- |
| `core/graph.py` | topologies, hop distances, shortest-path routing, clusters |
| `core/env.py` | deployments (network + hidden structure) and episodes (noise, nuisances, decoys, dropouts, six event types, failure conditions) |
| `core/signals.py` | node front end: transient stream, exceedances, send-on-delta level, context state |
| `core/structure.py` | unsupervised co-activation structure learning within a unit's view |
| `core/adapt.py` | ADAPT (local link discovery) and CDIR (central directory) |
| `core/arch.py` | architectures, references, delivery model, score definitions, ledgers |
| `core/metrics.py`, `core/run.py`, `core/cell.py` | alarms, matching, thresholds, evaluation rows |
| `core/bounds.py` | analytical detectability bounds |
| `core/decide.py` | Experiment D decision simulator and policies |
| `core/ledger.py`, `core/stats.py` | resource ledger; deployment bootstrap |
