# Pre-trigger information and send-on-delta communication

Both are tested as separately measured options. Neither is assumed to save anything.

## Part 1 — What is lost when ADC sampling is suspended?

G1A's diagnosis: event triggering does not remove conversion cost, it relocates it, because a
pre-trigger buffer needs continuous sampling. H01 measures three ways of knowing something about the
time before a trigger, on the same events.

| History | Images | What exists at the trigger | Cost source |
| --- | --- | --- | --- |
| Continuously maintained digital buffer | `ARM_A` (1024 Hz), `ARM_B_RING`, `ARM_C C_HIST=3` | 7 s of samples at the ring rate | continuous conversions, EasyDMA, retained RAM |
| Analog temporal trace | `ARM_C C_HIST=2` | two exponentially weighted averages (τ ≈ 1.0 s and 4.6 s) on capacitors | two 680 kΩ / film-cap networks fed from the sensor buffer; two conversions per wake |
| None | `ARM_C C_HIST=0`; `ARM_B_LP` (keeps only its running baseline) | nothing (C) or the detector's baseline (B) | nothing |

### Exactly what the two analog traces keep (audit of 2026-12-09)

TR1 and TR2 are first-order RC low-pass filters of the sensor-buffer output N2 (before the second
filter pole), with τ₁ = 680 kΩ × 1.5 µF = 1.02 s and τ₂ = 680 kΩ × 6.8 µF = 4.62 s (nominal; measured
in K1). At the wake instant t_w the ADC reads

  TR_k(t_w) = ∫₀^∞ (1/τ_k) e^(−s/τ_k) · x(t_w − s) ds,  k = 1, 2,

i.e. **two numbers**: exponentially weighted means of the past signal with two memory lengths.
Everything below follows from that (closed-form analysis, not a simulation; σ = 20 mV):

| Temporal summary | Preserved? | Notes |
| --- | --- | --- |
| Pre-event baseline (mean level over the last few seconds) | Yes, approximately | TR2 is used. Noise ≈ 0.5 mV (TR2), 1.1 mV (TR1). Contaminated by the triggering event: at a wake 23 ms after a step onset, TR2 holds 0.5 % and TR1 2.2 % of the step. For slow events (detected 1–4 s into the rise) the contamination is a large fraction of the ramp, so the baseline is biased high; this is expected to fail I1 for the slow classes. Offset by pin leakage × 680 kΩ (K1) |
| Recent change in level (precursor-like step) | Partially | Score TR1 − TR2. For a step of amplitude p that began L seconds before wake: p·(e^(−L/τ₂) − e^(−L/τ₁)) = 0.51p (L = 2 s), 0.40p (4 s), 0.27p (6 s). Amplitude and lead are confounded |
| Precursor amplitude and its start time separately | **No** | Two equations, three unknowns (baseline, amplitude, lead); no unique solution without assuming one of them |
| Onset time of the triggering event | **No** | Sub-τ₁ timing is averaged away; onset comes only from extrapolating the post-trigger capture (same as "none") |
| Rise time, waveform shape, anything faster than ≈ τ₁ | **No** | |
| Noise level / variance before the event | **No** | Linear averages carry no second-moment information |
| Number, order or timing of earlier sub-events | **No** | Many different histories give the same pair of values |
| Anything older than ≈ 3τ₂ ≈ 14 s | **No** (weight < 5 %) | |
| Peak of a previous event | **No** | |

So the analog trace can at best match the digital ring on baseline (fast classes) and provide a
weaker, confounded precursor score; it cannot match the ring on onset estimation, shape or
precursor timing. The characterization gate (`METRICS_AND_CRITERIA.md` §6) scores this explicitly
instead of letting matched recall imply matched information.

### Characterization task (identical in every arm)

After each detection the node estimates, with `firmware/common/evfeat.c`:

* **baseline** before the event, and hence the **amplitude**;
* **onset time** (as an offset before the trigger);
* **rise time** and a slow/fast class;
* **precursor score** (ring: mean over [−6 s, −1 s] minus the longer baseline; trace: TR1 − TR2).

Each output carries flags saying where it came from (pre-trigger samples, trace, baseline state,
capture tail, or unknown), so the analysis scores information loss by history type and never mixes
methods silently.

### Metrics (per history type, per class)

| Metric | Truth | Notes |
| --- | --- | --- |
| Baseline error (mV) | commanded baseline (+ calibration) | |
| Amplitude error (% of commanded) | commanded amplitude | |
| Onset error (ms) | commanded onset | no-history arms can only extrapolate from the post-trigger rise |
| Slow/fast classification accuracy | class | |
| Precursor AUC | precursor present vs absent (strong + nominal) | G1A: item stores missed 93 % of weak precursors; the 1σ precursor is deliberately hard |
| Fraction of reports with "unknown" baseline | — | the cost of having nothing |
| Complete energy | — | from the same runs (§ POWER_MEASUREMENT) |

