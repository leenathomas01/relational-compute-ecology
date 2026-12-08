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

G1 progress (2026-12-08): a reproducible toy model with convergence checks, matched comparators and automated tests exists in [simulations/](simulations/README.md). Its first results do not meet the outline's decision rule (see [results](simulations/results/README.md)); G1 remains open. A G1.1 mechanism-isolation study ([report](simulations/g11/results/REPORT.md)) localizes the failure mainly to cue routing and online readout learning. G1.2 ([report](simulations/g12/results/REPORT.md)) isolates representation, supervision and learning: with matched structure, access and supervision, conventional feature banks outperform the reservoirs, so the simpler architecture is recommended for this problem class. G1A ([report](simulations/g1a/results/REPORT.md)) reframes the question substrate-agnostically — what observation, memory, communication and processing can be avoided while keeping a capability — and finds that simple conventional components (coincidence threshold + persistence, send-on-delta, bounded event stores, confidence-band recruitment) do most of the avoiding, that gating relocates work to the sensor front end and saturates under noise, and that utility-estimated recruitment does not earn its overhead here. The only benchtop question it motivates is a measured comparison of an event-triggered sensor front end against continuous digital sampling with complete energy accounting.

## Open questions

Can the nine primitives be reduced to constrained adaptive coupling? What task equivalence survives heterogeneous transfer? How should residuals represent uncertainty rather than merely amplitude? Can local normalization and credit assignment beat their own overhead? When should a system retain a rare observation despite costly storage? Can exploration be made stable and compositional? When is physical shadow modeling cheaper than a small digital predictor? Which tasks justify their boundary-to-bulk ratio? Where does communication latency dominate?

Start by opening issues linked to a claim ID and include evidence, an experiment, or a concrete counterexample. No dates or performance promises are implied.
