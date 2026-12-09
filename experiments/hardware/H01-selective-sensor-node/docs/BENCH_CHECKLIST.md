# H01 minimal bench checklist — first characterization measurements

Standalone checklist for the builder. Items are ordered by **information value**: each one can
invalidate or reshape everything after it, so do them in order and stop at a failure. **M** =
mandatory before tuning; **O** = optional refinement. Details of each procedure:
[`POWER_MEASUREMENT.md`](POWER_MEASUREMENT.md), [`CIRCUITS.md`](CIRCUITS.md),
[`SAFETY.md`](SAFETY.md). Record every result in the characterization table of the preregistration.
Nothing here is a comparison run.

## 0. Before applying power — hardware safety (M)

- [ ] Every supply ≤ 5.5 V; meter current limit ≤ 50 mA; fixture LED feed polyfuse fitted; no lithium cells anywhere.
- [ ] Open circuit between node VDD/GND and every fixture conductor (only light, radio and the meter's logic port reach the node).
- [ ] Enclosure closed before the LED is driven; IR LED drive ≤ 22 mA by hardware (sense resistor).
- [ ] C-board cleaned (IPA) and dry; ESD precautions in place.

## 1. Meter calibration and dynamic pulse response (M) — can the effect be measured at all?

| Check | Pass | If it fails |
| --- | --- | --- |
| M0 warm-up, open-circuit offset, lead drop at 15 mA, logic-input loading of a node pin | offset recorded; drop < 2 mV; logic input < 100 nA | fix wiring / use remote sense |
| M1 static: 0.1 % loads from ≈ 3 µA to 15 mA, DMM reference, gain/offset per range (`h01.calib`) | residuals ≤ 0.5 % after correction | use a better instrument |
| M2 dynamic: 15 mA pulses of 20 µs / 100 µs / 1 ms on a 3 µA background | charge within 5 % (100 µs) and 2 % (1 ms); 20 µs error reported | — |
| M3 node-like: 1024 Hz train of 10 µs × 1.5 mA pulses on 2 µA | mean current within 3 % | **stop**: a 100 kS/s meter cannot resolve per-sample wakes — move to a tier-2/3 instrument |
| Uncertainty target: 95 % uncertainty of an arm-to-arm difference in mean current ≤ ⅓ of the minimum useful difference (≈ 0.2 µA on a 3–4 µA node) | met | report "not resolvable with this instrument" instead of verdicts |

## 2. Pin-map and supply-path validation (M) — is the meter measuring the node, the whole node, and nothing else?

- [ ] DK prepared for current measurement for **your** board revision (SB40 cut, P22 path); interface-MCU USB unplugged; no serial terminal.
- [ ] Single return path: with the node powered from the meter, lifting the meter GND lead removes all node current (no back-feed through markers, sync or USB).
- [ ] Each node marker (DET, WAKE, RADIO, ADC, CLOCK) toggled by a test image appears on the intended meter logic input; fixture sync on D7 decodes (`h01.align.decode_sync_indices`) over ≥ 32 s.
- [ ] Each analog pin reads what it should: a bench voltage on S, TR1, TR2, AIN4 read by test conversions within ±2 LSB; WAKE line toggles PIN_C_WAKE; pin numbers in `board.h` and `fixture/src/main.c` confirmed against the DK schematic.
- [ ] Clock-marker edges arrive every 10.000 s ± 1 % and pair with node ticks (`h01.align.node_clock_edges`).
- [ ] DK external flash deep power-down pins confirmed (or build with `DK_FLASH_DPD=0`).

## 3. Shared node floor — K0 (M)

| Measure | Image | Pass / decision |
| --- | --- | --- |
| Floor with flash power-down on/off, clock marker on/off, before/after a debugger attach + power cycle | `ARM_FLOOR` variants | floor ≤ PS System-ON figure + 2 µA after flash power-down; otherwise find the extra load or move to a module board |

## 4. ADC conversion charge at each sampling rate — K2 (M; the central unknown)

| Measure | Image | Output |
| --- | --- | --- |
| Charge per isolated conversion at 128, 256, 512, 1024 Hz from event-aligned averaging around RTC ticks | `ARM_B_LP` at each f_s with Δ set unreachably high (no wakes) | nC per conversion vs rate; replaces the 5–77.5 nC assumption that decides the estimated winner |

## 5. Analog front-end current and trip levels — K1 (M)

- [ ] C-board static current (comparators + ladder + bias divider) with J2 only.
- [ ] Comparator-1 trip and release levels relative to the measured baseline (slow triangle ramps); set R3* so trip − baseline = tuned Δ + h within ±2 mV; record values → digital `DELTA_COUNTS`, `HYST_COUNTS`.
- [ ] τ_p (persistence delay vs pulse width) and τ_b (step response of H) within ±10 % of design.
- [ ] Trip level with nRF DC/DC on vs off (supply ripple into thresholds) — difference < 2 mV.
- [ ] Trace-node offset from MCU pin leakage (TR1/TR2 with and without the pin connected) — if > 2 mV, switch to buffered traces and count the buffer's current.
- [ ] S-board alone: photodiode + buffer current at baseline light.

## 6. Wake-transition charge — K4 (M)

Event-aligned current around WAKE rising edges in each image: charge per wake (CPU start, clock
start), per-sample detector time, feature-computation time, and the clock-marker re-arm wake.

## 7. DMA and retained-history overhead — K3 (M if any configuration keeps a digital ring)

`ARM_B_RING` / `ARM_A` / `ARM_C C_HIST=3` at matched f_s versus `ARM_B_LP` (K2): extra current of
multi-sample EasyDMA buffers between samples; RAM retention difference (K0 with RAM sections
switched). Decides whether a continuously maintained digital buffer is affordable at all.

## 8. Actual detector timing and re-arming (M)

With strong, nominal, burst and nuisance schedules on each image: recognition latency distribution;
persistence boundary (shortest pulse detected); refractory and re-arm behaviour on 4-event bursts
(no member lost to capture blindness, duplicates counted); arm-C wake latency vs simulated ≈ 23 ms.
Score with `h01.score` (one-to-one policy) and check the ambiguity counts are near zero on the
production schedules.

## 9. On-chip LPCOMP — K5 (M; replaces the original a-priori exclusion)

`ARM_B_LPCOMP` idle vs `ARM_FLOOR` (System-ON cost), UP→wake latency, trip level vs REFSEL, 50 mV
hysteresis on/off. Then it enters the tuning split like any other arm-B candidate; inclusion is
decided by complete energy and quality.

## Optional refinements (O)

- [ ] M4 cross-check with a second instrument of a different principle (strongly recommended before the confirmatory block).
- [ ] M5 calibration drift at session end (mandatory once confirmatory runs start).
- [ ] K6 radio: charge per acknowledged packet, per retry, HFXO start; one-way latency via the clock-marker chain (mandatory only if communication runs are in the confirmatory set).
- [ ] Supply-voltage sweep (2.4 / 3.6 V) and DC/DC vs LDO.
- [ ] Re-simulate the C-board with vendor SPICE models.
- [ ] Temperature sensitivity of trip levels (±5 °C).

## Before tuning (stimulus side, M)

- [ ] S1 optical transfer table (LED drive → S) and S2 noise calibration (σ_S = 20.0 ± 0.5 mV); ambient light < 5 mV.
- [ ] Delivered-event check on one schedule of every condition (reference photodiode).
- [ ] Offline reference benchmark recordings for each condition.

## Gate: do not begin confirmatory testing until

1. Every **M** item above has passed, with results recorded.
2. The scoring and statistics tests pass on the analysis machine (`python -m pytest tests`), including
   the adversarial matching tests.
3. The safety checks of §0 have been repeated on the final wiring.
4. The instrument chain meets its uncertainty target (§1).
5. The preregistration is completed from the template and committed, with firmware hashes.
