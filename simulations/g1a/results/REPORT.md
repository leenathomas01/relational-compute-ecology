# G1A report — computation that need not happen

2026-12-08. This is a digital simulation. All costs are modeled counts of operations, messages, values
and stored items; **nothing here is energy**, and nothing here supports a hardware, data-centre or
intelligence claim. The protocol was committed as `05b2522` before any held-out run
([`../PREREGISTRATION.md`](../PREREGISTRATION.md)). Mechanical verdicts are in
[`CRITERIA.md`](CRITERIA.md); frontiers and break-even conditions are in [`E/frontiers.md`](E/frontiers.md);
full tables are in `A/ … D/summary.md`. Seeds were fresh (base seed 20261211) and intervals are 95 %
bootstraps over held-out episodes or streams. Implementation and analysis were AI-assisted (Claude).

![G1A overview](figures/g1a_overview.png)

## Answers

**What reduces downstream demand.** The largest savings come from not doing elaborate computation at
all, rather than from gating it.

* **A simple coincidence threshold with persistence (TPD).** It matched the best learned detector's recall
  at the same false-alarm rate (A-5: Δ = +0.01 [−0.03, +0.06] vs the multi-timescale bank) while using
  4.7·10⁵ downstream ops/h. The learned banks used 3.4–11·10⁶. Its slow-channel detector was weaker
  (S recall 0.49 vs 0.66).
* **Bounded memory.** A 60-value event store with FIFO eviction matched a complete 3000 s history of
  18 000 values for the risk model (C-1: AUC 0.659 vs 0.652).
* **Send-on-delta transmission.** It had the lowest payload at matched detection (P(det) ≥ 0.9) in all six
  variations of the frontier table: 0.07 values/sample vs 0.23 for a fixed gate at base. At noise ×2 it sent
  0.43 vs 1.75.

**What only relocates cost.**

* **Event-triggered digital detection (ETD) and the adaptive hierarchy (AHR).** Once they were required
  to keep the same quality, they cut downstream ops by only 33–34 % (A-1 not met; ≥ 50 % was required).
  They pay for it at the front end:
  * comparators and baselines (0 → 2.2·10⁵ ops/h for ETD);
  * continuous ADC sampling to fill the pre-trigger buffers;
  * buffers grow from 124 to 400 values (AHR);
  * buffer replay at every wake adds 10 % feature updates (AHR).

  Break-even, ignoring link and overhead terms: ETD is cheaper than continuous detection only if a
  front-end operation costs less than about 17× a downstream operation; AHR, less than about 5×. Only
  a physical measurement can settle that.
* **Noise-normalized thresholds.** They add monitoring work (3 ops per channel per sample).

**What fails.**

* **Gates under noise.**
  * Fixed thresholds saturate exactly as 1 − q^N predicts. The G1.2 operating point gives 0.9998
    analytically and in simulation (B-3), and the formula holds under its assumptions (B-2).
  * Correlated noise keeps gates open less often than the formula predicts (15/15 cells); heavy tails
    keep them open more often.
  * When noise doubles after tuning, a fixed gate is open 99.9 % of the time. A noise-normalized gate
    keeps its duty cycle (16 %) only by losing the events: P(det) 0.37 (B-4/B-5).
  * At an SNR of 2, no threshold policy is both selective and sensitive.
  * Hysteresis and refractory gates lock open.
  * In A, ETD/AHR saturated (downstream active fraction ≥ 0.8) in 4 of 6 noisy cells (A-3).
* **Rarity and weak signals.**
  * Weak events (amplitude 0.5–1.5) were essentially undetectable by every architecture (recall
    0.02–0.05), and precursor memory did not help (A-6).
  * Item stores missed 93 % of weak precursors.
  * A rare cue seen about 4 times was retained by the stores (coverage 0.43) but never learned
    (AUC ≈ 0.46). Retention without enough occurrences is useless. The protected rare-event store showed
    no benefit because the store never overflowed at the tuned threshold (C-3).
* **Changing relevance.**
  * Not computing the B path while B was irrelevant cost AHR 0.10 B recall after the switch
    ([−0.15, −0.05]). That is below the preregistered failure threshold of 0.15, but real.
  * Not sampling the slow channel while S was irrelevant cost 0.11 [−0.26, 0.00] S recall (only 28 events).
* **Self-assessment.** Every item store rated its own stored items 0.89–0.94 "useful". Audited
  coverage of predictive cues was 0.12–0.48 (C-4). An internal metric would have rewarded discarding
  information.

**Conventional mechanisms that should become RCE components.**

