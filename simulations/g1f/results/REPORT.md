# G1F — Selective shadow dynamics, interventional forecasting and counterfactual exploration: report

Preregistration: [`../PREREGISTRATION.md`](../PREREGISTRATION.md) (commit `457a911`, before any held-out run).
Mechanical verdicts: [`CRITERIA.md`](CRITERIA.md). Digital simulation. Integration steps, time compression and
operation counts are modeled counts, not energy or hardware speed. No imagination, consciousness or reasoning is
claimed from numerical prediction.

## Answer

Evaluating alternative interventions with a model is clearly worth doing here. Rolling out an identified second-order
model and choosing the action with the lowest predicted loss cuts regret by 5–9× against a reactive policy without
rollouts, and captures 93–97 % of the available improvement. Making the model selective, decoupled or physical-style
does not add utility:
* A physical-style shadow is never better than the same model run conventionally. In the linear environment it ties
  (+0.0004, CI spans 0); in the double well it is slightly worse (+0.010) because it re-expresses a sampled model as
  continuous dynamics.
* Activating the model on a 25 % budget loses most of the benefit under every deployable trigger. A residual trigger
  is no better than random.
* Synchronizing the model continuously buys nothing over estimating its state on demand from the last 40 samples.
* A model left to evolve autonomously goes stale within one decision interval.

**B-1 is not met.** The preregistered recommendation is conventional: the analytic Gaussian rule on the identified
model in the linear case, and always-on reduced-order rollouts initialized on demand in the double well.

## The six levels

| level | result | where |
|---|---|---|
| 1 passive prediction | 4-time-unit forecast NRMSE 0.53 (linear) and 0.99 (double well): poor, yet decisions are good — forecast accuracy is not the criterion | B-8 |
| 2 prediction under intervention | identified only from data whose inputs vary independently of the disturbances: passive data carry no information about the actuation; confounded operating data bias it by 233 %; randomized probes recover it within 4 % | A-2 |
| 3 comparing actions | rollouts with common random numbers capture 93–97 % of the available improvement (reactive: 53 % / 84 %) | B-2, B-7 |
| 4 individual counterfactuals | defined exactly (shared exogenous disturbances; factual = counterfactual of the taken action), but unattainable for any deployable method: the interventional optimum is not the best under the realized disturbance in 23 % / 14 % of decisions | A-1, A-4 |
| 5 selective activation | perfect knowledge would need the model in only 18–22 % of decisions at near-always-on quality, but no deployable trigger finds those decisions | B-5, C-2, C-3, F-2 |
| 6 physical implementation | equivalent to the reduced model when it integrates the same map; continuous evolution adds discretization mismatch; time compression is exact only if every device element rescales | B-4, D-2 |

## A — causal ground truth (all met)

The factual outcome equals the counterfactual of the action taken, exactly. RK4 with 4 substeps agrees with 64 to
7 × 10⁻⁷, and with exact ZOH to 4 × 10⁻¹². Monte Carlo expected losses agree with exact Gaussian moments in 150/150
cases.

Two environments with opposite actuation produce identical passive observations. Passive data contain no information
about the intervention law. An operator who counteracts disturbances she perceives yields an input-gain estimate off by
233 % (median), while randomized probes give 4 %. Deciding with the confounded model costs +0.65 regret per decision
[+0.38, +0.83].

Interventions matter: the best action is not "none" in 44 % / 50 % of decision points. Individual counterfactual
optimality is out of reach without knowing future disturbances (mean counterfactual regret of the interventional
optimum 0.04 / 0.03).

## B — does the shadow earn its existence? (30 worlds per environment; mean regret per decision)

