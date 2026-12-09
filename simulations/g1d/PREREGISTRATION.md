# G1D preregistration — relational representation and cross-substrate capability transfer

Committed **before any held-out run** (splits `eval`, `evalC`, `evalE`; Experiment A's seed key 102; key 101 was used during development). Code, configuration,
tuning grids, tests and the criteria script are frozen by the same commit. Development used the `test` split only.

Digital simulation. **No energy, no hardware speed, no communication-free or energy-free transfer is claimed.**
Transmitted values, metadata, map parameters, calibration observations, source and recipient computation, learning
updates, persistent state, reinitialization and decoding are separate modeled counts. No category-theoretic functor is
claimed (objects, morphisms, identity and composition are not defined here). Earlier gates and the H01 design work are
not modified (the G1C rounding erratum was committed separately, `b206902`).

## Question and hypothesis

Can a task-relevant relationship learned in one dynamical substrate be transferred to a substantially different one
so that the recipient keeps a useful capability after the source is disconnected? Hypothesis under test: a suitable
relational representation needs less information, calibration or retraining than a complete model. If conventional
system identification, parameter transfer or compact latent models match or dominate it, they are recommended.

Levels kept apart: (1) signal transmission, (2) driven synchronization, (3) dynamical correspondence, (4) retained
parameter/state adaptation, (5) transfer of task capability. Success at one level is not credited to the next.

## Substrates and task (core/systems.py, core/pairs.py)

* Series RLC (charge, current or capacitor-voltage output) and mass-spring-damper (position, velocity or spring-force
  output) with SI parameters spanning decades (ω₀ ≈ 10–10⁶ rad/s), random static gains and input units, sample periods
  with ω₀Δt ∈ [0.08, 0.35], recipient noise 2–10 % of output SD. Both reduce to ξ'' + 2ζξ' + ξ = w(τ).
* A pair = source of one substrate, recipient of the other. Conditions: **shared** (ζ_B = ζ_A (1 + N(0, 0.02))) and
  **mismatch** (independent ζ_B, |ζ_B − ζ_A| ≥ 0.1).
* Task: 10-step-ahead prediction of the recipient's output with known inputs, from the recipient's clean output history
  (the task scores dynamics, not state estimation); NRMSE = RMS error / output SD on 3000 held-out samples.
  **Quality floor:** NRMSE ≤ 0.3 for ≥ 75 % of pairs in a cell.
* The source learns its own model from 4000 samples (output-error identification) and derives every representation
  from that model only. The recipient gets N_cal ∈ {8, 12, 20, 40, 80, 160} calibration samples (primary N_cal = 20)
  under a band-limited probe from rest; it never reads its own or the source's true parameters (tested).

## Experiment A — mathematical ground truth (positive control, then limits)

Correspondence T∘Φ_A(t) ≈ Φ_B(αt)∘T with α = ω₀ᴬ/ω₀ᴮ and T from the reference scales (x_ref = g u_ref; velocity scaled by
x_ref ω₀). Admissible interventions: normalized input waveforms (free, step, impulse, sine 0.7, multisine, chirp) and
initial states; metric: relative RMS state error on held-out interventions and initial states over τ ≤ 30.
* **A-1 (A1, exact).** 20 pairs × 6 interventions × 3 initial states: max error ≤ 10⁻⁹; α-direction check: error ≤ 10⁻⁹
  with α and ≥ 0.1 with 1/α; unit change (kg/m/s → g/mm/ms) leaves normalized trajectories unchanged (≤ 10⁻⁹);
  dimensional algebra confirms ω₀ ~ s⁻¹ and ζ dimensionless; RK4 vs exact (linear) and RK4 substep convergence ≤ 10⁻⁶.
  A1 is a positive control of the implementation, not evidence of learning.
* **A-2 (A2, approximate).** Linear RLC vs pendulum with equal ζ: error vs amplitude (0.05–2) and horizon (5–30); the
  validity domain is the largest amplitude with median error ≤ 0.05 at τ = 20 (descriptive).
* **A-3 (A3, incompatible) and learned correspondence.** A correspondence is *learned* from data (α by search over
  10⁻⁶…10⁶ using playback of the source's input at candidate ratios; a 2×2 linear state map by least squares) and
  tested on held-out inputs and mapped initial states, for A1 (mech), A2 (small-amplitude pendulum) and A3 (first-order
  RC, van der Pol, overdamped). Met if A1/A2-small learned median error ≤ 0.05 and every A3 target ≥ 0.3; the fraction
  of pairs with α̂ within 5 % of α is reported (wrong-but-low-residual solutions are reported, not hidden).

## Experiment B — what must be transferred? (60 fresh pairs per condition)

Methods (core/transfer.py): NT4 (generic ARX(4,4), no transfer), SYSID (correct-order output-error identification =
conventional system identification), RAW and NORM waveform transfer (pooled; weight tuned), PHASE (3 phase lags at
frequency ratios 0.5/1/2; penalty weight tuned), LDO (dimensionless pole ζ), LRM (time ratio learned from paired
source replays while connected, then ζ + recipient numerator), CPT (standardized ARX coefficients as ridge prior;
λ tuned), TOT (impulse-response template; time scale and gain fitted), FULLFT (dimensional source model as prior on
(ω₀, ζ); λ tuned), ORACLE (privileged). Tuning: ≤ 4 settings, 20 tune pairs, shared, N_cal = 20, median NRMSE. Every
recipient predictor is a second-order ARX in the recipient's samples (NT4 excepted). The primary relational method is
**LDO** (declared now); PHASE and LRM are secondary.

Paired statistics: median of paired NRMSE differences with a pair-bootstrap 95 % CI (2000 resamples).
* **B-1 (relational benefit).** Shared, N_cal = 20: median Δ(LDO − SYSID) ≤ −0.10 × median(SYSID) with CI upper bound
  < 0, **and** LDO meets the floor → met.
* **B-2 (vs conventional transfer).** Shared, N_cal = 20: LDO median ≤ median of CPT, FULLFT and TOT + 0.01 each.
* **B-3 (data efficiency).** N* = smallest N_cal meeting the floor; relational benefit in data if N*(LDO) is at least one
  grid step below N*(SYSID).
* **B-4 (negative transfer).** Mismatch, N_cal ∈ {20, 40, 80}: Δ(LDO − SYSID) > 0 with CI lower bound > 0 → negative
  transfer confirmed at that budget.
* **B-5 (dimensionless ≠ sufficient).** PHASE and TOT carry coordinate-specific information: median NRMSE for pairs whose
  output coordinates differ in type minus pairs where they match (shared, N_cal = 20), vs the same difference for LDO.
* **B-6.** RAW and NORM vs SYSID (descriptive).

## Experiment C — disconnect the teacher (40 fresh pairs per condition)

After transfer at N_cal = 20 the source is replaced by a guard that raises on access. Scenarios: familiar, unseen
initial conditions (windows spanning a state reset excluded), unfamiliar disturbance combination, time constant × 1.15,
input scale × 20, unmodelled velocity kicks, 2000-sample quiet interval, slow drift (ζ × 1.5, ω₀ × 1.1), and the
mismatch pairs. Post-transfer experience K ∈ {0, 50, 200, 800} samples, refitting the same method; SYSID gets the same
samples; DIRECT_m gets N_cal + K + (method m's transmitted values)/2 samples.
* **C-1 (levels).** DRIVEN (live source replay through the learned map) median NRMSE ≤ floor while connected and >
  floor after disconnection → "synchronization is not retained transfer" demonstrated.
* **C-2 (transfer claim).** Shared, familiar: Δ(LDO − SYSID) < 0 with CI upper bound < 0 at K = 0; retained at each
  K where this still holds.
* **C-3 (same total information).** Δ(LDO − DIRECT_LDO) at each K (CI).
* **C-4 (robustness, descriptive).** Per scenario and K: medians of every method. K is experience gathered *before* the
  scenario change (from the unchanged recipient); adaptation after a change is not measured in G1D.
* **C-5 (negative transfer after disconnection).** Mismatch, familiar: Δ(LDO − SYSID) at each K.

## Experiment D — transfer economics

From B's ledgers and run_d: precision (4/8/16-bit quantization of the transmitted values for LDO, CPT, FULLFT, TOT),
a shared model library (LIB-K, K ∈ {4, 8, 16, 32} stored normalized models, nothing transmitted).
* **D-1.** Resource frontier tables (median NRMSE vs transmitted values, calibration values, map parameters, source
  samples and operations, recipient operations) — no single combined score.
* **D-2 (amortization).** Calibration samples saved by LDO vs SYSID at the floor (N* difference) against LDO's transfer
  cost (1 value + the source's 4000 development samples, amortized over R recipients): break-even R reported.
* **D-3 (precision).** Smallest bit width at which LDO is within 0.01 of its 32-bit median on the same 30 pairs (B's rows).
* **D-4 (library).** Best LIB-K vs LDO at N_cal = 20 (shared and mismatch) and the storage break-even.

## Experiment E — limits of structural correspondence (40 fresh pairs per scenario)

E1 identical relative phase, different amplitude (PHO); E2 identical frequency ratio, different absolute time
(NOTIME); E3 same free response, different response to interventions (free-decay calibration only); E4 a hidden mode
indistinguishable under the calibration probe; E5 a pendulum map valid locally but tested at large amplitude; E6
mismatch; E0 shared control. Detection: REJ (pre-deployment validation check against a no-transfer fit, κ ∈ {1, 1.5,
2} tuned on tune pairs) and an online residual monitor; their overheads are counted.
* **E-1.** For each limit scenario the targeted transfer fails (median NRMSE > floor) — the limit is demonstrated.
* **E-2 (shape is not task).** E1: median prediction–target correlation ≥ 0.9 while median NRMSE > floor.
* **E-3 (detection of parameter mismatch).** E6: REJ rejects ≥ 50 % of failing LDO transfers while rejecting ≤ 20 % of
  E0 (shared) LDO transfers → met.
* **E-4 (confidently wrong).** In E3, E4, E5: fraction of failures neither rejected nor flagged by the online monitor;
  ≥ 0.5 → "the system remains confidently wrong" in that scenario. In E3 the calibration is free decay only, so REJ is
  not applicable and only the online monitor counts.

The verdicts are computed mechanically by `scripts/criteria.py` (frozen by this commit) → `results/CRITERIA.md`.

## Recommendation rule

If B-1 is not met, recommend conventional system identification (SYSID). If B-1 is met, recommend LDO only for budgets
below N*(SYSID), and only with REJ if E-3 is met; otherwise SYSID. If CPT, FULLFT or TOT meets or beats LDO (B-2 not
met), recommend that conventional transfer instead. Results for all pairs are reported, not selected ones.

## Disclosed before evaluation

* Development used the `test` split (≤ 8 pairs per cell) and Experiment A seed key 101. On it, LDO beat SYSID at
  N_cal = 20 (shared), LDO hurt under ζ mismatch, REJ at κ = 1 rejected nothing, and the DRIVEN arm stayed above the
  floor even while connected. These observations motivated no change of criteria; they are recorded so that the
  held-out result can be compared with what was expected.
* Prior knowledge is unequal and declared: SYSID and every transfer method know the model order (2); NT4 does not.
  Order knowledge is itself transferred structure, so NT4 is the "nothing known" baseline and SYSID the strong one.
* Within linear second-order systems, the dimensionless pole (LDO) and the learned correspondence map (LRM) carry the same
  task information; LRM additionally needs the source connected during calibration. Neither is a functor.
* The learned correspondence (Experiment A) can lock onto a wrong time ratio in quasi-static regimes; this is reported.
* Experiment D reuses B's first 30 `eval` pairs per condition (same draws) so that quantized and 32-bit results pair.
