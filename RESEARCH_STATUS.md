# Research status and claim ledger

> **v0.2.0 checkpoint (2026-12-11, draft for review).** The first numerical programme (G1–G1G) is complete. This ledger
> is preserved as written, including the status column below, which still reflects the founding classification. The
> evidence-to-architecture matrix, with the v0.2.0 status categories (no entry is physically measured), is in
> [research/CLAIM_MATRIX.md](research/CLAIM_MATRIX.md). Module summaries: [research/FIRST_NUMERICAL_PROGRAMME.md](research/FIRST_NUMERICAL_PROGRAMME.md).
> Methodological issues: [research/AUDIT_REGISTER.md](research/AUDIT_REGISTER.md). Architecture:
> [architecture/v0.2.0.md](architecture/v0.2.0.md). The hardware experiment is called HW01 in v0.2.0 documents (directory
> `H01-selective-sensor-node`); it is unrelated to claim H01.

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

## Evidence ledger from the numerical models (added 2026-12-08)

This ledger does not change the status column above: all evidence comes from a digital toy model
([G1](simulations/results/README.md), [G1.1](simulations/g11/results/REPORT.md),
[G1.2](simulations/g12/results/REPORT.md), [G1A](simulations/g1a/results/REPORT.md), [G1B](simulations/g1b/results/REPORT.md), [G1C](simulations/g1c/results/REPORT.md), [G1D](simulations/g1d/results/REPORT.md), [G1E](simulations/g1e/results/REPORT.md), [G1F](simulations/g1f/results/REPORT.md), [G1G](simulations/g1g/results/REPORT.md)), not hardware, and no energy quantity has been measured or
estimated. Criterion IDs refer to the [G1.1](simulations/g11/PREREGISTRATION.md) and
[G1.2](simulations/g12/PREREGISTRATION.md) preregistrations.

**Negative evidence from G1** (for that specific implementation)

| Claim (as implemented) | Related | Evidence |
| --- | --- | --- |
| A fixed-W, assigned-timescale, three-reservoir network with one global online readout matches tuned conventional controllers on a toy disturbance-rejection task | H01 | Highest RMS on 10/13 held-out stages; never best |
| One-step-prediction residual cascade improves on parallel residual access | H01 | No-cascade ablation slightly better |
| Fixed sparse bypass / activity-dependent fatigue improve tracking | H01 | No measurable effect |
| Dither + instrumental-variable gain estimation enables in-episode recovery from polarity inversion for RCE | — | 0/20 recoveries; costs accuracy elsewhere |

**Not tested by G1 or G1.1**

H02 (local boundary feedback vs global reward), H03 (error-gated mixing), H04 (transfer), H05
(shadows), H06 (incorporation), H07 (scaling); learned timescale specialization; plasticity of
reservoir connectivity; non-reciprocal exploration; any physical substrate; every energy part of
H01–H07.

**Narrowed or supported by G1.1**

| Finding | Related | Criterion / status |
| --- | --- | --- |
| Reservoir states contain enough cue information to anticipate when the cue reaches medium/slow units (pulse-prediction R² 0.84–0.91); the deployed G1 states did not (0.24) | H01 | A-1 met for direct/bypass access; not met for G1 access |
| When feedback is provably too late, online-learned reservoir readouts barely use a valid cue (anticipation index ≤ 0.07 vs 0.51 for an adaptive controller); the same reservoir with an offline-fitted readout reaches 0.63 | H01 | D-1 not met for any reservoir arm; offline result exploratory |
| One-step predictive residual routing removes slowly accumulating information from downstream stages (−0.32 R²) but not a weak transient precursor | H01, failure register | B-1 met (slow drift only) |
| Gain-estimation noise accounts for about a quarter of RCE's stationary error; safety policies mitigate it but do not solve the polarity-detection trade-off for any controller | — | C-1 met for RCE; C-2 not met |
| Medium/slow regions are functionally almost unused by the G1-tuned readout (removal ≤ +2.7 % RMS); activation-gated recruitment works mechanically but saves little | H01 | E-2 met; E-1 not met |
| A surprise-gated bypass preserves open-loop cue information while transmitting on 9.5 % of samples | H01 | Descriptive (open loop only) |

