# G1E — Relational composition and reusable computational capabilities: report

Preregistration: [`../PREREGISTRATION.md`](../PREREGISTRATION.md) (commit `882a6a3`, before any held-out run).
Mechanical verdicts: [`CRITERIA.md`](CRITERIA.md). Digital simulation; all costs are modeled counts; no energy,
hardware-speed, abstraction or concept-formation claim. Mixing products appearing is a positive control, not a capability.

## Answer

Independently acquired relationships do combine into capabilities on combinations never seen together — but only when
the interaction law is itself learned as a compact, shared and identifiable object. A conventional compositional model
with shared interaction parameters (CMP: one attribute per component plus a sign, 9–17 values) predicts held-out
combinations at noise level (median NRMSE 0.05 vs 0.36 for adding the components), keeps the capability after the
teacher is removed, absorbs a new component from one paired example, and composes three stages without accumulating
appreciable error. Physical-style mixing does not add utility. Its plain-superposition mixer is exactly a shared-rule
prior, so it ties CMP when one rule holds for every pair (0.053 vs 0.052). It is worse than not interacting at all when
the rule depends on the components (0.57 vs 0.36). The generic alternatives — per-pair features, polynomial features,
random feature banks, an MLP combiner, sparse selection — reproduce familiar combinations but do not reach unfamiliar
ones. **P-1 is not met; the preregistered recommendation is conventional compositional modeling with shared
interaction parameters, sparse selection when interactions must be discovered, and revisable inheritance.**

## The six levels

| level | result | where |
|---|---|---|
| 1 signal superposition | exact (error 5 × 10⁻¹⁵); adds independently acquired relations on held-out pairs at noise level (0.052) | A-1, B-0 |
| 2 nonlinear interaction | sum/difference products, AM sidebands and phases exact; different input pairs give identical difference products; amplitude split and sign are unidentifiable | A-1, A-2 |
| 3 generation of new features | generating products is cheap and is not the problem: residual-triggered generation fills its 8-feature budget with wrong products from K = 8 on (0.7 of 3 true pairs found at K = 8, 0.03 at K = 32); a random-coupling mixer bank recruits 8 mixers and harms unfamiliar combinations | D-2, B (PMIX) |
| 4 task-relevant selection | conventional sparse selection finds the 3 true interactions among up to 528 candidates (K = 32) with 0.3 false discoveries; physical mixing followed by frequency separation fails from K = 4 because product bands collide | D-2–D-5 |
| 5 retained composite capability | persistent parameters keep it exactly; fading traces lose it (τ = 1000: 0.37); a synchronized recipient never had it (0.39, worse than additive) | C-1, C-2 |
| 6 unfamiliar combinations | met only by CMP (B3 held-out 0.050; depth-3 held-out triples 0.039) and only where the curriculum identifies the law; unidentifiable cells are flagged | B-3, B-4, E-3 |

## A — exact controls (all met)

Superposition through a relationship, cosine products (amplitude a₁a₂/2 at f₁ ± f₂, phases φ₁ ± φ₂, no leakage) and AM
sidebands are exact to 1.4 × 10⁻¹³. Two different input pairs with the same difference frequency give identical
difference products; (2a, b) and (a, 2b), and a joint sign flip, give identical products. From the full product, the
Jacobian of (a₁, a₂, φ₁, φ₂) has rank 3; from the difference band alone, rank 2. The difference frequency is sufficient
to recover f₁ − f₂ exactly, but predicting the interaction waveform from it alone gives NRMSE 1.000; adding amplitude and
phase gives 10⁻¹³. A product feature added to an additive task is useless (0.0389 → 0.0390, worse in 76 % of cases). A
phase-blind observation is identical (10⁻¹⁴) for two worlds whose targets differ by 1.84. A rank-one interaction law is
identifiable from a pair curriculum exactly when each connected training graph contains an odd cycle (Jacobian rank 8
of 8, reconstruction 2 × 10⁻⁵); bipartite and tree curricula have rank 7, and only cross-side pairs are identifiable.

## B — compositional generalization (30 worlds per family; median NRMSE; noise level ≈ 0.045)

| cell | ADD | LIN | FNB | POLY | POLYRAW | MNL | **CMP** | **PMIX** | SPS |
|---|---|---|---|---|---|---|---|---|---|
| B1 additive, held-out pairs | 0.052 | 0.052 | 0.249 | 0.053 | 0.055 | 0.053 | 0.053 | 0.052 | 0.052 |
| B2 shared rule, components never seen interacting | 0.361 | 0.361 | 0.494 | 0.361 | 0.362 | 0.340 | **0.052** | **0.053** | 0.361 |
| B3 structural rule, held-out pairs | 0.360 | 0.360 | 0.427 | 0.360 | 0.359 | 0.290 | **0.050** | 0.566 | 0.360 |
| B3 familiar pairs, new scenes | 0.365 | 0.364 | 0.396 | 0.050 | 0.050 | 0.137 | 0.051 | 0.171 | 0.169 |
| B3BIP within-side (unidentifiable) | 0.344 | 0.344 | 0.417 | 0.344 | 0.342 | 0.351 | 0.537 | 0.487 | 0.344 |
| B3U singles only (unidentifiable) | 0.367 | 0.367 | 0.465 | 0.370 | 0.373 | 0.367 | 0.367 | 0.367 | 0.367 |
| parameters / modeled ops (B3) | 40 / 0 | 41 / 5e7 | 297 / 2e9 | 45 / 6e7 | 861 / 2e10 | 329 / 2e10 | 10 / 8e5 | 17 / 3e7 | 4 / 7e6 |

