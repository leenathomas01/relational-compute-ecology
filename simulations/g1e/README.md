# G1E — Relational composition and reusable computational capabilities

Can relationships acquired from single components be combined into useful capabilities on combinations never seen
together — and does physical-style interaction (square-law mixing of component signals) earn its cost against
conventional compositional models once identifying, selecting and retaining interactions is counted?

Digital simulation only. Operation and candidate counts are modeled; no energy, hardware-speed or concept-formation claim.

* `PREREGISTRATION.md` — design, budgets, floors, criteria and held-out seeds (committed before held-out runs).
* `docs/DESIGN.md` — world, methods, identifiability and ledgers.
* `core/` — `signals.py` (modes, relationships, rules, scenes), `worlds.py` (families, curricula, held-out
  combinations), `models.py` (composition methods incl. CMP and PMIX), `select.py` (interaction-discovery policies).
* `scripts/` — `run_a.py` (exact controls), `run_b.py` (compositional generalization), `run_c.py` (persistence),
  `run_d.py` (discovery tax), `run_e.py` (depth, limits, economics), `criteria.py` (mechanical verdicts).

Reproduce (from `simulations/`; ≈ 1 h on 2 cores):
```
python3 -m pytest g1e/tests -q
python3 g1e/scripts/run_a.py --out g1e/results/A
python3 g1e/scripts/run_b.py --out g1e/results
python3 g1e/scripts/run_c.py --out g1e/results      # needs B/selected.json
python3 g1e/scripts/run_d.py --out g1e/results
python3 g1e/scripts/run_e.py --out g1e/results      # needs B/selected.json
python3 g1e/scripts/criteria.py --res g1e/results
```
`--quick` runs a few worlds on the development split; `G1E_PROCS` caps worker processes.