| method | linear: regret / captured | double well: regret / captured |
|---|---|---|
| ORACLE32 (privileged: true model and state, 32 draws) | 0.0029 / 0.97 | 0.0026 / 1.00 |
| REACT (no rollout) | 0.0616 / 0.53 | 0.1042 / 0.84 |
| ANALYTIC (linear: exact Gaussian moments; double well: hand rule) | **0.0049** / 0.95 | 0.1207 / 0.82 |
| FULL model, always on, synchronized | 0.0069 / 0.93 | 0.0230 / 0.97 |
| ROM, always on, synchronized | 0.0072 / 0.93 | **0.0216** / 0.97 |
| ROM, always on, on demand | 0.0068 / 0.94 | 0.0218 / 0.97 |
| ROM, best trigger at 25 % (VOC) | 0.0310 / 0.76 | 0.0570 / 0.91 |
| SHADOW, always on, on demand | 0.0071 / 0.93 | 0.0324 / 0.95 |
| SHADOW, best trigger at 25 % (VOC) | 0.0318 / 0.75 | 0.0627 / 0.91 |

* **B-1 not met.** Best shadow minus best conventional: linear +0.0011 [+0.0005, +0.0030]; double well +0.0104
  [+0.0055, +0.0141].
* **B-2.** Rollouts minus reactive: −0.035 (linear) and −0.076 (double well), both CIs below 0.
* **B-3.** A reduced-order model that ignores the secondary mode is as good as the full model (Δ +0.0002, −0.0008; both
  CIs span 0) at less than half the modeled work.
* **B-4.** The physical-integration effect, isolated: the same model with the same estimate, evolved continuously
  instead of by its own sampled map, gives +0.0004 [−0.0009, +0.0018] (linear) and +0.0098 [+0.0036, +0.0135] (double
  well).
* **B-6 (equivalence).** In the linear case the "analytic rule" and full-model Monte Carlo are the same model evaluated
  two ways. They choose the same action in 94 % of decisions (the rest is Monte Carlo noise and a different violation
  approximation). With semi-implicit Euler at the sample period, the shadow is the ROM exactly (tested). These are not
  different mechanisms.
* **B-8.** Passive forecasts are poor (NRMSE 0.53 and 0.99 over 4 time units) while decisions capture 93–97 %. The
  shadow should not be judged, or chosen, by trajectory accuracy.

## C — when should a model be activated?

* **C-1.** Ground truth says the reactive choice is already within 0.02 of the best in 78–79 % of decisions; a rollout
  rescues another 16–18 %; the model itself fails in 4–5 %.
* **C-2.** At a 25 % budget every deployable trigger loses most of the always-on benefit. Linear: fixed 0.045, event
  0.043, confidence band 0.047, residual 0.046, value of computation 0.031, random 0.048 (always-on 0.007). Double
  well: 0.085, 0.096, 0.060, 0.076, 0.057, 0.082 (always-on 0.022).
  * Residual-triggered activation is indistinguishable from random (−0.0007 [−0.0026, +0.0022]; −0.0012
    [−0.0086, +0.0046]). Persistent prediction error does not say when computation will change a decision — the G1A/G1C
    lesson again.
* **C-3.** A privileged oracle that knows when the model's choice beats the reactive one activates 22 % / 18 % of the
  time and reaches 0.0028 / 0.0167. The headroom is real; deployable triggers do not reach it.
* **C-4 (degraded sensor).** More rollouts do not help (256 vs 32: −0.0003 [−0.0018, +0.0011]): they cannot reduce
  state uncertainty. Waiting 5 samples to observe more, then deciding, is much worse (+0.114 [+0.053, +0.136]), because
  the delay costs more than the information is worth. Deferring only when the two best actions are statistically tied
  (14 % of decisions) gives −0.008 [−0.013, +0.003]: a small, not significant, gain. Targeted observation is useful only
  when it is cheap relative to delay.
* **C-5 (twice the disturbance).** Rollouts still capture 95 % (reactive 71 %): irreducible noise does not remove the
  value of evaluating interventions; it removes the value of more samples.
* **C-6 (abstention).** Requiring a 2-SE advantage before intervening cuts wrong interventions by 2–5×, but raises
  linear regret (+0.006) and leaves double-well regret unchanged. It is a safety preference, not a quality gain.

