# Power measurement, calibration, characterization and complete-system energy accounting

## 1. System boundary

```
              +------------------------- NODE (metered) -------------------------+
 meter VOUT --+--> nRF52840 DK nRF domain (via P22, SB40 cut)                     |
 (3.000 V)    +--> S-board: photodiode bias, LPV811                               |
              +--> C-board (J2): comparators, ladder, bias divider, persistence   |
 meter GND  <-+--- single star return                                            |
              +------------------------------------------------------------------+
 Outside: fixture DK, LED driver, reference photodiode, receiver, meter, PC.
```

**Primary quantity:** energy drawn at this single entry point over the preregistered observation
window, E = ∫ V(t) I(t) dt, with the same window length for every arm. Subcategory allocation comes
second and must close against the total (§6).

**Power conversion inside the boundary.** The node runs from 3.000 V with the nRF52840's internal
DC/DC (REG1) enabled; that converter's losses are inside the measurement. A battery-voltage
sensitivity run at 2.4 V and 3.6 V, and an optional variant with an external regulator measured
upstream (e.g. a nanopower buck or LDO from 3.6 V), are reported separately; the meter's own
supply conversion is outside.

**Development-kit overhead.** Parts of the DK other than the nRF52840 may share the measured
domain (the external QSPI flash is the obvious candidate; the firmware sends it a deep-power-down
command). Step K0 measures the floor; the overhead is identical in every arm, so it dilutes
relative savings and is reported explicitly as part of the shared floor.

## 2. Instruments (tiers)

| Tier | Instrument | Suitability |
| --- | --- | --- |
| 1 (minimum) | Nordic PPK2 in source mode, logic inputs D0–D7 | 100 kS/s, five auto-ranges; Nordic states ±10 % average accuracy with ±2 % offset (R1–R4). **Not sufficient for the primary claim without calibration** to the uncertainty target below; usable for characterization and pilot |
| 2 (recommended) | Joulescope JS220 (2 MS/s, 300 kHz, 0.5 nA resolution) or Qoitech Otii Arc | Read the vendor accuracy table before use; still calibrate |
| 3 (lab) | Source-measure unit with fast digitizer (e.g. Keysight N6705C + N6781A) | Best accuracy; check digitizer rate ≥ 100 kS/s and range-switching behaviour |

Uncertainty target (preregistered): after calibration, the 95 % uncertainty of the **difference**
in mean current between two arms must be below one third of the minimum practically useful
difference. With a 20 % target on a ≈ 3–4 µA node that means ≲ 0.2 µA. If the calibrated chain
cannot meet it, the experiment reports "not resolvable with this instrument" instead of a verdict.

## 3. Wiring rules

* Source mode at 3.000 V; sense leads at the node's terminals if the instrument supports remote
  sensing; otherwise measure the lead drop at 15 mA once (step M0) and correct.
* Node markers DET, WAKE, RADIO, ADC → meter logic D0–D3; node clock marker → D4; fixture sync → D7. Logic-port supply from
  the fixture's 3.3 V. Verify the logic inputs draw < 100 nA from a node pin held high (step M0).
* No other wire touches the node. No oscilloscope probe, no debugger, no serial terminal during an
  energy run (Nordic's DK guide warns that a connected serial terminal makes current measurements
  unreliable).
* Every run starts with a power cycle from the meter after flashing (debug interface current).

## 4. Meter calibration (M-series; every session)

