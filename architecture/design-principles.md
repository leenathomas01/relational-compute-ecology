# Six design principles from the first numerical programme

Engineering synthesis for the [v0.2.0 architecture](v0.2.0.md), 2026-12-11. These principles summarize what the ten
numerical modules (G1–G1G) repeatedly showed. **None is a new scientific idea.** Each restates something long
established in the fields named under it; what ABYSS adds is only the specific numerical evidence, within the
specified benchmarks, listed under "supporting" and "qualifying" findings. Module and criterion references point to
[FIRST_NUMERICAL_PROGRAMME.md](../research/FIRST_NUMERICAL_PROGRAMME.md).

Each principle lists findings that support it and findings that qualify or conflict with it. The qualifications are
part of the principle: they mark where applying it naively failed.

---

## A. Computational restraint

**Avoid resource consumption that does not improve the specified useful service.**

Operationally: before adding observation, storage, transmission, computation or external access, show that it changes
the service metric; prefer a simpler mechanism that meets the floor to an elaborate one used selectively.

**Supporting findings**

* A coincidence threshold with persistence matched learned multi-timescale detectors with about 7–24× fewer
  downstream operations (G1A A-5).
* A reduced-order model ignoring a secondary mode decided as well as the full model at less than half the modeled work
  (G1F B-3); continuous synchronization of a model was pure overhead (G1F D-1).
* A compositional model with 9–17 values generalized where models with 92–329 values did not (G1E E-3).
* Simulated annealing solved the constraint problems with orders of magnitude fewer interactions than oscillator
  dynamics (G1C B-3).

**Qualifying or conflicting findings**

* Restraint by gating mostly relocated work rather than removing it (G1A A-1: 33–34 % downstream saving, paid at the
  front end).
* Selective activation of a model did not keep quality at a 25 % budget, and learning when to compute cost more than
  computing every time over the evaluated deployment (G1F F-2). Restraint that degrades the service is not restraint.
* Not computing a path while it was irrelevant cost recall after relevance changed (G1A: −0.10 B recall).
* Abstaining avoids harm and computation but forgoes useful interventions (G1F C-6, E-5).

**Established related fields.** Resource-aware and energy-aware computing; event-based sampling and control
(send-on-delta, Lebesgue sampling); approximate computing; bounded rationality and metareasoning.

---

## B. Decision-relevant sufficiency

**Preserve the information needed to discriminate relevant outcomes rather than reconstructing the complete
environment.**

Operationally: judge representations, memories and models by the decisions they support, not by reconstruction or
forecast accuracy.

**Supporting findings**

* Passive forecasts were poor (NRMSE 0.53 and 0.99) while decisions captured 93–97 % of the available improvement
  (G1F B-8).
* A 60-value event store matched an 18 000-value history for outcome prediction (G1A C-1).
* Several model errors (gradual drift, a newly actuated hidden mode, unlogged actions) barely changed decisions (G1F E1,
  E3, E5).
* Knowing the model order was the most valuable structure in transfer (G1D B-1, against a generic ARX model).

**Qualifying or conflicting findings**

* Sufficiency is task-specific: a difference frequency is sufficient to recover f₁ − f₂ and insufficient to predict the
  interaction waveform (G1E A-3).
* Passive sufficiency is not interventional sufficiency: passive data carried no information about the actuation law
  (G1F A-2), and two contexts with identical passive behaviour needed opposite actions (G1F E-3).
* What was irrelevant can become relevant (G1A, changing relevance).
* An observation-limited signal cannot be made sufficient by downstream processing or coordination (G1B A-1).

**Established related fields.** Sufficient statistics; the information bottleneck and rate–distortion theory; model
order reduction; value of information; task-oriented (goal-oriented) communication; causal inference (interventional
vs observational distributions).

---

## C. Selection tax

**Account for the cost of identifying useful observations, interactions, processors, models and external resources.**

Operationally: a mechanism that chooses (what to observe, which interaction exists, which processor to recruit, which
structure to borrow, when to compute) must be charged for exploration, bookkeeping, calibration and errors, and must
beat a fixed simple choice after that charge.

**Supporting findings**

* Sparse selection screened all 528 candidate interactions at K = 32 to store about 3 (G1E D-5).
* A learned contextual routing policy was 12–144 % worse than deciding or abstaining on cheap evidence, because
  exploration with delayed partial labels cost more than it learned (G1B D-2).
* Utility-sensitive recruitment carried an exploration floor of about 0.065 calls per item and did not beat simpler
  rules (G1A D-1).
* One calibration of a borrowed structure took 3.8–486 executions to pay back, or never, depending on prices; adaptive
  discovery paid calibrations on unusable structures (G1G E-1, E-2).
* Setup traffic: about 34 000 transmissions per deployment for the central directory, 39 000 for local discovery (G1B).

**Qualifying or conflicting findings**

* Selection sometimes pays: sparse selection was necessary and sufficient for discovering interactions up to 32 modes
  (G1E D-4); cost-aware borrowing saved 9 % under memory-dear prices (G1G E-2); the directory's setup was amortized
  within the deployment (G1B B).
* The headroom is real: perfect activation knowledge would need the model in only 18–22 % of decisions (G1F C-3). The
  tax is about finding that subset deployably.

**Established related fields.** Active learning; optimal experimental design; exploration–exploitation and bandit
problems; metareasoning and the value of computation; feature and model selection (sparse regression, validation).

---

## D. Revisable inheritance

**Transferred knowledge is a correctable prior unless its validity is independently guaranteed.**

