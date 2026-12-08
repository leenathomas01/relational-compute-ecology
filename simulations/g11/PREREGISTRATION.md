# G1.1 mechanism isolation — preregistration

Frozen in git before any held-out (`eval`-split) G1.1 result was computed. Everything here refers
to code in `g11/mech/` and configs in `g11/configs/`. Deviations found later are appended in a
dated *Deviations* section, never edited in place.

The G1 model, configs, results and conclusions (`simulations/rce_sim`, `configs/`, `results/`,
commit `b8957ba`) are not modified. G1.1 imports `rce_sim` unchanged.

## 0. What G1 actually tested (audit)

The G1 implementation differs from the broader architecture in documented ways (fixed block-diagonal
W; continuously evolving units; assigned timescale bands; one global readout; one-step-prediction
residuals; cue only to the fast reservoir by default; bypass a static flag; gain normalization that
destabilizes when the estimate fluctuates; learning with a nominal plant model; no non-reciprocal
exploration). These are faithful to its stated specification (`docs/MODEL.md`), so they are not
defects. They limit which hypotheses G1 tested:

| # | Hypothesis as G1 actually instantiated it | G1 evidence |
| --- | --- | --- |
| G1-a | A fixed-W, assigned-band, three-reservoir network with one global readout trained by gated filtered-x NLMS matches tuned conventional controllers on a toy disturbance-rejection plant | Negative (highest RMS on 10/13 stages) |
| G1-b | One-step-prediction residual propagation beats parallel raw-residual access | Negative (no-cascade ablation slightly better) |
| G1-c | A fixed sparse raw bypass helps (cue reaches M/S only via bypass) | No measurable effect |
| G1-d | Activity-dependent fatigue helps | No measurable effect |
| G1-e | Residual-gated *learning updates* reduce update count without loss | Supported narrowly (48 % of samples, no RMS change); says nothing about computation |
| G1-f | Online adaptation aids recovery after actuator gain/delay changes vs the frozen network | Supported for gain increase and delay, not polarity |
| G1-g | Dither + IV gain estimation + gain normalization enables in-episode polarity recovery | Negative for RCE; costs accuracy everywhere |
| G1-h | RCE exploits a predictive cue | Not supported — but confounded: anticipation was unnecessary (PID won without cues) and the cue reached only the fast reservoir |

Not tested by G1 at all: H02 (no comparison with a global-reward learner), H03 (no mixer), H04–H07,
learned timescale specialization, plasticity of W, adaptive bypass, non-reciprocal exploration,
computational (activation) recruitment, and any energy quantity.

## Common rules

* Seeds: `base_seed = 20261209` (G1 used 20261208), so every G1.1 split is new. Probe experiments
  use split `dev` for probe training, `tune` for alpha / parameter selection, `eval` for held-out
  test. Closed-loop experiments use `dev` for development training, `tune` for tuning, `eval` for
  evaluation (20 seeds per condition).
* Debug runs (`--quick`) use only split `test` and are never reported.
* Statistics: means with percentile bootstrap 95 % CIs over held-out episodes (2,000 resamples);
  paired differences where conditions share seeds. No multiplicity correction; all comparisons
  listed here are reported whether or not they reach a criterion.
* Activity counts and operation counts are never described as energy.
* Equal-budget comparisons and tuning-coverage sensitivity analyses are labelled separately;
  no-retuning ablations are labelled separately from re-tuned reduced architectures.

## A. Representation before control (`run_a.py`)

Question: do reservoir states contain linearly recoverable information about past cues before any
learning rule or control loop is involved?

* Data: G1 `7_train` cue sequences (separate channel-1 and channel-2 events, 50 ms pulses, noise
  σ = 0.05), 20 train / 10 val / 20 test episodes of 30 s, 2 s burn-in.
