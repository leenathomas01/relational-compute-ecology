# Simulation workbench

> **v0.2.0 checkpoint (2026-12-11).** The first numerical programme — G1 and the nine modules below — is complete.
> A single summary of all ten modules (questions, preregistration and results commits, comparators, outcomes, verdicts,
> errata and reproduction) is in [research/FIRST_NUMERICAL_PROGRAMME.md](../research/FIRST_NUMERICAL_PROGRAMME.md);
> known methodological issues are indexed in [research/AUDIT_REGISTER.md](../research/AUDIT_REGISTER.md). Each module
> keeps its own README with reproduction commands. Nothing in this directory is a physical or energy result.

**Status (2026-12-08): a first reproducible numerical model for gate G1 is implemented,
tested and executed.** It is a digital toy model of hypothetical dynamics. It contains no
physical performance data, it is not validated against hardware, and nothing it computes is
energy. Results — including the negative ones — are in [`results/`](results/README.md).

| Path | Contents |
| --- | --- |
| [`docs/MODEL.md`](docs/MODEL.md) | Equations actually integrated, protocol, metrics, corrections to the outline, unresolved assumptions |
| [`minimal-three-timescale-outline.md`](minimal-three-timescale-outline.md) | Original outline (unchanged; superseded where `docs/MODEL.md` lists a correction) |
| `rce_sim/` | Python package: plant, scenarios, reservoirs, controllers, simulation loop, metrics, tuning protocol, reports |
| `configs/default.toml` | Primary configuration (every parameter, search range and seed) |
| `configs/sensitivity_long_delay.toml` | Exploratory post-hoc sensitivity configuration (100 ms delay) |
| `configs/smoke.toml` | Small configuration for tests and quick checks (not research results) |
| `scripts/run_experiment.py` | Full protocol: tune → development training → held-out evaluation → report |
| `scripts/convergence_check.py` | Integration-step convergence study |
| `scripts/network_seed_sensitivity.py` | Re-evaluation of reservoir arms on other random network draws |
| `tests/` | Automated tests (pytest) |
| `results/` | Outputs of the commands below |
| [`g11/`](g11/README.md) | G1.1 mechanism-isolation module (representation, residual semantics, gain estimation, anticipation benchmark, recruitment); [report](g11/results/REPORT.md) |
| [`g12/`](g12/README.md) | G1.2: representation, supervision and learning isolated (matched comparison, rare-event credit assignment, noise-robustness mechanism, selective coupling); [report](g12/results/REPORT.md) |
| [`g1a/`](g1a/README.md) | G1A: computational avoidance, selective retention and utility-sensitive recruitment (substrate-agnostic; detection architectures with resource ledgers, gate-saturation theory, bounded memory, recruitment, frontiers); [report](g1a/results/REPORT.md) |
| [`g1b/`](g1b/README.md) | G1B: emergent coordination, information locality and adaptive computational topology (networks of 8–64 simple nodes; information map with analytical bounds, seven coordination architectures incl. locally adaptive links vs a central directory, specialization and removal, recruitment vs observation, scaling and failure); [report](g1b/results/REPORT.md) |
| [`g1c/`](g1c/README.md) | G1C: physical constraint solving, frustration and adaptive reciprocity (coupled phase oscillators with W = S + a(t)A on Ising / Max-Cut instances with exhaustively verified optima; analytic correctness, reciprocal vs non-reciprocal vs SA / local search, local vs global exploration, reuse, non-idealities and scaling); [report](g1c/results/REPORT.md) |
| [`g1d/`](g1d/README.md) | G1D: relational representation and cross-substrate capability transfer (RLC ↔ mass-spring-damper; exact and learned correspondence, ten transfer representations vs system identification, disconnection of the source, economics ledgers, limits of correspondence with detection); [report](g1d/results/REPORT.md) |
| [`g1e/`](g1e/README.md) | G1E: relational composition and reusable capabilities (oscillatory modes; exact mixing/identifiability controls, compositional generalization to held-out combinations, persistence, interaction-discovery tax, depth and economics); [report](g1e/results/REPORT.md) |
| [`g1f/`](g1f/README.md) | G1F: selective shadow dynamics, interventional forecasting and counterfactual exploration (exact causal ground truth, identification of intervention laws, reactive/analytic/model/shadow decision makers, activation policies, decoupling and time compression, stale models and reconciliation, resource ledgers); [report](g1f/results/REPORT.md) |
| [`g1g/`](g1g/README.md) | G1G: environmental incorporation and borrowed physical computation (transmission line, thermal RC ladder and resonator with primary functions; internal, constructed, borrowed and offloaded implementations; calibration, drift, access, release; contention; borrowing policies; priced ledgers and break-even); [report](g1g/results/REPORT.md) |

