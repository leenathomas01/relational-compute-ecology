# G1A preregistration — computational avoidance, selective retention, utility-sensitive recruitment

Committed **before any G1A run on held-out (`eval`) seeds**. Code, configuration and tests are frozen by
the same commit. During development only the `test` split was used (`--quick`); none of those numbers
is reported. Anything not specified here is exploratory and will be labelled.

Digital simulation only. **No energy, no physical cost, no data-centre or intelligence claim.**
Operation, message, value and storage counts are modeled quantities and are never converted to joules.
RCE is treated as substrate-agnostic: a conventional filter, threshold or digital controller is an
acceptable component if it performs the function better.

## Central question

What is the minimum observation, memory, communication and processing needed to preserve a specified
useful capability under changing conditions? Hypothesis under test: conditional processing (do not
compute, store or send what is not needed) reduces downstream demand even with conventional algorithms,
without buying the saving by desensitization.

## Common rules

* Fresh seeds: `base_seed = 20261211` (G1 …08, G1.1 …09, G1.2 …10). Disjoint `dev` (training),
  `tune` (selection), `eval` (held-out) and `test` (debug) seed streams.
* Equal permissible access within each experiment: every architecture/policy may observe the same
  channels and the same observable context (objective schedule, sensor-status flags where defined),
  receives the same development data and is scored against the same deadlines. Ground truth (event
  lists, causes, labels not yet delivered) is outside the system boundary and used only for scoring
  (the audit log).
* Staged design: A establishes competent simple baselines; B analyses the gating failure G1.2
  reported; C and D add memory and recruitment mechanisms; E only aggregates. No mechanism is
  added after a held-out result is seen.
* Uncertainty: 95 % bootstrap intervals over independent episodes/streams (paired where arms share
  episodes). Conditions without scorable rare events are reported as "not evaluable", never as success.
* Resource ledger with an explicit boundary — **front end** (ADC conversions, comparator evaluations,
  continuously evolving state updates, buffers), **link** (messages and transmitted values: payload,
  not just event counts), **downstream** (feature updates, scorer multiply-accumulates, active-node
  samples, persistent and temporary storage), **overhead** (monitoring/noise-floor tracking, gating,
  learning, recruitment bookkeeping). Continuously evolving "physical-style" state is charged per
  update; nothing is free.

## Experiment A — information that earns its existence

**Environment.** 1200 s episodes at 10 Hz, four channels: two partially redundant primary sensors
(common-mode noise, gain 0.5–1 on the second, sensor dropouts), a weak-precursor channel, a slow
channel. Frequent single-channel nuisance transients (0.05/s), rare coincident events A (positive,
0.01/s, 60 % with a weak precursor 2–6 s earlier) and B (negative, slower, 0.0067/s), slow
accumulations S on the slow channel (0.0025/s), AR(1) noise with Markov bursts, background regimes
(noise scale and offset steps). Conditions: `base`, `switch_B` (B irrelevant then consequential),
`late_S` (S irrelevant then consequential — information discarded early becomes useful),
`weak_prec` (weak A events with 90 % precursors), `hi_noise` (noise ×2), `corr_noise` (τ 2 s,
twice the bursts), `heavy_tail` (t3 noise). Each condition: 32 held-out episodes.

**Architectures** (identical sensor access, objectives, deadlines, development data):
CSD continuous sampled digital detection (windowed taps + linear scorer); ETD optimized
event-triggered digital detection (front-end comparator wakes the CSD scorer, 6 s pre-trigger buffer,
slow path at block rate); TPD threshold + persistence detectors; MLB multi-timescale linear bank;
TMB thresholded/rectified bank; SRB selective retention (short rectified bank + bounded 8-slot
precursor memory + 60-slot coarse slow summary); AHR adaptive hierarchy (SRB representation recruited
by a cheap front-end detector; the slow path runs only while S is consequential). No reservoir: no
independently testable reservoir hypothesis remains after G1.2.

**Tuning budget.** ≤ 12 hyperparameter settings per architecture on `tune`; decision-stage
persistence (1/3/6/10 samples) and thresholds per type at 4 false alarms/h on `tune`. Gated
architectures (ETD, AHR) take the cheapest setting whose tune objective is within 0.02 of their
always-on counterpart (CSD, SRB) — they may not buy savings with sensitivity.

**Metrics.** Event-level recall, false alarms/h, precision, weak-event recall (amplitude < 2),
missed consequential events, median latency (alarm − onset; early alarms allowed up to 6 s), recall at
4 FA/h on the held-out FROC (matched false-alarm rate), event-window AUC (retained decision-relevant
information), full ledger.

**Criteria.**

* **A-1 (avoidance without loss).** ETD vs CSD and AHR vs SRB in `base`: downstream ops (feature
  updates + MACs) reduced by ≥ 50 % **and** paired Δ recall(A) ≥ −0.05 with CI lower bound ≥ −0.10
  **and** Δ FA/h ≤ +1. Met → "reduces downstream demand".