## D — decoupling and accelerated dynamics (12 worlds per environment)

| initialization of the reduced model | linear regret | double well regret |
|---|---|---|
| continuous synchronization (EKF over 400 samples) | 0.0093 | 0.0162 |
| on demand (40 samples) / warm start | 0.0093 / 0.0091 | 0.0162 / 0.0162 |
| periodic re-estimation (every 200), open loop between | 0.0723 | 0.2554 |
| retained, evolved autonomously since the last decision (40 samples) | 0.1116 | 0.2621 |
| cold (last observation, zero velocity) | 0.3534 | 0.4390 |
| retained for 400 samples | 0.2451 | 0.5019 |

* **D-1 met.** On-demand estimation equals continuous synchronization (Δ 0.0000) at no maintenance cost. A surrogate that
  evolves on its own, without observations or knowledge of applied inputs, is worse after a single 40-sample interval
  and useless after 400. Autonomous evolution of a model is not simulation of the environment.
* **D-2 met.** Compressing device time 10–1000× changes expected losses by ≤ 2 × 10⁻¹⁵ when every element rescales. A
  fixed 10⁻³ device lag — negligible at 1× — changes them by up to 18 at 1000×. If the injected noise intensity is not
  rescaled, estimated violation probabilities are off by up to 0.72. Numerical acceleration in emulation says nothing
  about faster hardware.
* **D-3.** RK4 with 4 substeps keeps errors at or below about 2 × 10⁻⁶ out to 640 samples. Treating the sampled map as a continuous
  integrator of the same coefficients (or the reverse) gives O(dt) errors up to 0.14. This is the root of B-4.
* **D-4.** The independent safety filter rarely binds (vetoes 0–0.3 %) and the shadow never reaches the environment
  except through it (tested).

## E — stale models, false confidence and reconciliation (10 worlds per condition)

| condition (regret before / after the change) | stale | residual re-identification | expiry | revisable (RLS) | RLS + abstain |
|---|---|---|---|---|---|
| E2 actuator reversal | 0.007 / 1.067 | 0.009 / 0.601 | 0.012 / 0.260 | 0.015 / **0.125** | 0.030 / 0.120 |
| E1 drift | 0.008 / 0.002 | 0.009 / 0.008 | 0.008 / 0.005 | 0.007 / 0.002 | 0.011 / 0.005 |
| E3 hidden mode | 0.013 / 0.028 | 0.019 / 0.021 | 0.018 / 0.025 | 0.016 / 0.017 | 0.020 / 0.022 |
| E5 gain 0.4×, half of actions unlogged | 0.012 / 0.004 | 0.016 / 0.004 | 0.011 / 0.004 | 0.015 / 0.005 | 0.014 / 0.007 |

* **E-1 met.** A reversed actuator makes the stale model 143× worse. The residual monitor alarms after a median of 5
  decisions. Recursive least squares with forgetting recovers best (−0.91 [−1.45, −0.56] vs stale); periodic expiry
  helps less, and residual-triggered re-identification least.
* **E1, E3, E5:** gradual drift to 0.2× gain, a newly actuated hidden mode, and a 0.4× gain with half the actions
  unlogged changed decisions little. Their regret stayed near the noise level for every strategy: not every model error
  is decision-relevant. In the double well the residual monitor alarms in 54–87 % of decisions *before* any change.
  Residual monitors are uninformative where the reduced model is merely approximate.
* **E-2 not met.** Using a transferred relation with a 0.4× gain as a revisable prior beats keeping it immutable by
  −0.002 [−0.014, +0.000]. The direction matches G1D, but the effect is small because 10 local decisions already
  dominate.
* **E-3 met (causal mismatch invisible to monitors).** Two contexts with identical passive behaviour and opposite
  actuation: the residual alarm fires in 1 % of decisions and passive likelihood picks the right context 50 % of the
  time (chance). The single model's regret in the other context is 0.37, against 0.008 with the right model.