### Expectations stated before measurement (not results)

* Digital ring: best baseline/onset/precursor information, highest cost; the estimate brackets its
  extra cost from ≈ 1 µA to several hundred µA depending on the unknown EasyDMA idle current.
* Analog trace: baseline within a few mV if pin leakage is small (K1 decides), precursor score
  weaker than the ring's, onset no better than "none".
* None: onset only by extrapolation; baseline unknown for events still high at the end of the 0.5 s
  capture (long holds, slow events).

The result is a trade-off table (information retained vs energy), not a single winner.

## Part 2 — Send-on-delta (SOD) as a separately testable option

### What is compared

| Option | Image | Rule |
| --- | --- | --- |
| Periodic | `ARM_SOD COMMS=COMMS_PERIODIC` | every sample at 128 Hz, 8 per packet (and decimated rates set in the preregistration) |
| Send-on-delta | `ARM_SOD COMMS=COMMS_SOD SOD_DELTA_COUNTS=δ` | the SAADC samples at 128 Hz with a hardware window last_sent ± δ; a crossing wakes the CPU, which sends the value and re-centres the window; a keyframe after 10 s of silence |
| Event reports | any arm with `COMMS_EVENT` | one acknowledged report per detection (features, not samples) |

δ is swept over {0.5, 1, 2, 4} σ. Periodic rates are chosen so that each periodic configuration
matches one SOD configuration's reconstruction RMSE on the tuning split; energy is then compared at
matched reconstruction quality, not at matched packet count.

### Packet contents (common/h01_protocol.h)

Every packet carries type, node id, **sequence number**, **node timestamp** (RTC ticks, 32 bits),
**channel identity**, and payload (value, values, or event features); the over-the-air frame adds
preamble, 4-byte address, length and 16-bit CRC. The receiver acknowledges; the node retries up to
three times. Payload fraction = payload bytes / all over-the-air bytes (G1B found headers,
timestamps and identifiers were 70–83 % of transmitted values in simulation; this measures the
physical counterpart).

### Receiver reconstruction (`tools/h01/sod.py`)

* Zero-order hold of the last received value (SOD); linear interpolation (periodic).
* Node timestamps are mapped to the fixture timebase **independently of the radio**: the node's
  hardware-timed clock marker (a GPIO toggle every 10 s at known RTC ticks, recorded by the meter)
  gives node ticks → meter time, and the fixture's coded sync pulses give meter time → fixture time
  (`align.node_to_fixture`). The first version fitted node ticks against packet arrival times; that fit
  absorbs the mean one-way delay into its offset, so measured "latency" would collapse to jitter
  around zero (demonstrated in `tests/test_tools.py`). If the clock marker is unavailable for a run,
  only latency jitter is reported and the absolute one-way delay is stated as unidentifiable.
* A sequence gap marks the reconstruction **uncertain** from the last good packet to the next
  received packet; a keyframe bounds how long an unnoticed loss can last.
* Reference signal: the commanded stimulus passed through the calibrated sensor model, validated
  against S recorded directly in characterization runs.

### Loss and resynchronization

Loss is injected at the receiver: scheduled "deaf" windows (0, 6 and 60 per hour, 0.5–5 s each)
during which the fixture neither acknowledges nor logs packets as received (it logs them as
dropped-by-design). The node therefore spends real retransmission energy, as with genuine loss.

### Metrics

| Metric | Definition |
| --- | --- |
| Reconstruction RMSE, max error | vs reference, over the window |
| Time in error | fraction of time with |error| > 2δ |
| Time flagged uncertain | fraction of time the receiver itself knows it may be wrong |
| Unflagged error | fraction of time with |error| > 2δ while not flagged (dishonest reconstruction) |
| Packets/h, bytes/h (over the air), payload fraction | from receiver log and node counters |
| Arrival latency | PPI-captured address match at the receiver (fixture time) − node timestamp mapped through the clock-marker chain; constant offsets (address match vs end of packet, PWM/LED path) reported separately |
| Lost packets | sent attempts (node log) vs received; failures after all retries |
| Resynchronization time | from the first lost packet to the next received packet or keyframe |
| Complete node energy | as for every run |

SOD "provides savings" only if, at matched RMSE and with loss included, its complete node energy
is lower than periodic transmission's, with the receiver's uncertainty flag honest (unflagged error
≤ the periodic option's).