**Negative evidence from G1.2** (representation, supervision and learning isolated; matched structure, access, supervision and exposure)

| Claim (as implemented) | Related | Evidence |
| --- | --- | --- |
| Recurrent physical-style reservoirs (G1 equations, linear or tanh) give independent representational utility over conventional causal feature banks for anticipatory feedforward | H01 | A-1 not met: thresholded raised-cosine bank pulse error 0.024 vs 0.063–0.068 (+157 % to +176 %), also with privileged supervision and 3× privileged re-tuning (exploratory); conventional bank learns faster and retains better on rare-event streams in every condition (B-2) |
| Reservoir noise robustness is a property of reservoir dynamics | H01 | Replicates vs linear banks (C-0 met), but is explained by an input-side static nonlinearity (tanh units without recurrence match; recurrence and fatigue ≈ 0) and is exceeded by a thresholded conventional bank (C-1, C-2) |
| A learned surprise predictor justifies its cost as a coupling gate | H01 | D-2 not met: same performance as a 4-operation threshold detector; all fixed gates open ≥ 99.9 % at cue noise 0.2 |
| Selective coupling into reservoir slow units has a reservoir-specific benefit | H01 | D-3: a raised-cosine bank fed by the identical gated stream is better in every condition (−3 % to −61 % pulse error) |

**Narrowed or supported by G1.2**

| Finding | Related | Criterion / status |
| --- | --- | --- |
| The G1.1 online/offline anticipation gap (0.03 vs 0.63) came from learning structure (integrated readout learning from its own error → separate feedforward branch learning from the closed-loop error) and algorithm (filtered-x → RLS), not from the supervision target | H02 (indirect) | A-5 descriptive; A-3 met for 6/6 (observable delayed target within 5 % of privileged) |
| Observable, delayed supervision suffices; RLS matches offline ridge for reservoirs and, on streams, for conventional banks; filtered-x/NLMS lag | — | A-3, A-4 [interp], B-1 met |
| Unlearning of a misleading cue vs retention across quiet periods is a trade-off set by forgetting, independent of representation | — | B-4, B-5 |
| Event-triggered transmission (threshold gate, ~8 % of samples) loses ≤ 10 % at low noise, but needs noise-adaptive thresholds; it works as well with a conventional bank | H01 | D-1 met in 2/12 cells; descriptive |

**Recommendation from G1.2 (preregistered rule):** for this problem class use the simpler
architecture — fixed feedback + conventional feature bank + RLS/ridge feedforward on an observable
target. The reservoir is not supported here; other reservoir designs were not tested.

*Addendum (recorded with G1A, results unchanged):* G1.2 criterion A-4 was scored "met for rcb, lres, nres"
under an interpretation that also counted learners trained on the privileged target. Under the stricter
observable-supervision reading it is met for lres and nres and **not met for rcb** (best observable
learner +27 % vs ridge). See [the addendum](simulations/g12/results/ADDENDUM_A4.md).

**Evidence from G1A** (substrate-agnostic: computational avoidance, selective retention and recruitment;
[report](simulations/g1a/results/REPORT.md), criteria in [the G1A preregistration](simulations/g1a/PREREGISTRATION.md))

| Finding | Related | Criterion / status |
| --- | --- | --- |
| A coincidence threshold + persistence detector matches learned multi-timescale detectors at a matched false-alarm rate with roughly 7–24× fewer downstream operations | H01 (narrowed to conventional components) | A-5 met |
| Event-triggered / conditionally recruited detection at matched quality cuts downstream work by only about a third and moves work to the sensor front end (comparators, baselines, continuous ADC for pre-trigger buffers) | H01, H05 | A-1 not met; A-2 relocation |
| Activation gates saturate as P(open) = 1 − q^N predicts; noise-normalized thresholds keep the duty cycle only by losing fixed-amplitude events; no threshold policy is selective and sensitive at SNR ≈ 2 | H01 | B-2, B-3 met; B-4 not met for normalization; A-3 fails in 4/6 noisy cells |
| A 60-value bounded event store matches a complete 18 000-value history for outcome prediction; fading traces are worse than explicit storage; self-assessed usefulness overstates audited retention | H01 | C-1 met; C-2; C-4 |
| Utility-sensitive recruitment did not beat a confidence-band rule or "never recruit" once its exploration and bookkeeping were charged; recruitment by error magnitude was worst | H02 (indirect), H03 | D-1 not met (0/4 prices); D-2 met |

