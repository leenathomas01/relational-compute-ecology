# Candidate circuits — proposed, partly simulated with idealized models, not validated

Status of each circuit:

| Circuit | Simulated? | Validated? |
| --- | --- | --- |
| S-board (sensor chain) | ngspice small-signal, idealized op amp (`../simulation/netlists/sensor_chain_ac.cir`) | No |
| C-board (comparator, persistence, traces) | ngspice transient, behavioral comparators (`frontend_tran.cir`); analytic tolerance analysis | No |
| Fixture LED driver, reference sensor | Not simulated (design equations only) | No |

Nothing here has been built. Values are design nominals; the threshold is set by measurement.
Vendor SPICE models were not available in the authoring environment; re-simulate with TI's
TLV3691/LPV811 models before committing to a PCB.

All node circuits run from the node supply VDD = 3.00 V (meter source mode). All fixture circuits
run from the fixture DK's 3.3 V/5 V USB rails. Maximum voltage anywhere: 5.5 V.

## 1. S-board — shared sensor chain (all arms)

```
            VDD (node, metered)
             |
             K  PD1 BPW34, reverse biased (cathode to VDD)
            _|_
            \ /  photocurrent I_ph ~ 0.50 uA at baseline
             |
     N1 -----+------------+---------------+
             |            |               |
           R_L 1.00M    C_L 1.5n C0G     |\
           0.1 %          |          ----|+ \   U1 LPV811
             |            |          |   |   >------+---- N2 (buffered, low impedance)
            GND          GND         +---|- /       |
                                     |   |/         |
                                     +--------------+          R_F 15.0k
                                                     N2 -----/\/\/----+---- S  -> nRF AIN0 (P0.02)
                                                                      |      -> J1 -> C-board
                                                                    C_F 100n C0G
                                                                      |
                                                                     GND
   U1 supply: VDD, 100 nF + 1 uF local decoupling.  J1: 2-pin jumper (open in arms A/B).
   N2 also feeds the C-board trace networks through J1b.
```

Design equations and assumptions:

* Signal: V_S = I_ph · R_L. Baseline I_ph = 0.50 µA → 0.50 V. A +200 mV event is +0.20 µA.
  The photodiode is used in photoconductive mode so that **its current is drawn from the node
  supply and metered** (sensor bias is part of the comparison, as in any real active sensor).
  Average photodiode supply cost: 0.50 µA × 3.0 V = 1.5 µW, common to all arms.
* Poles: f₁ = 1/(2π R_L (C_L + C_D + C_in)) ≈ 104 Hz with C_D ≈ 25–40 pF at ≈ 2.5 V reverse bias
  (BPW34 datasheet: 25 pF typ, 40 pF max at 3 V); f₂ = 1/(2π R_F C_F) = 106 Hz. Simulated overall
  −3 dB: 67.5 Hz.
* Intrinsic noise: shot noise of 0.5 µA in 67 Hz ≈ 13 µV rms and R_L thermal noise ≈ 1 µV rms at S,
  far below the stimulus noise (σ = 20 mV), so the noise condition is set by the stimulus and is
  identical across arms.
* SAADC: gain 1/2, internal 0.6 V reference → 0–1.2 V input range, 0.293 mV per count. The 100 nF at S
  dwarfs the SAADC sampling capacitance (charge-sharing error ≈ 3·10⁻⁵), so a 3 µs acquisition time
  is adequate despite the 15 kΩ source.
* Linearity: reverse-biased PIN photodiodes are linear over this range; the optical calibration
  (LED drive → S) is measured anyway.

## 2. C-board — comparator, persistence and analog traces (arm C)