Operationally: inherited parameters, transferred relations and datasheet models enter as priors that local data can
overrule, with a detection step for mismatch; they become hard constraints only when shared by construction.

**Supporting findings**

* A transferred relation fixed as a hard constraint caused persistent negative transfer that more data never repaired;
  soft-prior transfer recovered by 40 samples (G1D B-4, C-5).
* Inherited relations used as revisable priors repaired a 0.6 gain error (0.21 → 0.04; G1E E-2).
* An on-board library of prior designs was safer than a transmitted relation under mismatch (G1D D-4).

**Qualifying or conflicting findings**

* A revisable prior is still a prior: one strong prior toward the datasheet decoder, and a library of prior designs,
  never reached the floor for a borrowed structure (G1G C-1).
* The effect can be small when local data quickly dominate (G1F E-2: −0.002, CI touching 0).
* Detection has a price: a rejection check caught 77 % of harmful transfers and rejected 23 % of good ones (G1D, corrected).
* When the relation is truly shared, the hard transfer helped most at small budgets (G1D B-1, 12–20 samples).

**Established related fields.** Bayesian inference and regularization toward priors; transfer learning and negative
transfer; domain adaptation; system identification with prior knowledge.

---

## E. Contextual retention

**A retained relationship needs a validity domain, appropriate context and a mechanism for revision or rejection.**

Operationally: store what is retained explicitly, label the context it holds in, verify it against the service metric
on a schedule, and give it a path to revision (forgetting, re-identification) or rejection.

**Supporting findings**

* Learning a conflicting second context overwrote the first under fine-tuning (0.051 → 0.555); explicit per-context
  storage kept both (G1E C-6).
* After an actuator reversal a stale model was 143× worse; recursive re-identification with forgetting recovered best
  (G1F E-1).
* A once-calibrated decoder for a drifting structure ended at 0.475; verification plus recalibration ended at 0.076
  (G1G C-2).
* The forgetting factor set the trade-off between unlearning a misleading cue and retaining across quiet periods
  (G1.2 B-4, B-5; G1A C-6).
* Self-assessed usefulness of stored items (0.89–0.94) overstated audited coverage (0.12–0.48) (G1A C-4).

**Qualifying or conflicting findings**

* Validity checks can be blind: residual monitors did not see causal mismatch between contexts with identical passive
  behaviour (G1F E-3) and alarmed constantly where the model was merely approximate (G1F E).
* Per-context storage doubles storage and needs a context label (G1E C-6).
* A reversed interaction was not unlearned within 8 scenes by any method (G1E C-7).
* Retention without enough occurrences is useless: a rare cue was stored but never learned (G1A C).

**Established related fields.** Continual learning and catastrophic interference; concept drift and change detection;
adaptive filtering with forgetting; model validation and monitoring; data provenance.

---

## F. Boundary accountability

**Environmental incorporation and offloading must include interfaces, external burden, availability, recovery and
release.**

Operationally: any use of a resource outside the computing system — another processor, a network, a physical
structure — is accounted at a declared boundary that includes the interface, the burden on the resource's own
function, the cost of a fallback when access fails, and the time and cost to release it.

**Supporting findings**

* Reading a structure loaded it (a sensor changed the ladder's response by 70 %); driving it impaired its primary
  function; releasing it took 2486 samples (G1G A-4, C-6).
* Under 20 % loss of access, only a warm internal fallback met the floor, holding more storage (446 values) than
  computing internally (400) (G1G C-3). Simultaneous sharing destroyed every user's output (G1G D-2).
* Counted as free infrastructure, borrowing was cheapest in about a fifth of price space; with its elements counted,
  in 0–3 % (G1G F).
* Offloading met a deadline only where latency hid inside the task, and needed the same 400 values remotely (G1G B-5).
* Event-triggered detection moved work to the sensor front end (G1A A-1); headers were 70–83 % of transmitted values
  (G1B).

**Qualifying or conflicting findings**

* Where a structure is genuinely sunk, exclusive and long-lived, borrowing can win (the delay line in the memory-dear
  corner, G1G E, F).
* Boundaries can favour distribution: decisions kept at the nodes still happened when the sink was unreachable (G1B E-5).
* The choice of boundary decided most of the answer in G1G; the principle requires stating it, not choosing the
  widest one by default.

**Established related fields.** Life-cycle assessment; externalities in environmental economics; computation
offloading in edge and cloud systems; scheduling and contention for shared resources; safety engineering for coupled
systems.

---

## Canonical anchors (examples, not a review)

The following are widely cited starting points for the fields above. They are listed from general knowledge for
orientation and were **not** checked against publisher records at this checkpoint; verify before citing.

* R. A. Fisher (1922), on sufficiency — *On the mathematical foundations of theoretical statistics*.
* N. Tishby, F. Pereira and W. Bialek (1999), *The information bottleneck method*.
* B. C. Moore (1981), balanced truncation for linear-system model reduction.
* L. Ljung, *System Identification: Theory for the User*.
* B. Settles (2009), *Active Learning Literature Survey*.
* F. Pukelsheim, *Optimal Design of Experiments*.
* S. Russell and E. Wefald (1991), *Do the Right Thing: Studies in Limited Rationality*.
* K. J. Åström and B. Bernhardsson (2002), comparison of Riemann and Lebesgue (event-based) sampling.
* S. J. Pan and Q. Yang (2010), *A Survey on Transfer Learning*.
* J. Gama et al. (2014), *A survey on concept drift adaptation*.

The project's checked bibliography is [research/references.md](../research/references.md).
