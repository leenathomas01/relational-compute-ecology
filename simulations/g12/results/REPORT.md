# G1.2 scientific report — representation, supervision and learning, isolated

2026-12-08. Digital toy model; no hardware, **no energy**: operation counts, modeled messages and
actuator effort are never energy. The protocol was committed as `eeb6c78` before any held-out G1.2 run
([`../PREREGISTRATION.md`](../PREREGISTRATION.md)). Verdicts are computed mechanically in
[`CRITERIA.md`](CRITERIA.md); full tables are in `A/ … D/summary.md`. Fresh seeds (base seed
20261210), five reservoir realizations, 95 % hierarchical bootstrap CIs. Implementation and
analysis were AI-assisted (Claude).

![G1.2 diagnosis](figures/g12_diagnosis.png)

## Answer to the central question

**No. Once structure, information access, supervision and training exposure are matched, the
physical-style reservoirs add no independent utility on these tasks. Conventional feature banks
are better, and the simpler architecture is recommended.**

That architecture is a fixed feedback controller plus a conventional feature bank (a raised-cosine
delay bank, thresholded when cues are noisy) feeding a feedforward branch, trained by RLS or ridge
on an observable target. This is the preregistered recommendation rule (§6): A-1 not met, C-1
reproduced by conventional features, D-3 no reservoir-specific benefit.

| Question | Result |
| --- | --- |
| Representation, matched (A-1) | The thresholded raised-cosine bank (`trb`, chosen on validation) beats both reservoirs by a wide margin. Pulse error: trb 0.024, nonlinear reservoir 0.068 (+176 % [+155, +204]), linear reservoir 0.063 (+157 %). Anticipation index (AI): 0.88 vs 0.66 / 0.69. The result is the same under privileged S1 supervision. In an exploratory re-tuning (privileged objective, 3× budget), the reservoirs select the same parameters and stay at AI 0.66–0.69. |
| Supervision (A-3) | The observable delayed target S2, a disturbance-observer estimate available D + 1 samples late, comes within 5 % of the privileged ideal target for all six representations. The target was **not** what separated the G1.1 arms. |
| Learning (A-4, A-5) | With a separate feedforward branch, RLS matches ridge for the reservoirs (−1 % to −16 %, AI 0.66–0.73). Under privileged supervision it also matches ridge for rcb. Under S2, rcb's validation-selected RLS (λ = 0.9995) was 27 % worse than ridge. On 240 s streams, λ = 1 reached ridge level (0.029 vs 0.027; B, base). NLMS and filtered-x learners are 38–225 % worse. The G1.1 gap (AI 0.03 → 0.63) decomposes mainly into structure plus error signal (integrated RCE → separate branch learning from closed-loop error: 0.02 → 0.42) and algorithm (filtered-x → RLS: 0.42 → 0.66). Representation adds another +0.22 **in favor of the conventional bank**. |
| Rare-event credit assignment (B) | Learning from scratch works for both representations (B-1 met). The raised-cosine bank learns faster and retains better in every condition. In 13 representation × learner × condition cells only rcb reached the 75 % "learned" level, and there was no cell where only the reservoir did. Neither learns a 1.5 s cue lead: the tuned memory spans (≈ 0.7 s) are too short. Unlearning after cues become misleading depends on the forgetting factor, not the representation. |
| Noise robustness (C) | The G1.1 high-noise advantage of reservoirs over **linear** banks replicates on fresh seeds (C-0 met: +0.22 [0.19, 0.25] R² at σ = 0.2). Its source is a static nonlinearity applied to the raw cue before temporal integration: tanh units without recurrence do as well as the recurrent reservoir, and recurrence and fatigue contribute nothing. A conventional bank thresholded before filtering does much better (0.92 vs 0.63 R² at σ = 0.2; C-1 reproduced). |
| Selective coupling (D) | Gated coupling into the reservoir's slow units works at low noise (threshold gate: no loss vs continuous coupling with weak cues, on 7.6 % of samples). At σ = 0.2 every fixed-threshold or surprise gate is open ≥ 99.9 % of the time. The surprise predictor (132 vs 4 operations per sample) is **not justified** (D-2). A raised-cosine bank fed by the **same** gated stream beats every reservoir policy: −61 % pulse error at unit cues, σ = 0.05 (D-3). |

## A — matched representation × supervision × learner

The same fixed PID drove every arm, and feedforward features were causal functions of the cue
only. Each representation had 60 features and the same tuning budget (12 candidates, chosen on
an observable validation objective). Development exposure was identical (20 × 30 s). Held-out
data: 20 seeds × 5 stages.

* **Ranking (S2 ridge, pulse error | AI):**
  * trb 0.024 | 0.88
  * rcb 0.027 | 0.86
  * tdl 0.034 | 0.83
  * lres 0.063 | 0.69
  * nres 0.068 | 0.66
  * efb 0.074 | 0.63
  * References: PID alone 0.200; ORACLE 0.
  * Historical arms on the new seeds:
    * G1.1 online RCE: AI 0.025
    * G1.1 offline reservoir feedforward: 0.63
    * G1.1 offline raised-cosine feedforward: 0.86
    * G1.1 adaptive controller: 0.45
  * The G1.1 offline contrast therefore replicates.
