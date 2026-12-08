# Roadmap — gates, not promises

| Gate | Deliverable | Go/no-go |
| --- | --- | --- |
| G0 (current) | Architecture, claim ledger, protocols, references | Public critique of definitions, scope, baselines |
| G1 | Reproducible digital toy models, dimensional checks, stability sweeps | Numerical convergence and matched controls |
| G2 | Low-voltage E01 fixture, schematic, BOM, power calibration | Safe repeatable measurements |
| G3 | Frozen preregistration and five comparator runs | Equal service, complete energy, honest negative results |
| G4 | Adaptive routing, bypass, fatigue and mixing ablations | Incremental measured benefit, no hidden supervisor |
| G5 | Transfer, shadow and incorporation extensions | Retention after disconnection, calibrated predictions, net benefit |
| G6 | Scaling and workload inventory | Evidence of reduced infrastructure demand, not just relocated load |

G1 progress (2026-12-08): a reproducible toy model with convergence checks, matched comparators and automated tests exists in [simulations/](simulations/README.md). Its first results do not meet the outline's decision rule (see [results](simulations/results/README.md)); G1 remains open. A G1.1 mechanism-isolation study ([report](simulations/g11/results/REPORT.md)) localizes the failure mainly to cue routing and online readout learning. G1.2 ([report](simulations/g12/results/REPORT.md)) isolates representation, supervision and learning: with matched structure, access and supervision, conventional feature banks outperform the reservoirs, so the simpler architecture is recommended for this problem class. G1A ([report](simulations/g1a/results/REPORT.md)) reframes the question substrate-agnostically — what observation, memory, communication and processing can be avoided while keeping a capability — and finds that simple conventional components (coincidence threshold + persistence, send-on-delta, bounded event stores, confidence-band recruitment) do most of the avoiding, that gating relocates work to the sensor front end and saturates under noise, and that utility-estimated recruitment does not earn its overhead here. The only benchtop question it motivates is a measured comparison of an event-triggered sensor front end against continuous digital sampling with complete energy accounting. G1B ([report](simulations/g1b/results/REPORT.md)) moves from one node to networks of 8–64 nodes and asks whether local adaptive organization of communication earns its place: nodes can discover hidden long-range relations locally, but a locally adaptive topology did not beat fixed local processing, a centrally planned link directory or centralized event-triggered processing once all transmissions were counted, was not more robust under any of 12 failure conditions, and its specialization followed sensor access rather than interaction. The recommended organization for this problem class is fixed local processing with centrally planned long-range links; G4's "adaptive routing" ablation should therefore compare against a planned-routing baseline, and G6 should treat coordination cost per correct decision as a primary scaling metric.

## Hardware track

| ID | Question | Status (2026-12-08) |
| --- | --- | --- |
| [H01](experiments/hardware/H01-selective-sensor-node/README.md) selective sensor node | Does a physically implemented selective sensor front end (comparator + persistence, with send-on-delta as a separate option) reduce complete measured energy at equivalent detection quality, compared with a competent event-driven digital implementation? | **Designed, not built, not executed.** Design package only: block diagrams, candidate circuits (ngspice with idealized models; not validated), BOM, datasheet register, prototype firmware (compiled, never run), stimulus and ground-truth method, power calibration and energy-accounting procedure, data schema, preregistration template. No measurement exists. |

H01 is the first G2-type deliverable (low-voltage fixture, schematic, BOM, power calibration) but for
the H01 question that G1A motivated, not for E01; G2 stays open until H01's calibration and
characterization steps have produced safe, repeatable measurements. "H01" is a hardware experiment
ID and is unrelated to claim H01 in the [claim ledger](RESEARCH_STATUS.md).

## Open questions

Can the nine primitives be reduced to constrained adaptive coupling? What task equivalence survives heterogeneous transfer? How should residuals represent uncertainty rather than merely amplitude? Can local normalization and credit assignment beat their own overhead? When should a system retain a rare observation despite costly storage? Can exploration be made stable and compositional? When is physical shadow modeling cheaper than a small digital predictor? Which tasks justify their boundary-to-bulk ratio? Where does communication latency dominate? Can a local discovery rule find long-range structure as fast and as cheaply as a sparse central survey (G1B says not with beacon floods)?

Start by opening issues linked to a claim ID and include evidence, an experiment, or a concrete counterexample. No dates or performance promises are implied.