* **A-2 (relocation).** For each A-1 pair, list every resource class that increases (front-end ops,
  overhead, buffers) and the symbolic break-even condition; "relocates cost" if any upstream class
  increases.
* **A-3 (failure under noise).** In `hi_noise`, `corr_noise`, `heavy_tail`: a gated architecture
  *fails* if its downstream active fraction ≥ 0.8 (gate saturation) or Δ recall(A) vs its counterpart
  < −0.10 (point estimate) with CI upper bound < 0.
* **A-4 (changing relevance).** `late_S`: AHR fails if its S recall after the switch is lower than
  SRB's by ≥ 0.15 with the CI excluding 0. `switch_B`: AHR B recall vs SRB (same rule).
* **A-5 (simple suffices).** TPD vs the learned architecture with the best tune objective, `base`
  recall(A) at the tune threshold: TPD "suffices" if Δ ≥ −0.05 with fewer downstream ops.
* **A-6 (bounded explicit memory vs fading traces).** `weak_prec`: SRB vs TMB weak-event recall;
  advantage if Δ ≥ +0.05 with CI lower bound > 0.

## Experiment B — statistical recruitment saturation

**Analytic.** For a retriggerable gate on C channels with per-sample crossing probability p_c,
q = ∏(1 − p_c) and P(open) = 1 − q^N (N = hold samples). Validated by simulation (400 000 samples per
cell; C ∈ {1, 2, 4, 8}, θ/σ ∈ {1, 1.5, 2, 3, 5}, N ∈ {1, 5, 30, 100}). Departures: AR(1) noise
(τ ∈ {1, 3, 10, 30} samples, with a first-order Markov approximation), t3 noise (with the t3-marginal
formula), nonstationary scale (with the scale-mixture formula), and the G1.2 operating point.

**Policies** (streams of 60 000 samples, rare pulses of width 5 on one channel): fixed threshold,
causal noise-normalized threshold (EMA of x², contaminated by events), noise-normalized with the
estimate frozen while open, hysteresis (close after N samples below 0.6 θ), persistence (2 samples),
refractory (no reopening for N samples), send-on-delta, event-window transmission (W = N samples per
trigger). For each of 18 one-factor variations (channels, SNR, hold, correlation, rarity, bandwidth,
tails, nonstationarity, noise ×2 after tuning) the least sensitive setting with tune P(det) ≥ 0.9 is
evaluated on 8 held-out streams; full sweeps on 2 held-out streams give frontiers. Monitoring cost of
noise-floor estimation is counted; contamination is measured at event rates 2·10⁻⁴…3·10⁻².

**Criteria.**

* **B-1.** Under its assumptions the analytic result holds: |sim − analytic| ≤ 4 SE and ≤ 0.01 in
  every B1 cell.
* **B-2.** Correlated noise: 1 − q^N over-predicts (by > 4 SE) in ≥ 2/3 of cells with τ ≥ 3 and
  0.05 < P < 0.95; the Markov approximation has the smaller error in ≥ 2/3 of those cells. t3: the
  Gaussian formula under-predicts at θ/σ ≥ 2.5 and the t3-marginal formula is within 4 SE (or 0.02).
  Nonstationary: the mixture formula is within 4 SE (or 0.02); the rms-σ formula is not.
* **B-3.** The G1.2 point (2 channels, σ 0.2, θ 0.3, N 30) gives P(open) ≥ 0.999 analytically and in
  simulation.
* **B-4 (saturation vs adaptation).** `noise_x2`: the fixed threshold's transmitted fraction is
  ≥ 0.5 or ≥ 3× its `base` value; the normalized threshold stays within 2× of its `base` value while
  held-out P(det) ≥ 0.85.
* **B-5 (no savings by desensitization).** A policy's transmitted fraction or payload counts as a
  saving relative to the fixed gate only where its held-out P(det) ≥ 0.85 in that variation.
* **B-6 (contamination).** At event rate 0.03 the contaminated estimator's mean σ̂ exceeds the true σ
  by > 10 % and the frozen estimator reduces the bias.

## Experiment C — selective memory and changing relevance

21 000 s streams at 1 Hz, six cue channels (noise SD 1; cues are single-sample pulses, half weak
1.5–2.5, half strong 4–6) and an observable outcome E. Phases: P1 cue0→E +30 s, cue1→E +600 s, rare
cue3→E +300 s; 3000 s quiet gap; P2 same plus previously irrelevant cue2→E +100 s, cue0 misleading
from 12 000 s; P3 cue3 common (×37) and non-predictive. Policies with a matched 60-value memory
budget: raw FIFO buffer (10 s), single exponential trace, multi-timescale traces (10 τ), event-based
FIFO store (20 slots), selectively reinforced store (15 slots + strength), protected rare-event store
(20 slots, 5 reserved), reservoir sampling (20 slots); reference: complete 3000 s raw history
(outside the budget). All feed the same persistent learned parameters: a count-based association
learner (2 values per feature, forgetting λ = 0.9999, labels delayed by H = 60 s). Fading state
(traces), explicit deletion (stores, buffers) and persistent learned parameters are reported
separately. Thresholds/τ on 4 tune streams; 12 held-out streams. The audit log (all cues, causes,
outcomes) is outside the system and used only for scoring.

