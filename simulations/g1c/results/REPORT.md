# G1C report — do adaptive physical-style dynamics help solve constraints?

2026-12-09. Digital simulation. Every cost is a modeled count (coupling interactions, steps, evaluations,
monitoring, decoding, switching, initialization, readout). **Nothing here is energy, hardware speed or evidence
that a circuit would work.** Protocol, code, grids, budgets, criteria and seeds were committed as `82a06b7`
before any held-out run ([`../PREREGISTRATION.md`](../PREREGISTRATION.md)). Mechanical verdicts:
[`CRITERIA.md`](CRITERIA.md); raw rows: `A/`, `B/`, `C/`, `D/`, `E/`. Instances are fresh (base seed 20261213);
optima for n ≤ 20 come from exhaustive enumeration. Implementation and analysis were AI-assisted (Claude).

> **Erratum (2026-12-09).** `round_xy` (rotation-aware rounding) skipped some partitions; corrected and only A-6 rounding columns re-run — see [`ERRATUM_round_xy.md`](ERRATUM_round_xy.md). Effect: one cell changed (sk, n = 16: 0.84 → 0.91); the quoted range 84–100 % becomes **88–100 %**; no verdict and nothing in B–E changes. Superseded text is kept below and marked.

![G1C overview](figures/g1c_overview.png)

## Answer to the central question

**No.** On these instances, bounded non-reciprocal exploration added no independent utility to constraint
solving. A competent conventional discrete optimizer dominated every oscillator variant by two orders of
magnitude.

* **Exploration made the physical state worse.** Adaptive reciprocity (N3) returned an optimum about as often as
  reciprocal relaxation did, but only because it kept a best-so-far solution. That requires a global evaluation,
  which is centralized supervision. Its *final* physical state was optimal less often than plain relaxation:
  0.62 vs 0.81 at n = 20. It also lost an already-found optimum in 20 % of runs.
* **No exploration rule beat simple variants.** Neither the fixed, error-triggered, local, periodic nor random
  version beat reciprocal relaxation with random restarts.
* **The local trigger was precise but almost inert.** It did pick the right nodes (3× enrichment on nodes that
  disagree with the optimum), but it fired on about 0.1 % of node-time. It changed nothing relative to no
  exploration, to random activations with the same budget, or to a plain noise burst.
* **Simulated annealing was far faster.** It reached every exact optimum, with a visit-based time-to-solution
  (TTS99*) 160× lower than N3's at n = 20. At n = 64 it still found the best-known value in 99 % of runs; the
  oscillator methods managed 24–32 %.
* **Reuse helped, but persistence added nothing.** An ordinary warm start helped when few constraints changed.
  Keeping the physical state running (no re-annealing) added nothing beyond that, and SA re-optimized every
  problem in a few hundred interactions.

**Recommendation (preregistered rule):**
* Use **simulated annealing** (or multistart local search) for this problem class.
* Within oscillator dynamics, use reciprocal relaxation (with restarts if a digital controller is available).
* Use an ordinary warm start rather than a persistent physical state.

Two positive findings concern the reciprocal physics itself, not adaptivity:
* The reciprocal dynamics behave exactly as the mathematics says (A passes every check).
* Pure XY relaxation followed by rotation-aware rounding found the exact optimum in 84–100 % of runs on these
  small instances (A-6; 88–100 % after the rounding erratum — originally reported as 84–100 %). That is a relaxation plus a digital post-processing step, not a property of
  binarizing dynamics.

## A — correctness (all checks passed)

* **Two coupled elements.**
  * All 20 starts reached antiphase.
  * Jacobian eigenvalues are {−2J, 0} at antiphase and {0, 2J} at in-phase, as derived.
  * The analytic Jacobian matches finite differences to < 10⁻⁶.
* **Frustrated triangle.**
  * The XY minimum −1.5 (the 120° state, eigenvalues {−1.5, −1.5, 0}) is reached from every start.
  * The Ising minimum is −1, with 6 ground states, so the **relaxation gap is 0.5**.
  * A binary state is a saddle at K = 0 (eigenvalues {−3, 0, 1}) and becomes stable for second-harmonic
    strength K > 0.5, as the analysis predicts.
* **Rings, n = 4–9.**
  * Even rings have no gap.
  * Odd rings have gap n cos(π/n) − n + 2 (1.05, 1.31, 1.46 for n = 5, 7, 9).
  * Twisted-state eigenvalues match 2 cos Δ (1 − cos 2πm/n).
  * Even rings sometimes trap in higher-winding twisted states: 13 % of starts at n = 6, 23 % at n = 8.
