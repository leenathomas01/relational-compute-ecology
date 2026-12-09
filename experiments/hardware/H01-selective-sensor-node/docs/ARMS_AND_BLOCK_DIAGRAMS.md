# Research question, comparison arms and block diagrams

## Question

Does a physically implemented selective sensor front end reduce complete measured energy
consumption at equivalent detection quality, compared with a competent event-driven digital
implementation?

"Physically implemented selective front end" here means the conventional components G1A found
did most of the avoiding: a threshold comparator against an AC-coupled baseline followed by an
analog persistence stage, which wakes an MCU only for sustained excursions. No reservoir, no
learned dynamics. "Complete" means the energy drawn at the node's single supply entry point over
the whole observation horizon, idle and bursts included. "Equivalent detection quality" is a gate
that must be passed first (`METRICS_AND_CRITERIA.md`); energy is not interpreted for any
configuration that fails it. Equivalent detection does **not** imply equivalent information: what
each architecture retains about baseline, onset, amplitude, slow events and precursors is scored
against a separate characterization gate and frontier, and no claim of information equivalence is
made from recall alone.

## Two research questions (audit of 2026-12-09)

The original single question mixed two comparisons that need different rules. Both are kept, and
every result is labelled with the question it answers.

| | RQ1 — implementation comparison | RQ2 — system comparison |
| --- | --- | --- |
| Question | Does implementing **the same detection rule** in analog hardware (comparator + RC persistence) cost less complete energy than implementing it digitally? | Does the **best mixed-signal system** cost less complete energy than the **best competent digital system** at equivalent task quality? |
| Rule | Identical by construction: τ_b = 10 s un-protected baseline, Δ and ±17 mV hysteresis at the measured analog trip level, first-order 20 ms persistence (strict persistence on both sides if J3 is fitted), 300 ms refractory | Each side may differ in rule, within a prospectively defined optimization budget (below) |
| Digital side | B-matched: B-LP or B-ring with the matched rule; lowest-energy matched configuration passing the gate | B-best: lowest-energy configuration from the digital budget that passes the detection gate |
| Analog / mixed-signal side | C-matched: the C board as designed | C-best: lowest-energy configuration from the mixed-signal budget that passes the detection gate |
| Interpretation | Isolates the cost of the substrate for a fixed algorithm; inherits the analog rule's limits on purpose (e.g. very-slow events) | Answers the engineering question; neither side is forced to inherit the other's limitations |
| Primary verdict | Energy ratio C-matched / B-matched | Energy ratio C-best / B-best |

RQ2 is the question stated at the top of this document; RQ1 is its controlled sub-question.

### Prospective optimization budgets (RQ2)

Each side gets the same number of tuning-split settings (≤ 12), chosen only from its menu, fixed
here before any hardware exists. The tuning split selects the lowest measured complete energy among
settings that pass the detection gate; every tried setting is reported.

| Digital menu (B-best) | Mixed-signal menu (C-best) |
| --- | --- |
| Variant: B-LP, B-ring, B-LPCOMP (if K5 shows it is feasible) | History: none, analog trace, digital ring |
| Sample rate 128 / 256 / 512 / 1024 Hz | Persistence: leaky (J3 open) or strict (J3 fitted) |
| Sparse baseline update 1 / 4 / 16 Hz (B-LP) | Δ trim within ±1σ of the measured trip level |
| Event-protected baseline on/off | Re-arm: wait-for-low only, or early clear via CLR line |
| Baseline τ_b ∈ {5, 10, 30} s (digital constant only) | — (τ_b is a hardware constant; changing C_AC is a hardware revision, out of budget) |
| Δ within ±1σ of the measured trip level; refractory 200–400 ms | Refractory 200–400 ms |

Not in either budget: new sensors, new filters (the observation bandwidth stays matched), new
algorithms beyond threshold-persistence (no matched filters, no learned detectors), or radio changes.
The asymmetry in τ_b freedom (free in software, fixed in hardware) is a real property of the two
substrates and is reported as such, not removed.

## Arms

All arms share one physical node: the same photodiode, the same sensor buffer and filter (67.5 Hz
observation bandwidth, simulated), the same nRF52840, the same supply, the same post-detection
characterization code, the same optional radio code. They differ only in how the decision "an
event is happening" is reached and what pre-trigger history is kept.