No G1A result is a physical or energy result. The only benchtop question G1A motivates is whether a sensor-node
front end (comparator + persistence + send-on-delta) costs less than the downstream work it avoids; the break-even
ratios are in the report.

**Evidence from G1B** (distributed coordination across networks of 8–64 simple nodes; substrate-agnostic;
[report](simulations/g1b/results/REPORT.md), criteria in [the G1B preregistration](simulations/g1b/PREREGISTRATION.md))

| Finding | Related | Criterion / status |
| --- | --- | --- |
| Nodes can discover hidden long-range partner and context relations from local coincidence statistics alone (no labels, no global instructions), but after 8 development episodes they had found about half of them (60/128 pair links, context for 42/128 members) where a central directory found nearly all | H01 (organization), H07 | descriptive (C) |
| Locally adaptive topology does not beat fixed local processing, the fixed hierarchy, centralized event-triggered processing, continuous collection or a centrally planned directory once all transmissions are counted; it beats only conventional flooding (equal recall at 15 % of the traffic) | H01, H07 | B-1, B-2 not met |
| Recommended for this problem class: fixed 1-hop processing plus centrally planned long-range links (directory): macro recall 0.69 at 2.8 transmissions/block and 62 per correct detection at N = 32, lowest cost per correct detection at every size | H07 | B-3 |
| No task was coordination-limited under the best deployable scheme: central collection reached full-information recall on every event type; coordination limits appeared only for particular schemes, and ADAPT's deficit was missing links (data never arrived), not processing | H01 | A-2, A-3 |
| A slowly varying regional common mode makes a weak diffuse signal observation-limited (bound 1.00 → 0.006); no coordination scheme can recover it | — | A-1 under common_mode |
| Specialization followed sensor access, not interaction: provider roles moved with the hidden structure when it was re-drawn on the same network, and position explained almost nothing; the history-dependent part was incomplete discovery | H01 | C-1 not met (after a post-run analysis fix, disclosed), C-2 met |
| ADAPT was not more robust in any of 12 failure conditions and did not reorganize better than the directory after node removal; its event-triggered traffic grew 4.2× under a noise shift (others 2.2–2.6×) | H07 | E-2, C-4, E-4 |
| Requesting a new independent observation helps when re-processing does not (and vice versa), but with the bottleneck class hidden no deployable routing policy beat "decide or abstain on cheap evidence"; recruiting more processing by default was worse at every price | H02 (indirect), H03 | D-1 met (construction), D-2 not met, D-3 met |
| Local decision-making keeps detections in time when the sink is unreachable or slow (partition: 0.63 detected locally vs 0.54 delivered for the directory); centralized schemes have no such fallback | H07 | E-5, descriptive |
| Headers, timestamps and channel identifiers were 70–83 % of all transmitted values | — | B-5 audit |

No G1B result is a physical or energy result. G1B motivates no benchtop test of adaptive topology; it supports
treating long-range coordination as a planning problem for conventional infrastructure (a directory or central
event-triggered processing) with local decisions kept at the nodes for availability.

**Evidence from G1C** (coupled phase oscillators as constraint solvers; non-reciprocal exploration W = S + a(t)A;
[report](simulations/g1c/results/REPORT.md), criteria in [the G1C preregistration](simulations/g1c/PREREGISTRATION.md))