**Metrics.** Local event AUC (positives: max risk in the 60 s before an outcome; negatives:
event-free 60 s blocks within ±3000 s) per cause class and phase; audited coverage (predictive
cue still stored at its outcome); self-assessed usefulness (fraction of a store's own items followed by
an outcome — what the system can see about itself); missed weak precursors; storage; unlearning
(cue0 response after 12 000 s, only for streams where cue0 was acquired: pre-switch response > 0.02
and AUC > 0.7); rare→common false response.

**Criteria.**

* **C-1 (complete history unnecessary).** Some 60-value policy has event AUC (all classes) ≥ the
  complete-history reference − 0.03.
* **C-2 (explicit vs fading memory).** multi_trace vs event_fifo AUC (all) and lag-600 coverage;
  reported with CIs; "different" if the CI of the paired difference excludes 0.
* **C-3 (rare-event protection).** protected vs event_fifo: rare-cue (lag 300, P1) AUC or rare
  coverage higher by ≥ 0.05 with CI excluding 0 → protection works; P3 false response reported.
* **C-4 (audit).** For item stores, self-assessed usefulness exceeds audited coverage by ≥ 0.3 →
  internal metrics would overstate retention.
* **C-5 (unlearning).** Fraction of acquired streams that unlearn cue0, per learned-parameter
  forgetting (λ 0.999 / 0.9999 / 1); "not evaluable" if fewer than 3 acquired streams.
* **C-6 (quiet-gap retention).** lag-30 AUC after the gap minus before ≥ −0.05 for persistent
  parameters (λ ≥ 0.9999).

## Experiment D — recruit according to utility, not error

6000 items per stream; binary decisions (miss 10, false alarm 1); cheap processor always on; specialist
cost 20 units and 50 values of payload. Reducible (subtype R, needs the auxiliary sensor) and
irreducible items; observable category with R fraction 0.9/0.5/0.1/0; auxiliary-sensor outages;
phases nominal → cheap-model mismatch (categories 2–3) → specialist degradation (unknown to it) →
resource starvation (≤ 5 calls per 100 items). Labels delayed by 20 items for half of the items are the
only feedback. Policies (one parameter each): never, always, fixed hierarchical cascade, magnitude of
error (recent cheap error rate), confidence band, conventional budgeted token bucket,
utility-sensitive (per context: category × confidence bin × aux flag; running estimate of
loss_cheap − loss_spec from labelled recruited items; recruit if estimate > λ·20; ε = 0.05 exploration
counted as calls; bookkeeping and label messages counted), and a labelled ORACLE (counterfactual).
Prices λ ∈ {0.002, 0.01, 0.03, 0.1}; parameter per price on 4 tune streams; 16 held-out streams.

**Criteria.**

* **D-1 (utility earns its overhead).** At ≥ 2 of 4 prices the utility policy's held-out objective
  (loss + λ·20·calls) beats the best simple policy (never, always, fixed hierarchical, confidence,
  budgeted; each at its tune-chosen parameter) by ≥ 2 % with the paired CI excluding 0. The
  bookkeeping/label overhead is reported with the symbolic price at which the advantage vanishes.
* **D-2 (error-magnitude recruitment).** Its objective is worse than the confidence policy at every
  price → G1-style error recruitment rejected for this task.
* **D-3 (frontier dominance).** A utility frontier point is "dominated" if some simple policy point has
  ≤ loss and ≤ calls. Reported for every utility setting.
* **D-4 (changing usefulness).** In the degraded phase the utility policy's calls/item fall by ≥ 50 %
  relative to nominal; harmful-call fractions reported per phase.

## Experiment E — frontiers

No single efficiency score. Nondominated sets for (quality, resource) pairs and the full resource
vector in A; detection vs payload in B; AUC vs storage in C; loss vs calls in D. Symbolic break-even
conditions Σ_k c_k (n_k^X − n_k^Y) < 0 with measured count differences and symbolic prices.

## Reporting

`scripts/criteria.py` (written after the runs) implements exactly these rules; deviations are listed
in the report with reasons. The report answers: which mechanisms reduce downstream demand, which
relocate cost, which fail under noise/rarity/changing relevance, which conventional mechanisms should
become RCE components, whether utility-sensitive recruitment earns its overhead, and which surviving
mechanisms (if any) justify a benchtop implementation.
