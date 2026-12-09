# Detection metrics, information metrics, quality gates and decision criteria (proposed values)

All thresholds below are **proposals** to be reviewed and frozen in the preregistration before any
evaluation-split run. Code: `tools/h01/score.py` (matching, detection and characterization metrics)
and `tools/h01/stats.py` (clustered intervals, verdicts, sample size). Revised by the pre-construction
audit of 2026-12-09 (`AUDIT_2026-12-09.md`); the original version is in commit `c050439`.

## 1. Matching detections to ground truth (one-to-one)

The first version let one detection count for every event whose window contained it (two detections
could credit four items). It is replaced by a one-to-one policy, documented in full in the
`score.py` docstring and tested adversarially in `tests/test_scoring.py`:

* **Items** are all scheduled events, including nuisance pulses and events whose delivery check
  failed. Each has a window [onset − 50 ms, end + LATE] (LATE = 1 s for strong/nominal/weak, 0.3 s
  for burst members, 2 s slow, 4 s very slow, 0.5 s nuisance) and an **anchor** (onset; for slow
  classes the moment the commanded signal reaches half amplitude).
* **One-to-one:** a detection is credited to at most one item; an item receives at most one credited
  detection.
* **Primary policy ("optimal"):** the assignment with the most credited pairs, and among those the
  smallest total |detection − anchor|, solved exactly within each cluster of overlapping windows.
  Nuisance pulses and true events are treated by the same rule, so the policy does not favour the
  detector. **Sensitivity policy ("causal greedy")** — detections in time order take the most recent
  eligible cause — is reported alongside, with the number of items whose outcome differs.
* **Roles:** credited to a delivered must-detect event = *hit*; credited to a nuisance pulse =
  *nuisance acceptance* (a failure); credited to an undelivered event = *excluded* (neither hit nor
  false alarm; the event leaves all denominators); uncredited but inside some window = *duplicate* (or
  nuisance duplicate) of the nearest-anchor item, costed and reported; anything else = *false alarm*.
* **Deadlines** apply to the credited detection only: *detected* = credited; *timely* = credited and
  (detection − anchor) ≤ 100 ms for fast classes, ≤ 1 s for slow classes. A late credited detection is
  detected but not timely.
* **Ambiguity** (detections inside more than one window) is counted and reported for every run.

## 2. Recognition latency is not onset estimation

| Quantity | Definition | Measured by | Scored as |
| --- | --- | --- | --- |
| Recognition latency | credited DET-marker time − commanded onset (and − anchor for deadlines) | power-meter logic input, aligned to the fixture by coded sync | detection quality |
| Retrospective onset estimate | node's trigger time − its reported onset offset, mapped through the node clock marker | node run log / event report | characterization (information) |

Arm A's DET marker appears up to one 31 ms block after the sample that fired; B-ring's up to one block
later; arm C's at the wake. That is real decision delay and belongs to latency. The node's
estimate of when the event began is a separate, retrospective quantity and is never substituted
for latency (or vice versa).

## 3. Detection metrics reported for every run

Recall and timely recall per class; recognition latency median, p95 and maximum; false alarms per
hour; nuisance acceptance; duplicates and nuisance duplicates per hour; ambiguous detections; items
whose outcome differs under the sensitivity policy; and the energy quantities of
`POWER_MEASUREMENT.md` §6.

## 4. Offline reference benchmark (renamed from "reference ceiling")

Per condition, S is recorded directly at ≥ 8 kHz by a bench DAQ (characterization only) and an
offline detector with access to the whole record (a matched filter per class, threshold set for the
same false-alarm rate) is scored with the same matching rules. It is an **offline reference
benchmark**, not an upper bound: a non-causal matched filter is a strong detector, but no optimality
proof covers these mixed event shapes, drift and nuisance pulses, and a better offline detector may
exist. It anchors "absolute quality"; its energy is irrelevant.

## 5. Detection-quality gate (all must hold on the evaluation split before energy is interpreted)

Intervals are **clustered by schedule** (§8): events within one schedule are not independent.

| ID | Criterion (base condition unless stated) |
| --- | --- |
| Q1 | Strong: recall ≥ 0.98 and clustered 95 % lower bound ≥ 0.90; timely recall ≥ 0.95 |
| Q2 | Nominal: recall ≥ 0.90 (clustered lower bound ≥ 0.80); timely recall ≥ 0.85 |
| Q3 | Slow: recall ≥ 0.90 |
| Q4 | Nuisance acceptance ≤ 0.05 |
| Q5 | False alarms ≤ 2 /h (clustered upper bound ≤ 4 /h) |
| Q6 | Fast-class recognition latency p95 ≤ 100 ms |
| Q7 | Non-inferiority of the C configuration to the B configuration of the same research question, per class (strong, nominal, slow, bursts): paired schedule-clustered Δ recall ≥ −0.03 with lower bound ≥ −0.05; Δ false alarms ≤ +1 /h |
| Q8 | Absolute anchor: nominal recall ≥ offline reference benchmark − 0.10 for every configuration compared |
| Q9 | Weak and very-slow classes: no floor; recall, interval and benchmark reported. A configuration is not "equivalent" if it beats the other only by detecting more weak events at a higher false-alarm rate |

Under `noise_x2`, `noise_bursts` and `drift` the thresholds stay at the base tuning. A condition in
which **both** compared configurations fail is "quality not achieved — energy not interpreted".

## 6. Information (characterization) quality — separate from detection

Matching recall does **not** establish that two architectures preserve equivalent information.
Characterization is scored on credited hits, primarily on the **common-hit set** (events detected by
both compared configurations), so that differences in recall do not change the conditioning set.
Reference for non-inferiority: the configuration with a continuous digital ring (arm A).