| Finding | Related | Criterion / status |
| --- | --- | --- |
| Reciprocal oscillator dynamics are the gradient flow of the declared continuous objective (analytic fixed points, eigenvalues, relaxation gaps of frustrated triangles and odd rings, dissipation identity, numerical convergence all verified) | C01 | A met; B-1 met |
| A low continuous energy is weak evidence of a correct discrete solution: the XY relaxation goes 1–6 units below the true optimum and its energy correlates only 0.02–0.64 with the rounded discrete energy | C01 | A-6, descriptive |
| Every binary configuration is an equilibrium for any coupling; non-reciprocity moves a locked solution only by destabilizing it, and destabilizes optimal states more often than poor ones | non-reciprocal exploration | A-7 |
| Bounded non-reciprocal exploration (fixed, error-triggered, adaptive with hysteresis and dwell) does not beat reciprocal relaxation with restarts; its returned quality depends on a global best-so-far evaluation, while the physical end state gets worse (0.62 vs 0.81 optimal at n = 20) and found optima are lost in 20–37 % of runs | non-reciprocal exploration, H02 | B-2 not met; B-4 |
| Simulated annealing and multistart local search dominate every oscillator variant (visit-based time-to-solution 68–162× lower at n = 20; 0.97–1.00 vs 0.24–0.32 success at n = 64) | C01 (scope) | B-3 not met; E-3 |
| A local frustration trigger points at the right nodes (3× enrichment) but fires on ~0.1 % of node-time and changes nothing versus no exploration, a matched random trigger or a noise burst; a global trigger harms good configurations | H02, non-reciprocal exploration | C-2 not met; C-3 met; C-4 |
| Ordinary warm starts help re-optimization when ~5 % of constraints change (+0.20) and not at 20 % or for unrelated problems; keeping the physical state running adds nothing beyond a warm start | — | D-1 not met; D-2 |
| Frequency mismatch, coupling mismatch (unintended non-reciprocity) and drift degrade the oscillator physical state sharply; apparent robustness of the adaptive method is its digital best-so-far memory | C01 (feasibility) | E-2 |

No G1C result is a physical, speed or energy result. The recommended solver for this problem class is simulated
annealing (or local search); within oscillator dynamics, reciprocal relaxation, with restarts and rounding done by
a digital controller; for related problems, an ordinary warm start.

G1C erratum (2026-12-09): the rotation-aware rounding missed some partitions; corrected, only the SK n = 16 rounding
quality changed (0.84 → 0.91 optimal), no G1C verdict changed ([erratum](simulations/g1c/results/ERRATUM_round_xy.md)).

**Evidence from G1D** (cross-substrate transfer between RLC circuits and mass-spring-dampers; ten transfer
representations vs conventional identification; [report](simulations/g1d/results/REPORT.md), criteria in
[the G1D preregistration](simulations/g1d/PREREGISTRATION.md))

| Finding | Related | Criterion / status |
| --- | --- | --- |
| After nondimensionalization the two substrates correspond exactly (error 5 × 10⁻¹⁴) with time map Φ_B(αt), α = ω₀ᴬ/ω₀ᴮ; the correspondence is learnable from data for compatible systems and correctly absent for first-order, van der Pol and overdamped targets | task equivalence | A-1, A-3 met |
| Raw or normalized waveforms, standardized coefficients and impulse templates transfer poorly; templates and phase lags carry the measurement coordinate (charge vs velocity) with them | task equivalence | B-5, B-6 |
| One transmitted dimensionless value (ζ) halves the median 10-step error at 20 calibration samples (0.18 vs 0.35) and survives disconnection of the source, but does not reach the quality floor, does not lower the budget needed to reach it, and vanishes after 50 own samples | task equivalence | B-1 not met; B-2 met; B-3; C-2 met at K = 0 only |
| When the relation is not actually shared, transfer harms and more data does not repair it (hard constraint); soft-prior transfer recovers by 40 samples | — | B-4, C-5 |
| A driven (synchronized) recipient tracks only roughly while connected and keeps nothing after disconnection | — | C-1 not met |
| A local validation check (after a bug fix) catches 77 % of harmful transfers but rejects 23 % of good ones; an on-board library of 8 normalized models is safer under mismatch and worse when the relation is shared | — | E-3 not met; D-4 |

No G1D result is a physical or energy result. The recommended method for this problem class is conventional system
identification; transmitting a dimensionless invariant is justified only when it is shared by construction.

**Evidence from G1E** (composition of independently acquired relationships among oscillatory modes; nine composition
methods, eight interaction-discovery policies; [report](simulations/g1e/results/REPORT.md), criteria in
[the G1E preregistration](simulations/g1e/PREREGISTRATION.md))

