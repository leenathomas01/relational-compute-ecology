# From founding proposal to evidence: claim matrix

Consolidated 2026-12-11 for the v0.2.0 checkpoint. The original claim ledger in
[RESEARCH_STATUS.md](../RESEARCH_STATUS.md) is preserved unchanged, including its status column. This document adds
an evidence-to-architecture matrix: for every founding claim, primitive and proposed mechanism, what it was meant to do,
what the first numerical programme found, and what v0.2.0 recommends instead.

Evidence summaries and module links are in [FIRST_NUMERICAL_PROGRAMME.md](FIRST_NUMERICAL_PROGRAMME.md); known
methodological issues in [AUDIT_REGISTER.md](AUDIT_REGISTER.md).

## 1. The historical checkpoint

The founding proposal is **commit [`ce7ad32`](https://github.com/leenathomas01/relational-compute-ecology/tree/ce7ad32)**
("Establish Project ABYSS v0.1.0 research architecture and falsification protocols", 2026-12-08). No version tag
exists; cite the commit. Since that commit the founding documents — [manifesto](../MANIFESTO.md),
[architecture specification](../architecture/specification.md), [primitives](../primitives/README.md),
[formal sketch](../mathematics/formal-model.md), [mechanisms](../mechanisms/README.md),
[energy accounting](../energy-accounting/README.md), [failure register](../failure-modes/README.md),
[experimental protocols](../experiments/optical-benchmark.md), [extensions](../experiments/transfer-and-shadows.md),
[origins](../origins/abyss-checkpoint.md), [applications](../applications/README.md) and [glossary](../GLOSSARY.md) —
were not rewritten. At v0.2.0 some of them receive a one-line pointer to the v0.2.0 documents; their content is
otherwise unchanged. Only the README, claim ledger and roadmap, which are living documents, have been extended.

## 2. Status categories

| Category | Meaning |
| --- | --- |
| **Established external principle** | Known from the wider literature or standard engineering; not an ABYSS result |
| **Supported in a specified numerical benchmark** | A preregistered ABYSS simulation supports it, within that benchmark |
| **Conditional numerical benefit** | Supported only under stated conditions; harmful or neutral outside them |
| **Negative evidence for the tested implementation** | The implementation tested did not beat the conventional comparator; other implementations are not covered |
| **Untested** | No ABYSS experiment has addressed it |
| **Engineering design only** | A design exists (for example HW01) but nothing has been built or measured |
| **Physically measured** | Measured on hardware. **No entry qualifies: the project has no physical measurements.** |

A negative entry applies to the implementation, task and parameter ranges tested. It does not refute physical
computing, reservoir computing, oscillator computing, distributed systems or analog optimization.

## 3. Founding claims (C01, C02, H01–H07)

| ID | Originally proposed | Implemented numerically | What was tested | What the evidence supports | Negative evidence | Unresolved |
| --- | --- | --- | --- | --- | --- | --- |
| C01 | Physical dynamics can implement useful transformations | Oscillator networks (G1C), RLC / mass-spring (G1D), transmission line, RC ladder, resonator (G1G) | Exact mathematical controls; comparisons with conventional methods | The transformations occur exactly in simulation (G1C A, G1D A, G1G A) | Not competitive with simulated annealing for constraint solving (G1C); resonator worse than a biquad (G1G) | Any physical measurement by this project |
| C02 | Direct sensor coupling avoids some digitization and transport; savings conditional | Digital models of event-triggered front ends (G1A, G1.2 D); HW01 design | Modeled downstream work, front-end work, payload | Threshold + persistence and send-on-delta avoid downstream work (G1A) | Gating relocates work to the front end and saturates under noise (G1A A-1, B) | Complete measured energy (HW01, not built) |
| H01 | A multiscale residual mesh improves specialization and energy | G1 controller; G1.1 and G1.2 isolation | Tracking, anticipation, representation, specialization | — | RCE controller, residual cascade, bypass, fatigue (G1); reservoirs vs feature banks (G1.2); specialization followed sensor access (G1B) | Other reservoir families; every energy part |
| H02 | Local boundary feedback replaces frequent global reward | Indirectly: observable delayed supervision (G1.2), local triggers (G1C), local decisions (G1B) | No supervisor-removal test | An observable delayed target suffices for feedforward learning (G1.2 A-3) | Oscillator quality depended on a global best-so-far evaluation; local trigger inert (G1C) | The direct test |
| H03 | Error-gated nonlinear mixing supports reusable novel composite behaviour | Physical-style mixing and residual-triggered generation (G1E) | Generalization to unfamiliar combinations; discovery tax | Composition generalizes with a shared-parameter model (conventional) | P-1 not met; residual-triggered generation fails from 8 modes (G1E) | Mixing in a physical substrate |
| H04 | Calibrated relational observables enable cross-substrate skill transfer | Ten transfer representations (G1D) | Transfer after disconnection vs system identification | One dimensionless invariant helps briefly at 12–20 samples when shared by construction | B-1 not met; hard-constraint transfer harms under mismatch (G1D) | Nonlinear or physical substrates |
| H05 | Selectively triggered physical shadows improve predictive action per joule | Decoupled physical-style shadow, triggers (G1F) | Decision regret and modeled cost | Intervention evaluation with a conventional model pays (G1F B-2) | Shadow never better than the same model run conventionally; no trigger keeps quality at 25 % budget (B-1, F-2) | "Per joule": no energy measured |
| H06 | Authorized environmental incorporation reduces total task cost | Borrowed passive structures (G1G) | Internal resources, external burden, price space | Narrow internal savings (delay storage; half-order integration) | Borrowing wins 0–3 % of price space under total accounting; never borrowing best in 30/36 cells (G1G) | Physical drive, sensing and drift costs |
| H07 | Integrated ecology reduces selected centralized workloads at system scale | Not implemented | — | — | — | Entirely untested; G1B supplies a coordination-cost metric for any future test |

## 4. Primitives

| Primitive (role) | Intended function | Evidence | Function survives? | Proposed implementation survives? | Status | Recommended alternative |
| --- | --- | --- | --- | --- | --- | --- |
| State (distinguish) | Reliably distinguish configurations under declared noise | Gates saturate as 1 − q^N; no threshold is selective and sensitive at SNR ≈ 2 (G1A); a slow common mode makes a signal unobservable (G1B A-1) | Yes | Not a specific mechanism | Established external principle | Explicit sensing with declared noise range and missed-event limits |
| Interaction (transform) | Reproducible task-relevant transformation | Passive structures compute exactly (G1G A); oscillators relax as derived (G1C A) | Yes | Physical transformation as a substitute for computation: conditional (G1G delay), negative for oscillators (G1C) and reservoirs (G1.2) | Established external principle; conditional numerical benefit | Conventional computation by default; physical candidates must pass the substitution test |
| Invariance (remember) | Recover a relationship after deformation or time | Dimensionless invariant exact and transferable, short-lived benefit (G1D); stored shared parameters retain composites, fading traces lose them (G1E) | Yes, as retained relationships with validity domains | Physical invariance as memory: synchronization keeps nothing (G1D C-1, G1E C-2); topological representations untested | Conditional numerical benefit | Explicitly stored parameters with a validity domain and revision |
| Time (integrate) | Separate temporal contexts without storing every sample | Temporal diversity adds +0.33 R² (G1.2 C); raised-cosine banks beat reservoirs (G1.2); ladder integrates to half order (G1G) | Yes | Multi-timescale reservoirs: negative (G1.2) | Supported in a numerical benchmark (conventional banks) | Causal multi-timescale feature banks; reduced-order filters |
| Constraint (direct) | An independent boundary metric specifies success | Every module scored an independent external metric; self-assessed usefulness overstated retention (G1A C-4); residual monitors miss causal mismatch (G1F E-3) | Yes | Yes (as a requirement, not a mechanism) | Established external principle; supported in numerical benchmarks | Independent verification against the service metric |
| Residual error (recruit) | Unresolved discrepancy activates useful extra processing | Residual cascade no benefit (G1); predictive residual censors slow drift (G1.1); error-magnitude recruitment worst (G1A D-2); residual triggers no better than random (G1F C-2); residual-triggered generation fails (G1E D-2); local frustration trigger inert (G1C) | Partly: deciding whether to spend more remains a real problem | No | Negative evidence for the tested implementation | Explicit selection among distinct responses to uncertainty, priced and allowed to abstain; residuals only for change detection, with known blind spots |
| Resource limitation (select) | Bounded resources prevent uncontrolled dominance | Hard budget caps recommended (G1A); headers 70–83 % of traffic (G1B) | Yes, generalized to complete accounting | Physical conservation as the selector: untested | Established external principle; engineering design only for physical limits | Explicit budgets and complete resource vectors |
| Decoupling (imagine) | An isolated surrogate predicts outcomes under interventions | Intervention evaluation pays (G1F B-2); decoupled shadow adds nothing; autonomous evolution stale within one interval (G1F B-1, D-1) | Yes, as intervention evaluation | No | Negative evidence for the tested implementation | Conventional reduced-order model, state estimated on demand, evaluated every decision |
| Incorporation (extend) | Authorized external dynamics improve task cost, then are released | Real but narrow; needs calibration, verification, exclusive access, fallback; release takes thousands of samples (G1G) | Conditionally | Conditionally (delay line, memory-dear prices) | Conditional numerical benefit; physically untested | Boundary-accountable environmental access, off by default, selected cost-aware |

| Primitive | Remaining uncertainty | Evidence that would change the recommendation |
| --- | --- | --- |
| State | Real sensor noise and drift distributions | Measured missed-event and false-alarm rates on hardware |
| Interaction | Physical costs of driving and reading transformations | A physical transformation that beats the best conventional implementation on a measured complete resource vector at equal service |
| Invariance | Invariants in nonlinear and physical systems | A transferred invariant that lowers the calibration budget needed to reach the floor, with safe detection of mismatch |
| Time | Longer horizons and other kernels | A physical multi-timescale element that meets a feature bank's quality with lower measured cost |
| Constraint | Cost of independent verification at scale | — (kept as a design requirement) |
| Residual error | Better uncertainty signals | A deployable trigger that keeps always-on quality at a fraction of the cost (G1F F-2 met) |
| Resource limitation | Real prices and lifecycle costs | Measured costs that change which resource vector is dominated |
| Decoupling | Physical surrogates with matched time scaling | A shadow that beats the same model run conventionally on decisions and measured cost |
| Incorporation | Real drive, sensing, drift and impairment costs | Physical measurement placing a real medium in the region where borrowing wins under total accounting |

## 5. Proposed mechanisms (from the mechanism catalogue)

| Mechanism | Intended function | Evidence | Function survives? | Implementation survives? | Status | Recommended alternative |
| --- | --- | --- | --- | --- | --- | --- |
| Sensor-native analog/event front end | Avoid unnecessary ADC, memory traffic and wake-ups | Threshold + persistence avoids downstream work; gating relocates work to the front end; break-even only if a front-end op costs less than ≈ 5–17× a downstream op (G1A) | Yes | Unknown physically | Conditional numerical benefit; engineering design only (HW01) | Competent event-driven digital sensing as the baseline; HW01 measures the analog variant |
| Physical reservoir transients | Nonlinear temporal features without simulating dynamics | Reservoirs +157–176 % pulse error vs a thresholded raised-cosine bank (G1.2 A-1); noise robustness is an input nonlinearity (C) | Yes (temporal features) | No (tested family) | Negative evidence for the tested implementation | Causal feature banks, thresholded before filtering |
| Multiscale metabolic memory | Fast traces, slower adaptation, selective decay | Fading traces worse than an explicit store (G1A C-2); fading loses composites (G1E C-1); forgetting factor sets the retention/unlearning trade-off (G1.2 B) | Yes (bounded retention) | No (passive decay as memory) | Negative evidence for the tested implementation | Bounded explicit event stores; persistent parameters with explicit forgetting |
| Three-factor gating | Reinforce activity linked to outcome | Relevance gate made no material difference (G1) or slowed acquisition (G1.2 B); RLS on an observable target learns best | Yes (credit assignment) | No | Negative evidence for the tested implementation | RLS or ridge on an observable delayed target |
| Fatigue / bounded exploration | Reduce dominance; test dependence | Fatigue no effect (G1) and −0.02 R², not significant (G1.2 C); exploration no benefit (G1C) | Partly (causal tests remain useful) | No | Negative evidence for the tested implementation | Deliberate, budgeted probes (G1F A-2 randomized excitation) |
| Resonant / impedance-selective routing | Route compatible signals without explicit addresses | Not tested as routing; frequency separation of mixing products fails through band collisions (G1E D-3) | Unknown | Unknown | Untested | Explicit addressing or planned links (G1B) |
| Residual cascade with bypass | Recruit slow or extra regions only as needed | Cascade off slightly better (G1); predictive residual censors slow drift (G1.1 B-1); bypass restores cue access (G1.1) but a feature bank fed the same stream is better (G1.2 D-3) | Partly (protected access to observations) | No (cascade); bypass only as an access path | Negative evidence for the tested implementation | Direct access of every feature to the observations; protected raw observation path |
| Adaptive reciprocity | Balance retention and reorganization | Non-reciprocity destabilizes optimal states more than poor ones; no benefit over restarts; SA 162× faster (G1C) | No evidence for the function | No | Negative evidence for the tested implementation | Restarts, warm starts, conventional solvers |
| Error-gated nonlinear mixing | Produce candidate composite modes | Physical mixing ties only when one rule fits all pairs, otherwise worse than no interaction; residual-triggered generation fails (G1E) | Yes (composition) | No | Negative evidence for the tested implementation | Shared-parameter compositional model + sparse selection |
| Relational / topological representations | Robustness to selected transformations | Dimensionless relations cross substrates, waveforms and templates do not (G1D B-5, B-6); topology untested | Partly | Dimensionless: conditional; topological: untested | Conditional numerical benefit / untested | Identified models with dimensionless parameters where shared by construction |
| Dimensionless transfer membrane | Reuse dynamics across media | Brief benefit at 12–20 samples; no change in budget to floor; negative transfer if not shared (G1D) | Conditionally | Conditionally, as a soft prior with detection | Conditional numerical benefit | System identification; library prior; soft prior with rejection check |
| Closed-loop boundary feedback | Local objective without constant central reward | Observable delayed target suffices (G1.2 A-3); no supervisor-removal test | Likely, untested directly | Untested | Untested (H02) | Observable local targets with independent verification |
| Decoupled shadow dynamics | Selective internal prediction and intervention comparison | Shadow ties or trails the same model run conventionally; no trigger finds the decisions that matter (G1F) | Yes (intervention comparison) | No | Negative evidence for the tested implementation | Conventional reduced-order intervention evaluation |
| Incorporation | Borrow authorized ambient dynamics | See primitive above (G1G) | Conditionally | Conditionally | Conditional numerical benefit | Internal computation by default; cost-aware borrowing |
| Symbolic verifier / fallback | Exactness and accountability | Digital best-so-far, restarts and rounding carried oscillator quality (G1C); verification detected drift early (G1G C-2); independent safety filter (G1F D-4); a rejection check catches 77 % of harmful transfers but rejects 23 % of good ones (G1D) | Yes | Yes, and becomes the default substrate | Established external principle; supported in numerical benchmarks | — |

| Mechanism | Remaining uncertainty | Evidence that would change the recommendation |
| --- | --- | --- |
| Sensor-native front end | Charge per ADC conversion, comparator and wake costs | HW01 measurement showing lower complete energy at equal quality and information |
| Physical reservoir transients | Other reservoir designs and substrates | A reservoir that beats a thresholded raised-cosine bank on the G1.2 benchmark under matched conditions, or a physical reservoir with lower measured complete cost at equal quality |
| Metabolic memory | Physical retention costs | A decaying physical trace that matches an explicit store's audited retention at lower measured cost |
| Three-factor gating | Sparse, very delayed rewards | A task where RLS on an observable target fails and a three-factor rule succeeds |
| Fatigue / exploration | Harder or structured landscapes | Exploration that improves final physical state quality, not only returned quality |
| Resonant routing | Unexamined | A routing benchmark with overlapping spectra and novel inputs |
| Residual cascade | Other residual definitions | A residual definition that does not censor slow information and improves recruitment |
| Adaptive reciprocity | Structured antisymmetric coupling | Beating restarts and SA on time-to-solution with complete accounting |
| Nonlinear mixing | Physically separable products | Mixing that beats sparse selection when products collide |
| Relational representations | Topology; nonlinear invariants | A representation that survives disconnection and lowers the data needed to reach the floor |
| Transfer membrane | Mismatch detection | A detector that keeps the benefit while rejecting few good transfers |
| Boundary feedback | Removing the supervisor | The H02 test: remove the supervisor and measure independent outcome and stability |
| Shadow dynamics | Physical time compression | A shadow that wins on decisions and measured cost |
| Incorporation | Real media | Physical drive, sensing and drift measurement in the memory-dear corner (low priority) |
| Symbolic verifier | Verification cost | Tasks where verification costs more than the search it checks |

## 6. How to challenge an entry

Open an issue naming the claim, primitive or mechanism, and supply one of: a counterexample within the tested
benchmark, an independent reproduction that disagrees, a stronger conventional comparator, or a physical measurement.
Entries change category only on such evidence; renaming a mechanism does not change its category.
