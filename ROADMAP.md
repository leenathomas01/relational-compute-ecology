# Roadmap — gates, not promises

**Status at the v0.2.0 checkpoint (2026-12-11, draft for review).** The first numerical research programme (ten
modules, G1–G1G) is complete. No hardware has been built, nothing physical has been measured, and no
infrastructure-scale question has been addressed. The evidence-informed architecture is in
[architecture/v0.2.0.md](architecture/v0.2.0.md); the programme summary in
[research/FIRST_NUMERICAL_PROGRAMME.md](research/FIRST_NUMERICAL_PROGRAMME.md).

## Tracks

| Track | Status | Next step |
| --- | --- | --- |
| **Completed numerical evidence** | First numerical programme complete: G1, G1.1, G1.2, G1A, G1B, G1C, G1D, G1E, G1F, G1G. Conventional mechanisms were recommended in every module; physical-style mechanisms received negative or narrow conditional evidence for the tested implementations. | None required. New numerical modules only with a specific reason (see "Simplest useful next tests"). |
| **Unresolved methodological limitations** | Indexed in [research/AUDIT_REGISTER.md](research/AUDIT_REGISTER.md). Open items include rare-event retention under capacity pressure (G1A-2), discovery-message timing in G1B (G1B-3), the coarse budget grid in G1D (G1D-2), the B-1 comparator scope in G1G (G1G-1), and programme-level multiplicity (X-3). | Independent review of the register; targeted sensitivity analyses only if a reviewer judges an item decision-relevant. |
| **Hardware characterization** | HW01 (selective sensor node): designed, pre-construction audited, firmware compiled, synthetic tests passed; **not built, not executed, no physical measurements**. | Independent human electrical review, then the mandatory bench characterization steps. |
| **Independent reproduction** | None recorded. All numerical work was AI-assisted; no independent human review or reproduction is recorded in this repository. | Reproduce at least one module end to end on another machine by another person. |
| **Integrated architectural evaluation** | Not started. The v0.2.0 architecture has never been evaluated as a whole. | Only after hardware review and one independent reproduction (stop/go below). |
| **Infrastructure-scale evidence** | None. Claim H07 is entirely untested. | No work until a measured kernel shows a complete-cost advantage (see below). |

## Simplest useful next tests, with stop/go criteria

These are ordered. Each has an explicit condition for continuing and for stopping. None is a promise or a date.

1. **Independent human electrical review of HW01.** A qualified person reviews the [safety limits](experiments/hardware/H01-selective-sensor-node/docs/SAFETY.md),
   [circuits](experiments/hardware/H01-selective-sensor-node/docs/CIRCUITS.md), [BOM](experiments/hardware/H01-selective-sensor-node/docs/BOM.md)
   and [bench checklist](experiments/hardware/H01-selective-sensor-node/docs/BENCH_CHECKLIST.md).
   * **Go** to characterization when the reviewer records no unresolved safety or circuit issue.
   * **Stop** (revise the design, no power applied) on any unresolved safety issue.