```
  S (via J1) ----||---- H ----+----------------------------+
               C_AC 1.0u      |                            |
               film (PET/PPS) R_HA 20.0M to VDD_C           |   U2 TLV3691 (comparator 1)
                              R_HB 20.0M to GND             +---|+ \
                              (H DC = VDD/2 = 1.500 V,           |   >---- CMP1 (push-pull)
                               Thevenin 10 M, tau_b = 10 s)  +--|- /         |
                                                             |   |/          |  R_P 2.00M
                                                            VTH              +--/\/\/--+--- P
                                                                             |         |
   Reference ladder (VDD_C, 100 nA):                          [J3: BAS416 + 10k        C_P 10n C0G
                                                               across R_P = strict       |
   VDD_C - R1 11.0M - VPER - R2 3.32M - VTH - R3* - VMID - R4 15.0M - GND   persistence]  GND
            VPER = 0.632 VDD (1.90 V)    VTH = 1.5 V + Delta   VMID = 1.50 V (test point)
            R3* = 200k + 1M multiturn trimmer: Delta adjustable ~ 45-92 mV   P ---|+ \  U3 TLV3691
            each tap: 100 nF to GND                                      VPER ---|- /---- WAKE -> nRF P1.05
                                                                                         (GPIO SENSE high)
  Traces (from N2 via J1b):
     N2 --/\/\/-- TR1 --> nRF AIN1 (P0.03)      N2 --/\/\/-- TR2 --> nRF AIN2 (P0.04)
          680k     |                                 680k     |
                1.5u film                         6.8u film
                   |                                  |
                  GND                                GND
     tau1 = 1.02 s, tau2 = 4.6 s

  Optional: nRF P1.06 (CLR) --1k-- P  (normally a disconnected input; drive low to re-arm early)
  VDD_C = node VDD through jumper J2 (open in arms A/B; then the C-board draws nothing).
  Local decoupling 100 nF + 1 uF. Guard ring around H, P, TR1, TR2 and the ladder taps.
```

Design equations (nominal):

* Baseline time constant τ_b = C_AC · (R_HA ∥ R_HB) = 1 µF · 10 MΩ = 10 s. The coupled node has
  **its own** bias divider. Simulation caught an earlier draft that returned the coupling resistor to
  the ladder's VMID tap: the tap's bypass capacitor then sat in series with C_AC (effective τ ≈ 0.9 s)
  and the thresholds moved with the signal.
* Threshold above baseline: Δ = VTH − V_H,DC = VDD·(R3 + R4)/R_tot − VDD/2. Design 60 mV (3σ at
  σ = 20 mV). Comparator 1 trips at Δ + h and releases at Δ − h, h = 17 mV (TLV3691 internal
  hysteresis per datasheet; interpreted as half-width — verify on the bench).
* Persistence: P(t) = VDD(1 − e^(−t/τ_p)) while CMP1 is high; trips at 0.632·VDD after τ_p = R_P C_P =
  20 ms of continuous excursion. The symmetric RC is a *leaky* integrator of the comparator output
  (fraction of recent time above threshold); fitting jumper J3 makes it strict (any dip resets).
  The digital arms implement the same first-order rule.
