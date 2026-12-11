# Changelog

No release or version tag has been created. Cite commits.

## v0.2.0 — evidence-informed architectural checkpoint (unreleased; draft for review, 2026-12-11)

A scientific consolidation of the first numerical research programme. **No new experiment was run**: no held-out
evaluation, no new simulation family, no measurement. Every number in the new documents is copied from committed
reports, criteria files or errata, except one item of arithmetic on committed numbers that is labelled as such
(audit item G1F-4).

### What changed from the founding proposal

The founding proposal (v0.1.0, commit [`ce7ad32`](https://github.com/leenathomas01/relational-compute-ecology/tree/ce7ad32))
asked whether computation can be reduced by letting physical dynamics do part of it. Ten preregistered numerical modules
found that, in the tested benchmarks, the proposal's own mechanisms did not beat competent conventional ones. v0.2.0
keeps the question and changes the architecture:

* **Principal architectural changes.**
  * RCE is restated as a substrate-agnostic architecture for allocating observation, representation, memory,
    communication, computation and environmental access under explicit service and resource constraints.
  * Competent conventional mechanisms are the default for every component. Physical implementations are
    interchangeable candidates admitted only through a substitution test (same service, strongest comparator,
    constructed-equivalent control, complete resource vector, robustness, physical measurement for physical claims).
  * Conditional activation is not the default; cheap reduced-order models run always-on (G1F).
  * Reservoirs → causal feature banks; metabolic memory → bounded explicit stores and persistent context-specific
    parameters; residual recruitment → explicit selection among distinct responses to uncertainty, with abstention;
    shadow reservoirs → conventional reduced-order intervention evaluation; exploration regime removed; incorporation →
    an environmental access port, off by default; the symbolic core becomes the default substrate.
* **Surviving functional principles** (engineering synthesis, not novel): computational restraint, decision-relevant
  sufficiency, the selection tax, revisable inheritance, contextual retention, boundary accountability.
* **Rejected or deprioritized mechanisms** (for the tested implementations): the integrated three-timescale controller;
  one-step residual cascades and residual- or error-triggered recruitment; fatigue and three-factor relevance gating;
  physical-style reservoirs as default representation; learned surprise gates; locally adaptive topology; bounded
  non-reciprocal exploration and persistent physical state; synchronization and hard-constraint transfer; error-gated
  physical mixing and residual-triggered generation; decoupled physical shadows and residual-triggered activation;
  datasheet-only decoders and simultaneous sharing of borrowed structures.
* **Unresolved.** Integrated evaluation of the architecture; a deployable rule for selecting among responses to
  uncertainty; rare-event retention under capacity pressure; all physical costs and every energy question; independent
  reproduction and review; infrastructure scale (H07).
* **What still requires physical observation.** Everything physical. First: HW01's shared floor, ADC charge per
  conversion, analog front-end current and trip levels, wake charge and DMA overhead, then complete measured energy at
  equivalent quality and information. Later and conditional: drive and sensing energy, impairment and drift of one real
  delay medium (G1G).

### Added

* [`architecture/v0.2.0.md`](architecture/v0.2.0.md) — the evidence-informed architecture.
* [`architecture/design-principles.md`](architecture/design-principles.md) — six design principles traced to supporting
  and conflicting findings, with related established fields.
* [`research/FIRST_NUMERICAL_PROGRAMME.md`](research/FIRST_NUMERICAL_PROGRAMME.md) — one summary of all ten modules.
* [`research/CLAIM_MATRIX.md`](research/CLAIM_MATRIX.md) — historical checkpoint, status categories, and the
  evidence-to-architecture matrix for founding claims, primitives and mechanisms.
* [`research/AUDIT_REGISTER.md`](research/AUDIT_REGISTER.md) — consolidated methodological audit. Two items were
  identified during consolidation and are labelled as such (G1B-3 discovery-message timing; G1F-4 amortization
  horizon arithmetic).
* [`energy-accounting/resource-accounting-v0.2.md`](energy-accounting/resource-accounting-v0.2.md) — resource
  categories, perspectives, task-constrained optimization, avoided vs relocated computation.
* `CHANGELOG.md` — this file.

### Changed

* `README.md` — new entry point (status, five-minute overview, reading paths, HW01 status, how to contribute). The
  tagline, collaboration acknowledgments, licence and research keywords are kept; "computational restraint" was added
  to the keywords; Claude's acknowledged role was updated to cover G1–G1G and this consolidation; the distinction
  between AI-assisted work and independent human review is stated. The v0.1.0 inversion diagram is kept; the original
  abstract is linked at `ce7ad32`.
* `ROADMAP.md` — numerical programme marked complete; tracks for unresolved limitations, hardware characterization,
  independent reproduction, integrated evaluation and infrastructure scale; ordered next tests with stop/go criteria.
  The original gate table, open questions and progress log are preserved; hardware, physical-energy and scaling gates
  remain open.
* `RESEARCH_STATUS.md`, `simulations/README.md`, the HW01 README — a v0.2.0 note at the top; existing content unchanged.
* `architecture/specification.md`, `primitives/README.md`, `mechanisms/README.md`, `energy-accounting/README.md` — a
  one-line pointer to the v0.2.0 documents; content otherwise unchanged since `ce7ad32`.

### Preserved

All founding documents, every module's code, configurations, results, reports, criteria files, errata and negative
results, the H01/HW01 design package and its audit. `CITATION.cff` still says version 0.1.0; it should be updated only
when the checkpoint is accepted and released.

### Verification performed for this checkpoint

* **Relative links and anchors** in every new or modified document resolve to existing files and headings
  (scripted check). **Commit references** resolve in the repository history (`git cat-file`).
* **Quantitative summaries** were spot-checked against the source reports and criteria files.
* **Test suites executed** (Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1, Numba 0.68.1), all passing:

  | Suite | Tests passed |
  | --- | --- |
  | G1 (`simulations/tests`) | 32 |
  | G1.1 | 32 |
  | G1.2 | 31 |
  | G1A | 28 |
  | G1B | 23 |
  | G1C | 14 |
  | G1D | 19 |
  | G1E | 11 |
  | G1F | 12 |
  | G1G | 11 |
  | HW01 analysis tools (`experiments/hardware/H01-selective-sensor-node/tests`) | 63 |
  | **Total** | **276** |

* **Not executed:** no experiment script, held-out run or criteria script was re-run; the HW01 firmware was not
  recompiled (no ARM toolchain in this environment) and no circuit simulation was re-run (no ngspice). Expected
  RuntimeWarnings appear in the G1D and G1F suites, from tests that deliberately exercise NaN and divergent cases.

## Between v0.1.0 and v0.2.0 (research commits)

| Commit | Content |
| --- | --- |
| `f286e66`, `bd5838e` | Minimal three-timescale outline (G1 specification) |
| `b8957ba` | G1 model and results |
| `bb5665b`, `e84cf0a` | G1.1 preregistration, results |
| `eeb6c78`, `eb706d5` | G1.2 preregistration, results (with G1.1 `max_abs_x` erratum) |
| `70949b5` | Collaboration acknowledgments and keywords |
| `05b2522`, `5e81113` | G1A preregistration, results (with G1.2 A-4 addendum) |
| `81e35e8`, `d66c4f6` | G1B preregistration, results |
| `c050439` | H01/HW01 design package |
| `82a06b7`, `daef615`, `b206902` | G1C preregistration, results, rounding erratum |
| `42a8873` | H01/HW01 pre-construction audit |
| `8a1be91`, `74c0f25` | G1D preregistration, results (with REJ erratum) |
| `882a6a3`, `397e1f7` | G1E preregistration, results |
| `457a911`, `787345d`, `d2c0051` | G1F preregistration, results, non-finite audit |
| `5957ba1`, `0f8f85e` | G1G preregistration, results |

## v0.1.0 — The Abyss Checkpoint (2026-12-08)

Commit [`ce7ad32`](https://github.com/leenathomas01/relational-compute-ecology/tree/ce7ad32): founding architecture,
manifesto, nine primitives, formal sketch, mechanism catalogue, experimental protocols, energy accounting, failure
register, origin record, claim ledger and roadmap. Conceptual checkpoint; no implementation or measurement.