| Arm | Variant (image) | Decision mechanism | Pre-trigger history | What wakes the CPU |
| --- | --- | --- | --- | --- |
| **A** conventional | `ARM_A` | SAADC at 1024 Hz (RTC→PPI), CPU runs the detector on every sample in 32-sample blocks | Continuous digital ring (8 s) | Every block (32 Hz) |
| **B** competent event-driven digital | `ARM_B_LP` at f_s ∈ {1024, 512, 256, 128} Hz, `B_LP_BASELINE_HZ` ∈ {1, 4, 16} | RTC→PPI starts, samples and stops the SAADC per sample with a one-sample buffer; the SAADC hardware limit (baseline + Δ + h) wakes the CPU, which then runs the detector per sample until it decides | None (baseline state only) | Limit crossings; sparse baseline updates |
| | `ARM_B_RING` at f_s ∈ {1024, 512, 256, 128} Hz | RTC→PPI sampling into an EasyDMA ring; CPU runs the detector per block (block length bounds latency) | Continuous digital ring | Every block |
| | `ARM_B_LP` + `PROTECT_BASELINE=1` | as B-LP, baseline frozen while above threshold (a digital advantage the analog front end lacks; RQ2 only) | None | as B-LP |
| | `ARM_B_LPCOMP` (added by the audit) | On-chip LPCOMP on a second S pin (AIN4) vs a VDD fraction; UP wakes the CPU; strict 20 ms persistence by timer, cancelled by DOWN | None | LPCOMP crossings |
| **C** analog/mixed-signal | `ARM_C C_HIST=0` | Comparator vs AC-coupled baseline → RC persistence → persistence comparator → GPIO SENSE wake; then 0.5 s ADC capture at 1024 Hz | None | Persistence comparator only |
| | `ARM_C C_HIST=2` | as above | Analog trace: two RC integrators (τ ≈ 1.0 s, 4.6 s) read by the ADC at wake | as above |
| | `ARM_C C_HIST=3` | as above | Continuous digital ring at f_s (SAADC kept running) | as above + ring blocks |

Arm A is reported as the conventional reference under both questions; it is not the comparator
either question names. Every configuration also runs the node clock marker (a hardware-timed GPIO
toggle every 10 s, identical cost in every arm) used for independent clock alignment.

### Audit of the B-LP sparse baseline versus arm C's continuous baseline

B-LP sees the signal only through one sample per update between candidate episodes, so its
baseline is an EWMA of sparse, essentially independent samples (sample spacing ≫ the 2.4 ms noise
correlation time). With τ_b = 10 s and σ = 20 mV its standard deviation is σ·√((1 − a)/(1 + a)),
a = exp(−1/(f_update·τ_b)):

| Baseline | SD (mV) | in σ | Extra cost |
| --- | --- | --- | --- |
| Arm C (continuous AC coupling) and A / B-ring (every sample) | 0.35 | 0.017 | — |
| B-LP, 1 Hz update (original design) | 4.47 | 0.22 | 1 CPU wake/s |
| B-LP, 4 Hz | 2.24 | 0.11 | 4 wakes/s |
| B-LP, 16 Hz | 1.12 | 0.056 | 16 wakes/s |

At 1 Hz the threshold therefore jitters by about a fifth of σ relative to the continuous designs, a
handicap the analog arm does not have. The audit (a) fixed a firmware defect — the sparse EWMA
coefficient was hard-wired to 1 Hz — (b) made the update rate a budget parameter, and (c) requires
that RQ1's B-matched configuration use an update rate whose baseline SD is ≤ 0.06σ (16 Hz) or B-ring,
so that the matched-rule comparison is not won by baseline noise. The cost of the extra wakes is
measured, not assumed.

### On-chip LPCOMP: measured, not excluded

