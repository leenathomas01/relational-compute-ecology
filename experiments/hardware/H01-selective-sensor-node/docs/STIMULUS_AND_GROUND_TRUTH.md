# Stimulus generation and independent ground truth

## Principle

Every arm sees the same physical stimulus: an IR LED inside a light-tight box, driven by the
fixture with a waveform that is a deterministic function of a seeded schedule. Ground truth is
the schedule itself (what was commanded and when), checked against an independent reference
photodiode that no arm can see. Arms are run one after another on the same schedule, in a
counterbalanced order; nothing about the stimulus depends on what the node does.

## Signal model (at the node's S terminal)

* Baseline 0.50 V (0.50 µA photocurrent), optionally drifting (condition `drift`).
* Gaussian noise generated per stimulus tick (4000 ticks/s) and band-limited by the sensor chain;
  σ is specified **at S** and converted to the white per-tick σ with the chain's equivalent noise
  bandwidth (initially computed, ≈ 4.9 × σ_S; then replaced by the measured ratio from calibration).
* Events: trapezoids (rise, hold, fall), optionally preceded by a precursor step.

## Event classes

Amplitudes are fixed in volts at S (as in G1A, so that a noise shift makes events relatively
weaker, rather than rescaling them).

| Class | Amplitude | Rise | Hold | Fall | Purpose | Must detect? |
| --- | --- | --- | --- | --- | --- | --- |
| strong | +200 mV (10σ at base) | 5 ms | 100–400 ms | 5 ms | Easy case; absolute recall floor | yes |
| nominal | +100 mV (5σ) | 5 ms | 100–400 ms | 5 ms | Main operating point | yes |
| weak | +50 mV (2.5σ) | 5 ms | 100–400 ms | 5 ms | Exposes the sensitivity floor; G1A found weak events essentially undetectable | yes (reported; no floor) |
| slow | +100 mV | 2 s | 2 s | 0.5 s | Baseline-tracking interaction | yes |
| very slow | +100 mV | 10 s | 4 s | 2 s | Expected loss for an un-protected 10 s baseline (simulated) | yes (reported; no floor) |
| burst member | +100 mV | 5 ms | 100–200 ms | 5 ms | 4 events 0.8–1.2 s apart: re-arming, refractory, post-event undershoot, capture blindness | yes |
| nuisance | +200 mV | 1 ms | 3 ms | 1 ms | Short spikes the persistence stage must reject | **no** — detecting one is a failure |
| precursor | +20 mV (1σ) step lasting 2–6 s before 50 % of strong/nominal events | — | — | — | Pre-trigger information test | scored as a characterization task |

Minimum quiet time between events (after an event ends and before the next precursor): 3 s.

## Conditions (one schedule each; seeds disjoint across tuning and evaluation)

| Condition | Duration | Events | Noise σ at S | Other |
| --- | --- | --- | --- | --- |
| `base` | 1 h | 10 strong, 15 nominal, 10 weak, 6 slow, 4 very slow, 15 nuisance, 2 bursts (8 members) | 20 mV | — |
| `noise_x2` | 1 h | as base | 40 mV | thresholds stay at the base tuning |
| `noise_bursts` | 1 h | as base | 20 mV, ×3 for 2–10 s at 20 bursts/h | — |
| `drift` | 1 h | as base | 20 mV | baseline ramps between 0.40 and 0.65 V every 5–20 min |
| `rare` | 4 h | 2 strong + 2 nominal + 4 nuisance per hour | 20 mV | idle-dominated horizon |
| `idle` | 1 h | none | 20 mV | floor and false-alarm rate |

`tools/h01/stimulus.py make --condition <c> --seed <n>` writes `schedule.json` (ground truth) and
`ground_truth_events.csv`. The tuning split and the evaluation split use disjoint seed ranges
fixed in the preregistration (suggested: tuning 1000–1099, evaluation 2000–2999).

## Generation chain

```
schedule.json --(tools/h01/stimulus.py header)--> schedule_gen.h --> fixture firmware build
fixture firmware: stim_synth.c -> microvolts -> calibration table -> PWM compare (4000 values/s)
PWM 16 kHz -> 2-pole RC (1.6 kHz) -> V-to-I LED driver -> IR LED -> diffuser -> both photodiodes
```

* **Determinism.** `firmware/common/stim_synth.c` uses integer arithmetic and a xorshift32 noise
  source; `tools/h01/stimulus.py` contains an independent Python implementation. They were checked
  bit-for-bit over 1.43 million ticks of a base schedule (about 6 minutes including a precursor
  event); the test suite repeats the check on every run.
* **Timing.** PWM values are hardware-timed by the fixture's HFXO; the start is triggered by a timer
  compare through PPI, and every sequence start is time-stamped by PPI capture. Stimulus tick k is
  commanded at `start_at_us + 250 µs · k` (+ a constant latency through the PWM filter and LED driver,
  measured in step K1).
* **Calibration of the optical path (step S1).** With the node's S-board connected to a bench DAQ
  (characterization only, never in an energy run): sweep the commanded value slowly from 0 to full
  scale and record S; fit a 33-point piecewise-linear table commanded-µV → PWM compare that makes S
  linear in the commanded value; store it as `led_cal.json`. Repeat at the start and end of every
  session; a drift > 2 % of span invalidates the session.
* **Noise calibration (step S2).** Run the `idle` schedule, record S directly (characterization),
  measure σ_S and the band-limited spectrum; set `noise_white_gain` so that σ_S = 20.0 mV ± 0.5 mV.
* **Ambient light.** With the LED off and the box closed, S must be < 5 mV above its dark level.

## Independent ground truth

1. **Commanded truth.** Onset, amplitude, shape, class and precursor of every event come from
   `schedule.json`, mapped to the fixture timebase by the formula above.
2. **Delivered truth.** The reference photodiode (fixture domain, own buffer, sampled at 2 kHz by
   the fixture) must show each commanded event: for every must-detect event, the reference signal
   filtered with the same two-pole response must reach ≥ 80 % of the commanded amplitude within
   10 ms of the commanded onset (slow classes: within 2 % of the ramp duration). Events failing this
   are excluded from scoring for **all** arms of that schedule and listed in the run report.
3. **Clock alignment.** The fixture's 1 Hz sync pulses carry their own index in their widths
   (a 30 ms marker every 16 s, then 15 bits); the power meter records them on a logic input next to
   the node's DET/WAKE/RADIO/ADC markers. `tools/h01/align.py` decodes the indices and fits
   meter time → fixture time (offset and rate). Residual RMS must be < 50 µs.
4. **Detection times.** A detection is a rising DET marker on the meter's logic input, mapped to
   stimulus time. Latency is DET time minus commanded onset (minus the measured LED-path latency).
   The node's own timestamps (RTC ticks in the run log and radio packets) are used for
   characterization and send-on-delta reconstruction. They are mapped to fixture time through the
   node's hardware clock marker (GPIO toggle every 10 s at RTC ticks t0 + k·P, recorded on meter
   logic input D4) and the fixture sync — never by fitting them to radio arrival times or to DET
   edges, which would absorb real delays into the clock offset.
5. **No arm sees truth.** The node receives nothing from the fixture except light. The receiver
   learns nothing about events. The analysis joins truth and detections only after a run is closed
   and its raw files are hashed into the manifest.
