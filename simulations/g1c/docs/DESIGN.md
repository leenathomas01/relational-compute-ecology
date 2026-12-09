# G1C design notes

**Why phase oscillators.** Coupled oscillators with second-harmonic injection are a standard physical-style
Ising solver: with symmetric coupling the phases follow the gradient of a declared continuous energy whose binary
points equal the Ising energy. That gives a clean place to ask what non-reciprocity adds, because the reciprocal
case has a Lyapunov function and the non-reciprocal case does not.

**Separations kept throughout.**
1. The continuous objective E_K is not the discrete objective H. Decoded states are always re-scored with H and
   compared with exhaustive enumeration (n ≤ 20).
2. Analytical bounds and correctness checks (A) are kept apart from tuned comparisons (B–E).
3. Who reads what: a global trigger reads the network's energy (centralized supervision, charged as
   monitoring values and objective evaluations); a local trigger reads only a node's own and neighbours' phases
   (charged as local monitoring); best-so-far memory is a global evaluation and is reported separately from the
   final physical state.
4. Optimization performance (B–D) is separate from implementation feasibility (E) and from energy (never).

**A structural fact that shapes the design.** Every binary configuration θ ∈ {0, π}ⁿ is an equilibrium of the
oscillator field for *any* coupling W, because all sin(θᵢ − θⱼ) vanish there. Non-reciprocal coupling can therefore
move a locked solution only by destabilizing it (changing the Jacobian), or act before phases lock. A-7 measures
how often, and whether it discriminates between good and bad states.

**Budgets.** All methods get the same per-run budget in coupling interactions (oscillator step = 2|E| + n). The
discrete baselines are incremental implementations; their costs are counted in the same currency.