2. **HW01 characterization (bench checklist §0–§9).** Measure the shared floor (K0), ADC charge per conversion at each
   sampling rate (K2, the central unknown), analog front-end current and trip levels (K1), wake charge (K4), DMA overhead
   (K3) and LPCOMP (K5).
   * **Go** to a confirmatory run only when every mandatory item passes, the instrument chain meets its uncertainty
     target, scoring and statistics tests pass on the analysis machine, and the preregistration is completed and committed
     with firmware hashes (the checklist's gate).
   * **Stop and report** if the instrument cannot resolve the expected differences ("not resolvable with this
     instrument"), or if characterization alone places the analog front end outside any plausible break-even (G1A: a
     front-end operation must cost less than about 5–17× a downstream operation).
3. **HW01 confirmatory run.** Mutually exclusive energy verdicts with margins 0.80 / 1.25, after the quality gate and
   the information gate ([metrics and criteria](experiments/hardware/H01-selective-sensor-node/docs/METRICS_AND_CRITERIA.md)).
   * **Go** to a revised node (custom board, two-sensor coincidence) only on "C practically lower" for the
     best-system question at equivalent quality and information.
   * **Stop** the analog-front-end branch, and record a negative result, on "practically equivalent" or "C practically
     higher".
4. **Independent reproduction of one or two modules.** Candidates: G1.2 (the central representation result) and G1G
   (fast to run). Run the module's tests and scripts from a clean checkout.
   * **Go**: reproduced verdicts and numbers within reported intervals (platform-level last-bit differences aside).
   * **Stop** relying on that module in the architecture, and open an audit item, on any unexplained discrepancy.
5. **One integrated evaluation (only after 1–4).** One task; the v0.2.0 assembly of conventional defaults against a
   strong monolithic conventional design for the same task, under a preregistered service contract and complete
   resource vector.
   * **Go** to further architectural work only if the assembly meets the service contract without being dominated on
     the resource vector.
   * **Stop** architecture-level claims, and report, if it is dominated.
6. **Delay-medium measurement (low priority, conditional).** From G1G: drive and sensing energy per sample of one real,
   already installed delay medium against digital retention energy, plus impairment of its own traffic and its drift
   rate. **Go** only if a specific application with expensive retention and exclusive access exists. No hardware
   package is to be developed for it now.

## Infrastructure-scale evidence still required

Before any statement about reduced centralized workload (H07): a measured kernel with a complete-cost advantage; a
workload inventory and the deployable fraction; coordination cost per correct decision as networks grow (G1B's
metric); availability and fallback costs; lifecycle impacts; and rebound effects. None of this exists.

## Original gate table (v0.1.0, preserved) and status

| Gate | Deliverable | Go/no-go |
| --- | --- | --- |
| G0 (current) | Architecture, claim ledger, protocols, references | Public critique of definitions, scope, baselines |
| G1 | Reproducible digital toy models, dimensional checks, stability sweeps | Numerical convergence and matched controls |
| G2 | Low-voltage E01 fixture, schematic, BOM, power calibration | Safe repeatable measurements |
| G3 | Frozen preregistration and five comparator runs | Equal service, complete energy, honest negative results |
| G4 | Adaptive routing, bypass, fatigue and mixing ablations | Incremental measured benefit, no hidden supervisor |
| G5 | Transfer, shadow and incorporation extensions | Retention after disconnection, calibrated predictions, net benefit |
| G6 | Scaling and workload inventory | Evidence of reduced infrastructure demand, not just relocated load |

| Gate | Status at v0.2.0 |
| --- | --- |
| G0 | Delivered at v0.1.0 (`ce7ad32`); public critique remains open. |
| G1 | **Numerical programme complete.** Reproducible models with convergence checks and matched controls exist for ten modules. The founding controller did not meet its decision rule; the go/no-go concerned numerical soundness, not success of the mechanism. |
| G2 | **Open.** HW01 is a G2-type deliverable for the G1A question, not for E01: design only. G2 stays open until safe, repeatable measurements exist. |
| G3 | **Open.** No comparator run on hardware. |
| G4 | **Not prioritized.** Adaptive routing (G1B), bypass and fatigue (G1), and mixing (G1E) received negative numerical evidence; a hardware ablation would need a new reason. |
| G5 | **Open physically; narrowed numerically.** Transfer (G1D), shadows (G1F) and incorporation (G1G) were tested numerically with negative or narrow conditional results. Only the low-priority delay-medium measurement remains as a physical candidate. |
| G6 | **Open; untested.** |

## Hardware track

| ID | Question | Status |
| --- | --- | --- |
| [HW01](experiments/hardware/H01-selective-sensor-node/README.md) selective sensor node (directory `H01-selective-sensor-node`) | Does a physically implemented selective sensor front end (comparator + persistence, with send-on-delta as a separate option) reduce complete measured energy at equivalent detection quality, compared with a competent event-driven digital implementation? | **Designed, pre-construction audited (2026-12-09), firmware compiled, synthetic tests passed; not built, not executed, no physical measurements.** [Bench checklist](experiments/hardware/H01-selective-sensor-node/docs/BENCH_CHECKLIST.md) · [BOM](experiments/hardware/H01-selective-sensor-node/docs/BOM.md) · [safety](experiments/hardware/H01-selective-sensor-node/docs/SAFETY.md) · [reproduction](experiments/hardware/H01-selective-sensor-node/docs/REPRODUCTION.md) · [audit and unresolved risks](experiments/hardware/H01-selective-sensor-node/docs/AUDIT_2026-12-09.md) |

"HW01" is used from v0.2.0 on for the hardware experiment, to distinguish it from claim H01 in the
[claim ledger](RESEARCH_STATUS.md); the directory keeps its original name so that links remain valid. No second hardware
package is planned.

## Open questions

What remains open after the numerical programme is listed in the [architecture](architecture/v0.2.0.md#11-open-questions)
and the [claim matrix](research/CLAIM_MATRIX.md). The original v0.1.0 open questions, with the answers the programme
gave in parentheses, are preserved below.

Can the nine primitives be reduced to constrained adaptive coupling? What task equivalence survives heterogeneous transfer (G1D: an exact dimensionless invariant does, with a small, short-lived benefit; waveforms do not)? How should residuals represent uncertainty rather than merely amplitude? Can local normalization and credit assignment beat their own overhead? When should a system retain a rare observation despite costly storage? Can exploration be made stable and compositional (G1C: bounded non-reciprocal exploration was stable enough but not useful)? When does composition of acquired relations generalize (G1E: when the interaction law is shared, compact and identified by the curriculum — not through physical mixing)? When is physical shadow modeling cheaper than a small digital predictor (G1F: not shown — the shadow matched or trailed the same model run digitally, and selective activation could not be targeted)? Which tasks justify their boundary-to-bulk ratio? Where does communication latency dominate? Can a local discovery rule find long-range structure as fast and as cheaply as a sparse central survey (G1B says not with beacon floods)?

Start by opening issues linked to a claim ID and include evidence, an experiment, or a concrete counterexample. No dates or performance promises are implied.

## Progress log (preserved from earlier checkpoints)

G1 progress (2026-12-08): a reproducible toy model with convergence checks, matched comparators and automated tests exists in [simulations/](simulations/README.md). Its first results do not meet the outline's decision rule (see [results](simulations/results/README.md)); G1 remains open. A G1.1 mechanism-isolation study ([report](simulations/g11/results/REPORT.md)) localizes the failure mainly to cue routing and online readout learning. G1.2 ([report](simulations/g12/results/REPORT.md)) isolates representation, supervision and learning: with matched structure, access and supervision, conventional feature banks outperform the reservoirs, so the simpler architecture is recommended for this problem class. G1A ([report](simulations/g1a/results/REPORT.md)) reframes the question substrate-agnostically — what observation, memory, communication and processing can be avoided while keeping a capability — and finds that simple conventional components (coincidence threshold + persistence, send-on-delta, bounded event stores, confidence-band recruitment) do most of the avoiding, that gating relocates work to the sensor front end and saturates under noise, and that utility-estimated recruitment does not earn its overhead here. The only benchtop question it motivates is a measured comparison of an event-triggered sensor front end against continuous digital sampling with complete energy accounting. G1B ([report](simulations/g1b/results/REPORT.md)) moves from one node to networks of 8–64 nodes and asks whether local adaptive organization of communication earns its place: nodes can discover hidden long-range relations locally, but a locally adaptive topology did not beat fixed local processing, a centrally planned link directory or centralized event-triggered processing once all transmissions were counted, was not more robust under any of 12 failure conditions, and its specialization followed sensor access rather than interaction. The recommended organization for this problem class is fixed local processing with centrally planned long-range links; G4's "adaptive routing" ablation should therefore compare against a planned-routing baseline, and G6 should treat coordination cost per correct decision as a primary scaling metric. G1C ([report](simulations/g1c/results/REPORT.md)) tests the untested exploration branch on constraint solving: coupled phase oscillators behave exactly as their gradient-flow analysis predicts, but bounded non-reciprocal exploration (W = S + a(t)A, global, local, periodic or random triggering) adds no independent utility; reciprocal relaxation with restarts matches it, simulated annealing and local search dominate by two orders of magnitude, and persistent physical state adds nothing beyond an ordinary warm start. G4's exploration ablation is therefore not a priority; any physical constraint-solving demonstrator should compare a reciprocal oscillator array plus digital controller against a conventional solver on an explicit time-to-solution and complete-energy basis. G1D ([report](simulations/g1d/results/REPORT.md)) asks whether a task-relevant relation learned in one dynamical substrate transfers to a different one after the source is disconnected: RLC circuits and mass-spring-dampers correspond exactly after nondimensionalization, and transmitting a single dimensionless value (the damping ratio) improves a recipient's prediction at small calibration budgets and survives disconnection, but it does not reach the quality floor, does not reduce the data needed to reach it, fades after 50 own samples, and causes persistent negative transfer when the relation is not shared; waveforms, coefficients and templates transfer worse. The recommended method remains conventional system identification, with transfer only as a soft prior plus a detection step; G1D motivates no benchtop experiment. G1E ([report](simulations/g1e/results/REPORT.md)) asks whether independently acquired relationships combine into capabilities on unfamiliar combinations and whether physical-style mixing earns its cost: a conventional compositional model with a few shared interaction parameters generalizes to combinations never seen together, retains the capability, absorbs a new component from one example and composes three stages; physical-style mixing only matches it when one rule fits every pair and is worse than no interaction otherwise, and generating combinations on persistent residual error fails from 8 modes on while sparse selection scales to 32. Retention needs stored parameters, conflicting contexts need explicit separation, and inherited relations should be revisable. G1E motivates no benchtop experiment. G1F ([report](simulations/g1f/results/REPORT.md)) asks whether selectively building and evolving a model of alternative interventions earns its full cost: evaluating interventions with an identified reduced-order model is clearly worth it once the intervention law is identified from unconfounded excitation, but a decoupled physical-style shadow adds no decision benefit over the same model run conventionally, no deployable trigger finds the minority of decisions where computation matters, on-demand estimation makes continuous synchronization unnecessary, and residual monitors cannot detect causal mismatch. G1F motivates no benchtop experiment. G1G ([report](simulations/g1g/results/REPORT.md)), the last numerical gate before the v0.2.0 consolidation, asks whether borrowing the dynamics of existing passive structures yields net computational utility: the structures perform their transformations exactly and calibrated borrowing can reduce internal storage (delay) or narrowly undercut a reduced-order filter (half-order integration), but the saving is moved into actuation, observation, calibration, impairment of the structure's own function and release; it disappears under intermittent or shared access because a safe fallback restores the internal buffer, and it wins about a fifth of sampled price space only when the structure is treated as free infrastructure. Internal computation remains the default. G1G motivates no benchtop experiment beyond, if ever pursued, measuring drive and sensing cost per sample of one real delay medium against digital retention cost.

Hardware track as recorded on 2026-12-09 (preserved):

| ID | Question | Status (2026-12-08) |
| --- | --- | --- |
| [H01](experiments/hardware/H01-selective-sensor-node/README.md) selective sensor node | Does a physically implemented selective sensor front end (comparator + persistence, with send-on-delta as a separate option) reduce complete measured energy at equivalent detection quality, compared with a competent event-driven digital implementation? | **Designed and pre-construction audited (2026-12-09); not built, not executed.** Design package only ([audit](experiments/hardware/H01-selective-sensor-node/docs/AUDIT_2026-12-09.md), [bench checklist](experiments/hardware/H01-selective-sensor-node/docs/BENCH_CHECKLIST.md)): block diagrams, candidate circuits (ngspice with idealized models; not validated), BOM, datasheet register, prototype firmware (compiled, never run), stimulus and ground-truth method, power calibration and energy-accounting procedure, data schema, preregistration template. No measurement exists. |

H01 is the first G2-type deliverable (low-voltage fixture, schematic, BOM, power calibration) but for
the H01 question that G1A motivated, not for E01; G2 stays open until H01's calibration and
characterization steps have produced safe, repeatable measurements. "H01" is a hardware experiment
ID and is unrelated to claim H01 in the [claim ledger](RESEARCH_STATUS.md).

*Note added at v0.2.0:* "absorbs a new component from one example" in the G1E sentence above means one supervised scene of 512 samples ([audit item G1E-4](research/AUDIT_REGISTER.md)). "G1 remains open" was the status on 2026-12-08; see the gate status table above for the current reading.