| Finding | Related | Criterion / status |
| --- | --- | --- |
| Mixing products, collisions and identifiability behave exactly as derived; a rank-one interaction law is identifiable from a pair curriculum only if the training graph has an odd cycle | — | A-1 to A-4 met |
| A compositional model with shared interaction parameters (9–17 values) predicts combinations never seen together at noise level (0.05 vs 0.36 additive); per-pair, polynomial, random-feature and MLP models reproduce familiar combinations but not unfamiliar ones | composition | B-2, B-3, E-3 met |
| Physical-style square-law mixing adds no utility: its plain-superposition mixer equals a uniform-rule prior (ties when the rule is uniform), and random couplings make unfamiliar combinations worse than not interacting (0.57 vs 0.36) | composition | P-1 not met |
| Generating new products when residual error persists (the original proposal) fails from 8 modes on; one physical mixer creates all products cheaply but separating them by frequency fails (band collisions) at about 2–3× the modeled operations of sparse selection, which finds the true interactions up to 32 modes | discovery | D-2, D-3 met (against the mechanism) |
| Composite capability persists only in stored parameters: fading traces lose it, a synchronized recipient never has it; conflicting contexts need explicit separation; a reversed interaction is not unlearned within 8 scenes by any arm tested | retention | C-1, C-2, C-6 met; C-7 |
| Inherited relations used as revisable priors repair a wrong inheritance (0.21 → 0.04); choosing a law by validation on familiar combinations picks one that does not generalize; an unfamiliar interaction rule defeats every method | composition | E-2, E-4 met; E-6 |

No G1E result is a physical or energy result, and none is evidence of abstraction or concept formation. The recommended
methods are conventional: shared-parameter compositional models with an identifiability check, sparse selection for
discovery, and revisable inheritance.

**Evidence from G1F** (evaluating alternative interventions with identified models and a decoupled physical-style
shadow; linear and double-well environments with exact causal ground truth;
[report](simulations/g1f/results/REPORT.md), criteria in [the G1F preregistration](simulations/g1f/PREREGISTRATION.md))

| Finding | Related | Criterion / status |
| --- | --- | --- |
| Interventional and individual-counterfactual outcomes are defined exactly; passive data carry no information about the intervention law, confounded operating data bias it (233 %), randomized probes identify it (4 %) | intervention | A-1 to A-3 met |
| Rolling out an identified model and comparing actions captures 93–97 % of the available improvement and cuts regret 5–9× against a reactive policy, although passive forecasts are poor | intervention | B-2, B-7, B-8 |
| A decoupled physical-style shadow is never better than the same model run conventionally (ties in the linear case, slightly worse in the double well because of the sampled-to-continuous representation change) | shadow | B-1 not met; B-4 |
| No deployable trigger (event, confidence band, residual, value of computation, fixed) keeps always-on quality at a 25 % budget; residual triggers equal random; perfect activation knowledge would need 18–22 % | activation | B-5, C-2, C-3; F-2 not met |
| On-demand state estimation equals continuous synchronization; a surrogate evolved autonomously is stale within one decision interval; time compression is exact only if every device element rescales | decoupling | D-1, D-2 met |
| Residual monitors cannot see causal mismatch between contexts with identical passive behaviour; recursive re-identification recovers from an actuator reversal; a small probe beats guessing but abstaining was better | reconciliation | E-1, E-3 met; E-2, E-4 not met |

No G1F result is a physical, energy or speed result, and none is evidence of imagination or reasoning. Recommended:
conventional identified models (or the analytic rule they imply) evaluated on demand for every decision, randomized
excitation to identify the intervention law, recursive re-identification for drift, and abstention when the causal
structure is ambiguous.

G1F audit (2026-12-10): the preregistered non-finite handling was implemented for Experiment D's PERIODIC variant and
reproduced with the original seeds — 14 explicit failures, identical numbers, no verdict change
([erratum](simulations/g1f/results/ERRATUM_nonfinite.md)).

**Evidence from G1G** (borrowing an existing passive structure — transmission line, thermal RC ladder, structural
resonator — for delay, half-order integration and bandpass tasks; [report](simulations/g1g/results/REPORT.md), criteria in
[the G1G preregistration](simulations/g1g/PREREGISTRATION.md))

