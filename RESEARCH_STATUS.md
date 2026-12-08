# Research status and claim ledger

As of 2026-12-08: conceptual checkpoint only. No RCE hardware, empirical energy benchmark, validated simulations or proof of universal computation are presented. The following statuses apply to the proposed architecture, not to the entire underlying scientific field.

| ID | Claim | Status | How to challenge |
| --- | --- | --- | --- |
| C01 | Physical dynamics can implement useful computational transformations | Established in particular systems | Literature and task-specific implementation |
| C02 | Direct sensor coupling can avoid some digitization and transport | Established mechanism; savings conditional | Compare complete energy with event-driven MCU |
| H01 | A multiscale residual mesh improves useful specialization and energy | Hypothesis | E01, matched arms, bypass/adaptation ablation |
| H02 | Local boundary feedback replaces frequent global reward for selected control tasks | Hypothesis | Remove supervisor, measure independent outcome and stability |
| H03 | Error-gated nonlinear mixing supports reusable novel composite behavior | Hypothesis | E01 stage 7; compare modular nonlinear controller |
| H04 | Calibrated relational observables enable cross-substrate skill transfer | Hypothesis | E02 disconnection and held-out inputs |
| H05 | Selectively triggered physical shadows improve predictive action per joule | Hypothesis | E03, include false alarms and initialization |
| H06 | Authorized environmental incorporation reduces total task cost | Hypothesis | E04; account external resource burden |
| H07 | Integrated ecology reduces selected centralized workloads at system scale | Speculative extrapolation | Workload inventory, scaling and reliability study after measured kernels |

## G1 numerical model (added 2026-12-08)

A first reproducible digital toy model of the minimal three-timescale outline is implemented and executed in [simulations/](simulations/README.md) (equations and corrections to the outline in [simulations/docs/MODEL.md](simulations/docs/MODEL.md); results in [simulations/results/](simulations/results/README.md)). In that model the RCE controller did not outperform matched comparators: a tuned fixed PID had the lowest tracking error on 10 of 13 held-out stages, an adaptive/predictive controller used the predictive cue while RCE did not, and the residual cascade, bypass and fatigue showed no measurable benefit in ablations. This is evidence about one simulated implementation, not a hardware result, and it does not change the status of H01–H07; it narrows which mechanisms are worth building next. No energy was estimated.

## Claims explicitly rejected

Reality is not free RAM. Passive forgetting does not violate thermodynamics. Topological features are not universally error-proof. Non-reciprocity does not guarantee escape from local minima. Resonance is not semantic understanding. Critical slowing down is not a universal precursor. Closed-loop regulation and prediction remain within control theory. Verification is not universally cheaper than search. The world does not execute our hypothetical interventions for free. A new physical representation does not imply consciousness.

## What would weaken the central thesis?

If the best event-driven digital or conventional analog/adaptive system consistently dominates matched tasks after full accounting, reduce the scope to a narrower kernel or abandon that implementation. If local mechanisms only work with expensive global optimization, report that dependence. If scaling increases communication costs faster than useful capacity, do not claim an infrastructure-level benefit. A failure on one implementation does not logically refute all physical computation, but it does constrain the architecture's practical domain.

See [selected references](research/references.md). This is not an exhaustive literature review or novelty/patent assessment.