* **Nonlinearity in the conventional bank helps a little at σ = 0.05.** trb vs rcb: −10 % [−16, −5] with S2; −6 % with S1 (A-2).
* **False-cue responses track anticipation strength.** On shuffled cues, the arms that anticipate
  more also act more on cues that carry no pulse (trb 0.205, nres 0.155, PID 0.014). This is the
  inevitable cost of trusting a cue, not a discriminating property of either representation.
* **Reservoir whole-episode RMS penalty (+9 % to +34 % on stationary episodes) is a start-up
  artifact** (exploratory, `exploratory/A_stationary_ff.md`).
  * Readouts are fitted only after burn-in.
  * While slow reservoir units relax from the episode reset, the feedforward reaches 1–9 n.u. and saturates the actuator, and the error spills past the 2 s burn-in.
  * Muting the feedforward during burn-in removes the penalty (0.0717–0.0721 vs PID 0.0716).
  * After burn-in, with S1 readouts, the reservoir feedforward is still 4–5× noisier than trb's on event-free episodes (0.007–0.009 vs 0.002 n.u. RMS). With S2 readouts both carry ≈ 0.012–0.015.
  * Pulse-attributable metrics are unaffected (each arm is differenced against its own stationary twin).
* **Hyperparameter selection was noisy.** Every reservoir candidate had negative validation R² against the noisy S2 target, so the reservoir choice was nearly arbitrary. The exploratory re-tuning with the privileged target and 36 candidates (`exploratory/A_privileged_tuning.md`) picks essentially the same parameters, with the same held-out result. The deficit is not a tuning artifact.
* **Plausible explanation, not tested here:** the benchmark needs an exact 0.55 s lag at 0.1 s resolution, and G1.1 A-3 found reservoir memory capacity below that of a raised-cosine bank.

## B — credit assignment across rare events

Setup:

* Streams were 240 s long, 8 per condition, learned from zero weights with the observable target.
* Hyperparameters came from A's validation selection.
* Conditions varied one factor at a time: delay, sparsity, amplitude, noise, dropout, misleading cues and quiet gaps.

Findings:

* **Speed and retention.** In the base condition, rcb+RLS acquires within 0.5 events and retains r = 0.22. nres+RLS takes 2.5 events and retains 0.36. On rcb, NLMS is nearly as fast (1.1 events) but retains less (0.31). On nres, NLMS and filtered-x need 11–24 events. Filtered-x needs about 24 events on both representations.
* **Delay.** Every learner on rcb learns at 0.25 s and 0.8 s leads, but only RLS does on nres. Nothing learns at 1.5 s.
  * This is a memory-horizon limit of the tuned representations, not of credit assignment. The rcb span is 0.71 s and the nres parameters were also tuned for 0.4 s.
  * A longer-span bank was not tested.
* **Sparsity.** At 15 s gaps (about 15 events per stream), at most 38 % of streams reach the retention criterion with any learner.
* **Eligibility mismatch (B-3: sensitive in 4/8).** Filtered-x fails with a 4× shorter eligibility trace. A trace 5 samples too short costs 0.1 in retention, while 5 samples too long costs nothing. With a 4× longer trace, nres breaks down but rcb improves.
* **Gates.** The cue gate and the default relevance gate change little. The strong relevance gate slows acquisition (24 → 32–38 events).
* **Persistent vs rapid adaptation is a trade-off set by forgetting, for both representations.**
  * Unlearning (B-4, only streams that first learned and then acted on false cues):
    * rcb+RLS λ = 0.9995: 7/8 streams
    * rcb+NLMS: 5/8
    * λ = 1: 0/8
    * nres+RLS (λ = 1 was selected): 0/24
    * nres λ = 0.999: 4/24
  * The same forgetting costs retention across an 80 s quiet gap (B-5): rcb+RLS r 0.26 → 0.46; nres with λ = 1 is unchanged.
  * Too much forgetting (λ = 0.99 with 61 rcb features) destabilizes learning (r 1.07–1.18).
* **Generalization.** On held-out episodes, frozen weights follow the same ordering.
  * The best result is rcb+RLS λ = 1 in the base condition: pulse error 0.029, AI 0.86.
  * For sparse_15s there is no generalization value, because the 30 s held-out episodes contain no scorable pulse.

## C — what makes representations noise-robust

The task was the G1.1 experiment-A task, using open-loop probes with fresh seeds, 12
representations and three cue-noise levels. Factor contrasts at σ = 0.2 (R² for the pulse
0.04 s ahead) attribute the robustness as follows:

