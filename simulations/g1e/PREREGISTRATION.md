# G1E preregistration — relational composition and reusable computational capabilities

Committed **before any held-out run** (splits `tune` = 1 and `eval` = 2 of every experiment; Experiment A seed 404).
Code, configuration (`configs/base.toml`), tuning grids, tests and `scripts/criteria.py` are frozen by this commit.
Development used split `dev` = 9 and Experiment A seed 303 only.

Digital simulation. **No energy, hardware-speed or integration-time claim.** Operation counts, candidate counts,
stored values and routed samples are modeled counts. No category-theoretic composition, general intelligence, abstraction,
reasoning or concept formation is claimed from mixing. Earlier gates, errata, negative evidence and the H01 hardware
design are not modified.

## Question

Can independently acquired task-relevant relationships be combined into useful new computational capabilities, and
does physical-style interaction (square-law mixing of the component signals) offer utility beyond conventional
compositional models — once the cost of identifying, selecting and retaining the interactions is counted?

Levels kept apart: (1) signal superposition, (2) nonlinear interaction, (3) generation of new features, (4) task-relevant
feature selection, (5) retained composite capability, (6) generalization to unfamiliar combinations. Success at one
level is not credited to the next.

## World (core/signals.py, core/worlds.py)

* K oscillatory component modes s_k = a_k(t) cos(2π f_k t + φ_k), carriers f_k ∈ [0.03, 0.22] cycles/sample, slowly
  varying envelopes, scene amplitudes U(0.5, 1.5), independent phases. Observations x_k = s_k + 0.01 noise on every
  channel. A component's **relationship** is a causal FIR h_k (5 taps, unit gain at f_k): u_k = h_k * s_k.
* Targets (noise 0.05): additive Σu_k; pair Σu_k + Σ_{i<j} Γ_ij u_i u_j (mutual amplitude modulation, sum and difference
  frequencies) with Γ = λ c cᵀ; triple adds μ Σ c_i c_j c_k u_i u_j u_k. c = 1 gives one shared rule λ; random c
  (signs, |c| ∈ [0.5, 1.5]) gives a structural rule that depends on a latent component attribute.
* **What can be learned in development:** each component alone (3 scenes of 512 samples, the third is the internal
  validation scene), and a curriculum of training combinations (3 scenes each). Development scenes are labelled with
  their active components; test scenes are not. No method reads u, s, h, Γ, c, λ, μ or the clean target (tested).
* Metric: NRMSE = RMS error / target SD pooled over a world's test scenes. **Quality floor:** NRMSE ≤ 0.2 in ≥ 75 % of
  worlds (Experiment D: interaction NRMSE ≤ 0.3, see below). ORACLE (privileged clean target) gives the noise level.
* Statistics: medians over worlds, paired differences with pair-bootstrap 95 % CIs (2000 resamples).

## Experiment A — exact controls (seed 404)

* **A-1** superposition through a linear relationship; products of cosines on FFT bins give exactly a₁a₂/2 at f₁ ± f₂
  with phases φ₁ ± φ₂ and no leakage; amplitude modulation gives sidebands m/2: all errors ≤ 10⁻⁹.
* **A-2** distinct input pairs with identical difference products; amplitude split (2a, b) vs (a, 2b); sign flip: identical
  observations (≤ 10⁻⁹). Jacobian rank of (a₁, a₂, φ₁, φ₂): 3 from the full product, 2 from the difference band only.
* **A-3** tasks: (a) the difference frequency is sufficient to recover f₁ − f₂ (exact); (b) it is insufficient to predict
  the interaction waveform without amplitude and phase (frequency-only NRMSE ≥ 0.99; with them ≤ 10⁻⁶); (d) a
  generated product irrelevant to an additive target gives no gain (median NRMSE with ≥ without − 10⁻⁴); (e) a
  phase-blind observation is identical for two worlds whose targets differ by ≥ 1 (unrecoverable).
* **A-4** identifiability of a rank-one law from a pair curriculum: with a connected non-bipartite training graph the
  Jacobian has full rank K and unseen pairs are reconstructed (≤ 10⁻⁴); bipartite or tree curricula have rank K − 1
  and only cross-side pairs are identifiable (≤ 10⁻⁴ on those).

## Experiment B — compositional generalization (K = 8; 10 tune and 30 eval worlds per family)

