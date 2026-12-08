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
configuration that fails it.

## Arms

All arms share one physical node: the same photodiode, the same sensor buffer and filter (67.5 Hz
observation bandwidth, simulated), the same nRF52840, the same supply, the same post-detection
characterization code, the same optional radio code. They differ only in how the decision "an
event is happening" is reached and what pre-trigger history is kept.

| Arm | Variant (image) | Decision mechanism | Pre-trigger history | What wakes the CPU |
| --- | --- | --- | --- | --- |
| **A** conventional | `ARM_A` | SAADC at 1024 Hz (RTC→PPI), CPU runs the detector on every sample in 32-sample blocks | Continuous digital ring (8 s) | Every block (32 Hz) |
| **B** competent event-driven digital | `ARM_B_LP` at f_s ∈ {1024, 512, 256, 128} Hz | RTC→PPI starts, samples and stops the SAADC per sample with a one-sample buffer; the SAADC hardware limit (baseline + Δ + h) wakes the CPU, which then runs the detector per sample until it decides | None (baseline state only) | Limit crossings; 1 Hz baseline update |
| | `ARM_B_RING` at f_s ∈ {1024, 512, 256, 128} Hz | RTC→PPI sampling into an EasyDMA ring; CPU runs the detector per block (block length bounds latency) | Continuous digital ring | Every block |
| | `ARM_B_LP` + `PROTECT_BASELINE=1` | as B-LP, baseline frozen while above threshold (a digital advantage the analog front end lacks) | None | as B-LP |
| **C** analog/mixed-signal | `ARM_C C_HIST=0` | Comparator vs AC-coupled baseline → RC persistence → persistence comparator → GPIO SENSE wake; then 0.5 s ADC capture at 1024 Hz | None | Persistence comparator only |
| | `ARM_C C_HIST=2` | as above | Analog trace: two RC integrators (τ ≈ 1 s, 4.6 s) read by the ADC at wake | as above |
| | `ARM_C C_HIST=3` | as above | Continuous digital ring at f_s (SAADC kept running) | as above + ring blocks |

**Which configuration represents each arm in the confirmatory comparison.** Arm B is the variant and
sample rate with the lowest measured energy among those that pass the quality gate on the tuning
split (a competent designer picks the cheapest thing that works). Arm C is the trace variant unless
the preregistration names another. Arm A is reported as the conventional reference but is not the
comparator the research question names. Each tuned threshold is set from measurement (below).

**Matched by construction**

* Same sensor, same bandwidth, same noise: one physical sensor chain; the arm-C board taps it
  through jumpers and changes the bandwidth by < 0.1 Hz (simulation, `../simulation/`).
* Same stimulus: arms are run sequentially on the same deterministic schedule (same seed), in a
  counterbalanced order; the independent reference photodiode verifies each delivery.
* Same decision rule: the digital detector is the sampled form of the analog circuit's rule
  (baseline τ_b = 10 s, threshold Δ with ±17 mV hysteresis, first-order persistence τ_p = 20 ms,
  trip at 0.632, refractory 300 ms). In simulation the two agree on 93.5–100 % of event decisions at
  base noise. Δ for the digital arms is set to the **measured** trip level of the analog board,
  because component tolerances move the analog threshold by up to ±23 mV (`../simulation/results/tolerance.md`).
* Same requirement: identical quality gates, deadlines and scoring for every arm.
* Same everything after detection: identical capture length and rate, feature code, packet
  format, radio code and retry policy.

**Allowed to differ (that is the comparison):** sample rate, block size, buffer strategy, which
peripheral wakes the CPU, and whether a digital history is kept. These are tuned per arm within a
fixed budget on the tuning split.

## Considered and excluded

| Candidate | Why excluded | What would bring it back |
| --- | --- | --- |
| On-chip LPCOMP in System ON as the arm-B wake source | Nordic support reports ≈ 17 µA extra in System ON on the nRF52840 (forum, not datasheet); its references are VDD/8 or VDD/16 steps (≈ 190 mV at 3 V, ≈ 9σ) or a fixed external pin, which cannot follow baseline drift | Step K5 measures the System-ON adder; if it is < 1 µA and an external tracking reference is acceptable, add it as a B variant |
| LPCOMP wake from System OFF (0.86 µA, PS) | No RTC in System OFF, so no timestamp; wake is a reset | Drop the timestamp requirement |
| On-chip COMP | 30.1 µA typical (PS) | — |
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