| ID | Information criterion (proposed tolerance) | Metric |
| --- | --- | --- |
| I1 | Baseline: error within ±10 mV (0.5σ) for ≥ 90 % of reports, non-inferior to reference by 0.05; "baseline unknown" in ≤ 5 % | fraction within tolerance, unknown fraction |
| I2 | Onset estimation (fast classes): within ±20 ms for ≥ 80 %, non-inferior to reference by 0.10 | fraction within tolerance |
| I3 | Amplitude (strong, nominal): within ±10 % for ≥ 90 % | fraction within tolerance |
| I4 | Slow-event recognition: slow/fast classification accuracy ≥ 0.90 among detected slow and fast events | accuracy |
| I5 | Precursor retention: AUC (precursor present vs absent, strong + nominal) with schedule-clustered bootstrap interval; non-inferior to reference by 0.05 | AUC |

Each architecture is reported as passing or failing **each** criterion; statements take the form
"equivalent on I1, I3, I4; not on I2, I5", never a blanket equivalence. Alongside the gate, an
**energy–information frontier** is plotted per condition: complete mean current against each of
I1–I5 for every configuration, marking dominated configurations. Energy savings bought by giving up
information are visible on the frontier, not hidden behind equal recall.

## 7. Energy verdicts (mutually exclusive and exhaustive)

R = E_C / E_B (complete node energy per hour) for the configurations named by the research question
(RQ1: C-matched / B-matched; RQ2: C-best / B-best), estimated as the mean of per-schedule log ratios
with a t interval over schedules (`stats.log_ratio_ci`). Practical margin 20 %, log-symmetric:
lower boundary 0.80, upper boundary 1/0.80 = 1.25. Rules are applied in order; exactly one holds
(`stats.energy_verdict`, tested on a dense grid):

| Order | Verdict | Condition on the 95 % interval [L, U] |
| --- | --- | --- |
| 1 | C practically lower | U < 0.80 |
| 2 | C practically higher | L > 1.25 |
| 3 | Practically equivalent | 0.80 < L and U < 1.25 (a note records if the interval also excludes 1) |
| 4 | Inconclusive | otherwise (the interval touches or straddles a boundary) |

The first version allowed one interval to be both "no practical difference" and "C increases
energy" (e.g. [1.05, 1.20]); that case is now "practically equivalent, C slightly higher".
Always reported alongside: absolute difference in µA, the shared floor in µA, R against arm A,
and the verdict per condition (no averaging across conditions), and whether the instrument chain
met its uncertainty target (else "not resolvable with this instrument" replaces the verdict).

## 8. Statistics

* **Independent unit:** one schedule (seed). Within a seed every configuration runs once, in a
  counterbalanced (Latin-square) order.
* **Clustering.** Events are nested in schedules, so per-event intervals are anti-conservative.
  Proportions (recall, timely recall, nuisance acceptance, within-tolerance fractions) use a pooled
  estimate with a design-effect-adjusted Wilson interval: DEFF = cluster-robust ratio-estimator
  variance / binomial variance, floored at 1, n_eff = N / DEFF (`stats.clustered_proportion`). Paired
  differences between configurations use per-schedule differences with a cluster-robust t(G − 1)
  interval (`stats.paired_cluster_difference`). Rates use the wider of the exact Poisson interval and
  the cluster-robust interval (`stats.clustered_rate`). AUC uses a schedule-level bootstrap.
  Per-event Wilson intervals are still printed, labelled "independent (descriptive)".
* **Energy:** per-schedule log ratios, t interval (G − 1 df); paired bootstrap as sensitivity.
* **Sample size targets the boundary, not zero.** The first version sized for "80 % power at the
  20 % effect", i.e. for distinguishing R from 1. A "C practically lower" verdict requires the upper
  bound to fall below 0.80, so the planning question is how many schedules give 80 % probability of
  U < 0.80 when the true ratio is r_plan < 0.80 (`stats.n_for_margin`, non-central t, verified by
  simulation in `tests/test_stats.py`). If r_plan ≥ 0.80 the boundary cannot be cleared on average and
  no finite n is planned for that verdict. For an equivalence aim, `stats.n_for_equivalence` sizes the
  interval to fall inside (0.80, 1.25).
* **Planning procedure.** From the pilot (≥ 3 seeds per condition): s = SD of per-schedule log R,
  inflated to its upper 80 % confidence bound; r_plan = pilot R̂ moved halfway towards the 0.80
  boundary (deliberately pessimistic). n = max(10, `n_for_margin(s, r_plan)`). If n exceeds the
  feasible bench time, the preregistration states the reduced aim (equivalence or descriptive) before
  any evaluation run.

  Illustration of the arithmetic only — these are computed from assumed inputs, not from data:

  | s (SD of log R) | r_plan = 0.50 | 0.60 | 0.70 | 0.75 | equivalence (true R = 1) |
  | --- | --- | --- | --- | --- | --- |
  | 0.10 | 3 | 4 | 7 | 21 | 5 |
  | 0.15 | 4 | 5 | 12 | 45 | 7 |
  | 0.20 | 4 | 6 | 20 | 78 | 11 |
  | 0.30 | 6 | 11 | 42 | 172 | 22 |

  (Values below 10 are raised to the minimum of 10 schedules.)
* **Pilot:** 3 seeds × all configurations × `base` and `noise_x2`.
* **Tuning:** tuning split only, ≤ 12 settings per side from the menus in
  `ARMS_AND_BLOCK_DIAGRAMS.md`, lowest energy among gate-passing settings; every tried setting reported.
* **Exclusions:** void runs (instrument gaps, fixture underruns, calibration drift, sync or clock-marker
  decode failure) are listed with the reason and repeated with the same seed; no outcome-based exclusion.
* Bench temperature is logged; a session whose temperature moves by > 3 °C is flagged.