* Representations (60 features each + intercept): reservoir `fast_only` (G1), `direct_all` (cue to
  every unit), `fixed_bypass` (G1 sparse bypass), `adaptive_bypass` (bypass gated by the fast
  stage's one-step cue-prediction surprise > 0.3, hold 0.3 s); conventional tapped delay line
  (`tdl`), raised-cosine bank (`rcb`) and exponential filter bank (`efb`, τ 10 ms–2 s), each 30 per
  channel spanning 2 s; `raw` (current sample, floor). Plus the states of the **deployed G1 RCE**
  recorded in closed loop. Features at sample k use cue samples ≤ k−1.
* Parameter regimes: G1 parameters (no re-tuning) and re-tuned (12 random candidates per reservoir
  configuration over in_scale ∈ [0.3, 3] log, coupling ∈ [0.3, 1]; candidate 0 = G1). Objective
  (validation only): 0.5·mean lag-R² + 0.5·mean pulse-prediction R². Conventional banks have no
  free parameters beyond the fixed 2 s span.
* Probes: ridge on standardized features, alpha per target from {1e-6 … 1} by validation R².
* Metrics: R² of the clean cue at lags 0.01–2 s (memory curve), memory capacity MC = mean of
  clipped R² over lags and channels, memory horizon (largest lag with R² ≥ 0.5), R² of the
  cue-triggered pulse disturbance 0.04 s and 0.2 s ahead, identity accuracy by elapsed-time bin,
  timing RMSE of elapsed time since the last cue (≤ 2 s). Noise/amplitude sweep:
  (amp, σ) ∈ {(1, 0), (1, 0.05), (1, 0.2), (1, 0.5), (0.25, 0.05)} with re-tuned parameters.
* Criteria:
  * **A-1 sufficiency**: a representation contains sufficient information for anticipation if
    pulse-prediction R² ≥ 0.5 at both horizons (point estimate) with CI lower bound > 0.3.
  * **A-2 G1 access deficit**: supported if, with G1 parameters, `fast_only` R² at lag 0.3 s < 0.2
    and `direct_all` R² at lag 0.3 s ≥ 0.5.
  * **A-3 reservoir vs conventional**: a reservoir configuration matches conventional features if
    its MC ≥ 0.9 × the best conventional MC; it falls short if its MC CI upper bound < 0.9 × that.

## B. Residual semantics (`run_b.py`)

Question: does one-step predictive residual routing remove task-relevant information that a
different residual definition would pass downstream?

* Signal: observation s = fast nuisance (OU τ 20 ms, σ 0.1) + slow drift (OU τ 5 s, σ 0.15) + weak
  negative precursor dips (−0.25, 0.5 s) + events (+0.6, 0.2 s) 0.8 s after each precursor + white
  noise 0.05; independently measured outcome o = event + drift + noise 0.02. 40 s episodes, first
  10 s discarded; 20 train / 10 val / 20 test.
* Definitions (exact equations in `mech/exp_b.py`): predictive (G1), correction (unresolved task
  error, horizon H = 0.3 s), representation (part of the previous input the upstream state failed
  to preserve), parallel (no cascade), frequency (fixed band-pass to M, low-pass to S). G1 network
  and G1 RCE parameters; online local readouts with the G1 rate; sensitivity μ × {0.1, 10} for
  predictive and correction (labelled parameter sensitivity).
* Targets: T1 event amplitude 0.3 s ahead, T2 slow drift, T3 precursor began within 1 s. Probes on
  M+S states (what downstream received), all states, F only, and a 2 s raised-cosine history of the
  transmitted ρ1.
* Criteria:
  * **B-1**: predictive routing removes task-relevant information if, for T1, T2 or T3, downstream
    (M+S) R² under predictive minus parallel ≤ −0.10 with paired CI upper bound < 0.
  * **B-2**: a definition preserves more than predictive if its M+S R² exceeds predictive's by ≥ 0.10
    on any target with paired CI excluding 0 (reported for all definitions).
* Design calibration (on split `test`, before freezing): with the initially planned precursor
  (+0.15, 0.3 s) and noise (fast 0.3, drift 0.3) no representation, including a full linear
  history, decoded T1/T3 (R² ≤ 0.03); the signal was changed to the values above so the comparison
  is informative.

## C. Boundary gain estimation (`run_c.py`)

Question: how much of G1's error is caused by dither, by gain-estimation noise, and by the
normalization policy, and can safer policies fix it for every controller that uses the estimator?

* Controllers (G1-tuned parameters, development-trained with the G1 estimator, then the policy is
  swapped in): PID_GS (G1 PID divided by g_eff, dither 0.03, λ_g 0.999), ADAPT, RCE.
* Policies: ORACLE_ND, ORACLE (diagnostic bounds with the true gain), PASSIVE, E0 (G1), EB, EC, EH,
  EF, EFULL (definitions and fixed constants in `mech/exp_c.py`).
* Scenarios: known gain; unknown constant gain 0.5 and 2.0; gain up ×2.5; gain down ×0.4; polarity
  inversion; delay +3 samples. 20 seeds each.
* Metrics: RMS, post-switch RMS, recovery, chatter, saturation; ĝ bias and within-episode SD,
  SD of |g_eff|/|g|, sign-error fraction, sign-recovery time.
* Decomposition on the known-gain scenario: dither-induced = ORACLE − ORACLE_ND; estimation-induced
  = E0 − ORACLE (paired).
* Criteria:
  * **C-1**: gain-estimation error dominates dither error for a controller if
    (E0 − ORACLE) − (ORACLE − ORACLE_ND) > 0 with paired CI excluding 0 (reported via both CIs).
  * **C-2**: a policy fixes estimator-induced degradation for a controller if, on the known-gain
    scenario, it removes ≥ 75 % of the E0 − ORACLE RMS gap, its sign-error fraction is ≤ E0's, and
    its tracking-recovered count after polarity inversion is ≥ E0's − 2 (of 20).
  * **C-3**: the conclusion is controller-general if C-2 holds for the same policy in all three
    controllers.
* Tuning-coverage sensitivity (labelled): PID_GS, dither ∈ {0.01, 0.02, 0.04, 0.08} ×
  λ_g ∈ {0.995, 0.999, 0.9995}, policies E0 / EFULL / ORACLE, known and polarity scenarios.

## D. Make anticipation necessary (`run_d.py`, `configs/d_benchmark.toml`)

Question: when feedback is provably too late, does any learning arm — and in particular any RCE
variant — exploit a valid cue?

* Design (frozen): actuator delay 0.15 s; earliest feedback effect 0.16 s after onset; pulse width
  0.12 s; cue lead 0.40 s (0.24 s margin); pulses 0.4–0.6.
* Arms, each re-tuned with an equal budget of 24 candidates (objective: geometric-mean RMS over
  stages 1_stationary and 3_cue, 3 seeds each, as in G1): PID, ADAPT, STATIC_G1 (fast-only),
  STATIC_DIRECT, RCE_G1 (fast-only, as specified), RCE_DIRECT (cue to all units), RCE_MIN
  (re-tuned *reduced* architecture: direct access, no cascade, no gain estimator, no dither, no
  fatigue). No-retuning ablations of RCE_DIRECT: no cascade, no gain estimator, no fatigue, frozen.
  Tuning-coverage sensitivity (labelled): ADAPT_X4 and RCE_DIRECT_X4 with 96 candidates. OPEN (no
  control) and ORACLE (tuned PID + true future pulse; privileged) are reference bounds.
* Evaluation: stages 1_stationary, 3_cue, 3_no_cue, 3_cue_shuffled, 6_misleading_cue; 20 new seeds.
* Primary metric: pulse-attributable peak error — max |e_stage − e_matched_stationary| over
  [onset, onset + 0.5 s] for the same arm and seed (exact for linear time-invariant controllers;
  includes state divergence for adaptive ones). Also RMS, pulse peak, cue-locked error and
  cue-locked error after the cue becomes misleading.
* Criteria:
  * **D-V (validity)**: PID / OPEN pulse-attributable peak ≥ 0.8 *and* ORACLE / PID ≤ 0.2 on 3_cue.
    If either fails, no anticipation conclusion is drawn.
  * **D-1**: an arm anticipates if its anticipation index AI = 1 − peak(3_cue)/peak(3_no_cue) is
    ≥ 0.25 with CI lower bound > 0, and its shuffle effect 1 − peak(shuffled)/peak(no_cue) ≤ 0.10.
  * **D-2**: RCE anticipation is competitive if the best RCE-family arm (equal budget) has
    AI ≥ 0.8 × ADAPT's AI.
  * **D-3**: unlearning is adequate if cue-locked error after the switch in stage 6 is ≤ 1.2 × PID's.
* Design calibration (on split `test`, before freezing): the first-planned metric (raw pulse peak)
  includes background tracking error that no cue can remove, which made the oracle check
  unattainable; it was replaced by the pulse-attributable metric above.

## E. Computational recruitment (`run_e.py`)

Question: can additional regions stay dormant (no integration, no messages, no updates) until
recruited by an independently grounded residual, without losing tracking or rare events — and do
the regions matter at all?

* Arms (G1-tuned parameters, no re-tuning, development-trained with their own recruitment):
  PID, ET_PID (send-on-delta δ = 0.02, heartbeat 0.2 s), RCE_ALWAYS (equals G1 RCE; tested),
  RCE_RECRUIT (residual + cue-salience recruitment), RCE_RECRUIT_RESID (residual only),
  RCE_F_ONLY (M and S permanently dormant). Recruitment constants fixed a priori (`RECRUIT` in
  `mech/exp_e.py`).
* Stages: 1_stationary, 3_cue, 3_cue_rare (`configs/e_rare.toml`, events ≥ 7 s apart),
  5_disconnect (M removed permanently at the switch). 20 seeds each.
* Metrics: RMS, pulse peak, missed-pulse fraction (peak error > 0.5 × pulse amplitude), active-node
  time fraction, region active fractions, integrated unit-substeps per second, inter-region messages
  per second, recruitments per minute, recruitment latency after a cue that found M dormant, fraction
  of pulses at whose onset M was active, ET-PID update fraction, learning-gate fraction,
  reorganization after removal.
* Criteria:
  * **E-1**: recruitment reduces activity without loss if RCE_RECRUIT's active-node fraction ≤ 0.6
    on 1_stationary and 3_cue, its paired relative RMS difference vs RCE_ALWAYS has CI upper bound
    < +5 % on 3_cue and 3_cue_rare, and its missed-pulse fraction exceeds RCE_ALWAYS's by ≤ 0.05.
  * **E-2**: the recruitable regions are functionally unused if RCE_F_ONLY's paired relative RMS
    difference vs RCE_ALWAYS has CI upper bound < +5 % on every stage; in that case activity savings
    from recruitment are uninformative.
  * **E-3**: reported, no criterion: ET_PID update fraction and RMS vs PID; reorganization after
    removal.

## Deviations

(none at freezing time)

Recorded 2026-12-08, after the held-out runs (preregistration commit `bb5665b`):

1. **B-2 implementation omission.** The frozen `run_b.py` computed paired differences only against
   parallel access, not against the predictive definition that B-2 names. The comparison was added
   and B re-run; all previously produced outputs were byte-identical (deterministic), so no result
   changed. No criterion was changed.
2. **Exploratory analysis added (D).** `scripts/explore_d_offline_readout.py` (PID plus a
   feedforward read from cue-driven features with an offline-fitted ridge readout) was written
   after seeing that no online-learning reservoir arm anticipated. It is post hoc, hypothesis-
   generating, and not used for any criterion.
3. **Mechanical criteria evaluation.** `scripts/criteria.py` was added to evaluate every criterion
   from the saved CSVs; it does not change any criterion. Interpretation note: D-3 is met
   trivially by arms that never learned the cue, and ORACLE's anticipation index is 0 by
   construction (it uses the true future pulse, not the cue).
4. **Operational.** The first launch of the C/D/E chain started from the wrong directory and ran
   nothing; it was relaunched unchanged.
