# The first numerical research programme (G1 – G1G)

Consolidated 2026-12-11 for the v0.2.0 checkpoint. This document summarizes ten numerical modules so that a reader
does not need to open each one. It adds no new results: every number below is copied from the module's committed
report, criteria file or erratum, which remain the authoritative sources. No held-out run was performed for this
consolidation.

**What this programme is.** Ten digital simulation studies. Each asked whether a mechanism from the founding
proposal (or a substrate-agnostic version of its purpose) earns its cost against a competent conventional comparator.
From G1.1 on, each study froze its protocol, code, criteria and fresh held-out seeds in a preregistration commit
before any held-out run, and scored its verdicts mechanically.

**What it is not.** Nothing here is a physical measurement, an energy figure or a hardware speed. Operation counts,
stored values, transmissions, coupling interactions, integration steps and price-space samples are modeled counts
inside a simulation. A negative result applies to the implementation that was tested, not to a research field.

**No aggregate score.** The modules use different tasks, metrics and quality floors (tracking RMS, anticipation index,
recall at a matched false-alarm rate, AUC, NRMSE, regret, time-to-solution, modeled cost). They are not combined into a
single performance number, and no ranking across modules is implied.

Commit links point to `https://github.com/leenathomas01/relational-compute-ecology/commit/<hash>`.
Methodological issues are indexed in [AUDIT_REGISTER.md](AUDIT_REGISTER.md); how each result bears on each original
primitive is in [CLAIM_MATRIX.md](CLAIM_MATRIX.md).

## At a glance

