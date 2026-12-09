# G1C preregistration — physical constraint solving, frustration and adaptive reciprocity

Committed **before any held-out run** (splits `eval`, `dseq`, `scale`). Code, configuration
(`configs/base.toml`), tuning grids (`core/methods.py`), tests and the criteria script are frozen by the same
commit. Development used the `test` split only; none of those numbers is reported.

Digital simulation only. **No measured energy, no hardware speed, no physical feasibility is established.**
Simulated time, integration steps, objective evaluations, coupling interactions, monitoring, decoding, switching,
initialization and readout are modeled counts kept in separate columns and never converted into joules or seconds.
G1–G1B code, results, errata and negative evidence are not modified.

## Question

Do adaptive physical-style dynamics — continuous coupled phase oscillators whose coupling W(t) = S + a(t)A gains
a bounded antisymmetric (non-reciprocal) part when progress stalls — contribute independent utility to constraint
solving, compared with ordinary reciprocal relaxation, simple stochastic or restart variants, and competent
conventional discrete optimization? If reciprocal relaxation, simulated annealing or ordinary warm starts dominate
the adaptive architecture, they are recommended.

## Model (core/problems.py, core/dynamics.py)

* Discrete problem: Ising H(s) = ½ sᵀJs, s ∈ {±1}ⁿ (Max-Cut for non-negative weights: cut = (Σw − H)/2).
  Families: `sk` (dense ±1), `reg3` (random 3-regular antiferromagnet = unweighted Max-Cut), `torus` (2-D ±J
  spin glass on an L₁×L₂ torus); `gauss` (Gaussian SK) only in E where coupling precision matters.
* Continuous objective: E_K(θ) = ½ Σ J_ij cos(θᵢ − θⱼ) − (K/2) Σ cos 2θᵢ (couplings normalized to max row sum 1).
  K = 0 is the XY relaxation (min E₀ ≤ min H); the second-harmonic term pushes phases to {0, π}. Encoding:
  s = cos θ at binary points; decoding: s = sign(cos θ) (rotation-aware rounding for pure XY states).
  **A low continuous energy is never taken as a correct discrete solution**: every decoded state is re-evaluated
  with H and compared with exhaustive enumeration (n ≤ 20) or labelled best-known values (n > 20).
* Dynamics: dθᵢ = [Σⱼ Wᵢⱼ sin(θᵢ − θⱼ) − K(t) sin 2θᵢ + ωᵢ] dt + σ dB, W = S + a(t)A (global) or
  S + diag(a(t))A (local), A antisymmetric on the support of S, 0 ≤ a ≤ a_max. K ramps 0 → K_max. Euler–
  Maruyama, dt = 0.1, 2000 steps (T = 200) per run. With a = 0, ω = 0, σ = 0 it is the gradient flow of E_K.
  No scalar energy is assumed for a ≠ 0.
* Budget currency: coupling interactions (one coupling-term read or update). Oscillator step = 2|E| + n; SA
  attempt = 1, accepted flip = +deg; local search restart = 2|E|, steepest scan = n, flip = deg. Every run gets
  the same per-run budget B = 2000 (2|E| + n). Global objective evaluations (|E| each + n values gathered),
  local monitoring, decoding, switches, adaptation, initialization/reset and readout are counted separately.
* Matched initialization: 64 initial phase vectors per instance, shared by every method (discrete methods start
  from their decoded signs); common random-number seeds.

## Experiment A — correctness (pass/fail; tolerances fixed here)

* **A-1** Two elements: antiphase reached from 20 random starts (|Δφ − π| < 10⁻⁶); Jacobian eigenvalues
  {−2J, 0} (antiphase) and {0, 2J} (in-phase) within 10⁻⁹; analytic vs finite-difference Jacobian < 10⁻⁶.
* **A-2** Frustrated triangle: XY minimum −1.5 reached from all starts (10⁻⁶); eigenvalues {−1.5, −1.5, 0};
  Ising minimum −1 with 6 ground states; relaxation gap 0.5; binary state is a K = 0 saddle {−3, 0, 1}; SHIL
  stability threshold K = 0.5.
* **A-3** Rings n = 4…9: Ising minima −n / −n + 2 (even/odd), XY minimum −n cos(π/n) for odd n, twisted-state
  eigenvalues 2 cos Δ (1 − cos 2πm/n); fraction of starts reaching the XY minimum reported.