| factor | contrast | Δ R² |
| --- | --- | --- |
| nonlinearity, no recurrence | tanh − linear leaky units | +0.28 [0.24, 0.32] |
| nonlinearity, with recurrence | nres − lres | +0.23 |
| recurrence | nres − tanh leaky units | −0.00 [−0.02, 0.02] |
| recurrence (linear) | lres − leaky_lin | +0.04 |
| temporal diversity | multi-τ − single-τ | +0.33 |
| smoothing | rcb − tdl | +0.19 |
| fatigue | | −0.02 (n.s.) |
| capacity | 20 → 60 → 120 features | nres 0.36 → 0.63 → 0.65; rcb flat at 0.42 |
| conventional: threshold before filtering | trb − rcb | **+0.49** |
| conventional: rectification before filtering | refb − efb | +0.18 |
| conventional: saturation after filtering | sefb − efb | +0.01 |

The pattern is consistent: a static nonlinearity applied to the raw cue **before** temporal
integration suppresses noise. A saturation applied after filtering does not. In the reservoirs this
comes from the input-side tanh; recurrence adds nothing. A tuned threshold
(θ = 0.31 when tuned at σ = 0.05, 0.47 at σ = 0.2) does the same job far better. Instrumentation over full trajectories:

* nres states stay small: max |x| 0.35–0.42, mean local slope 0.98, saturation fraction < 0.0005.
* The nonlinearity is therefore weak on average but decisive at cue peaks.
* Effective rank (participation ratio) is 4.8 for nres vs 34–55 for rcb/trb. This fits the reservoirs' poorer exact-lag reconstruction.

**Audit (C-3).** G1.1's `max_abs_x` was the final-state value (0.27–0.29). The trajectory
maximum is 0.48–0.50, reached by fast units at cue events. The G1.1 report has been corrected in
place, with an [erratum](../../g11/results/ERRATUM.md). No G1.1 verdict depended on it.

## D — selective coupling

* **Low noise (σ = 0.05).**
  * Threshold and surprise gates send on 8–9 % of samples.
  * With unit cues they lose 10 % vs continuous coupling [+4, +16].
  * With weak cues there is no loss, although they miss 14–22 % of weak cues (scale < 0.5).
  * Send-on-delta (2.4 % of samples) loses 7–81 %.
  * Coupling at all helps the reservoir (continuous sparse vs none: −8 % to −24 %).
* **High noise (σ = 0.2).** Fixed thresholds are not selective: gates are open ≥ 99.9 % of samples
  and send-on-delta sends on 50 %. D-1 is therefore met in only 2/12 cells.
* **Surprise gate.** Its performance matches the 4-operation threshold detector within ±4 %, and it
  misses 0.08 fewer weak cues. D-2 is not met, so the predictor is not justified.
* **Gate-open fraction vs message volume.** These coincide for gated policies; send-on-delta has no gate.
* **The decisive comparison: a conventional bank on the same stream.** A raised-cosine bank fed the
  identical gated stream has lower pulse error than the reservoir in every condition.
  * Unit cues, σ = 0.05: −61 % [−63, −58] (threshold), −58 % (send-on-delta).
  * Other conditions: −3 % to −19 %.
  * rcb_threshold (8.7 % of samples) is within 0.004 of continuous rcb.
  * Event-triggered transmission is useful, but it needs no reservoir.

## What this changes

* **Narrowed:** the G1 cue failure was a learning-structure problem plus a representation that is
  merely adequate. With a separate feedforward branch and RLS, the reservoir anticipates (AI ≈ 0.66). A conventional bank does so better and more cheaply (AI 0.86–0.88).
* **Rejected for this problem class:** that recurrent physical-style dynamics provide
  representational value beyond conventional causal feature banks (A-1 not met; B-2, D-3). The G1.1 noise-robustness finding (C) is explained by an input nonlinearity, which conventional design reproduces and exceeds.
* **Supported, architecture-independent:**
  * Observable delayed supervision is sufficient (A-3).
  * RLS is the learner of choice for rare-event feedforward.
  * Forgetting governs the unlearning/retention trade-off.
  * Event-triggered transmission can cut messages by about 10× at low noise without loss, but needs noise-adaptive thresholds.

## Deviations, limitations and disclosures

* **A-4 interpretation.** "Best validation-selected online learner" was evaluated as "at least
  one learner meets both conditions" [interp]. With only observable supervision, rcb's closest
  learner is 27 % worse than ridge (A-4 would then not be met for rcb).
* **Filtered-x step size.** Selection used the observable closed-loop RMS, which barely
  discriminates. μ was chosen at the lower grid edge (0.001–0.003) for most cases, so the
  filtered-x learners may be under-tuned; this affects A-4/A-5 and B.
* **Exploratory analyses** were added after seeing A: the start-up/RMS analysis and the privileged re-tuning.
  Both are labelled and in `exploratory/`; neither changes a verdict.
* **sparse_15s.** Generalization values are missing (no scorable events in 30 s held-out episodes).
* **G1.1 code.** Only explanatory comments were added (no behavioural change); G1.1 results were not rerun.
* **Scope.**
  * Toy first-order plant; one benchmark family; linear readouts.
  * The reservoir equations follow G1. Other reservoir designs (e.g. larger, tuned spectral radius, learned input weights) were not tested, so the negative result applies to this reservoir family.
  * No multiplicity correction.
  * Conventional banks are deterministic: their CIs reflect seeds only.
  * No energy or physical cost estimated anywhere.