| Module | Question in one line | Preregistered | Results | Mechanical outcome for the RCE-specific mechanism | Recommended instead |
| --- | --- | --- | --- | --- | --- |
| [G1](#g1--minimal-three-timescale-model) | Does the minimal three-timescale RCE controller match tuned conventional control? | no (specification [`f286e66`][f286e66]) | [`b8957ba`][b8957ba] | Decision rule not met (RCE highest RMS on 10/13 stages) | — (diagnose; led to G1.1) |
| [G1.1](#g11--mechanism-isolation) | Why did G1 fail? | [`bb5665b`][bb5665b] | [`e84cf0a`][e84cf0a] | D-1 not met (online reservoir arms barely use a valid cue) | — (diagnosis: routing and online readout learning) |
| [G1.2](#g12--representation-supervision-and-learning-isolated) | Do reservoirs beat conventional feature banks when everything else is matched? | [`eeb6c78`][eeb6c78] | [`eb706d5`][eb706d5] | A-1 not met | Fixed feedback + conventional feature bank + RLS/ridge feedforward |
| [G1A](#g1a--computational-avoidance-selective-retention-and-recruitment) | What computation can be avoided while keeping a capability? | [`05b2522`][05b2522] | [`5e81113`][5e81113] | A-1 not met (gating relocates work); D-1 not met (0/4 prices) | Threshold + persistence, send-on-delta, bounded event store, confidence band |
| [G1B](#g1b--distributed-coordination-and-adaptive-topology) | Does locally adaptive network topology earn its place? | [`81e35e8`][81e35e8] | [`d66c4f6`][d66c4f6] | B-1, B-2 not met | Fixed local processing + centrally planned links |
| [G1C](#g1c--physical-constraint-solving-and-adaptive-reciprocity) | Does non-reciprocal exploration help oscillators solve constraints? | [`82a06b7`][82a06b7] | [`daef615`][daef615] | B-2, B-3 not met | Simulated annealing / local search |
| [G1D](#g1d--cross-substrate-transfer) | Does a relation learned in one substrate transfer to another? | [`8a1be91`][8a1be91] | [`74c0f25`][74c0f25] | B-1 not met | Conventional system identification |
| [G1E](#g1e--relational-composition) | Do acquired relations compose; does physical mixing help? | [`882a6a3`][882a6a3] | [`397e1f7`][397e1f7] | P-1 not met | Shared-parameter compositional model + sparse selection |
| [G1F](#g1f--intervention-evaluation-and-selective-shadows) | Does a selective physical-style shadow improve decisions? | [`457a911`][457a911] | [`787345d`][787345d] | B-1, F-2 not met | Conventional reduced-order model, evaluated for every decision |
| [G1G](#g1g--environmental-incorporation-and-borrowed-computation) | Does borrowing an existing passive structure pay? | [`5957ba1`][5957ba1] | [`0f8f85e`][0f8f85e] | B-1 met narrowly; borrowing wins 0–3 % of price space (total accounting) | Internal computation by default |

Later corrections: G1.1 erratum in [`eb706d5`][eb706d5]; G1.2 addendum in [`5e81113`][5e81113]; G1C erratum
[`b206902`][b206902]; G1D erratum in [`74c0f25`][74c0f25]; G1F audit [`d2c0051`][d2c0051]. None changed a
recommendation; one (G1B C-3/C-1, before its results commit) changed a verdict. See the audit register.

## How the programme developed

The sequence was not planned in advance; each module was designed from the previous one's result.

1. **G1 → G1.2: the founding controller.** G1 implemented the founding proposal's minimal controller and found no
   advantage. G1.1 localized the failure to cue routing and online readout learning, not to a lack of information in
   the reservoir states. G1.2 then matched structure, access, supervision and exposure, and found conventional
   feature banks better than the reservoirs. The founding implementation was not supported on this problem class.
2. **G1A: reframing.** The question became substrate-agnostic: which observation, memory, communication and
   processing can be avoided while keeping a capability? Simple conventional components did most of the avoiding.
3. **G1B – G1G: one original mechanism per module.** Each module took one remaining mechanism from the founding
   proposal — adaptive topology, non-reciprocal exploration, cross-substrate transfer, error-gated mixing, decoupled
   shadows, environmental incorporation — and tested it against the strongest conventional alternative, with exact
   mathematical controls first.

## Positive mathematical controls (simulator correctness, not evidence for RCE)

These checks show that the simulations implement the stated mathematics. They are prerequisites for interpreting the
comparisons and do not by themselves support any architectural claim.

| Module | Control | Outcome |
| --- | --- | --- |
| G1 | RK4 convergence with exogenous inputs held | ≈ 4th order on short horizons; per-episode RMS differs from the m = 32 reference by ≤ 5.2 × 10⁻⁵ |
| G1A | Gate opening probability P = 1 − q^N | Validated in 77/80 cells; the other 3 have ≈ 1 expected trigger in 400 000 samples, which Monte Carlo cannot resolve (B-1 is therefore mechanically "not met") |
| G1B | Analytical observability bounds; separation of four bottleneck classes | Every event type observable at base (A-1); D-1 met by construction |
| G1C | Reciprocal oscillators as gradient flow | Fixed points, Jacobian eigenvalues, relaxation gaps of frustrated triangles and odd rings, dissipation identity (2 × 10⁻¹⁰) all as derived |
| G1D | RLC ↔ mass-spring-damper correspondence after nondimensionalization | Exact to 5 × 10⁻¹⁴ with time map Φ_B(αt); correctly absent for first-order, van der Pol and overdamped targets |
| G1E | Mixing products, collisions and identifiability | Products exact to 1.4 × 10⁻¹³; a rank-one interaction law is identifiable from a pair curriculum only if the training graph has an odd cycle |
| G1F | Causal ground truth | Factual = counterfactual of the taken action; Monte Carlo vs exact Gaussian moments agree in 150/150 cases |
| G1G | Passive structures | Ladder ZOH vs RK4 4 × 10⁻⁹; unloaded ladder within 2 % of half-order integration weights over n = 10–500; line delay recovered within one sample 10/10; resonator peak within 0.05 % |

## Comparative findings by evidential kind

**Demonstrated numerical mechanisms** (supported within a specified benchmark; conventional unless stated):

* A coincidence threshold with persistence matches learned multi-timescale detectors at a matched false-alarm rate with
  about 7–24× fewer downstream operations (G1A A-5).
* A 60-value bounded event store matches an 18 000-value complete history for outcome prediction (G1A C-1).
* A fixed feedback controller plus a separate feedforward branch, trained by RLS or ridge on an observable delayed
  target, anticipates a cue; a thresholded raised-cosine bank is the best representation tested (G1.2).
* Centrally planned long-range links found almost all hidden relations (124/128) and had the lowest transmissions per
  correct detection at every network size (G1B).
* Simulated annealing and multistart local search solve the tested constraint problems far more cheaply than any
  oscillator variant (G1C).
* A shared-parameter compositional model predicts combinations never seen together at noise level, when the training
  curriculum identifies the law (G1E).
* Rolling out an identified reduced-order model to compare actions captures 93–97 % of the available improvement; the
  intervention law must be identified from unconfounded (randomized) excitation (G1F).
* On-demand state estimation equals continuous synchronization of a model (G1F D-1).
* Existing passive structures perform their transformations exactly, given a calibrated decoder (G1G A, B).

**Conditional numerical benefits** (real only under stated conditions):

* Event-triggered transmission cuts messages about 10× without loss at low noise, but needs noise-adaptive thresholds;
  gates saturate under noise (G1.2 D, G1A B).
* Transmitting one dimensionless invariant halves prediction error at 12–20 calibration samples when the relation is
  shared by construction; it is gone after 50 own samples and harmful when not shared (G1D).
* An ordinary warm start helps re-optimization when about 5 % of constraints change (G1C D-2).
* Decisions made at the nodes still happen when the sink is unreachable (G1B E-5).
* Inherited relations used as revisable priors repair a wrong inheritance (G1E E-2); the benefit was small in G1F E-2.
* Abstention is the best tested response to causal ambiguity that monitors cannot see (G1F E-5).
* Calibrated borrowing of a delay line saves internal storage where stored values are expensive relative to
  actuation, observation and impairment, with exclusive, long-lived, verifiable access (G1G).

**Negative evidence for the tested implementation**: the G1 RCE controller; the one-step residual cascade, fixed
bypass and fatigue (G1); recurrent physical-style reservoirs as representations (G1.2, for that reservoir family);
the learned surprise gate (G1.2 D-2); utility-sensitive and error-magnitude recruitment (G1A D); locally adaptive
topology (G1B); bounded non-reciprocal exploration and persistent physical state (G1C); synchronized recipients and
hard-constraint transfer (G1D); error-gated physical-style mixing and residual-triggered generation (G1E); a decoupled
physical-style shadow and every deployable selective-activation trigger tested (G1F); borrowing a resonator, datasheet
decoders, and simultaneous sharing of one structure (G1G).

**Untested physical claims**: every physical substrate, every energy quantity, hardware speed, and infrastructure-scale
reduction (claim H07). The only developed hardware package, HW01, is designed but not built
([hardware status](../experiments/hardware/H01-selective-sensor-node/README.md)).

---

## Module summaries

Each module's code, configuration and tests live under [`simulations/`](../simulations/README.md); every
reproduction command runs from that directory.

### G1 — minimal three-timescale model

* **Research question.** Does the minimal three-timescale controller from the founding proposal (three leaky-tanh
  reservoirs with fast, medium and slow time constants, one-step residual routing, an eligibility-trace × signed
  residual × relevance-gate learning rule, sparse bypass, fatigue and a boundary gain estimator) match or beat matched
  conventional controllers on a toy disturbance-rejection task with a predictive cue?
* **Principal hypothesis.** The outline's decision rule, restated without energy: non-inferior tracking and lower
  actuator effort than the adaptive controller.
* **Preregistration.** None in the later sense. The outline ([`f286e66`][f286e66]) was committed before the
  implementation, and every protocol change made before the results is listed in
  [`docs/MODEL.md` §6a](../simulations/docs/MODEL.md).
* **Results commit.** [`b8957ba`][b8957ba].
* **Strongest conventional comparator.** A tuned fixed PID (lowest tracking error) and an adaptive/predictive
  controller (cue use, polarity recovery).
* **Primary outcome.** RCE had the highest mean RMS of the four arms on 10 of 13 held-out stages and the lowest on
  none; RCE − PID was +0.031 to +0.037 n.u. on the nine stages without an actuator switch. The adaptive controller used
  the predictive cue (pulse peak 0.077 vs 0.117 without); RCE did not (0.180 vs 0.162).
* **Verdict.** Decision rule met only on `4_delay`, where a frozen static reservoir had lower RMS still. No mechanical
  criteria file (the gate predates that practice).
* **Recommended mechanism.** None; the result motivated G1.1.
* **Scope limitations.** Toy first-order plant; one network draw in the primary run (three more checked afterwards);
  equal random-search budgets cover 4-D (PID) better than 9–11-D (ADAPT, RCE); ablations not re-tuned; 20 seeds per
  stage (pilot scale).
* **Errata or deviations.** Pre-result protocol changes (tuning objective, dither headroom, a second forgetting factor
  for the adaptive controller with a full re-run) and one post-hoc exploratory configuration; see the audit register.
* **Sources.** [Results](../simulations/results/README.md) · [model and protocol](../simulations/docs/MODEL.md) ·
  [`configs/default.toml`](../simulations/configs/default.toml) · [reproduce](../simulations/README.md#reproduce).

### G1.1 — mechanism isolation

* **Research question.** Which mechanism caused G1's negative result: representation, cue routing, residual
  semantics, gain estimation or recruitment?
* **Principal hypothesis.** Preregistered criteria A–E, one per mechanism; D-1 asks whether reservoir arms anticipate
  a cue when feedback is provably too late.
* **Preregistration / results.** [`bb5665b`][bb5665b] / [`e84cf0a`][e84cf0a].
* **Strongest conventional comparator.** The adaptive controller (anticipation index 0.51); a raised-cosine delay bank
  for memory capacity; a gain-scheduled PID for gain normalization.
* **Primary outcome.** Every reservoir arm had anticipation index ≤ 0.07. In open loop, reservoirs with direct cue
  access predicted the pulse at R² 0.84–0.91, against 0.24 for the deployed G1 states. A post-hoc offline readout of
  the same reservoir reached 0.63.
* **Verdicts.** A-1 met for direct/bypass access, not for G1 access; B-1 met (slow drift only); C-1 met for RCE, C-2 not
  met; D-1 not met; E-1 not met; E-2 met (medium/slow regions almost unused).
* **Recommended mechanism.** None adopted; the diagnosis pointed to readout credit assignment and routing of
  observations to slow units.
* **Scope limitations.** G1-tuned parameters reused without re-tuning in C and E; linear probes only; the offline-readout
  result and the D metric calibration were decided after looks at non-held-out data (disclosed).
* **Errata.** `max_abs_x` reported the final state, not the trajectory maximum ([erratum](../simulations/g11/results/ERRATUM.md)); no verdict used it.
* **Sources.** [Report](../simulations/g11/results/REPORT.md) · [criteria](../simulations/g11/results/CRITERIA.md) ·
  [preregistration](../simulations/g11/PREREGISTRATION.md) · [`configs/`](../simulations/g11/configs/) ·
  [reproduce](../simulations/g11/README.md).

### G1.2 — representation, supervision and learning isolated

* **Research question.** With structure, information access, supervision and training exposure matched, do
  physical-style recurrent reservoirs give representational utility beyond conventional causal feature banks?
* **Principal hypothesis.** A-1: a reservoir matches or beats the best conventional bank on anticipatory feedforward.
* **Preregistration / results.** [`eeb6c78`][eeb6c78] / [`eb706d5`][eb706d5].
* **Strongest conventional comparator.** A thresholded raised-cosine delay bank (`trb`) with ridge or RLS readout.
* **Primary outcome.** Pulse error 0.024 (trb) vs 0.068 for the nonlinear reservoir (+176 %) and 0.063 for the linear one
  (+157 %); anticipation index 0.88 vs 0.66 / 0.69. The G1.1 noise-robustness advantage came from a static input
  nonlinearity, which a threshold applied before filtering reproduces and exceeds.
* **Verdicts.** A-1 not met; A-3 met for 6/6 representations (an observable delayed target suffices); C-0 met, C-1
  reproduced by conventional features; D-2 not met (a learned surprise gate is no better than a 4-operation threshold);
  D-3 no reservoir-specific benefit. A-4 was scored met for all three representations under an interpretation;
  under the stricter observable-supervision reading it is not met for `rcb` ([addendum](../simulations/g12/results/ADDENDUM_A4.md)).
* **Recommended mechanism.** Fixed feedback + conventional feature bank (thresholded when cues are noisy) + separate
  feedforward branch trained by RLS or ridge on an observable target.
* **Scope limitations.** One benchmark family on a toy plant; the reservoir follows the G1 equations (larger or
  differently designed reservoirs were not tested); filtered-x learners may be under-tuned; no multiplicity correction.
* **Errata / addenda.** A-4 interpretation addendum; exploratory analyses labelled.
* **Sources.** [Report](../simulations/g12/results/REPORT.md) · [criteria](../simulations/g12/results/CRITERIA.md) ·
  [preregistration](../simulations/g12/PREREGISTRATION.md) · [`configs/base.toml`](../simulations/g12/configs/base.toml) ·
  [reproduce](../simulations/g12/README.md).

### G1A — computational avoidance, selective retention and recruitment

* **Research question.** Substrate-agnostically: which observation, memory, communication and processing can be avoided
  while keeping a detection and prediction capability, and does utility-sensitive recruitment earn its overhead?
* **Principal hypotheses.** A-1: event-triggered or conditionally recruited detection cuts downstream work by ≥ 50 % at
  matched quality. D-1: utility-sensitive recruitment beats simpler rules at a majority of prices.
* **Preregistration / results.** [`05b2522`][05b2522] / [`5e81113`][5e81113].
* **Strongest conventional comparator.** Continuous sampled digital detection and learned multi-timescale banks (A); a
  complete history (C); a confidence-band rule and "never recruit" (D).
* **Primary outcome.** Event-triggered and adaptive-hierarchy detection cut downstream operations by only 33–34 % at
  matched quality and moved work to the front end (comparators, baselines, continuous ADC for pre-trigger buffers). A
  threshold + persistence detector matched the learned banks at 4.7 × 10⁵ vs 3.4–11 × 10⁶ downstream ops/h. Utility
  recruitment won at 0 of 4 prices.
* **Verdicts.** A-1 not met; A-5 met; B-1 mechanically not met (3/80 cells unresolvable by Monte Carlo), B-2 and B-3
  met, B-4 not met for normalization; C-1 met; D-1 not met; D-2 met (error-magnitude recruitment worst).
* **Recommended mechanism.** Coincidence threshold + persistence at the sensor; send-on-delta links; a bounded FIFO
  event store behind a tuned threshold; a count-based association learner with an explicit forgetting factor; a
  confidence-band rule for expensive specialists; hard budget caps; noise-floor tracking protected against events.
* **Scope limitations.** Single synthetic environments, costs and loss weights; linear or count-based learners; weak
  events were a uniform failure, not a comparison; the rare-event protection test was not exercised (the store never
  overflowed).
* **Deviations.** `criteria.py` written after the runs (implements the preregistered rules, choices marked [interp]);
  two summary header labels corrected after the runs without changing numbers.
* **Sources.** [Report](../simulations/g1a/results/REPORT.md) · [criteria](../simulations/g1a/results/CRITERIA.md) ·
  [frontiers and break-even](../simulations/g1a/results/E/frontiers.md) · [preregistration](../simulations/g1a/PREREGISTRATION.md) ·
  [`configs/base.toml`](../simulations/g1a/configs/base.toml) · [reproduce](../simulations/g1a/README.md).

### G1B — distributed coordination and adaptive topology

* **Research question.** In networks of 8–64 simple nodes, does locally adaptive organization of communication beat
  conventional coordination once every transmission is counted?
* **Principal hypotheses.** B-1: the adaptive topology (ADAPT) beats fixed local processing, flooding and a fixed
  hierarchy; B-2: it beats central coordination.
* **Preregistration / results.** [`81e35e8`][81e35e8] / [`d66c4f6`][d66c4f6].
* **Strongest conventional comparator.** A central directory (CDIR) that learns links from reported development data
  and re-plans from a sparse survey; centralized event-triggered processing (CET).
* **Primary outcome (N = 32).** CDIR macro recall 0.69 at 2.8 transmissions per block and 62 per correct detection;
  ADAPT 0.63 at 4.7 and 134; CET 0.71 at 6.0. ADAPT beat only flooding (equal recall at 15 % of the traffic).
* **Verdicts.** B-1, B-2 not met; B-3 recommends CDIR; C-1 not met (after a disclosed post-run fix), C-2 met (roles
  follow sensor access); C-4 not met; D-1 met by construction, D-2 not met, D-3 met; E-2 0/12 failure conditions
  favour ADAPT.
* **Recommended mechanism.** Fixed 1-hop processing plus centrally planned long-range links; central event-triggered
  processing where an extra hop is acceptable; alarm decisions kept at the nodes for availability; decide or abstain
  on cheap evidence rather than recruiting more processing by default.
* **Scope limitations.** One graph model and set of event rates; ADAPT's discovery rules are one design; the tuning
  grid was larger for ADAPT (favouring it); bandwidth and route-repair models are approximate; headers were 70–83 % of
  transmitted values.
* **Errata / deviations.** Post-run fix to the specialization ablation changed C-3 and C-1 from met to not met
  (superseded output kept); bounds under correlated and common-mode noise computed by a script added after the run.
* **Sources.** [Report](../simulations/g1b/results/REPORT.md) · [criteria](../simulations/g1b/results/CRITERIA.md) ·
  [preregistration](../simulations/g1b/PREREGISTRATION.md) · [`configs/base.toml`](../simulations/g1b/configs/base.toml) ·
  [reproduce](../simulations/g1b/README.md).

### G1C — physical constraint solving and adaptive reciprocity

* **Research question.** Does bounded non-reciprocal exploration (W = S + a(t)A), triggered globally, locally,
  periodically or at random, help coupled phase oscillators solve Ising / Max-Cut problems?
* **Principal hypotheses.** B-2: adaptive reciprocity beats the best reciprocal method; B-3: it is competitive with
  conventional solvers.
* **Preregistration / results / erratum.** [`82a06b7`][82a06b7] / [`daef615`][daef615] / [`b206902`][b206902].
* **Strongest conventional comparator.** Simulated annealing (SA) and multistart local search.
* **Primary outcome (n = 20).** Adaptive reciprocity minus reciprocal relaxation with restarts: −0.048 [−0.088, −0.012]
  in returned-optimal probability. SA's visit-based time-to-solution was 162× lower than adaptive reciprocity's and
  local search's 68× lower. At n = 64, SA 0.97–1.00 vs oscillators 0.24–0.32 against best-known values.
* **Verdicts.** A met; B-1 met (reciprocal descent); B-2, B-3 not met; C-1 met only because global exploration damages
  the state; C-2 not met; C-3 met (local frustration points at the right nodes); D-1 not met (persistent state adds
  nothing beyond a warm start).
* **Recommended mechanism.** Simulated annealing or local search; within oscillator dynamics, reciprocal relaxation with
  restarts and rounding done digitally; an ordinary warm start for related problems.
* **Scope limitations.** n ≤ 20 exact, ≤ 64 best-known; three instance families; the budget currency (coupling
  interactions) favours sequential digital methods and oscillator parallelism was not credited; the tuned coupling sat
  at the lowest grid value.
* **Errata / deviations.** Step counter fixed after the runs; recommendation-rule ambiguity resolved by
  interpretation; rotation-aware rounding erratum (one cell 0.84 → 0.91, no verdict change).
* **Sources.** [Report](../simulations/g1c/results/REPORT.md) · [criteria](../simulations/g1c/results/CRITERIA.md) ·
  [erratum](../simulations/g1c/results/ERRATUM_round_xy.md) · [preregistration](../simulations/g1c/PREREGISTRATION.md) ·
  [`configs/base.toml`](../simulations/g1c/configs/base.toml) · [reproduce](../simulations/g1c/README.md).

### G1D — cross-substrate transfer

* **Research question.** Does a task-relevant relation learned in one dynamical substrate (RLC circuit) transfer to a
  different one (mass-spring-damper) and help after the source is disconnected?
* **Principal hypothesis.** B-1: a transfer method beats system identification at small calibration budgets and
  reaches the quality floor.
* **Preregistration / results.** [`8a1be91`][8a1be91] / [`74c0f25`][74c0f25] (REJ erratum in the same commit).
* **Strongest conventional comparator.** Conventional system identification of the correct model order (SYSID); an
  on-board library of eight normalized models (D-4).
* **Primary outcome.** Transmitting the damping ratio (one value) gave median 10-step NRMSE 0.18 vs 0.35 at 20 samples
  and survived disconnection, but met the floor in 62 % of pairs (75 % required), did not move the budget at which the
  floor is reached (40 samples for both), vanished after 50 own samples, and caused persistent negative transfer when
  the relation was not shared (+0.14 to +0.32).
* **Verdicts.** A-1, A-3 met; B-1 not met; B-2 met; B-4 met (negative transfer); C-1 not met; C-2 met at K = 0 only;
  E-1 met; E-3 not met in the preregistered (inoperative) and corrected runs.
* **Recommended mechanism.** System identification; transfer only as a soft prior with a detection step, and only
  where the relation is shared by construction.
* **Scope limitations.** Linear second-order substrates; budget grid 8/12/20/40/80/160; predictions start from the
  recipient's clean output history (dynamics, not state estimation).
* **Errata.** REJ validation check inoperative in the preregistered run ([erratum](../simulations/g1d/results/ERRATUM_rej.md)); corrected re-run kept separately.
* **Sources.** [Report](../simulations/g1d/results/REPORT.md) · [criteria](../simulations/g1d/results/CRITERIA.md) ·
  [corrected criteria](../simulations/g1d/results/CRITERIA_rejfix.md) · [preregistration](../simulations/g1d/PREREGISTRATION.md) ·
  [`configs/base.toml`](../simulations/g1d/configs/base.toml) · [reproduce](../simulations/g1d/README.md).

### G1E — relational composition

* **Research question.** Do independently acquired relationships combine into capabilities on combinations never seen
  together, and does physical-style (square-law, error-gated) mixing earn its cost?
* **Principal hypothesis.** P-1: physical-style mixing beats the best conventional method on unfamiliar combinations.
* **Preregistration / results.** [`882a6a3`][882a6a3] / [`397e1f7`][397e1f7].
* **Strongest conventional comparator.** A compositional model with shared interaction parameters (CMP), selected
  as the best among polynomial, sparse-selection, MLP-combiner and compositional models.
* **Primary outcome.** On held-out pairs under a component-dependent rule, CMP 0.050 vs adding the components 0.360 and
  physical-style mixing 0.566; under one shared rule, mixing ties CMP (0.053 vs 0.052). Generating products on
  persistent residual error fails from 8 modes on; sparse selection finds the true interactions up to 32 modes.
* **Verdicts.** A-1 to A-4 met; B-0 to B-4 met; P-1 not met; C-1, C-2, C-3, C-5, C-6 met; D-2, D-3 met (against the
  original generation mechanism); E-2, E-3, E-4 met.
* **Recommended mechanism.** Shared-parameter compositional model with an identifiability check (fall back to
  additive where unidentifiable), sparse selection for discovery, revisable inheritance, explicit per-context storage.
* **Scope limitations.** Targets were generated from the rank-one interaction family that CMP fits; an unfamiliar
  rule defeats every method (E-4). "One example" in C-5 means one supervised scene of 512 samples.
* **Deviations.** Candidate-exhaustion crash at K = 4 fixed and D re-run in full; the preregistration text says 20 worlds
  per E cell while the frozen configuration and the run used 30.
* **Sources.** [Report](../simulations/g1e/results/REPORT.md) · [criteria](../simulations/g1e/results/CRITERIA.md) ·
  [preregistration](../simulations/g1e/PREREGISTRATION.md) · [`configs/base.toml`](../simulations/g1e/configs/base.toml) ·
  [reproduce](../simulations/g1e/README.md).

### G1F — intervention evaluation and selective shadows

* **Research question.** Does selectively building and evolving a model of alternative interventions — in particular
  a decoupled physical-style shadow — improve decisions enough to earn its full cost?
* **Principal hypotheses.** B-1: the shadow beats the best conventional decision method; F-2: a conditional policy
  reaches always-on quality at less than half the cost.
* **Preregistration / results / audit.** [`457a911`][457a911] / [`787345d`][787345d] / [`d2c0051`][d2c0051].
* **Strongest conventional comparator.** A reduced-order identified model evaluated always-on with on-demand state
  estimation; the analytic Gaussian rule (linear environment).
* **Primary outcome.** Rollouts cut regret 5–9× against a reactive policy and captured 93–97 % of the available
  improvement. Best shadow minus best conventional: +0.0011 [+0.0005, +0.0030] (linear), +0.0104 [+0.0055, +0.0141]
  (double well). At a 25 % activation budget every deployable trigger lost most of the benefit; a residual trigger was
  indistinguishable from random.
* **Verdicts.** A met; B-1 not met; F-2 not met; D-1, D-2 met; E-1, E-3 met; E-2, E-4 not met.
* **Recommended mechanism.** The analytic rule on the identified model (linear) and always-on reduced-order rollouts
  initialized on demand (double well); randomized excitation to identify the intervention law; recursive
  re-identification for drift; abstention when causal structure is ambiguous.
* **Scope limitations.** Two low-dimensional environments with three actions; ground truth is a 64-draw Monte Carlo
  bank; costs of learning when to compute are amortized over the evaluated deployment.
* **Errata / deviations.** Experiment E crash fixed and re-run; non-finite decisions in D handled by the preregistered
  fallback after the audit, with identical numbers ([erratum](../simulations/g1f/results/ERRATUM_nonfinite.md)).
* **Sources.** [Report](../simulations/g1f/results/REPORT.md) · [criteria](../simulations/g1f/results/CRITERIA.md) ·
  [preregistration](../simulations/g1f/PREREGISTRATION.md) · [`configs/base.toml`](../simulations/g1f/configs/base.toml) ·
  [reproduce](../simulations/g1f/README.md).

### G1G — environmental incorporation and borrowed computation

* **Research question.** Does borrowing the dynamics of existing passive structures (a transmission line, a thermal RC
  ladder, a structural resonator) yield net computational utility once actuation, observation, calibration,
  impairment, access and release are counted?
* **Principal hypothesis.** B-1: calibrated borrowing meets the floor with fewer internal operations and less storage
  than every internal method meeting the floor, in at least one task.
* **Preregistration / results.** [`5957ba1`][5957ba1] / [`0f8f85e`][0f8f85e].
* **Strongest conventional comparator.** Reduced-order internal implementations (decimated buffer, sum of eight
  exponentials, biquad); also an internally constructed copy of the physics and ordinary offloading.
* **Primary outcome.** Half-order integration: borrowing 10 ops / 7 values vs 16 / 8 for the reduced-order internal
  filter, which is 3× more accurate (NRMSE 0.018 vs 0.053). Delay: 8× less storage (50 vs 400) at 5–10× more operations.
  Priced over 4000 sampled price vectors, borrowing is cheapest in 23 % (delay) and 19 % (half-order) of price space if
  the structure is free, 0 % and 3 % if its elements are counted. Never borrowing is the best deployable policy in 30 of
  36 economic cells.
* **Verdicts.** A met; B-1 met narrowly (half-order task only); B-2, B-4 met; C-2, C-3 met; D-1, D-2 met.
* **Recommended mechanism.** Internal computation (reduced order where it meets the floor) by default; borrow only where
  stored values are expensive relative to actuation, observation and impairment, with exclusive, long-lived,
  verifiable access and an affordable fallback.
* **Scope limitations.** Linear passive structures, exactly discretized; prices are illustrative log-uniform
  distributions; the resonator failed the floor even at the highest tested impairment.
* **Deviations.** None after the preregistration; see the audit register for the B-1 comparator-scope reading.
* **Sources.** [Report](../simulations/g1g/results/REPORT.md) · [criteria](../simulations/g1g/results/CRITERIA.md) ·
  [preregistration](../simulations/g1g/PREREGISTRATION.md) · [`configs/base.toml`](../simulations/g1g/configs/base.toml) ·
  [reproduce](../simulations/g1g/README.md).

## Reproducing the programme

Requirements: Python ≥ 3.11, NumPy, SciPy; Numba for G1C; Matplotlib only for figures. Each module's README lists its
commands and approximate run time (from minutes for G1G to 1–2 hours for G1D on two cores). Seeds are derived from
each module's `base_seed` with disjoint development, tuning and evaluation splits. Results are deterministic on a
given platform up to the last bits of NumPy/BLAS arithmetic. Test suites run in under a minute each; the counts
executed at this checkpoint are recorded in the [changelog](../CHANGELOG.md).

[f286e66]: https://github.com/leenathomas01/relational-compute-ecology/commit/f286e66
[b8957ba]: https://github.com/leenathomas01/relational-compute-ecology/commit/b8957ba
[bb5665b]: https://github.com/leenathomas01/relational-compute-ecology/commit/bb5665b
[e84cf0a]: https://github.com/leenathomas01/relational-compute-ecology/commit/e84cf0a
[eeb6c78]: https://github.com/leenathomas01/relational-compute-ecology/commit/eeb6c78
[eb706d5]: https://github.com/leenathomas01/relational-compute-ecology/commit/eb706d5
[05b2522]: https://github.com/leenathomas01/relational-compute-ecology/commit/05b2522
[5e81113]: https://github.com/leenathomas01/relational-compute-ecology/commit/5e81113
[81e35e8]: https://github.com/leenathomas01/relational-compute-ecology/commit/81e35e8
[d66c4f6]: https://github.com/leenathomas01/relational-compute-ecology/commit/d66c4f6
[82a06b7]: https://github.com/leenathomas01/relational-compute-ecology/commit/82a06b7
[daef615]: https://github.com/leenathomas01/relational-compute-ecology/commit/daef615
[b206902]: https://github.com/leenathomas01/relational-compute-ecology/commit/b206902
[8a1be91]: https://github.com/leenathomas01/relational-compute-ecology/commit/8a1be91
[74c0f25]: https://github.com/leenathomas01/relational-compute-ecology/commit/74c0f25
[882a6a3]: https://github.com/leenathomas01/relational-compute-ecology/commit/882a6a3
[397e1f7]: https://github.com/leenathomas01/relational-compute-ecology/commit/397e1f7
[457a911]: https://github.com/leenathomas01/relational-compute-ecology/commit/457a911
[787345d]: https://github.com/leenathomas01/relational-compute-ecology/commit/787345d
[d2c0051]: https://github.com/leenathomas01/relational-compute-ecology/commit/d2c0051
[5957ba1]: https://github.com/leenathomas01/relational-compute-ecology/commit/5957ba1
[0f8f85e]: https://github.com/leenathomas01/relational-compute-ecology/commit/0f8f85e