## Reproduce

Requires Python ≥ 3.11 and NumPy (`pip install -r requirements.txt`). From this directory:

```bash
python -m pytest                                                       # 32 tests, ~15 s
python scripts/run_experiment.py --config configs/default.toml --out results           # ~4 min on 1 core
python scripts/convergence_check.py --config configs/default.toml --tuned results/tuned_params.json --out results
python scripts/network_seed_sensitivity.py --config configs/default.toml --tuned results/tuned_params.json --out results
python scripts/run_experiment.py --config configs/sensitivity_long_delay.toml --out results/sensitivity_long_delay
```

Every exogenous signal is drawn from `numpy.random.SeedSequence(base_seed, spawn_key=(split,
episode, component))`; development, tuning and evaluation splits are disjoint by construction.
Runs are deterministic on a given platform (NumPy version and BLAS can change the last bits).

## What the model contains

* First-order plant with actuator saturation, configurable gain, polarity and transport delay,
  additive disturbance and observation noise; exogenous inputs zero-order-held on a 10 ms grid;
  RK4 integration with a documented number of substeps.
* Three 20-unit leaky-tanh reservoirs with fast (20–50 ms), medium (0.1–0.3 s) and slow
  (0.6–2 s) time constants, bounded row-L1 couplings, fatigue, residual propagation through
  local one-step predictive readouts, a switchable sparse raw-signal bypass, an eligibility-trace
  × signed-residual × relevance-gate learning rule, and a boundary gain/polarity estimator.
* Matched comparators: fixed PID with anti-windup; static reservoir with frozen readout; an
  adaptive/predictive controller (disturbance observer, multiple-forgetting RLS predictor with
  cue and cue-interaction features, gain-normalized PI, the same gain estimator). All arms see
  the same observations, cues, actuator limits and nominal plant knowledge, and get the same
  random-search tuning budget.
* 13 evaluation stages covering optical-benchmark challenges 1–7, including cue-shuffle and
  no-cue controls, actuator sign/gain/delay switches, reservoir disconnection, misleading cues,
  and held-out additive and interacting cue combinations.
* Separate reports of tracking error, peak deviation, recovery time, actuator effort,
  saturation, adaptation frequency and computational activity proxies.

## Original workbench notes

No physical performance data or validated simulation is included in this checkpoint. First implement a minimal, deterministic three-timescale dynamical model and test local adaptation, residual routing and mixing against fixed and adaptive controllers. Then add stochastic disturbance, reproducible seeds, parameter sweeps, integration-step convergence and explicit failure reporting. Keep model time and state units explicit. Simulated arithmetic counts, proxy losses and time steps are not measured joules.

A concrete starting specification is in [minimal-three-timescale-outline.md](minimal-three-timescale-outline.md). It defines the plant, three leaky reservoirs with residual routing, a three-factor adaptation rule, matched comparators, and the metrics needed to check stages 1–4 of the optical benchmark before any hardware is built.

Suggested initial modules: plant and disturbance generator; baseline controllers; reservoir dynamics; bounded adaptation and bypass; experiment harness; metrics and tests. Freeze comparator access and tuning budgets before evaluating a held-out challenge. A simple runnable energy-accounting helper may be useful but is not an implementation of RCE.