* **B-0, B-1 met.** Additive composition from singles works; the interaction matters (adding gives 0.36).
* **B-2.** On components never seen interacting, only CMP and PMIX meet the floor. Both encode "one rule for every pair":
  CMP by its shared-rule default, PMIX because its first mixer squares the plain superposition, giving every pair the same
  coefficient. Per-pair methods (POLY, SPS) are exactly additive on unseen pairs.
* **B-3.** On unfamiliar combinations under a component-dependent rule, only CMP meets the floor. MNL generalizes partly
  (0.29). PMIX recruits a median of 8 random-coupling mixers whose implied coefficients on unseen pairs are arbitrary; it
  is worse than adding (0.566 vs 0.360) and does not even fit familiar pairs well (0.171).
* **B-4 met.** CMP flags every unidentifiable held-out pair (B3U, B3BIP within-side) and none of the identifiable ones.
  Not scored — but note that CMP's unflagged *use* of the unidentified scale is harmful (0.537 vs additive 0.344): a
  deployable system should fall back to additive where its own flag fires.
* **P-1 not met.** B2: PMIX − CMP +0.0005 [+0.0002, +0.0013] (a practical tie, formally worse); B3: +0.515
  [+0.432, +0.808].

## C — does the composite persist? (30 worlds)

Acquisition evidence comes first: components 0.073, CMP 0.052 and POLY 0.051 meet the floor; PMIX (0.157 median) does
not in enough worlds, so its retention numbers are not interpreted.

| after the teacher is removed (Q = 4000) | familiar | held-out | amp × 2 | freq × 1.1 | envelope × 4 | time × 0.8 |
|---|---|---|---|---|---|---|
| STORE_CMP (persistent parameters) | 0.052 | 0.051 | 0.026 | 0.119 | 0.055 | 0.202 |
| STORE_POLY | 0.051 | 0.370 | 0.621 | 0.415 | 0.375 | 0.446 |
| FADE_CMP τ = 1000 / 4000 | 0.369 / 0.243 | 0.363 / 0.237 | | | | |
| PRIOR (fixed global mixer, no learning) | 0.411 | 0.432 | 0.720 | | | |
| ADD | 0.375 | 0.369 | 0.619 | 0.417 | 0.374 | 0.445 |