* **A-4** Dissipation: dE_K/dt = −|∇E_K|² (relative error < 10⁻⁵); no energy increase along RK4 trajectories
  (> 10⁻¹⁰); phase sum conserved for symmetric coupling (< 10⁻⁹); for W = S + aA the phase sum drifts and the
  Jacobian is asymmetric (reported).
* **A-5** Numerical convergence: Euler dt = 0.1 vs 0.025 (same T and starts) on 18 eval instances, pooled
  success difference ≤ 0.05.
* **A-6** Relaxation and decoding (eval, n = 12–20): observed XY gap, rounding never below E*, probability that
  rounding / SHIL decoding is optimal, Spearman ρ(E₀, H), and the fraction of run pairs whose continuous-energy
  order disagrees with their discrete order (descriptive; tests "low continuous energy ⇒ correct discrete").
* **A-7** Binary configurations are equilibria for every W; the fraction of reciprocal-dynamics end states that
  W = S + aA destabilizes is reported for a ∈ {0.5, 1, 2, 4, 8}, K ∈ {0.5, 1, 2}, split into optimal / non-optimal
  states (can non-reciprocity move a locked state, and does it discriminate?).
* A also reports persistent motion and descent violations under fixed non-reciprocal coupling.

## Experiment B — reciprocity versus exploration (eval: 3 families × 20 instances × n = 12, 16, 20)

Methods (tuning grids ≤ 6 settings, chosen on 18 tune instances at n = 20 by mean exact-optimum probability,
ties by smaller median time-to-target): R0 reciprocal relaxation; R1 + random restarts; R2 + annealed noise;
N1 fixed non-reciprocal coupling; N2 error-triggered non-reciprocal coupling (global stall of E₀); N3 adaptive
reciprocity (global stall, hysteresis via ON/OFF dwell, slew-limited a, 30 % cap, off in the last 10 %); SA
simulated annealing; LS multistart local search. N2/N3 keep a best-so-far solution (charged global evaluations),
so do R1 and SA (incremental); returned and final-state success are both reported.

Primary metric: per-instance probability p that the returned solution is an exact optimum at budget B;
TTS99 = B ln 0.01 / ln(1 − p) at that budget; visit-based TTS99* = min over restart lengths τ ≤ B of
τ ln 0.01 / ln(1 − P(first visit ≤ τ)) (assumes a visited optimum is recognized; used for B-3 because a fixed
generous budget hides how early a method succeeds); time-to-target (interactions at the first visit, audit); gap.
Paired comparisons over instances (bootstrap 95 % CI, 2000 resamples), pooled over families at n = 20 unless stated.

* **B-1 (reciprocal dynamics descend the declared objective).** R0 and R1 (noise-free, a = 0): zero descent
  violations of E_K at fixed K on audit steps.
* **B-2 (exploration helps).** N3 vs the best reciprocal variant (R0, R1, R2 by pooled p): Δp ≥ +0.05 with CI
  lower bound > 0, at n = 20 → met.
* **B-3 (versus conventional).** Median visit-based TTS99* ratio N3 / SA and N3 / LS at n = 20. The adaptive architecture is
  "competitive" only if the ratio ≤ 1 for one of them; otherwise SA or LS is recommended for these instances.
* **B-4 (useful exploration or persistent oscillation?).** For N1–N3: final-state p vs returned p, fraction of
  runs that visited an optimum and ended elsewhere (lost), nonstationary end states, energy-descent violation
  rate. Exploration "improves final quality" only if final-state p ≥ the best reciprocal p − 0.02; if the gain
  exists only through best-so-far memory, it is credited to the global evaluation, not to the dynamics.
* **B-5 (fixed non-reciprocity).** N1 vs R0: Δp with CI.

## Experiment C — can exploration remain local? (eval n = 20 and 16)

Arms share K and a of tuned N3 and differ only in the trigger: G global stall (centralized supervision), L local
frustration (node i reads only its own and its neighbours' phases: f_i = (Σⱼ Jᵢⱼ cos(θᵢ−θⱼ) + Σ|Jᵢⱼ|)/(2Σ|Jᵢⱼ|),
persistence and hysteresis), P periodic (global clock), RND random node activations with the activation budget
matched to L, LN local trigger with a phase-noise burst instead of non-reciprocity, NONE. L, P and LN tune ≤ 3
trigger settings each on tune instances; primary output is the final state (no best-so-far memory).

