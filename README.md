# Project ABYSS — Relational Compute Ecology (RCE)

**Don't simulate what reality can compute for you.**  
*But measure the cost of asking reality, too.*

v0.2.0 evidence-informed checkpoint — **draft for review**, 2026-12-11 · Founding proposal v0.1.0: commit
[`ce7ad32`](https://github.com/leenathomas01/relational-compute-ecology/tree/ce7ad32) (2026-12-08) · Open research
programme · Apache-2.0

> **What this repository is.** An open research programme investigating computational restraint and resource-aware
> architecture: how little a system needs to observe, store, transmit, compute and borrow from its environment to
> deliver a declared service, once every cost is counted. It contains a founding speculative proposal, ten preregistered
> numerical studies (mostly negative or narrowly conditional for the proposal's own mechanisms), an evidence-informed
> architecture, and one hardware design that has not been built.
>
> **What it is not.** It is not a demonstrated replacement for data centres or for any computing infrastructure. It
> contains no physical measurement, no energy result and no hardware-speed result.

## Five-minute overview

**The founding idea (v0.1.0).** Instead of sensing, digitizing, storing and computing everything, let appropriate
physical dynamics — reservoirs, oscillators, passive structures, decoupled "shadow" surrogates — do part of the work,
and escalate to conventional computation only when needed.

**What was done.** Ten digital simulation modules (G1–G1G). From G1.1 on, each froze its protocol, criteria and fresh
held-out seeds before running, compared one proposed mechanism against the strongest conventional method available,
and published negative results and errata alongside positive ones.

**Principal findings.** All are simulation results within specified benchmarks, not physical measurements.

* **Every module's recommendation was a conventional mechanism; the proposal's own mechanisms were at best narrowly
  conditional.** Tuned feedback control beat the founding controller (G1); conventional causal feature banks beat
  physical-style reservoirs (G1.2); centrally planned links beat locally adaptive topology (G1B); simulated annealing
  beat oscillator exploration (G1C); system identification was recommended over cross-substrate transfer, which helped
  only briefly (G1D); shared-parameter compositional models beat physical mixing (G1E); a small conventional model
  matched or beat a decoupled shadow (G1F); internal computation beat borrowing passive structures in most of sampled
  price space, although borrowing narrowly saved internal resources on one task (G1G).
* **Restraint worked mainly by choosing simpler mechanisms.** A threshold-with-persistence detector matched learned
  detectors with about 7–24× fewer modeled downstream operations; a 60-value event store matched an 18 000-value
  history; a reduced-order model decided as well as the full one (G1A, G1F).
* **Selective activation mostly relocated or failed to save work.** Gating moved work to the sensor front end and
  saturated under noise (G1A). No deployable trigger kept full decision quality at a 25 % compute budget; evaluating
  the small model every time was better (G1F).
* **Borrowed physics is real but narrow.** Existing structures do compute; using them moves cost into actuation,
  observation, calibration, impairment of their own function, fallback and release (G1G).
* **Some ideas survive in conventional form:** decision-relevant sufficiency, bounded explicit memory with explicit
  forgetting, revisable (soft-prior) transfer, identifiable compositional models, and abstention when causal structure
  is ambiguous.

**What it changes.** The [v0.2.0 architecture](architecture/v0.2.0.md) keeps the founding question but uses competent
conventional mechanisms as defaults, treats physical implementations as candidates that must pass a substitution test,
and does not make conditional activation the default.

**What is still open.** Every physical and energy question. The only hardware package (HW01) is designed but not built.

## Reading paths

| If you want… | Read |
| --- | --- |
| **The five-minute version** | This page, then the [claim matrix](research/CLAIM_MATRIX.md) §3 |
| **The original speculative architecture (v0.1.0)** | [Manifesto](MANIFESTO.md) · [specification](architecture/specification.md) · [nine primitives](primitives/README.md) · [formal sketch](mathematics/formal-model.md) · [mechanisms](mechanisms/README.md) · [origins](origins/abyss-checkpoint.md) — preserved as written at [`ce7ad32`](https://github.com/leenathomas01/relational-compute-ecology/tree/ce7ad32) |
| **The evidence-informed v0.2.0 architecture** | [architecture/v0.2.0.md](architecture/v0.2.0.md) · [six design principles](architecture/design-principles.md) · [resource accounting v0.2](energy-accounting/resource-accounting-v0.2.md) · [changelog](CHANGELOG.md) |
| **The complete numerical programme** | [research/FIRST_NUMERICAL_PROGRAMME.md](research/FIRST_NUMERICAL_PROGRAMME.md), then each module's report via the [simulation index](simulations/README.md) |
| **Reproduction and methodological audits** | [Audit register](research/AUDIT_REGISTER.md) · [claim ledger](RESEARCH_STATUS.md) · module READMEs (commands, configs, seeds) · per-module errata |
| **Hardware builder entry point (HW01)** | [HW01 package](experiments/hardware/H01-selective-sensor-node/README.md) · [bench checklist](experiments/hardware/H01-selective-sensor-node/docs/BENCH_CHECKLIST.md) · [BOM](experiments/hardware/H01-selective-sensor-node/docs/BOM.md) · [safety limits](experiments/hardware/H01-selective-sensor-node/docs/SAFETY.md) · [reproduction](experiments/hardware/H01-selective-sensor-node/docs/REPRODUCTION.md) · [audit and unresolved measurement requirements](experiments/hardware/H01-selective-sensor-node/docs/AUDIT_2026-12-09.md) |
| **What happens next** | [Roadmap](ROADMAP.md) (tracks, simplest next tests, stop/go criteria) |
| **How to contribute** | Below, and [CONTRIBUTING.md](CONTRIBUTING.md) |

Also preserved from v0.1.0: [experimental protocol](experiments/optical-benchmark.md) ·
[transfer and shadow experiments](experiments/transfer-and-shadows.md) · [energy accounting](energy-accounting/README.md) ·
[failure register](failure-modes/README.md) · [applications](applications/README.md) · [glossary](GLOSSARY.md) ·
[literature](research/references.md).

## Hardware status: HW01

**Designed, pre-construction audited, firmware compiled, synthetic tests passed — not built, not executed, no
physical measurements.** HW01 asks whether a comparator-and-persistence sensor front end uses less complete measured
energy than a competent event-driven digital design at equivalent detection quality. The next physical step is an
**independent human electrical review**, then the mandatory characterization steps in the
[bench checklist](experiments/hardware/H01-selective-sensor-node/docs/BENCH_CHECKLIST.md). The directory keeps its
original name `H01-selective-sensor-node`; "HW01" distinguishes it from claim H01 in the ledger.

## How to contribute

Results that narrow the design space are progress, including results against this project.

* **A counterexample.** Name the claim, primitive or mechanism in the [claim matrix](research/CLAIM_MATRIX.md), and give
  the benchmark, comparator and evidence that would move it to a different category.
* **An independent reproduction.** Run a module's tests and scripts from a clean checkout (commands in each module's
  README) and report agreement or disagreement with the committed numbers, with your platform and library versions.
  A disagreement becomes an [audit register](research/AUDIT_REGISTER.md) item.
* **A negative result.** Report it with the same care as a positive one: preregistration, comparator, complete
  accounting, and what would have counted as success.
* **A stronger baseline.** If a comparator in any module was weak, show a better one; the recommendation follows the
  stronger comparator.
* **A physical measurement.** Follow the HW01 bench checklist and safety limits, and keep measurements separate from
  estimates and simulations.

Open an issue linked to a claim ID. See [CONTRIBUTING.md](CONTRIBUTING.md) for provenance, licensing and safety
expectations.

## The original inversion (v0.1.0, preserved)

Instead of sensing, digitizing, transmitting, storing and reconstructing everything by default, let appropriate physical dynamics resolve what they can; escalate unresolved tasks only when justified. A digital verifier or symbolic solver remains available for precision, detached reasoning and safety. The physical world is a computational partner, not free memory.

```mermaid
flowchart TD
    E[Environment / permitted external resources] <-->|physical coupling| B[Boundary membrane]
    B <-->|observations and actions| R[Heterogeneous adaptive reservoirs]
    R -->|residual and uncertainty| M[Additional local reservoirs]
    R <-->|bounded transfer| S[Isolated shadow reservoirs]
    R <-->|typed requests and results| D[Symbolic core]
    B --> O[Independent observer and hard safety limits]
    O -->|enforced constraints| B
```

The diagram describes responsibilities, not a centralized scheduler. Safety interlocks are intentionally not emergent.
At v0.2.0 the reservoirs, residual recruitment and shadow reservoirs are replaced by conventional defaults; see
[architecture/v0.2.0.md §2](architecture/v0.2.0.md#2-from-v010-to-v020).

The v0.1.0 testability criteria still apply, and the numerical programme was run against them:

* A physical front end must beat an optimized event-driven digital baseline, not merely continuous polling.
* A locally adaptive network must demonstrate measurable specialization, transfer or composition beyond a well-tuned conventional controller.
* Every gain must survive interface, actuation, idle, drift, learning, verification and lifecycle accounting.
* Negative results, including cases where ordinary analog or digital control wins, are first-class contributions.

The original v0.1.0 abstract is in this file at commit
[`ce7ad32`](https://github.com/leenathomas01/relational-compute-ecology/blob/ce7ad32/README.md).

## Project posture

We welcome skeptics, physicists, control engineers, circuit designers, computer scientists and people with a working multimeter. A result that narrows the design space is progress. Do not claim novelty merely because an established mechanism has acquired an evocative name. The six design principles in v0.2.0 restate established ideas; they are not ABYSS inventions.

Maintained by the repository owner and contributors. Cite an exact commit when referring to the proposal or the evidence; no release or version tag has been created for v0.2.0. See [LICENSE](LICENSE).

## Research collaboration and provenance

Project ABYSS was initiated and is maintained by [leenathomas01](https://github.com/leenathomas01). AI-assisted contributions are acknowledged by role:

- **ChatGPT (OpenAI):** architectural synthesis, initial research documentation, experimental design, hypothesis refinement and critical review of numerical findings.
- **Grok (xAI):** initial three-timescale numerical model outline.
- **Claude (Anthropic):** implementation, execution, testing and reporting of the G1–G1G numerical investigations, including negative results, errata and methodological corrections; design package and pre-construction audit for hardware experiment HW01 (not built or executed); the v0.2.0 consolidation documents.

These acknowledgments identify assistance, not institutional sponsorship, endorsement, independent peer review or human authorship. **AI-assisted work is not independent human review:** at this checkpoint no independent human review of the numerical programme, and no independent reproduction, is recorded in this repository. The project maintainer and human contributors retain responsibility for published claims. See the [origin record](origins/abyss-checkpoint.md), [claim ledger](RESEARCH_STATUS.md) and commit history for provenance.

## Research keywords

Physical computing · embodied computation · computational ecology · computational avoidance · computational restraint · event-driven computing · edge computing · energy-efficient computing · neuromorphic computing · reservoir computing · adaptive systems · dynamical systems · distributed computing · signal processing · information theory · resource-aware computing · open research · reproducible research · negative results · alternative computing architectures.