* Coincidence threshold + persistence detectors at the sensor.
* Send-on-delta links.
* Bounded FIFO event stores behind a tuned detection threshold.
* A count-based association learner whose forgetting factor is the explicit stability/plasticity
  control. In C, λ = 0.999 unlearned a misleading cue in 9/9 acquired streams and λ = 1 in 5/8; learned
  parameters survived a 3000 s quiet gap for every policy (C-6).
* A confidence-band rule for calling expensive specialists.
* Hard budget caps.
* Noise-floor tracking, but only with protection against contamination by events. At event rate 0.03
  the unprotected estimate inflated σ̂ by 11 % and dropped P(det) to 0.88 (vs 0.95 frozen, B-6). It must
  also not be mistaken for a way to keep sensitivity at low SNR.

**Does utility-sensitive recruitment earn its overhead? No (D-1: 0 of 4 prices).**

* At low prices the confidence band was as good or better: +0.8 % [−0.4, +1.9] and −0.1 % [−0.9, +0.7].
* At high prices "never recruit" won by 5–18 %, because exploration and unexplored contexts impose a
  floor of about 0.065 calls/item.
* Its low-price frontier points (0.12–0.18 calls/item) were not dominated, and it cut calls when the
  specialist degraded at 2 of 4 prices (D-4).
* Recruitment by error magnitude (the original RCE rule) was worse than the confidence band at every
  price (D-2).
* The counterfactual oracle (0.564 loss at 0.12 calls) shows the headroom: real, but not reached by a
  causal estimator on 6000 items with delayed, partial labels.

**What justifies a benchtop implementation.** No mechanism here showed an advantage specific to a
physical substrate. One narrow question is worth a measured bench test: whether a sensor-node front end
(comparator + persistence + send-on-delta, with its ADC and buffer duty) costs less than the downstream
work it avoids. The break-even ratios above (front-end op < ~5–17× a downstream op) define what such a
test must measure, with complete accounting including ADC and buffer power. Nothing else in G1A
warrants hardware.

## Experiment summaries

* **A.** Seven architectures, seven conditions, 32 held-out episodes each (344–423 A events per
  condition).
  * At base, recall at 4 false alarms/h was 0.41–0.51 for every architecture. The environment is hard:
    events of amplitude 1.2–6 in bursty, regime-switching noise with frequent single-channel nuisances.
  * Thresholds tuned at base produced 18–55 false alarms/h when noise doubled, for every architecture.
  * Fixed operating points do not transfer under noise shift, gated or not.
* **B.** The analytic result was validated in 77/80 cells. The 3 cells outside had about one expected
  trigger in 400 000 samples, which Monte Carlo cannot resolve; they are listed under B-1, so B-1 is
  mechanically "not met". Departures behave as predicted by the Markov, t3 and mixture formulas (B-2).
  In 50 policy × variation cells a policy sent less than the fixed gate while keeping P(det) ≥ 0.85.
  6 apparent savings were desensitization.
* **C.** Fading multi-timescale traces were worse than an explicit event store (−0.037 [−0.057, −0.016]
  AUC, C-2). Reservoir sampling and the reinforced store retained the wrong items (coverage 0.12 and
  0.17).
* **D.** Phases: nominal, cheap-model mismatch, specialist degradation, starvation. The utility policy's
  overhead was 3.6–3.9 bookkeeping ops plus label messages per item. Where it was marginally better
  (λ = 0.01, −0.1 %), the break-even overhead price is 1.6·10⁻⁴ objective units per op.

## Deviations, limitations, disclosures

* **Post-run fixes.** `criteria.py`, `run_e.py` and `plot_g1a.py` were written after the runs.
  `criteria.py` implements the preregistered rules; operational choices are marked [interp]. Two summary
  header labels were corrected after the runs without changing any number: the FA target "2/h" → "4/h"
  in A, and "RLS" → "association learner" in C.
* **B-1 standard error.** The SE floor (binomial) was an [interp]. A post hoc Poisson diagnostic for
  clustered openings is shown, labelled, and does not change the verdict.
* **A metrics.** The A-3 active fraction includes slow-path block evaluations, so it can exceed 1. A
  criteria use recall at the tune-fixed threshold; E and the figure use recall at the held-out matched
  false-alarm rate.
* **Unexercised or inconclusive tests.** The weak-precursor condition is a uniform failure, not a
  comparison. The rare-event protection test was not exercised because the store never overflowed.
* **Single settings, not general limits.** The environments, costs and loss weights are single
  synthetic choices; the conclusions are about these tasks. Learners are linear or count-based. Utility
  estimation used simple context bins; a better estimator could change D.
* **No energy, anywhere.**
