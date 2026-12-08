# G1 results — minimal three-timescale model (2026-12-08)

Executed digital toy model. **Not hardware, not validated, and nothing here is energy.**
Model and protocol: [`../docs/MODEL.md`](../docs/MODEL.md) (section 6a lists every post-hoc
change). Commands: [`../README.md`](../README.md). Implementation and runs were produced with
AI assistance (Claude); all numbers below are copied from the generated files in this directory.

## Headline

In this model, **the RCE controller did not show an advantage.** On the primary configuration
it had the highest mean tracking-error RMS of the four arms on 10 of 13 stages (all except
the polarity, gain-increase and delay switches), it never had the lowest mean on any of the 13 held-out stages, and it did not
exploit the predictive cue. The outline's decision rule (restated without energy: non-inferior
tracking *and* lower actuator effort than the adaptive controller) was met only on `4_delay`,
where a frozen static reservoir had lower RMS still. These conclusions hold across four random
reservoir realizations. A post-hoc exploratory configuration with a longer actuator delay
narrowed the gap but did not reverse it.

This is a result about *this* implementation of *this* reading of the outline (see the
unresolved assumptions in MODEL.md §9), not a refutation of physical reservoir computing.

## Primary configuration (`configs/default.toml`, 20 held-out seeds × 13 stages × 10 arms)

Mean true-error RMS (n.u.), lower is better. Full tables with 95% bootstrap CIs:
[`summary.md`](summary.md); every episode: [`episodes.csv`](episodes.csv).

| stage | PID | STATIC | ADAPT | RCE |
| --- | --- | --- | --- | --- |
| 1_stationary | **0.014** | 0.034 | 0.020 | 0.047 |
| 3_cue | **0.020** | 0.043 | 0.024 | 0.057 |
| 4_polarity | 0.772 | 0.315 | **0.297** | 0.609 |
| 4_gain_up | 0.263 | 0.164 | **0.027** | 0.070 |
| 4_delay | 0.179 | **0.081** | 0.367 | 0.093 |
| 7b_interaction | **0.023** | 0.049 | 0.033 | 0.059 |

![RMS by stage](figures/rms_by_stage.png)

Findings, each traceable to `summary.md`:

1. **Tracking.** The fixed PID (tuned on the tuning split) had the lowest mean RMS on 10 of 13
   stages; ADAPT on the polarity and gain-increase switches; STATIC on the delay switch. RCE
   minus PID ranged from +0.031 to +0.037 n.u. on the nine stages without an actuator switch
   (paired 95% CIs exclude 0).
2. **Predictive cue (stage 3 vs matched controls).** ADAPT used the cue: pulse-peak error
   0.077 with the cue vs 0.117 without it and 0.118 with shuffled cues. RCE did not: 0.180 with
   the cue vs 0.162 without — the cue input slightly *hurt*. In this configuration pulses are
   slow relative to the loop, so PID (no cue access) rejects them by feedback (0.084).
3. **Actuator switches.** ADAPT recovered from polarity inversion in 19/20 episodes (mean
   5.0 s); RCE, PID and STATIC in 0/20. RCE's gain estimator does flip sign, but 6–10 s after
   the switch, too late within the episode. After a delay increase RCE recovered in 19/20
   episodes (mean 4.7 s) and its frozen ablation in 0/20, so online adaptation helped here;
   ADAPT recovered in only 2/20 (model-based prediction is fragile to an unannounced delay).