* **C-1 (local as good as global).** L final-state p ≥ G final-state p − 0.02 → met.
* **C-2 (local triggers find useful opportunities).** L − RND ≥ +0.05 with CI lower bound > 0, and L − NONE
  ≥ +0.05 with CI lower bound > 0 → met.
* **C-3 (trigger precision).** Enrichment of activations on nodes misaligned with the nearest ground state
  (activation misalignment rate ÷ base misalignment rate) ≥ 1.5 → met.
* **C-4 (harm to useful regions).** Lost rate (optimum visited, then left) of L, P, G exceeds NONE's by ≥ 0.05
  → "exploration harms already useful configurations" for that arm.
* **C-5 (non-reciprocity needed?).** L vs LN (same trigger, noise burst): Δp with CI.
* **C-6 (pathologies, descriptive).** Nonstationary end states, unlocked (not binarized) end states, switches per
  node per 100 time units (chattering), sensitivity to 10⁻⁶ initial perturbations, stable frustrated
  configurations (activations on nodes already aligned with an optimum).

## Experiment D — reuse rather than repeated reconstruction (sk, torus; n = 20; 10 sequences × 4 conditions)

Conditions: 5 % or 20 % of couplings change sign; gauge (misleading previous configuration); unrelated (negative
control). Each later problem gets B/4. Arms: cold, warm (previous phases, re-annealed), persist (previous phases,
K held), select (changed couplings identified at |E| comparisons; touched nodes re-randomized), persist_nr
(persist + N3 exploration), sa_cold, sa_warm (previous solution, starting temperature tuned on 3 settings).

* **D-1 (persistent state beyond warm start).** persist − warm ≥ +0.05 with CI lower bound > 0 in either rho
  condition → met.
* **D-2 (warm start helps related problems and fails on controls).** warm − cold per condition (CI); a reuse
  benefit is claimed only for conditions where warm − cold ≥ +0.05 (CI > 0) **and** the unrelated control does
  not show a benefit of the same size.
* **D-3 (versus conventional incremental).** Median time-to-target (first visit) and p of the best oscillator
  reuse arm vs sa_warm.
* **D-4 (selective preservation).** select − warm (CI), with identification and reset costs reported.
* **D-5 (misleading previous configuration).** In gauge: warm/persist − cold (CI); negative = reuse harms.
  Retained structure: overlap of the previous solution with the new optimum; movement between solutions.

## Experiment E — resources and feasibility

* **E-1 (resource table).** Per method at n = 20: simulated time, steps, coupling interactions, objective
  evaluations, monitoring values (global) and local monitoring, decoding, switches, adaptation operations,
  initialization/reset, readout — separately, from B.
* **E-2 (sensitivity).** n = 20, 8 instances × (sk, torus, gauss): coupling precision 3/4/6 bits, phase noise
  0.02–0.2, frequency mismatch 0.01–0.1, independent coupling mismatch 0.05–0.4 (unintended non-reciprocity),
  frequency drift 0.003–0.03, strength ceilings (K ≤ 0.03; a ≤ 0.5), with settings tuned on ideal dynamics.
  Returned and final-state p are both reported (best-so-far memory masks degradation of the physical state).
  "Robust to X" means p within 0.05 of base at that level (descriptive).
* **E-3 (scaling).** n = 12 … 64; beyond n = 20 against a labelled best-known reference (10×-budget SA and every
  method's result). Success and median visit-based TTS99* by size.
* **E-4 (implementability).** A qualitative assessment table: which mechanisms map to analog oscillator
  circuits (coupling, SHIL injection, local phase comparison, hysteresis/dwell timers, bounded a) and which need
  an external digital controller (global energy readout, best-so-far memory, exact readout, re-planning). It is
  an assessment, not evidence.

## Recommendation rule

If SA or LS has lower median visit-based TTS99* than every oscillator method at n = 20, recommend it for this problem class.
Among oscillator methods, if the best reciprocal variant has p ≥ N3's − 0.02 (final state and returned), recommend
reciprocal relaxation (with restarts if R1 is best). If warm start (or sa_warm) matches persistent physical state
within 0.02, recommend the ordinary warm start.

## Reporting

`scripts/criteria.py` (committed now) computes the verdicts mechanically; [interp] marks operational choices.
Any change after held-out runs is listed as a deviation. Success probabilities, quality-gap distributions,
time-to-target, failure rates and resource columns are reported for all instances, not selected trajectories.