The first design excluded LPCOMP on a support-forum figure (≈ 17 µA extra in System ON). The audit
replaces that with step K5: `ARM_B_LPCOMP` is run idle to measure its real System-ON cost and in the
tuning split to measure quality, timing (UP→wake latency) and complete energy. It enters B-best if
it passes the detection gate and is the cheapest passing digital configuration, whatever its
peripheral current. Known design limits, stated in advance: the reference is a fixed VDD fraction
(Ref3_16Vdd = 0.5625 V at 3.0 V, ≈ 62 mV above a 0.50 V baseline), so it cannot follow baseline drift
and scales with supply voltage; its hysteresis option is 50 mV rather than 17 mV; persistence is
strict. A variant feeding LPCOMP from a passive AC-coupled network (tracking drift) would be
mixed-signal and belongs to C-best's menu only if built; it is documented, not built.

**Matched by construction**

* Same sensor, same bandwidth, same noise: one physical sensor chain; the arm-C board taps it
  through jumpers and changes the bandwidth by < 0.1 Hz (simulation, `../simulation/`).
* Same stimulus: arms are run sequentially on the same deterministic schedule (same seed), in a
  counterbalanced order; the independent reference photodiode verifies each delivery.
* Same decision rule (RQ1 only; RQ2 relaxes it within the budgets above): the digital detector is
  the sampled form of the analog circuit's rule
  (baseline τ_b = 10 s, threshold Δ with ±17 mV hysteresis, first-order persistence τ_p = 20 ms,
  trip at 0.632, refractory 300 ms). In simulation the two agree on 93.5–100 % of event decisions at
  base noise. Δ for the digital arms is set to the **measured** trip level of the analog board,
  because component tolerances move the analog threshold by up to ±23 mV (`../simulation/results/tolerance.md`).
* Same requirement: identical quality gates, deadlines and scoring for every arm.
* Same everything after detection: identical capture length and rate, feature code, packet
  format, radio code and retry policy.

**Allowed to differ (that is the comparison):** under RQ1, sample rate, block size, buffer strategy,
which peripheral wakes the CPU, and whether a digital history is kept; under RQ2, additionally the
rule elements listed in each side's budget. Tuning is on the tuning split within the fixed budgets.

## Considered and excluded

