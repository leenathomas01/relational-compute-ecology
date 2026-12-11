# Nine candidate primitives

> **Historical v0.1.0 text; content unchanged since `ce7ad32` apart from this note.** For each primitive's evidence and current status see the [claim matrix](../research/CLAIM_MATRIX.md#4-primitives).

This is a provisional design vocabulary, not a proof of minimality or independence.

| Primitive | Role | Operational test | Caveat |
| --- | --- | --- | --- |
| State | Distinguish | Reliably distinguish at least two configurations under declared noise | Distinguishability costs resources |
| Interaction | Transform | Input causes a reproducible task-relevant transformation | Dynamics alone are not computation |
| Invariance | Remember | Recover a relationship after admissible deformation or time | Invariants are task-defined; retention may dissipate energy |
| Time | Integrate | Separate temporal contexts without storing every sample | Drift and bandwidth matter |
| Constraint | Direct | An independent boundary metric specifies success | Physics does not choose our goals |
| Residual error | Recruit | Unresolved discrepancy activates useful extra processing | Error is not intrinsically uncertainty or an address |
| Resource limitation | Select | Bounded energy/coupling prevents uncontrolled dominance | Conservation alone does not enforce fairness or usefulness |
| Decoupling | Imagine | An isolated surrogate predicts unseen outcomes under interventions | Free-running prediction is not counterfactual reasoning by itself |
| Incorporation | Extend | Authorized external dynamics improve task cost, then can be released | Must account for access, safety and externalities |

Candidate reductions: invariance may arise from state and interaction under a symmetry; time is intrinsic to dynamics; decoupling and incorporation may be special cases of constrained variable coupling. Constraint and resource accounting may be properties of the task boundary rather than elementary substrate operations. Demonstrating such reductions is welcome.

Do not confuse these primitives with universal gates or axioms of physics. Their purpose is to make design choices and experiments explicit.