* **Dissipation.**
  * dE/dt = −|∇E|² to 2 × 10⁻¹⁰ relative error, and energy never increased along integration.
  * The phase sum is conserved to 2 × 10⁻¹⁴ under symmetric coupling.
  * Under W = S + A the phase sum drifts (6.1 rad over the test) and the Jacobian is asymmetric: no scalar
    energy should be assumed.
* **Numerical convergence.** dt = 0.1 and dt = 0.025 gave the same pooled success (0.444 vs 0.444) and the same
  decoded state in 98 % of runs.
* **Fixed non-reciprocal coupling with no binarization (A).** With a ≥ 1–2 essentially every run stayed in
  motion, and the declared energy rose on 21–57 % of audited steps. Non-reciprocity produces persistent motion,
  not descent.
* **Relaxation vs discrete solution (A-6, eval instances).**
  * The XY relaxation reaches energies 1–6 units *below* the true discrete optimum.
  * Rounding never produced anything below the optimum.
  * Rank correlation between XY energy and the rounded discrete energy was only 0.02–0.64: a low continuous
    energy is weak evidence of a good discrete solution.
  * The strongly binarized decoder (K = 1) was optimal in only 7–80 % of runs, against 84–100 % for XY plus
    rounding (88–100 % after the rounding erratum).
* **Can non-reciprocity unlock a solution? (A-7).**
  * Every binary configuration is an equilibrium for *any* coupling. Non-reciprocity can move a locked state
    only by destabilizing it.
  * With K = 1 that needs a ≥ 4; with K = 2 it needs a = 8.
  * It is **anti-selective**: at K = 0.5, a = 2 it destabilized 47 % of *optimal* locked states but only 28 % of
    non-optimal ones. At K = 1, a = 4 the figures were 57 % vs 36 %.

## B — reciprocity versus exploration (60 fresh instances per size, 64 matched starts each)

| method (n = 20) | P(returned optimal) | P(final state optimal) | lost after finding | visit-based TTS99* (interactions) |
| --- | --- | --- | --- | --- |
| R0 reciprocal relaxation | 0.811 [0.766, 0.855] | 0.811 | 0.03 | 2.0 × 10⁵ |
| R1 + restarts | **0.865** [0.824, 0.905] | 0.525 (last restart) | 0.34 | 2.0 × 10⁵ |
| R2 + annealed noise | 0.814 [0.771, 0.858] | 0.814 | 0.03 | 2.3 × 10⁵ |
| N1 fixed non-reciprocal | 0.771 [0.710, 0.827] | 0.771 | 0.05 | 2.3 × 10⁵ |
| N2 error-triggered non-reciprocal | 0.833 [0.789, 0.877] | 0.464 | 0.37 | 2.3 × 10⁵ |
| N3 adaptive reciprocity | 0.817 [0.763, 0.872] | 0.620 | 0.20 | 2.1 × 10⁵ |
| SA simulated annealing | **1.000** [0.999, 1.000] | 0.982 | – | **1.3 × 10³** |
| LS multistart local search | 1.000 | – | – | 3.1 × 10³ |

* **B-1 met.** Reciprocal dynamics never increased the declared objective at fixed K (0 violations).
* **B-2 not met.** N3 − best reciprocal (R1) = −0.048 [−0.088, −0.012].
* **B-3 not met.** N3 needs 162× the interactions of SA and 68× those of LS.
* **B-4.** Exploration raised final-state quality in no variant. N2 and N3 kept their success only through
  best-so-far memory. They spent 82–90 % of runs in non-stationary end states and lost a found optimum in
  20–37 % of runs; that is persistent oscillation, not useful search.
* **B-5.** Fixed non-reciprocity was worse than plain relaxation: −0.040 [−0.085, −0.002].
* **Resources (E-1).** All methods spent the same 3.9 × 10⁵ coupling interactions per run, 2000 steps (T = 200)
  for the oscillators.
  * N2 and N3 additionally needed 201 global objective evaluations and 4000 centrally gathered values per run,
    plus 2000 decode operations and 4–10 switches.
  * Their gain over R0 is entirely attributable to that global evaluation.

## C — can exploration remain local? (n = 20; final physical state, no best-so-far)