| Candidate | Why excluded | What would bring it back |
| --- | --- | --- |
| On-chip LPCOMP excluded a priori | **Withdrawn by the 2026-12-09 audit**: now variant `ARM_B_LPCOMP`, decided by measurement (step K5) | — |
| LPCOMP wake from System OFF (0.86 µA, PS) | No RTC in System OFF, so no timestamp; wake is a reset | Drop the timestamp requirement |
| On-chip COMP | Its datasheet idle current (30.1 µA typical, PS) is about ten times the estimated complete current of every other arm; unlike LPCOMP this is a datasheet value, but it is still a typical figure | Add as a variant if K-series measurements show the estimate of the other arms is far too low |
| Power-gating the sensor between samples | The matched 67.5 Hz filter needs ≈ 15 ms to settle to 12 bits after power-up, longer than any useful sample period | A different (sampled-data) filter design would need its own matched comparison |
| GPIOTE IN-event wake for arm C | 17.37 µA idle (PS) vs 2.36 µA with the PORT event | — |
| Analog bucket-brigade / switched-capacitor delay line for pre-trigger history | Power and availability; not a minimal design | A separate experiment |
| Two-channel coincidence front end (G1A's best detector) | Doubles every board; single-channel persistence already tests the persistence ingredient | Extension H01-X2 after a single-channel result exists |

## Block diagrams

### Whole bench and energy boundary

```mermaid
flowchart LR
    subgraph FIX[Fixture domain - not metered as node energy]
        PC[PC: schedule generation, logging] -->|USB| FDK[Fixture nRF52840 DK]
        FDK -->|PWM 16 kHz| DRV[LED driver: 2-pole RC, op amp, MOSFET, sense R]
        DRV --> LED[IR LED + diffuser]
        RPD[Reference photodiode + buffer] -->|AIN0, 2 kHz| FDK
        FDK -->|coded 1 Hz sync| SYNC((sync))
        FDK -. radio RX / ACK .- ANT1(( ))
    end
    subgraph BOX[Light-tight enclosure]
        LED -->|light| RPD
        LED -->|light| SPD
    end
    subgraph NODE[NODE - everything inside is metered at ONE entry point]
        SPD[Sensor photodiode, reverse biased] --> SB[S-board: 1 MΩ load, LPV811 buffer, RC filter -> S]
        SB -->|S| MCU[Node nRF52840 DK, nRF domain via P22]
        SB -->|S via J1| CB[C-board: AC coupling, comparator, persistence, traces]
        CB -->|WAKE, TR1, TR2| MCU
        MCU -. radio TX .- ANT2(( ))
    end
    METER[Power meter: source mode 3.000 V, logic inputs] ==>|VOUT, GND| NODE
    MCU -->|DET, WAKE, RADIO, ADC markers| METER
    SYNC -->|logic D7| METER
    ANT2 -. 2.4 GHz .- ANT1
```

The only galvanic connections to the node are the meter's supply leads and its logic inputs (which
reference the meter's ground). The fixture reaches the node only through light and radio, so no
current can bypass the meter.

### Arm A — conventional continuous sampling

```mermaid
flowchart LR
    S[S] --> ADC[SAADC 1024 Hz]
    RTC[RTC2 tick] -->|PPI SAMPLE| ADC
    ADC -->|EasyDMA 32-sample blocks| RING[(8 s ring)]
    RING -->|END irq, every 31 ms| CPU[CPU: detector on every sample]
    CPU -->|fire| FEAT[features: pre from ring, post 0.5 s] --> OUT[log / marker / radio]
```

### Arm B — event-driven digital (B-adc-lp)

```mermaid
flowchart LR
    S[S] --> ADC[SAADC, one-sample buffer]
    RTC[RTC2 tick at f_s] -->|PPI START| ADC
    ADC -->|PPI STARTED->SAMPLE, END->STOP| ADC
    ADC -->|LIMITH: x > baseline + Δ + h| CPU[CPU wakes: candidate mode, detector per sample]
    TMR[RTC1 1 Hz] -->|baseline + limit update| CPU
    CPU -->|fire| CAP[capture 512 @ 1024 Hz] --> FEAT[features: baseline state only] --> OUT[log / marker / radio]
```

### Arm C — analog comparator + persistence front end

```mermaid
flowchart LR
    S[S] -->|1 µF| H[H: AC-coupled, τ_b 10 s, own 20M/20M bias]
    H --> C1[Comparator 1 vs VTH = 1.5 V + Δ, ±17 mV hyst]
    C1 -->|2 MΩ| P[Persistence node, 10 nF: τ_p 20 ms]
    P --> C2[Comparator 2 vs 0.632 VDD]
    C2 -->|WAKE, GPIO SENSE / PORT event| CPU[MCU wakes]
    N2[sensor buffer output] -->|680 kΩ| TR[Traces: 1.5 µF, 6.8 µF] -->|read at wake| CPU
    CPU --> CAP[capture 512 @ 1024 Hz] --> FEAT[features: trace / none / ring] --> OUT[log / marker / radio]
```

### Send-on-delta study (separate firmware, separate runs)

```mermaid
flowchart LR
    S[S] --> ADC[SAADC 128 Hz, one-sample buffer]
    ADC -->|LIMITL / LIMITH = last_sent ∓ δ| CPU[CPU wakes]
    CPU -->|PKT_SOD: channel, seq, timestamp, value| RAD[radio + ACK, ≤ 3 retries]
    HB[10 s heartbeat] -->|keyframe| CPU
    RAD -. 2.4 GHz .- RX[Fixture receiver: arrival time by PPI capture, scheduled deaf windows]
    RX --> REC[Host: zero-order-hold reconstruction, gaps -> uncertain]
```

### Timing of one detection (arm C)

```mermaid
sequenceDiagram
    participant L as Light at sensor
    participant S as S node
    participant C as Comparator 1
    participant P as Persistence / Comparator 2
    participant M as MCU
    L->>S: event onset (t = 0)
    S->>C: crosses VTH + h after filter delay (~2-5 ms for strong events)
    C->>P: output high, P charges with τ_p = 20 ms
    P->>M: WAKE at ~23 ms (simulated, +200 mV step)
    M->>M: DET marker, read traces (2 × 40 µs acquisition), capture 0.5 s
    M->>M: features, optional radio report, refractory 300 ms, re-arm when WAKE low
```