| Step | Procedure | Pass criterion |
| --- | --- | --- |
| M0 | Warm-up 30 min. Open-circuit offset for 5 min. Lead-drop at 15 mA. Logic-input loading | offset recorded; drop < 2 mV |
| M1 static | 0.1 % resistors 1.00 MΩ, 300 kΩ, 100 kΩ, 30 kΩ, 10 kΩ, 1.00 kΩ, 200 Ω across the output at 3.000 V (≈ 3 µA … 15 mA). Reference current = DMM 4-wire resistance and terminal voltage. ≥ 60 s per point. Fit gain/offset per range and overall (`h01.calib static`) | residuals ≤ 0.5 % (or the instrument's specification if tighter) after correction |
| M2 dynamic | 2N7002 switching 200 Ω (15 mA) for t_on = 20 µs, 100 µs, 1 ms at 10 Hz on top of a 3 µA static load (1 MΩ). Expected charge per pulse = V/R · t_on with t_on from a scope (characterization only) | integrated charge within 2 % (1 ms), 5 % (100 µs); report the 20 µs error |
| M3 node-like | 1024 Hz train of 10 µs, 1.5 mA pulses over 2 µA background (mimics per-sample SAADC wakes) | mean current within 3 %; this is the test that decides whether a 100 kS/s meter is adequate |
| M4 cross-check | Once per arm per pilot: measure the same run with a second instrument of a different principle (tier 2/3, or a capacitor-discharge method with a characterized capacitor and the node on an LDO) | difference within combined uncertainty |
| M5 drift | Repeat three M1 points at session end | change ≤ 1 %; else the session is void |

## 5. Characterization of the node (K-series; before any comparison run)

The order and the mandatory/optional split are in [`BENCH_CHECKLIST.md`](BENCH_CHECKLIST.md).

These measurements replace the assumptions in `../estimates/parameters.toml`. They are
**characterization**, not results, and are reported in their own table.

| Step | Image / setup | Measures |
| --- | --- | --- |
| K0 floor | `ARM_FLOOR` with and without DK flash power-down, with and without the clock marker (`CLOCK_MARK=0`); before and after a debugger attach + power cycle | DK floor vs PS System-ON figure; flash, debug and clock-marker overheads |
| K1 analog | C-board only (J2 closed, J1 to a bench source); S-board alone | comparator + ladder + divider static current; trip/release levels and offsets; τ_p; τ_b; pin leakage on TR1/TR2 (compare trace voltage with and without the ADC pin connected); DC/DC on vs off effect on thresholds; LED-path latency |
| K2 SAADC | `ARM_B_LP` with Δ huge (no wakes) at 128/256/512/1024 Hz; event-aligned average current around each RTC tick | charge per isolated conversion (the central unknown) and its rate dependence |
| K3 DMA | `ARM_B_RING` and `ARM_A` at the same f_s; compare with K2 | extra current of EasyDMA multi-sample buffers between samples |
| K4 CPU | WAKE marker widths and event-aligned current in all images | wake overhead, per-sample detector time, feature time |
| K5 LPCOMP | `ARM_B_LPCOMP` idle (no events) vs `ARM_FLOOR`; then on a tuning schedule | real System-ON cost of LPCOMP (prior: ≈ 17 µA forum figure), UP→wake latency, trip level vs REFSEL, behaviour with/without 50 mV hysteresis. Inclusion in B-best is decided by complete energy and quality in the tuning split, not by this current alone |
| K6 radio | `ARM_C ... COMMS_EVENT` with a strong-event schedule; `ARM_SOD` | charge per acknowledged packet, per retry, HFXO start-up; arrival latency |

## 6. Complete-system energy accounting procedure

For each run:

1. **Window.** From the first sync pulse after stimulus start + 60 s (settling) to 10 s before the
   schedule ends, mapped to meter time by `h01.align`. Identical length across arms of a schedule.
2. **Total.** `h01.energy`: calibrated current × measured (or corrected set-point) voltage,
   integrated over the window. Report E (J), mean current (µA), mean power (µW), energy per hour,
   and the calibration-propagated uncertainty.
3. **Normalizations.** Energy per hour of observation (primary); energy per timely detected
   must-detect event; energy per hour in idle-only (`idle`, `rare`) vs event-rich conditions.
4. **Allocation (secondary).** Using markers: energy while WAKE high, while ADC high, while RADIO
   high, and with all markers low (the "idle" component). Using K-series charges × counted
   activities from the run log (wakes, limit events, candidates, captures, trace reads, blocks,
   packets, retries): a component ledger.
5. **Closure check.** Σ(ledger components) + measured floor must equal the measured total within
   5 %; the unexplained residual is reported, never hidden or redistributed.
6. **Fixture energy** (stimulus, reference DAQ, receiver, meter) is reported separately as
   experimental overhead and is never part of the node total. The stimulus contributes no electrical
   energy to the node: the photodiode current comes from the node supply.

### Component checklist (every item appears in the ledger, measured or explicitly zero)

| Component | How it is measured or counted |
| --- | --- |
| Sensor bias (photodiode current) | Shared; K1 (S-board alone with LED at baseline) |
| Sensor buffer | Shared; K1 |
| Analog comparators | Arm C; K1 static current |
| Reference voltages | Ladder and bias divider (arm C, K1); SAADC internal reference start-up is inside the per-conversion charge (K2) |
| Persistence circuitry | Arm C; K1 static + duty-dependent charging from the C-board current vs comparator-1 duty |
| MCU sleep | K0 floor (System ON, RTC, retained RAM sections) |
| Wake transitions | K4 event-aligned profiles × wake counts (run log) |
| Clock marker (instrumentation, identical in all arms) | K0 difference with/without `CLOCK_MARK` |
| ADC conversions | K2 charge per conversion × conversions (rate × time, captures × 512, trace reads × 2) |
| Pre-trigger buffers | K3 DMA idle current; RAM retention difference (K0 with different RAM power configurations) |
| Memory | Retained RAM sections (configured: 64 kB, RAM8 off); flash reads inside CPU charge |
| Communication | K6 charge per packet × packets, × retries; HFXO start-ups |
| Packet overhead | Bytes over the air from the run log and receiver: header, timestamp, identifiers, CRC vs payload |
| Power conversion | Inside the total (DC/DC on); DC/DC vs LDO sensitivity run; supply-voltage sweep |
| Unexplained | Total − ledger; reported |

## 7. Equivalent observation horizons

All arms of one schedule are integrated over windows of identical length covering identical
stimulus content (idle intervals, bursts, noise bursts, drifts). A run that ends early, loses meter
samples (> 0.1 % gaps), or shows a fixture underrun is void for every arm of that schedule block.
