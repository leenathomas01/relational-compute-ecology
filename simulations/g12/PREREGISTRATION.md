# G1.2 preregistration — representation, supervision and learning, isolated

Written and committed **before any G1.2 run on held-out (`eval`) seeds**. Code, configuration,
tests and this document are frozen by the commit that adds them. Everything below that is not in
this file is exploratory and is labelled so in the report. Debug runs used only the `test` split
(`--quick`) and their numbers are not reported anywhere.

Digital toy model. **No energy and no physical cost is measured or estimated.** Operation counts,
messages and actuator effort are modeled quantities, never energy.

## 0. Why G1.2

G1.1 found an anticipation index of ≈ 0.03 for online-trained RCE readouts and ≈ 0.63 for an
exploratory offline readout of the same reservoir states (raised-cosine bank with the same
offline procedure: ≈ 0.86). That contrast changed three things at once — **structure** (a
separate feedforward branch on a PID vs RCE's integrated readout), **target** (an ideal
disturbance-derived target vs RCE's own error signal) and **algorithm** (batch ridge vs gated
filtered-x NLMS) — so it does not identify which one mattered, and it did not ask whether the
reservoir adds anything a conventional feature bank does not. G1.1 also reported that reservoirs
were more noise-robust than *linear* delay banks; it did not test *nonlinear* conventional banks.

**Central question.** Once structure, information access, supervision and training exposure are
matched, does a physical-style (recurrent, nonlinear, leaky) representation add independent
utility over conventional feature banks? If not, the simpler architecture is recommended.

## 1. Common platform (all experiments)

* **Task.** The G1.1 "anticipation necessary" benchmark (`g11/configs/d_benchmark.toml`):
  first-order plant τ_p = 0.1 s, actuator delay D = 15 samples (0.15 s), pulses 0.12 s wide of
  amplitude 0.4–0.6, a cue 0.40 s before each pulse (cue width 0.05 s, cue noise σ = 0.05),
  30 s episodes, Ts = 0.01 s, RK4 with 2 substeps. Feedback cannot act on a pulse before it ends.
* **Backbone.** One fixed PID (the G1.1 D-tuned gains, anti-windup) for every arm. A
  feedforward branch adds `ff_k = w·φ_k` to the PID command. Only the branch differs between arms.
* **Matched information access.** Every feature vector φ_k is a causal function of cue samples
  ≤ k−1 only (tested). No arm sees the disturbance, plant output or noise through its features.
  With frozen weights the feedforward is an exogenous sequence, so arms differ only in what the
  representation and learner extracted from the cue.
* **Matched capacity.** 60 features for every representation (30 per cue channel; reservoirs
  have 60 units) plus a bias, standardized with development-set statistics.
* **Supervision.**
  * **S1 (privileged, development only):** `t1_j = −dpulse_{j+D}/g`, the command that cancels the
    pulse exactly (tested). Used only to train on `dev` and to select on `tune`; it is an
    upper-bound condition, not a deployable one.
  * **S2 (observable):** `t2_j = −dhat_{j+D}/g`, where `dhat` is what a nominal-model disturbance
    observer computes from the observed output and the applied command (tested equal to the
    closed-loop computation). It contains observation noise and becomes available at sample
    j+D+1; online learners receive every label (S1 and S2) only at j+D+1 (tested).
  * **S2a (observable closed-loop error):** filtered-x learning on the tracking error, with
    eligibility from the open-plant model (`fx_open`) or from the nominal PID+plant loop
    (`fx_closed`, tested equal to the true closed-loop sensitivity).
* **Learners.** Offline ridge (α on validation); online NLMS; online RLS (forgetting λ);
  delay-matched eligibility traces (filtered-x, `fx_open` / `fx_closed`); event-gated learning
  (updates only within 1.0 s after an observable cue detection |c| > 0.3). All online learners
  see the development episodes once, in order — the same samples ridge sees.
* **Fresh seeds.** `base_seed = 20261210` (G1: …08, G1.1: …09). Splits are separate seed streams:
  `dev` (training), `tune` (validation/selection), `eval` (held-out), `test` (debug only).
* **Reservoir realizations.** Network seeds 7, 101, 202, 303, 404; all five are used and none is
  selected. Conventional banks are deterministic (one "realization").
* **Statistics.** Means with 95 % hierarchical bootstrap CIs (resampling realizations and
  seeds; seeds paired across arms). Relative paired differences `(a − b)/b`. No multiplicity
  correction; criteria are few and prespecified.