4. **Failure mode: chattering.** RCE shows bursts of high-frequency oscillation
   ([traces](figures/error_traces.png)) that coincide with dips of its gain estimate
   (ĝ ≈ 0.65 when the true gain is 1, i.e. ~1.5× loop gain) and, after polarity inversion, with
   ĝ passing the ±g_min clamp. The estimator is unbiased (mean 0.97 over 20 seeds) but noisy
   (σ 0.22 for RCE's tuned dither), and the learned readout has little gain margin.
5. **Ablations** (tuned RCE parameters, one flag changed, not re-tuned):
   * raw bypass on, fatigue off, gate off: no material change (stage-1 RMS 0.045–0.047 vs 0.047);
   * residual cascade off: slightly *lower* RMS (0.042 vs 0.047 on stage 1) — no evidence that
     residual propagation helps here;
   * gain estimator off (and no dither): lower RMS on every stage except polarity and gain
     increase (stage 1: 0.028 vs 0.047) — the polarity mechanism costs accuracy everywhere and still
     failed its purpose within the episode;
   * adaptation frozen in evaluation: lower RMS on stationary stages (0.032 vs 0.047) but far
     worse after gain increase (0.340 vs 0.070) and delay increase (0.149 vs 0.093).
6. **Disconnection (stage 5).** Removing the medium reservoir mid-episode changed RCE RMS from
   0.057 (3_cue) to 0.056; recovery 20/20. Without a medium-reservoir contribution to lose,
   this is not evidence of graceful degradation.
7. **Composition (stage 7).** No arm learned the held-out joint term from data; RCE RMS was
   0.058 (additive) and 0.059 (interaction) vs 0.057 on 3_cue — robust to composition shift only
   because it was not using the cues.
8. **Effort and saturation.** RCE mean |u| was higher than ADAPT's on every stage 1–4 except
   4_gain_down (CI includes 0) and 4_delay (lower, because ADAPT saturated in 41% of samples).
9. **Adaptation frequency and activity proxies** (mean over stages; not energy). RCE adapted on
   48% of samples (ungated: 100%, with no material RMS difference); ADAPT updated on 99.9%. Analytic
   readout+adaptation operation counts per simulated second: PID 1.2e3, STATIC 1.4e4,
   RCE 3.8e4, ADAPT 4.4e5. Digitally emulating the reservoir ODEs costs a further 7.9e5 per
   second at m = 2; in a physical reservoir these would not be digital operations, but nothing
   here estimates what they would cost instead.
10. **Boundedness.** 0 of 2,600 evaluation episodes violated a monitor (finite values, plant
    bound, |x| ≤ 1, fatigue ≤ f_max, coupling budgets).

## Numerical checks

* [`convergence.md`](convergence.md): with exogenous inputs held, short-horizon (0–3 s)
  trajectory errors fall at ≈4th order for all arms (STATIC's order drops to ~2 at the finest
  steps, consistent with the non-smooth fatigue threshold). Over full 30 s episodes the RCE
  closed loop amplifies integration differences: at the default m = 2 its pointwise trajectory
  differs from the m = 32 reference by up to 1.5e-2 n.u., while per-episode RMS differs by at
  most 5.2e-5 — far below between-arm differences. m = 1 is inadequate for RCE
  (RMS difference up to 2.6e-2). Development-trained weights at m = 2 differ from m = 8 by a
  relative 4.8e-6.
* [`network_seed_sensitivity.md`](network_seed_sensitivity.md): on four reservoir draws RCE
  stage-1 RMS was 0.047–0.053 and STATIC 0.028–0.034; the network used in the primary run was
  not unusually unfavourable to RCE.
* Automated tests: 32 passing (`python -m pytest`).

## Exploratory sensitivity: 100 ms actuator delay (post hoc)

[`sensitivity_long_delay/summary.md`](sensitivity_long_delay/summary.md). Added after the
primary run because stage 3 could not discriminate cue use; treat as hypothesis-generating.
With 100 ms delay and 150 ms pulses, feedback can no longer track pulses, the arms are closer,
and ADAPT has the lowest mean RMS on 7 of 13 stages (PID on the other 6). ADAPT used the cue
(pulse peak 0.132 with cue vs 0.188 without); RCE barely did (0.171 vs 0.181). RCE recovered
from polarity inversion in 13/20 episodes (ADAPT 20/20, PID/STATIC 0/20) and had lower RMS than
ADAPT on held-out cue combinations (0.070 vs 0.123; ADAPT's untrained interaction features
mispredicted) and on the delay switch (0.139 vs 0.254), but PID was lower than both on those
stages. RCE was not the lowest-mean arm on any stage.

## What would change these conclusions

A residual definition other than one-step prediction, a learning rule that reaches the
slow/medium reservoirs' cue memory (e.g. bypass plus a faster or differently normalized
readout), a lower-noise polarity mechanism, intrinsic reservoir dynamics matched to the
disturbance timescales, a larger tuning budget for the high-dimensional arms, or a task where
the feedback path is far slower than the cue lead. Each is a testable next step for G1.

## Files

| File | Contents |
| --- | --- |
| `summary.md` / `summary.csv` | All metrics by arm × stage (mean, SD, median, bootstrap 95% CI) |
| `episodes.csv` | One row per evaluation episode (2,600 rows) |
| `tuning.csv`, `tuned_params.json` | Every tuning candidate and its objective; selected parameters |
| `manifest.json` | Config, config hash, seeds scheme, versions, network description |
| `traces_seed0.npz` | Float32 traces (y, u, ĝ, disturbance, cues) for held-out seed 0 of three stages |
| `convergence*.{md,csv}`, `network_seed_sensitivity.{md,csv}` | Numerical and realization checks |
| `figures/` | RMS by stage; error traces |
| `sensitivity_long_delay/` | Same outputs for the exploratory configuration |