| trigger | P(final optimal) | lost | time with exploration ON | activations on nodes already right | monitoring |
| --- | --- | --- | --- | --- | --- |
| none | 0.819 | 0.029 | 0 | – | – |
| global stall (centralized) | 0.639 | **0.188** | 25 % | – | 2000 gathered values |
| local frustration | 0.818 | 0.029 | 0.10 % | 39 % (3× enrichment on wrong nodes) | 17 333 neighbour reads |
| periodic | 0.802 | 0.040 | 8 % | – | – |
| random, matched budget | 0.824 | 0.028 | 0.09 % | 89 % | – |
| local trigger, noise burst instead | 0.821 | 0.029 | 0.10 % | 40 % | 17 333 neighbour reads |

* **C-1 met, but only because global exploration damages the state.** The local rule is no worse than
  centralized supervision: 0.818 vs 0.639.
* **C-2 not met.** Local vs random: −0.006 [−0.011, −0.001]. Local vs none: −0.001 [−0.008, +0.007].
* **C-3 met.** The local frustration signal does point at the right nodes (enrichment 2.99).
* **C-4.** Only the global trigger harmed already-good configurations (lost 0.19 vs 0.03).
* **C-5.** Non-reciprocity was not what mattered: swapping it for a noise burst with the same trigger changed
  nothing (−0.003 [−0.007, +0.002]).
* **Why the local trigger fires so rarely.** Frustrated-but-optimal nodes are common in spin glasses, so the
  tuned threshold (frustration > 0.5 sustained, with hysteresis) rarely fires. When it does, 39 % of activations
  hit nodes that are already right, because stable frustrated configurations look the same locally.
* **Pathologies (C-6).**
  * Chattering stayed low for local triggers: 0.01 switches per node per 100 time units.
  * Sensitivity to 10⁻⁶ initial perturbations was 0 in every arm.
  * Final states were usually not fully binarized at the tuned K = 0.06 (91–94 % "unlocked"). The answer then
    depends on a sign-decoding readout.
* n = 16 shows the same pattern.

## D — reuse rather than repeated reconstruction (sk and torus, n = 20, B/4 per re-optimization)

| condition | cold | warm | persist | select | persist + NR | SA warm |
| --- | --- | --- | --- | --- | --- | --- |
| 5 % of couplings flipped | 0.46 | **0.66** | 0.62 | 0.58 | 0.64 | 1.00 |
| 20 % flipped | 0.47 | 0.46 | 0.46 | 0.47 | 0.45 | 1.00 |
| gauge (misleading) | 0.44 | 0.50 | 0.49 | 0.46 | 0.48 | 1.00 |
| unrelated (control) | 0.46 | 0.43 | 0.42 | 0.46 | 0.43 | 1.00 |

* **Warm start helps only for small changes (D-2).**
  * With 5 % of couplings changed, warm − cold = +0.20 [+0.13, +0.27], and time-to-target fell 11×
    (3.6 × 10³ vs 4.0 × 10⁴ interactions).
  * With 20 % changed the benefit vanished.
  * The unrelated control showed none (−0.04 [−0.10, +0.02]).
  * The misleading gauge condition gave a marginal +0.055 [+0.003, +0.107]. A flipped cluster is fixed by
    local field forces rather than trapping the state.
* **Persistent state is not better than an ordinary warm start (D-1 not met).** Persist − warm was −0.044
  [−0.084, −0.011] at 5 %.
  * Selectively re-randomizing nodes touched by changed couplings was worse than warm (−0.086), and needed 115
    identification comparisons plus resets of 42–97 % of nodes.
  * Adding non-reciprocal exploration to the persistent state did not help.
* **Conventional incremental optimization dominates (D-3).** SA solved every re-optimization, warm or cold. From
  the previous solution it reached the new optimum in a median of 160 interactions, against 1.7 × 10⁴ for the
  best oscillator reuse arm.

## E — resources and feasibility

**Sensitivity (E-2; n = 20, sk / torus / Gaussian SK; settings tuned on ideal dynamics).**
* **Precision.** 4–6-bit couplings cost the oscillators ≤ 0.03; 3-bit cost 0.10. SA degraded more in relative
  terms on Gaussian couplings (1.00 → 0.94 / 0.83 / 0.71) but stayed ahead.