* Response to slow events: at the end of a linear ramp of duration T_r and amplitude A the high-passed
  amplitude is A·(τ_b/T_r)(1 − e^(−T_r/τ_b)): 90 % for 2 s, 63 % for 10 s. The very-slow class
  (10 s rise, +100 mV) is therefore expected to be missed at Δ = 60 mV by arm C and, by the
  matched rule, by arms A/B (unless B's event-protected baseline variant is used).
* After a long event the AC-coupled baseline has absorbed part of it and undershoots when the event
  ends (simulated −40 to −58 mV); a following event within a few τ_b is seen with reduced margin.
  The burst class exposes this.
* Static current at 3.0 V (design): comparators 2 × 75 nA typ (150 nA max each, datasheet),
  ladder 100 nA, bias divider 75 nA → ≈ 0.33 µA typ. Plus persistence charging ≈ duty(CMP1) ·
  VDD/R_P (≈ 8 nA at the simulated 0.5 % duty at base noise; ≈ 80 nA at 5 %).
* Traces: TR1, TR2 are exponentially weighted averages of the sensor over ≈ 1 s and ≈ 4.6 s, read by
  the SAADC with 40 µs acquisition. The trace capacitors dominate the SAADC sampling capacitance, so
  charge sharing is negligible; **MCU pin leakage × 680 kΩ is not**: 10 nA would offset a trace by
  6.8 mV. Pin leakage is not in the datasheet register and is measured in step K1; if the offset is
  > 2 mV, add an always-on LPV812 buffer (cost ≈ 0.85 µA, counted against arm C) and re-run.
* Trace contamination: at wake (~25 ms after onset) the 1 s trace holds ≈ 2.5 % of the event; the
  feature code uses TR2 as the baseline and TR1 − TR2 as the precursor score.

Assumptions that must be checked on the bench (step K1): comparator offsets (datasheet max 15 mV,
TLV3691) and hysteresis; leakage of the 10–20 MΩ nodes (clean the board; humidity matters); film
capacitor leakage and dielectric absorption; that DC/DC switching ripple on VDD does not modulate
the thresholds (measure trip level with REG1 DC/DC on and off).

### Setting the threshold by measurement

1. With arm-C firmware and the fixture producing slow 0.1 Hz triangle ramps (amplitude 150 mV),
   log S with the SAADC at the instant WAKE rises (DET marker) and the H-node baseline (from S
   averaged over the preceding 30 s).
2. Adjust R3* until the median trip level minus baseline equals the tuned Δ + h within ±2 mV.
3. Record the measured trip and release levels; the digital arms use exactly these levels
   (converted to ADC counts) as `DELTA_COUNTS` and `HYST_COUNTS`.

## 3. Fixture LED driver (outside the energy boundary)

```
  Fixture P1.01 (PWM 16 kHz, 0-3.3 V)
     --/\/\/--+--/\/\/--+------|+ \  U4 MCP6001/MCP6002 (5 V supply)
       10k    |   10k   |      |   >----/\/\/--- gate  Q1 2N7002 (or BC547 + base resistor)
            10n        10n  +--|- /     100R          drain -- LED cathode; LED anode -- 5 V via 47R
              |         |   |  |/                     source -- R_S 150R to GND
             GND       GND  +----------------------------------- source (feedback)
   I_LED = V_in / R_S: 0-3.3 V -> 0-22 mA (limit with drive range).  Two RC poles at 1.6 kHz:
   PWM ripple at 16 kHz attenuated ~40 dB, then ~(16 kHz / 105 Hz)^2 more by the sensor filter.
   Polyfuse 50 mA in the 5 V feed. LED: any 850-950 nm IR LED with a datasheet.
```

Light level is set by geometry and a diffuser (opal glass or PTFE sheet), not by drive current
alone: the target is 0.50 µA photocurrent in the sensor photodiode at mid-scale drive, leaving
headroom for +0.2 µA events, noise and drift. The commanded-value → S transfer (including LED
nonlinearity and PWM polarity) is measured and written to the calibration table used by the
fixture firmware (`tools/h01/stimulus.py header --calibration`).

## 4. Reference sensor (independent ground truth, fixture domain)

```
   Fixture 3.3 V -- K BPW34 (reference, same diffuser, symmetric position) -- N_R
   N_R -- 1.00M -- GND ; N_R -> MCP6001 buffer -> 10k -> 10n -> fixture AIN0 (P0.02), 2 kHz sampling
```

Its noise and gain differ from the node sensor's; it is used to verify that each commanded event was
delivered (onset time, amplitude) and to calibrate the noise level, never by any arm.

## 5. Grounding and interconnect

Additional node connections added by the 2026-12-09 audit (no new components):

* S also goes to nRF **AIN4 (P0.28)** through a short wire, for the `ARM_B_LPCOMP` variant, so that
  LPCOMP and the SAADC never share a pin. In other arms the pin is an unused analog input (its
  leakage is part of K1).
* Node clock marker **P1.07** → meter logic input D4 (all arms).

* Node: one star point at the meter's GND lead. The S-board and C-board connect to the DK through
  short leads (≤ 10 cm) to its P22 rail and GND.
* No fixture ground or signal touches the node. The meter's logic-input ground is the meter's ground;
  the fixture's sync output also connects to that logic port (with the fixture ground tied to the logic
  ground). The node's return current has a single path through the meter.
* The node DK's debugger USB is unplugged during measurement, and every run starts with a power
  cycle from the meter: on nRF52-series parts the debug interface, once activated, is understood to
  keep drawing extra current until a power reset (from vendor documentation as recalled; not
  re-verified here, so the K0 floor is measured both before and after a debugger attach).