* **Metrics** (pulse-attributable: arm error minus the same arm-free stationary twin, G1.1 D):
  absolute pulse error (max over [onset, onset + 0.5 s)); anticipation index
  `AI = 1 − pulse_err(3_cue) / pulse_err(3_no_cue)`; pre-event intervention error (max over
  [cue, onset)); false-cue response (shuffled cues; post-switch misleading cues); whole-episode
  tracking RMS; actuator effort (mean |u|, not energy).
* **References.** PID alone (ff = 0); ORACLE (ff = S1 target, privileged bound); G1.1 arms as
  historical references, unchanged and not re-tuned: the G1.1 adaptive/predictive controller
  (`G11_ADAPT`), the G1.1 direct-access RCE (`G11_RCE_DIRECT`), and the two G1.1 exploratory
  offline feature-feedforward arms refitted on G1.2 development data with the G1.1 procedure.

## 2. Experiment A — matched representation × supervision × learner (staged factorial)

**Representations (A1, all six):** tapped-delay line `tdl`, raised-cosine bank `rcb`,
exponential filter bank `efb`, thresholded/rectified raised-cosine bank `trb`
(rcb on relu(c − θ)), linear recurrent reservoir `lres`, nonlinear recurrent reservoir `nres`
(G1 equations, no fatigue, direct cue access to all units).
**Tuning budget:** 12 hyperparameter candidates per representation (same budget for all),
objective = validation R² of the S2 target with a ridge readout, averaged over realizations for
reservoirs. The best conventional bank (`best_conv`) is the conventional representation with the
highest validation score; it is fixed before evaluation.

* **Stage A1.** Offline ridge × {S1, S2} × all six representations.
* **Stage A2.** Online learners × {rcb, lres, nres}: S1-NLMS, S1-RLS, S1-NLMS-cue-gated,
  S2-NLMS, S2-RLS, S2-NLMS-cue-gated, S2a-fx-open, S2a-fx-closed, S2a-fx-closed-cue-gated.
  Equal 6-point grid per learner (NLMS/fx μ ∈ {0.001 … 0.3}; RLS λ ∈ {0.99 … 1.0}), selected per
  representation by validation (S1: R² vs t1; S2: R² vs t2; S2a: validation closed-loop RMS,
  which is observable).
* **Evaluation:** 20 `eval` seeds × stages {1_stationary, 3_cue, 3_no_cue, 3_cue_shuffled,
  6_misleading_cue}, frozen weights.

**Criteria (3_cue pulse error unless stated).**

* **A-1 (independent representation utility).** For each reservoir kind r ∈ {nres, lres} and each
  ridge regime (S1, S2): *advantage* if `(r − best_conv)/best_conv ≤ −10 %` with the 95 % CI upper
  bound < 0, **and** its shuffled-cue false response and stationary RMS are not worse by more than
  10 %. *Conventional dominates* if `≥ +10 %` with CI lower bound > 0. Otherwise *no detectable
  difference*. A-1 is **met** only if a reservoir shows an advantage in both regimes.
* **A-2 (conventional nonlinearity).** trb vs rcb under the same rule (descriptive for C).
* **A-3 (observable supervision suffices).** For each representation, S2-ridge pulse error is
  within 10 % of S1-ridge. Reported per representation.
* **A-4 (online learning is not the bottleneck when structure and target are matched).** For each
  of rcb, lres, nres, the best validation-selected online learner reaches pulse error within 20 %
  of the same representation's S2-ridge **and** AI ≥ 0.5.
* **A-5 (decomposition of the G1.1 gap, descriptive).** AI along the chain
  `G11_RCE_DIRECT` (integrated RCE, own error, gated fx-NLMS) → `nres|S2_fx_closed` (separate
  branch, observable error, fx) → `nres|S2_nlms`/`S2_rls` (observable target) → `nres|S2_ridge` →
  `nres|S1_ridge` (privileged target) → ORACLE. Steps are attributed to structure, learning rule
  and target; not a significance test.

## 3. Experiment B — credit assignment across rare events

Learning from zero weights on 240 s streams (8 streams per condition, `eval` split offset 1000)
with the fixed PID backbone and S2 supervision only (observable). Representations: rcb and nres on
realizations 7, 101, 202 (standardizers from `dev`). Learners and hyperparameters are taken from
A's validation selection (S2-NLMS, S2-RLS, S2a-fx-closed); not re-tuned per condition. One factor
changes at a time from the base condition:

| condition | change |
| --- | --- |
| base | as Experiment A |
| delay_0.25 / 0.8 / 1.5 | cue-to-pulse lead 0.25 / 0.8 / 1.5 s |
| sparse_6s / sparse_15s | minimum gap 6 s (rate 0.2/s) / 15 s (rate 0.1/s) |
| amp_variable | pulse amplitudes 0.1–0.9 |
| noisy_cue | cue noise σ = 0.2 |
| incomplete_cue | 30 % of cues dropped (pulse still occurs) |
| misleading | after 160 s cues are no longer followed by pulses |
| quiet_gap | no events between 100 s and 180 s |

Extra variants: base and misleading — RLS λ ∈ {1.0, 0.999, 0.99} and NLMS μ × {0.3, 3}
(persistent vs rapid adaptation); base — fx eligibility time constant × {0.25, 4}, eligibility delay
D_e ∈ {10, 20} (true 15) (mismatched eligibility), relevance gate (G1 hysteresis on low-passed |ε|,
default and strong thresholds) and cue gate (suppressive / permissive gates).

**Measures.** Event-level `r = pulse error / PID-only pulse error` for the same event.
Acquisition = number of events before the first 5-event window with mean r ≤ 0.75 (NaN if
never). Retention = mean r over the last 10 events before the switch (or end); a stream has
*learned* if retention ≤ 0.75. Generalization = pulse error and AI of the final (pre-switch)
weights on 5 new 30 s episodes of the same condition, with no-cue and stationary twins (`eval`
offset 6000). False anticipatory action = response to cues without pulses after the switch.
**Unlearning is counted only for streams that learned and then showed false-action excess
> 0.02** over PID; unlearned = 3-cue mean falls below 25 % of the initial excess. Quiet-gap
retention = mean r of the 5 events before vs after the gap.

**Criteria.**

* **B-1 (delayed credit assignment works).** In `base`, for each representation at least one of
  the three learners acquires in ≥ 75 % of streams (all realizations pooled).
* **B-2 (delay and sparsity limits).** For each representation × learner, the conditions in which
  ≥ 75 % of streams learn. A reservoir advantage is recorded if nres learns in a condition where
  rcb does not under the same learner (and conversely).
* **B-3 (eligibility mismatch).** fx-closed variants with τ_e × {0.25, 4} or D_e ± 5 change mean
  retention by more than 0.10 from the matched variant → *sensitive*.
* **B-4 (unlearning).** For `misleading`, the fraction of eligible streams that unlearn, per
  representation × learner; *not evaluable* when fewer than 3 streams are eligible.
* **B-5 (retention).** `quiet_gap`: r after − r before ≤ 0.10 for streams that learned.

## 4. Experiment C — noise-robustness mechanism

Open-loop probes on the G1.1 experiment-A task (two cue channels, G1.1 base configuration) with
**fresh seeds** (base_seed 20261210; `dev` 20 / `tune` 10 / `eval` 20 episodes), 5 realizations,
cue noise σ ∈ {0.05, 0.2, 0.5}; ridge readouts of the cue-triggered pulse 0.04 s and 0.2 s ahead.

Representations (12, all with 60 features and 12 tuning candidates): conventional tdl, rcb, efb,
trb, `refb` (exponential bank on rectified input), `sefb` (saturating tanh after exponential
filtering); reservoir-type `leaky_lin` (independent leaky units, multi-τ), `leaky_lin_1tau`
(one τ), `leaky_tanh` (independent tanh units), lres, nres, `nres_fat` (with fatigue).
Tuning at σ = 0.05 (G1.1 protocol) is primary; tuning at σ = 0.2 is a labelled sensitivity.

* **C-0 (replication).** With the unchanged G1.1 code and G1.1-tuned direct-access parameters,
  the reservoir − rcb R² difference at σ = 0.2 (pulse + 0.04 s) is positive with CI lower bound
  > 0 on fresh seeds and realizations.
* **C-1 (competent nonlinear conventional banks).** At σ ∈ {0.2, 0.5} (tuned@0.05): if the best
  of {trb, refb, sefb} is within 0.05 R² of nres or better, the reservoir's robustness is
  *reproduced by conventional nonlinear features*; otherwise *reservoir-specific*.
* **C-2 (factor attribution).** Contrasts (paired, hierarchical): nonlinearity without recurrence
  (leaky_tanh − leaky_lin), with recurrence (nres − lres), after filtering (sefb − efb), threshold
  before filtering (trb − rcb), rectification (refb − efb), recurrence (lres − leaky_lin,
  nres − leaky_tanh), temporal diversity (leaky_lin − leaky_lin_1tau), smoothing (rcb − tdl),
  fatigue (nres_fat − nres), and capacity (rcb and nres with 20 / 60 / 120 features at σ = 0.2).
  A factor *contributes* at a noise level if |Δ| ≥ 0.05 R² with the CI excluding 0.