Families: **B1** additive, curriculum = random spanning tree + 3 edges (non-bipartite), test = held-out pairs.
**B2** interactive, one shared λ; curriculum = the 6 pairs among components 0–3 (examples of the rule on other
components); test **disjoint** = pairs among 4–7 (never seen interacting), plus cross pairs. **B3** structural (random c),
curriculum as B1, test = 18 held-out pairs. **B3BIP** bipartite curriculum (10 edges between {0–3} and {4–7}): within-side
pairs are unidentifiable, cross pairs identifiable. **B3U** singles only: the law is unidentifiable. Unidentifiable cells
are reported and never used to penalize a method.

Methods (same development scenes, same modules where modular; capacity reported; ≤ 3 settings tuned on B2 + B3 tune
worlds by median held-out NRMSE): ADD (fixed additive modules), LIN (monolithic linear FIR on all channels), FNB (fixed
random tanh feature bank, 256 features), POLY (bilinear and square features of module outputs, per-pair coefficients),
POLYRAW (all degree-2 products of lagged raw inputs), MNL (modules + MLP combiner, 32 hidden), CMP (competent
compositional predictor: per-pair residual coefficients → rank-one shared law s v vᵀ by ALS; components never seen
interacting take the mean v — a declared shared-rule default), **PMIX** (error-gated physical-style mixing: a medium whose
first quadratic mixer sees the plain superposition and the others fixed random couplings, plus per-mode square-law
elements; mixers recruited in blocks of 4 while validation NRMSE > gate, up to K(K+1)/2 — no utility test), SPS (adaptive
sparse selection: OMP over pair/square features with validation stopping).

* **B-0** B1: ADD meets the floor on held-out pairs (positive control: additive composition from singles).
* **B-1** ADD fails the floor on B2-disjoint and B3 held-out (the interaction is task-relevant) → met.
* **B-2 / B-3** methods meeting the floor on B2-disjoint / B3 held-out (reported per method).
* **B-4** CMP's identifiability flag fires in ≥ 90 % of worlds for B3U and B3BIP-within, and marks ≥ 90 % of B3 held-out
  pairs identifiable → met.
* **P-1 (primary: physical-style utility).** For B2-disjoint and B3 held-out, let C* be the best conventional method
  (lowest median among POLY, POLYRAW, SPS, MNL, CMP). Met if PMIX beats C* by ≥ 10 % of C*'s median with CI upper < 0 in at
  least one cell and is not worse (CI lower > 0) in the other. Otherwise the conventional winner is recommended.

## Experiment C — persistence (K = 9, component 8 acquired later; 30 eval worlds)

Components 0–7 from singles, interactions from a non-bipartite curriculum (B3-type), then the teacher is removed for
Q = 4000 samples. Arms: STORE (persistent parameters: CMP, POLY, PMIX), FADE (the learned interaction decays as
exp(−Q/τ), τ ∈ {1000, 4000}; CMP and PMIX), SYNC (temporary state: the live teacher's residual one sample late; nothing
persists), PRIOR (fixed architecture: global mixer with a fixed coefficient 0.5, no learning), ADD.
* **C-0** acquisition evidence first: retention/forgetting are interpreted only for arms whose acquisition meets the floor.
* **C-1** FADE with τ = 1000 fails the floor on familiar combinations after Q (fading traces do not retain) → met.
* **C-2** SYNC disconnected fails the floor (synchronization is not a retained capability) → met.
* **C-3** STORE_CMP meets and STORE_POLY fails the floor on held-out combinations → met.
* **C-4** (descriptive) amplitude × 2, carrier frequency × 1.1, envelope 4× faster, time stretch 0.8.
* **C-5** reuse with a separately acquired component (singles only, then one supervised scene with one old component):
  CMP meets the floor with one example and POLY does not → met.
* **C-6** interference: a second context with a conflicting rule (sign flipped for components 0–3). FT (new context only),
  REG (L2 toward context A, weight 1 neighbour-equivalent), REPLAY (pooled stored evidence), MOD (explicit per-context
  storage). Met if FT fails the floor on context A afterwards and MOD meets it on both.
* **C-7** unlearning a reversed interaction (λ → −λ) with 1, 2, 4, 8 new supervised scenes: HARD (old and new pooled),
  REVISE (old evidence discounted to 10 %), FT (new replaces old on touched edges), RESET (a residual check — old model
  worse than additive on the new scenes — discards the old evidence). Reported: smallest n meeting the floor.

## Experiment D — the interaction discovery tax (K ∈ {4, 8, 16, 32}; 3 true pairs among all K simultaneously active
modes; 10 tune worlds at K = 8, 16; 30 eval worlds per K)