* **Phase noise.** Up to 0.1 was harmless; 0.2 cost 0.07.
* **Frequency mismatch, coupling mismatch and drift break the oscillators.**
  * Frequency mismatch 0.03 → −0.08, and 0.1 → −0.37.
  * Independent coupling mismatch (unintended non-reciprocity) 0.2 → −0.17, and 0.4 → −0.38.
  * Drift 0.01 → −0.49, and 0.03 → near zero.
* **Apparent robustness of N3 is memory.** N3's *returned* p looked robust under drift and mismatch (0.64 at
  drift 0.01), but its final physical state collapsed like the others (0.20). The robustness comes from digital
  best-so-far memory, not the dynamics.
* **Strength ceilings.** Capping K at 0.03 cost about 0.07; capping a at 0.5 cost nothing, because a was rarely
  needed.

**Scaling (E-3).** Oscillator success fell from 0.87–0.98 (n = 12) to 0.24–0.32 (n = 64, against best-known
values). SA stayed at 0.97–1.00, and its TTS99* grew from 3 × 10² to 2.5 × 10⁴ interactions, against 5–8 × 10⁶
for the oscillators.

**Implementability (E-4) — an assessment, not evidence.**

| mechanism | plausible in low-voltage oscillator circuits? | needs an external digital controller? |
| --- | --- | --- |
| symmetric coupling, second-harmonic injection, annealed injection ramp | yes; oscillator Ising machines with these elements have been built and analysed (Wang & Roychowdhury 2019; Vaidya et al. 2022) | ramp timing only |
| bounded antisymmetric coupling a(t)A | plausible (directional coupling elements), but matched, stable asymmetry is a calibration problem; unintended mismatch already produces it | setting a |
| local frustration trigger, hysteresis, dwell timers | plausible (per-edge phase comparators, comparators with hysteresis, RC timers) | no, but adds a comparator per edge |
| global stall trigger | no: needs the network's energy | yes: readout of all phases and an evaluation |
| best-so-far memory, restarts, exact readout and scoring | no | yes |
| rotation-aware rounding of XY states | no | yes (O(n²) post-processing) |

The useful parts of the oscillator approach are the reciprocal ones. The parts that recovered quality
(best-so-far, restarts, rounding) are digital. Nothing here implies a speed or energy advantage: simulated time
is not hardware time.

## Deviations, limitations, disclosures

* **Accounting bug, fixed after the runs.** The `steps` counter was not multiplied by the batch size (it
  reported 31.2 instead of 2000 per run). The criteria table now derives steps as T / dt. The counter is fixed
  in `core/dynamics.py`. No other quantity used it.
* **Recommendation rule ambiguity.**
  * The mechanical rule compares the best reciprocal method's *final-state* p with N3's. The best reciprocal
    method by returned p is R1, whose final state is just its last restart. The rule therefore did not list
    reciprocal relaxation.
  * R0 meets both conditions (0.811 vs 0.817 returned; 0.811 vs 0.620 final). The report recommends reciprocal
    relaxation on that basis [interp].
* **A-6 misordered pairs.** The "misordered pairs" column is uninformative for locked (K = 1) states, where E₀
  equals H by construction. The XY rank correlations are the informative measure.
* **Added after the runs:** `scripts/plot_g1c.py`.
* **Development bug before preregistration.** A sign bug (`~` on a Python bool) made exploration pulses end
  after one check. It was found by a test and fixed before the preregistration commit. No held-out result was
  affected.
* **Scope and choices.**
  * Small instances (n ≤ 20 exact, ≤ 64 best-known) of three families. Harder or larger instances, other
    oscillator models (soft spins, amplitude dynamics) or other non-reciprocal designs (structured rather than
    random A, gating of K) could behave differently.
  * The budget currency (coupling interactions) favours sequential digital methods. Oscillators update all
    couplings in parallel, but that parallelism is not evidence of hardware speed and was not credited.
  * Grids were ≤ 6 settings per method. The tuned K sat at the lowest grid value (0.06) for every oscillator
    method; lower K behaves increasingly like pure XY relaxation.
* **No energy, anywhere.**

Sources: Wang & Roychowdhury, "OIM: Oscillator-based Ising Machines for Solving Combinatorial Optimisation
Problems" (2019), [arXiv:1903.07163](https://arxiv.org/abs/1903.07163); Vaidya, Surya Kanthi & Shukla, "Creating
electronic oscillator-based Ising machines without external injection locking", Sci. Rep. (2022),
[doi:10.1038/s41598-021-04057-2](https://doi.org/10.1038/s41598-021-04057-2).