* **Instrumentation** (complete test trajectories, every sample): max and mean |x|, mean |pre-
  activation|, fraction of pre-activations > 1, mean local derivative 1 − tanh², saturation
  fraction (|tanh(pre-activation)| > 0.9), fraction of |pre-activation| > 2, participation ratio, entropy rank and mean absolute feature correlation.
* **C-3 (audit of G1.1 `max_abs_x`).** G1.1 `exp_a.reservoir_states` returned `|x|.max()` of the
  **final state** only. C recomputes the G1.1 A runs (same configuration, seeds, parameters and
  split) and reports logged final-state value, trajectory maximum and 99/99.9th percentiles. G1.1
  statements based on it are corrected or qualified in an erratum regardless of direction.

## 5. Experiment D — selective coupling

Closed-loop with the fixed PID + an S2 ridge feedforward readout, and open-loop probes (held-out
R² of the ideal target from S1 and S2 readouts). The fast region always receives the cue; policies
differ in how the cue reaches medium/slow units (nres, A-tuned, no fatigue) or feeds a
conventional bank (rcb, A-tuned):

`none`, `continuous_direct` (all M/S units), `continuous_sparse` (G1 sparse bypass units),
`threshold_sparse` (open while max|c| > 0.3, hold 0.3 s), `sod_sparse` (send-on-delta 0.3 with
0.5 s heartbeat, receiver holds), `surprise_sparse` (G1.1 learned one-step cue predictor on fast
states, open while |c − ĉ|₁ > 0.3, hold 0.3 s), `rcb_continuous`, `rcb_threshold`, `rcb_sod`.
Conditions: unit or weak cues (scale U(0.15, 1)) × cue noise σ ∈ {0.05, 0.2}; `dev` 20 /
`tune` 10 / `eval` 20 (offset 3000) with no-cue and stationary twins.

**Accounting (none of it energy).** Communication-event fraction (samples in which anything
crosses the coupling), channel messages per second (volume), gate-open fraction (gated policies
only; SoD has no gate), detector operations per sample (analytic count; the detector runs every
sample), missed cues and missed weak cues (scale < 0.5) = cues whose samples were never carried.

**Criteria.**

* **D-1 (selective coupling retains what matters).** A sparse policy (threshold, SoD, surprise)
  is *sufficient* in a condition if its pulse error is within 10 % of `continuous_sparse`
  (paired CI upper bound < +10 %) with a communication-event fraction ≤ 0.3.
* **D-2 (surprise predictor justified).** surprise_sparse beats threshold_sparse by ≥ 10 % pulse
  error (CI upper bound < 0) or misses ≥ 0.10 fewer weak cues, in at least one weak-cue condition;
  otherwise its predictor (2(n_F + 1)·3 + 6 operations per sample vs 4) is *not justified*.
* **D-3 (reservoir coupling vs event-triggered conventional bank).** `rcb_threshold` vs
  `threshold_sparse` and `rcb_sod` vs `sod_sparse` under the A-1 rule; if the conventional
  event-triggered bank is not worse, selective coupling confers no reservoir-specific benefit.

## 6. Recommendation rule (fixed now)

* If A-1 is not met for either reservoir kind **and** C-1 reports robustness reproduced by
  conventional nonlinear features **and** D-3 shows no reservoir-specific benefit → the report
  **recommends the simpler architecture** (fixed feedback + conventional feature bank + standard
  learner) for this problem class and states that the reservoir is not supported here.
* If a reservoir advantage appears in only one of A, C or D, it is reported as a narrow, conditional
  effect with its conditions; no general claim.
* Learning conclusions (A-3, A-4, B) are reported independently of the representation verdict.

## 7. Convergence, tests, reporting

`g12/tests` (31 tests) check causal access for every representation and controller, delayed-label
timing, the S2 observer equivalence, exact cancellation by the S1 target, closed-loop eligibility
against brute-force sensitivity, stream editing, metric definitions, coupling counts, boundedness,
and RK4 convergence of reservoir features (substeps 1/2/4 vs 32). Deviations from this document
are listed in the report with reasons. Criterion verdicts are computed mechanically by
`g12/scripts/criteria.py` (written after the runs, implementing exactly the rules above).