Budget: ≤ 8 stored interaction features. Policies: FIXED (8 random pairs chosen without data), RAND (16 rounds × 4 random
candidates, keep the best if validation improves by > tol), RESID (the original proposal: while the validation residual
exceeds gate × the noise level estimated from singles, generate a random new product and keep it; no utility test),
CONF (univariate |t| > threshold over all candidates), SPARSE (OMP with validation stopping), UTIL (screen 8 by
correlation, add the best only if validation improves by more than a cost), PHYS1 (one global square-law mixer + mode
squares; no selection), PHYSFB (global mixer followed by a band-pass channel at each candidate's sum and difference
frequency, ±0.015 cycles/sample, using carriers estimated from singles; OMP over channels), ORACLE (true pairs;
privileged). Metric: test RMS error / RMS of the interaction part; floor 0.3 in ≥ 75 % of worlds. Ledger: generated,
screened, evaluated, stored, discarded candidates, routed samples, modeled operations; false discoveries, frequency
collisions (a false pair whose band overlaps a true pair's band), redundant selections (|corr| > 0.9), single-component
NRMSE (interference).
* **D-1** tables per K. **D-2** residual-triggered generation is dominated: RESID − SPARSE CI lower > 0 at ≥ 2 of 4 K → met.
* **D-3** the cheap physical mixer creates an expensive downstream problem: PHYSFB − SPARSE CI lower > 0 at ≥ 2 of 4 K → met;
  operations ratio and PHYS1's floor reported.
* **D-4** largest K at which each policy meets the floor. **D-5** recommended policy: deployable, meets the floor at
  K = 32 with ≤ 1 false discovery on average, lowest operations among those within 10 % of the best median.

## Experiment E — depth, limits and economics (K = 8; 20 eval worlds per cell)

Worlds of depth 1 (additive), 2 (pair), 3 (pair + triple) and a wide depth-1 control with 7 active components (7 terms,
as many as a depth-3 triple). Curriculum: singles, the B3 pair curriculum, 4 training triples among components 0–4; tests
on 12 held-out triples each containing a component from 5–7 (composition over unfamiliar combinations). Curricula:
nominal, few (2 singles per component), inherit (component 0 has no singles; its relationship is inherited with a 0.6
gain error). Stress tests: 5× sensor noise, channel calibration ± 15 %, sampling timescale 0.8, amplitude × 2, an
unfamiliar degree-3 pair rule, and familiar triples. Methods: ADD, CMP_HARD (stage-wise, inherited values immutable),
CMP_REV (inherited values as revisable priors: joint Gauss–Newton with an L2 prior 10⁻³), DIRECT (every term up to
degree 3 with its own coefficient), MNL, LIB (a shared library of five law forms chosen by validation).
* **E-1** (descriptive) depth 3 vs wide depth 1 at equal term count; error growth with depth under noise.
* **E-2** inherit: CMP_REV − CMP_HARD CI upper < 0 at depth 2 and 3 → met.
* **E-3** depth 3 nominal: CMP_REV − DIRECT CI upper < 0 and CMP_REV meets the floor → met; also vs MNL and LIB.
* **E-4** the unfamiliar rule defeats every method (none meets the floor) → limit demonstrated; timescale reported.
* **E-5** cost of discovering and specifying the law: values that specify the interaction law (ADD 0; CMP_HARD K + 1;
  CMP_REV 2K + 1; DIRECT one per term; MNL all weights; LIB the chosen form's), composite development scenes, modeled operations.
* **E-6** library choices (does validation on familiar combinations pick a law that generalizes?).

## Recommendation rule

If P-1 is not met, recommend the conventional winner of each B cell over physical-style mixing. Recommend the D-5
policy for interaction discovery. Recommend revisable inheritance only if E-2 is met. All worlds are reported.

## Disclosed before evaluation

Development runs (split 9, 2–4 worlds per cell) suggested: PMIX ≈ CMP when one shared rule holds (its first mixer is the
plain superposition, which imposes equal pair coefficients), PMIX worse than additive on B3 held-out pairs; per-pair
methods do not reach unseen pairs; SPARSE/UTIL find the true pairs up to K = 32 while RESID and RAND do not; the
filter-bank physical mixer fails from K = 8 because product bands overlap; LIB chose per-pair laws at depth 2. These
motivated no change of criteria. The single-start ALS in CMP stalled in a wrong sign pattern during development; it uses
8 seeded restarts (tested). Validation diagnostics raise on windows shorter than 100 samples or non-finite values.