* **C-1 met.** Stored parameters retain the composite exactly; a physical-style trace that decays with τ = 1000 samples
  is back to additive after 4000. **C-2 met.** The synchronized arm (the live teacher's residual one sample late) is
  worse than nothing while connected (0.389 vs 0.375): sum-frequency products change faster than a one-sample lag can
  follow. **C-3 met.** **C-4.** The stored composite tolerates amplitude and envelope-speed changes (the law is
  multiplicative). A 10 % carrier shift (0.119) and a 0.8 time stretch (0.202) degrade it because the component
  relationships are tied to the sampling period. These are limits of the components, not of composition.
* **C-5 met.** A component acquired alone after disconnection composes at 0.324 with the shared-rule default (its
  attribute is unknown); after one supervised scene with one old component, at 0.052. POLY with the same scene: 0.358.
* **C-6 met (interference).** Learning a second context whose rule conflicts on half the components overwrites the
  first under fine-tuning (context A 0.051 → 0.555). L2 regularization (0.457 / 0.381) and replay (0.655 / 0.512) give
  compromises that serve neither context. Explicit per-context storage keeps both (0.051 / 0.051) at twice the storage
  and needs the context label.
* **C-7 (unlearning).** When the interaction reverses sign, no arm recovers held-out quality within 8 new scenes.
  Pooling old and new evidence stays at 0.72. Discounting old evidence to 10 % reaches 0.56. A residual check that
  discards the old law fires in every world and helps most (0.42 after one scene), but rebuilding a law that generalizes
  needs a new identifying curriculum (17 % of worlds at the floor after 8 scenes).

## D — the interaction discovery tax (3 true pairs among K active modes; 30 worlds per K; interaction NRMSE, floor 0.3)

| policy | K = 4 | 8 | 16 | 32 | false discoveries (32) | candidates generated (32) | modeled ops (32) |
|---|---|---|---|---|---|---|---|
| ORACLE (privileged) | 0.080 | 0.077 | 0.085 | 0.106 | 0 | 3 | 3.7 × 10⁴ |
| SPARSE (OMP + validation) | 0.080 | 0.077 | 0.085 | 0.106 | 0.3 | 528 | 6.6 × 10⁶ |
| UTIL | 0.080 | 0.077 | 0.085 | 0.106 | 0.6 | 528 | 7.3 × 10⁶ |
| CONF | 0.080 | 0.077 | 0.085 | 0.106 | 1.6 | 528 | 1.7 × 10⁶ |
| RAND | 0.080 | 0.086 | 0.766 | 1.005 | 0.7 | 64 | 6.1 × 10⁵ |
| RESID (original proposal) | 0.080 | 0.878 | 1.003 | 1.007 | 8.0 | 8 | 9.2 × 10⁵ |
| FIXED | 0.080 | 0.826 | 1.003 | 1.008 | 8.0 | 8 | 2.6 × 10⁵ |
| PHYS1 (one global mixer) | 0.976 | 0.993 | 1.004 | 1.009 | — | 1 | 4.5 × 10⁶ |
| PHYSFB (mixer + filter bank) | 0.808 | 0.906 | 0.979 | 1.007 | 1.5 | 496 | 2.0 × 10⁷ |

* **D-2 met.** Generating a new product whenever the residual persists, with no utility test, fills the 8-feature
  budget with wrong products from K = 8 on (RESID − SPARSE +0.82 to +0.92, all CIs above 0). Only K = 4, where the
  budget exceeds the 6 candidates, works. This is the G1A/G1C lesson again: persistent error does not justify more
  generation.
* **D-3 met (cheap mixing, expensive selection).** One square-law mixer creates every product at once, for the cost of a
  single element, but with equal weights (PHYS1 fails at every K). Separating its output by frequency costs 1.8–3.1× the
  operations of sparse selection and still fails, because sum and difference bands of different pairs overlap. Most
  false selections are frequency collisions.
* **D-4, D-5.** Only SPARSE, UTIL and CONF reach K = 32. CONF stores 1.6 false interactions on average there, so the
  preregistered rule recommends **SPARSE**. The tax is real and it scales: candidates grow as K², and sparse selection
  screens all 528 at K = 32 to store about 3 (more than 150× the stored features).

## E — depth, limits and economics (30 worlds per cell; held-out triples)

* **E-1.** Depth is not the cost here; feature count and identification are. A depth-3 law costs +0.010
  [+0.006, +0.013] over a wide depth-1 task with the same 7 terms. Under 5× sensor noise the error grows mildly with
  depth (0.091, 0.104, 0.110).
* **E-2 met.** When component 0's relationship is inherited with a 0.6 gain error, treating inherited values as
  revisable priors repairs it from the composite data (depth 2: 0.208 → 0.042; depth 3: 0.203 → 0.044). This confirms
  G1D's lesson in a new setting.
* **E-3 met.** Composition beats direct training with every term free (−0.391 [−0.430, −0.372]; DIRECT 0.433) and the MLP
  (−0.317). These use 9–17 values to specify the law, against DIRECT's 92 and the MLP's 329, and need two (CMP_REV) to four (CMP_HARD) orders of magnitude fewer modeled operations than the MLP. LIB ties CMP at depth 3.
* **E-4 met (limits).** An unfamiliar interaction rule defeats every method (0.70–0.87; the structured models are worst,
  because they are confidently wrong). A 0.8 sampling-timescale change pushes even CMP to 0.22.
* **E-6 (library selection).** Choosing a law by validation on familiar combinations picks the per-pair form in 30/30
  depth-2 worlds. It fits familiar pairs slightly better and cannot reach unfamiliar ones (LIB 0.376 vs CMP 0.039). The
  rank-one form is chosen only when per-pair cannot fit the training triples. A library is only as good as the
  criterion that selects from it, and familiar-combination validation does not measure compositional generalization.

## Deviations

1. **Experiment D crash (K = 4).** The residual-triggered policy tried to generate a seventh pair when only six exist, and
   the first evaluation run stopped before writing `D/eval.csv`. The loop now stops when no new pair remains. D was
   re-run in full. The tuning results reproduced byte-for-byte; only K = 4 rows could change. Log of the failed run:
   `logs/d_crash.log`.
2. The preregistration text says 20 worlds per Experiment E cell; the frozen configuration (and the run) used 30. The
   criteria table header was corrected to 30 after the run.
3. No criterion threshold, setting or method changed after the preregistration commit.

## What this changes for the programme

* Composition works when the interaction law is a small, shared, identified object, and when the curriculum identifies
  it (an odd cycle in the training graph). That is a property of the model and the data, not of the physical substrate.
* Physical-style mixing contributes a prior (equal coupling) that is right only when the rule really is uniform, and it
  produces a combinatorial selection problem that frequency separation cannot solve once products crowd the band.
  Generating combinations on persistent residual error is the worst policy tested.
* Retention requires persistent parameters; fading traces and synchronization do not hold a composite. Conflicting
  contexts need explicit separation. Reversed interactions are hard to unlearn without a fresh identifying curriculum.
* No benchtop experiment is motivated by G1E.
