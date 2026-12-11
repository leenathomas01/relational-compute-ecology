# Complete cost or it doesn't count

> **v0.1.0 protocol, still in force.** Extended at v0.2.0 by [resource-accounting-v0.2.md](resource-accounting-v0.2.md) (resource categories, perspectives, task-constrained optimization, avoided vs relocated computation).

Primary criterion: performance-constrained total resource cost over a common operating horizon. Compare equal service, error distribution, throughput, response deadlines, reliability and availability.

Partition energy at a declared physical boundary into encoding/sensing, reservoir dynamics, memory, communication, adaptation, verification, maintenance/calibration, actuation and shared infrastructure. Include idle, power conversion and cooling when relevant. Avoid double-counting components that perform several functions; measure total supply energy first and allocate subcategories second.

For measured rails, E = sum of integrals of V(t) I(t) dt. Treat bidirectional flow explicitly; distinguish energy drawn, recovered and dissipated. Include the incremental external energy burden of environmental coupling and distinguish experimental fixture energy from the candidate system. Report both operational energy and lifecycle sensitivity (fabrication, replacement, resource use, maintenance) if data permit. No claim of zero-cost access or energy.

## Break-even toy model

Normalize the conventional energy to E0. Let f be the fraction of baseline energy that is eligible for substitution, k the realized substrate efficiency ratio for that fraction, and h incremental normalized overhead. Then

E_RCE/E0 = (1-f) + f/k + h.

Break-even: h < f(1-1/k). For f=0.7, k=10, h=0.12 the ratio is 0.49 (51% reduction). These are hypothetical numbers, not measurements. f refers to energy, not task count or FLOPS. Avoided work can be analyzed separately or included in f with a justified counterfactual. If k=1, positive overhead cannot win.

The boundary-to-bulk heuristic favors many useful transformations per costly interface crossing; it is not a theorem. Measure actual transduction, control and readout costs, not a proxy for internal operations. An architecture may increase energy while improving another metric: report the trade-off rather than claiming efficiency.

Landauer's ideal bound of k_B T ln 2 concerns logically irreversible erasure of an equiprobable bit under specified thermodynamic conditions. Passive decay can avoid an actively powered deletion operation but still dissipates energy and loses recoverability. Static storage need not consume fundamental maintenance energy, yet real retention, protection and reading may. Thermal fluctuations are not an unlimited work source.

Do not extrapolate benchtop savings to data-centre capacity without a workload inventory, deployable fraction, networking and availability assumptions, lifecycle impacts and rebound effects.