* **E-4 not met.** A small probe push (0.5 U for 5 samples) identifies the context in 76 % of decisions (< 90 %). It beats
  guessing (−0.048 [−0.089, −0.020]) but loses to simply abstaining when the two context models disagree (+0.037
  [+0.031, +0.063]): the probe's own cost and delay, plus its errors, exceed the value of what it reveals.
* **E-5.** Abstention is the best deployable response to unresolved causal ambiguity here (−0.100 vs guessing), even
  though it forgoes useful interventions.

## F — resource accounting (modeled operations per decision; ledgers in CRITERIA.md)

| | linear: total / regret | double well: total / regret |
|---|---|---|
| REACT | 3.5 × 10² / 0.062 | 3.5 × 10² / 0.104 |
| ANALYTIC | 4.5 × 10⁴ / 0.005 | 1.0 × 10² / 0.121 |
| ROM always on (synchronized / on demand) | 4.4 × 10⁴ / 0.007 | 4.8 × 10⁴ / 0.022 |
| ROM event-triggered at 25 % | 1.2 × 10⁴ / 0.043 | 1.5 × 10⁴ / 0.096 |
| ROM value-of-computation at 25 % | 3.0 × 10⁵ / 0.031 | 3.0 × 10⁵ / 0.057 |
| SHADOW always on, on demand | 7.5 × 10⁵ / 0.007 | 7.5 × 10⁵ / 0.032 |
| SHADOW event-triggered at 25 % | 1.8 × 10⁵ / 0.044 | 2.1 × 10⁵ / 0.097 |

* **F-2 not met.** No conditional policy reaches always-on quality in either environment. Cheap triggers cut work
  ~3–4× but multiply regret 4–6×.
* The only trigger that helps measurably (value of computation) moves the work rather than removing it. Learning when
  to compute requires running the model on development decisions, and amortized over the deployment that costs 7× more
  than simply running the model every time.
* Continuous synchronization's maintenance is pure overhead here, since on-demand estimation is as good.
* The shadow's integration steps are counted as modeled operations; an analog device would pay for them differently.
  Nothing here measures that, and B-1 is decided on decision quality alone.

## Deviations

1. **Experiment E crash (E4).** With only 10 development decisions, one action was never tried in some worlds and the
   reactive policy's per-action regression was singular. The first run stopped before writing `E/eval.csv`
   (`logs/e_crash.log`). The reactive regression now falls back to pooled data for an action with fewer than 2 samples,
   a condition that never occurs in A–D (≥ 100 development decisions). E was re-run in full.
2. **Non-finite diagnostics not raised in D.** In the double well, the PERIODIC initialization's open-loop propagation
   diverged in 14 of 1080 decisions (5 worlds). The rollouts were non-finite and `argmin` silently picked an action
   instead of raising, contrary to the preregistration. Excluding those decisions, PERIODIC's regret is 0.248 instead
   of 0.255; no verdict changes. This failure is itself evidence that open-loop surrogates can diverge.
   **Audit (2026-12-10):** corrected and reproduced for PERIODIC only — 14 explicit failures with the bounded
   no-action fallback, identical numbers, no verdict change ([`ERRATUM_nonfinite.md`](ERRATUM_nonfinite.md)).
3. No threshold, setting or method was changed after the preregistration commit.

## What this changes for the programme

* Evaluating interventions with an identified model earns its cost when the intervention law is identified. That
  needs randomized or otherwise unconfounded excitation; passive or confounded operating data are not enough.
* Selective activation is the open problem, not model construction. The headroom (18–22 % activation at near-full
  quality) is real, but cheap triggers, residuals and uncertainty bands do not locate it. Learning to locate it costs
  more than running the model.
* A decoupled physical-style shadow adds a representation change (sampled → continuous), device time constants and
  noise-scaling requirements, without a decision benefit. Autonomous evolution goes stale within one decision interval.
* When causal structure is ambiguous and invisible to monitors, abstaining was better than probing at the probe size
  tested.
* G1F motivates no benchtop experiment.