| Finding | Related | Criterion / status |
| --- | --- | --- |
| The structures perform the claimed transformations (delay within one sample; the unloaded ladder integrates to half order within 2 %), but driving and sensing them costs power, impairs their primary function, loads them (a sensor changes the ladder's response by 70 %) and leaves state that takes thousands of samples to release | incorporation | A-1 to A-4 met |
| Calibrated borrowing cuts internal storage 8× for the delay (at 5–10× the operations) and narrowly undercuts the best reduced-order internal half-integrator (10 vs 16 ops, 7 vs 8 values, 3× less accurate); a datasheet decoder fails every task; a resonator is no substitute for a biquad | incorporation | B-1 met (narrowly), B-2, B-4 met |
| An internally constructed copy of the same physics achieves the same internal savings; the external structure's advantage is only that its elements already exist | incorporation | B-3 |
| Drift needs verification and recalibration; intermittent or shared access needs a warm internal fallback that restores (or exceeds) the internal storage; simultaneous sharing destroys every user's output; the resonator cannot meet the floor within its admissible impairment | incorporation | C-2, C-3, D-1, D-2 met |
| Never borrowing is the best deployable policy in 30/36 economic cells; cost-aware selection is the only policy never worse than it; one calibration takes 4–486 executions to pay back depending on prices | selection | E-1, E-2 |
| Over sampled prices, borrowing is cheapest in about a fifth of price space if the structure counts as free, and in 0–3 % if its elements are counted | accounting | F |

No G1G result is an energy, speed or free-computation result. Recommended: internal computation (reduced order where it
meets the floor) by default; borrow only where stored values are expensive relative to actuation, observation and
impairment, with exclusive, long-lived, verifiable access and an affordable fallback.

## Hardware experiment H01 (added 2026-12-08) — design only

A design package for the benchtop test G1A motivated is in
[experiments/hardware/H01-selective-sensor-node/](experiments/hardware/H01-selective-sensor-node/README.md):
three arms (continuous digital sampling; competent event-driven MCU sensing; analog comparator +
persistence front end with event-triggered ADC), send-on-delta as a separately measured option, a
pre-trigger information study, complete-system energy accounting and a quality gate that must pass
before energy is interpreted. **Nothing has been built or measured.** Its simulations (idealized
circuit models) and datasheet estimates are kept apart from measurements and change no status in the
table above, including C02. The hardware experiment ID H01 is unrelated to claim H01.
A pre-construction audit on 2026-12-09 corrected the event scoring (one-to-one matching), separated
the matched-rule and best-system questions, added an information gate, made energy verdicts mutually
exclusive, re-based the sample size on the preregistered boundary, clustered uncertainty by schedule
and made node clock alignment independent of radio arrivals
([audit log](experiments/hardware/H01-selective-sensor-node/docs/AUDIT_2026-12-09.md)). Still design only.

## Claims explicitly rejected

Reality is not free RAM. Passive forgetting does not violate thermodynamics. Topological features are not universally error-proof. Non-reciprocity does not guarantee escape from local minima (in G1C it did not help at all, and destabilized optimal locked states more often than poor ones). Resonance is not semantic understanding. Synchronization is not retained transfer, and a shared dimensionless invariant is not a transferable capability by itself (G1D). Nonlinear mixing is not composition, and generating new combinations on persistent residual error is not discovery (G1E). A shadow that generates plausible trajectories is not thereby a better decision-maker, and an autonomously evolving model is not a simulation of the environment (G1F). Environmental dynamics are not free computation: borrowing them moves cost into actuation, observation, calibration, impairment and fallback (G1G). Critical slowing down is not a universal precursor. Closed-loop regulation and prediction remain within control theory. Verification is not universally cheaper than search. The world does not execute our hypothetical interventions for free. A new physical representation does not imply consciousness.

## What would weaken the central thesis?

If the best event-driven digital or conventional analog/adaptive system consistently dominates matched tasks after full accounting, reduce the scope to a narrower kernel or abandon that implementation. If local mechanisms only work with expensive global optimization, report that dependence. If scaling increases communication costs faster than useful capacity, do not claim an infrastructure-level benefit. A failure on one implementation does not logically refute all physical computation, but it does constrain the architecture's practical domain.

See [selected references](research/references.md). This is not an exhaustive literature review or novelty/patent assessment.
