# G1F — Selective shadow dynamics, interventional forecasting and counterfactual exploration

Does building and evolving a model of alternative interventions — selectively, decoupled from the environment, possibly
as a physical-style "shadow" — improve decisions enough to earn its full cost, compared with reactive rules, analytic
rules, ordinary predictive models and event-triggered simulation?

Digital simulation only; all costs are modeled counts. No imagination, consciousness or reasoning is claimed.

* `PREREGISTRATION.md` — protocol, floors, criteria, held-out seeds (committed before held-out runs).
* `docs/DESIGN.md` — environments, causal ground truth, models, shadow, activation, ledgers.
* `core/` — `env.py` (environments, interventions, loss, ground truth), `models.py` (identification, EKF, rollouts,
  shadow), `decide.py` (deployable decision makers, triggers, safety filter), `analysis.py` (methods, metrics, ledger).
* `scripts/` — `run_a.py` … `run_e.py`, `criteria.py` (experiment F is computed in `criteria.py` from B's rows).

Reproduce (from `simulations/`; ≈ 1 h on 2 cores):
```
python3 -m pytest g1f/tests -q
python3 g1f/scripts/run_a.py --out g1f/results/A
python3 g1f/scripts/run_b.py --out g1f/results
python3 g1f/scripts/run_c.py --out g1f/results     # needs B/selected.json
python3 g1f/scripts/run_d.py --out g1f/results
python3 g1f/scripts/run_e.py --out g1f/results
python3 g1f/scripts/criteria.py --res g1f/results
```
`--quick` uses a few worlds on the development split; `G1F_PROCS` caps worker processes.
