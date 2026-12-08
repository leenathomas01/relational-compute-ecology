# E01 — optical disturbance benchmark

Protocol proposal, not preregistered or executed. Primary question: can a heterogeneous local physical network provide comparable closed-loop control with less complete energy and recover useful behavior across changing conditions?

## Apparatus

Use a low-voltage, enclosed LED disturbance source and an independent photodiode monitoring target illumination. A second bounded light source or controlled attenuator provides correction; choose a target with sufficient actuator headroom in both directions. A reference sensor can observe incident disturbance separately. Use an isolated acoustic transducer or voltage ripple as a controllable predictive cue. No lasers, mains-level modifications or human-critical control loops are needed.

Candidate network: three nonlinear RC or oscillator reservoirs with deliberately different intrinsic time constants, adjustable bounded couplings, optional fatigue and a sparse raw-signal bypass. Passive resistive summation into a comparator may wake an MCU in the hybrid configuration. Passive networks alone do not supply arbitrary gain, sign or adaptation; count active elements and their supplies. Use independent data acquisition for calibration and evaluation, not learning. The primary architecture must not receive task labels identifying reservoir roles.

Start with measured plant response, noise, saturation, time constants, and an independent current/energy meter with characterized bandwidth and burden voltage. Keep hardware limits outside all adaptive pathways. Test polarity change by a bounded reversible signal mapping in the fixture, not unsafe electrical rewiring.

## Comparators

Five comparison arms (plus RCE variants):
1. Conventional sampled digital controller with a justified sample rate.
2. Optimized event-driven MCU with sleep, hardware thresholds and equivalent observation access.
3. Fixed physical reservoir plus digital readout/verifier (isolates benefit of learning/routing from static reservoir).
4. Competently tuned conventional analog feedback/PID, with fair saturation and anti-windup.
5. Adaptive/predictive controller, e.g. system identification plus feedforward or bounded MPC with a suitable nonlinear/modular variant for stage 7.

All arms receive the same allowable cues and actuator authority. Match sensor quality, control objective, disturbance schedules, training exposure, latency constraints and safety limits. Tune using a separate development set. Report tuning budget and hardware differences; do not deliberately destabilize a comparator that could reasonably include sign detection or safe reset.

## Seven challenges

| Stage | Input / intervention | Evidence sought |
| --- | --- | --- |
| 1 | Stationary and mixed optical disturbances | Stable baseline tracking |
| 2 | Shift frequencies and amplitudes | Adaptation and specialization |
| 3 | Noisy cue preceding an optical spike (e.g. 200 ms, adjustable) | Prediction versus matched cue-shuffle and no-cue trials |
| 4 | Bounded actuator sign/gain switch or delay | Safe recovery, no sustained saturation |
| 5 | Disconnect one reservoir with defined bypass | Graceful degradation and recovery versus fixed topology |
| 6 | Predictive cue becomes misleading | Unlearning; avoid persistent false actions |
| 7 | Held-out combinations | Additive, nonlinear interaction and structural composition separately |

For structural composition, define the new joint relation independently of the model; for example a disturbance with a joint term proportional to two independently observed cues, under held-out combinations and magnitudes. Include a controller with interaction features as comparator. A novel frequency in the spectrum alone does not establish successful composition.

## Measurement plan

Record synchronized incident light, independent target light, reference, actuator command and actual response, cues, supply voltage/current per component, temperature, event wakes, safety trips, and coupling readouts where feasible. Characterize sensor and power-meter uncertainty. Meter all system rails, including sensor bias, analog amplifiers, MCU, conversion, idle, communication and actuator power; report fixture energy separately and include any incremental burden on the environmental source. Track calibration and training energy amortization.

Metrics: integrated squared tracking error, peak deviation, deadline misses, settling/recovery time, intervention count, retained performance, false-trigger rate, cumulative energy, energy at equivalent performance, and system cost. Use matched randomized disturbance sequences and report per-trial outcomes, confidence intervals and failure rate. For a first pilot use at least 10 independently seeded runs per arm as a planning target; use pilot variance to determine a powered confirmatory sample size. Repeated time points are not independent trials.

## Decision rules

Before confirmatory runs fix thresholds, seeds or seed generation, noninferiority margin, minimum practically useful energy improvement, acceptable safety-trip rate, and stopping rules. Illustrative pilot targets (not validated specifications): zero violations of hard safety limits; upper confidence bound on relative tracking degradation below 5%; at least 20% lower complete energy than the best eligible comparator. Select thresholds appropriate to instrument resolution and task needs before testing.

Ablate bypass, adaptation, fatigue, non-reciprocity, mixer and shadow independently. Report if a simpler circuit wins. A stage-specific benefit is publishable even if full RCE fails. No claim of physical specialization without measuring differentiated response and testing causal removal.

## Raw data format

CSV fields: run_id, arm, stage, seed, timestamp_s, target, incident, observed, cue, actuator_cmd, actuator_actual, rail_id, voltage_V, current_A, temp_C, safety_trip. Store hardware revision, component tolerances, firmware, sampling rates, calibration files, exclusions and analysis script alongside data. Avoid publishing personal or unrelated sensor data.

All experiments are proposed; no BOM, circuit schematic, firmware or measured results yet.
