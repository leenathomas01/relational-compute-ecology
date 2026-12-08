# H01 simulations — idealized models, not hardware evidence

Everything in this folder is **simulation or analysis of a candidate design**. No circuit here has
been built, and no number here is a measurement. Vendor SPICE models could not be downloaded
in the authoring environment (shell network access is restricted), so every active device is an
idealized behavioral stand-in; the netlist headers list the simplifications. A builder should
re-run these with vendor models (TI provides TLV3691 and LPV811 SPICE models) before ordering a PCB.

| File | What it does | Tool |
| --- | --- | --- |
| `netlists/sensor_chain_ac.cir` | Small-signal response of the shared sensor chain, with and without the arm-C board connected | ngspice-42 |
| `netlists/frontend_tran.cir` | Transient of the arm-C front end: spike rejection by persistence, slow-ramp attenuation by AC coupling | ngspice-42 |
| `analyze_frontend.py` | Summarizes the transient → `results/frontend_summary.md`, `results/frontend_tran.png` | Python |
| `tolerance.py` | Analytic Monte Carlo of threshold, persistence time, baseline τ under part tolerances → `results/tolerance.md` | Python |
| `behavioral_compare.py` | Discrete-time comparison of the analog rule (arm C) with the digital rule (arms A/B) at several sample rates, thresholds and noise levels → `results/behavioral_compare_delta*.md/json` | Python (+ numba if installed) |

## Reproduce

```bash
cd netlists
ngspice -b sensor_chain_ac.cir      # prints f3db_sboard / f3db_cboard
ngspice -b frontend_tran.cir        # writes results/frontend_tran.txt (≈33 MB, git-ignored)
cd ..
python3 analyze_frontend.py
python3 tolerance.py
python3 behavioral_compare.py --minutes 60          # ≈10 s with numba, minutes without
```

Tested with ngspice-42, Python 3.11, NumPy 2.5, SciPy 1.18, numba 0.68 (2026-12-08).

## What the simulations say (under their assumptions)

* **Observation bandwidth.** The two-pole sensor chain has a −3 dB point of 67.5 Hz; connecting the
  arm-C board moves it by < 0.1 Hz (67.39 vs 67.47 Hz), so the C board does not change what the ADC
  observes.
* **Persistence.** Rectangular +200 mV pulses of 5, 10 and 15 ms are rejected; 20 ms and longer wake
  the MCU about 23 ms after onset (`results/frontend_summary.md`).
* **Slow events.** The 10 s AC-coupled baseline passes a 2 s ramp at 90 % of its amplitude and a
  10 s ramp at 63 %; a +100 mV event with a 10 s rise is missed at Δ = 60 mV. The digital arms use
  the same baseline time constant by rule, so this loss is matched; it is a property of the
  un-protected baseline, and the "very slow" class exists to expose it.
* **A design error caught by simulation.** The first draft returned the coupling resistor to the
  threshold ladder's VMID tap. Its bypass capacitor then sat in series with the coupling capacitor
  (effective τ ≈ 0.9 s) and the thresholds moved with the signal. The coupled node now has its own
  20 MΩ / 20 MΩ bias divider; slow-ramp peaks agree with the closed-form response to within 1 mV.
* **Matched decision rule.** At base noise the analog rule and the digital rule agree on 93.5–100 %
  of event decisions for sampling rates 128–1024 Hz, with median latency differences within ±2 ms
  (`results/behavioral_compare_delta*.md`).
* **Noise-driven wakes.** At σ = 20 mV and Δ = 3σ, the un-persisted threshold is crossed about
  190–530 times per hour (depending on f_s); at σ = 40 mV with the threshold left at 60 mV, 12 000–42 000
  times per hour, while the analog persistence comparator fires about 70–110 times per hour. A digital
  arm that wakes its CPU on every SAADC limit event therefore inherits the gate-saturation problem
  G1A described; whether that costs more than the analog front end's static current is exactly
  what H01 must measure.
* **Undersampling.** At 128 Hz the digital persistence rule degrades under doubled noise
  (≈300 false alarms/h at Δ = 3σ). Arm B's sample rate is therefore a tuned parameter subject to the
  quality gate, not a free saving.
* **Repeat firings.** Slow events produce repeated detections (≈20/h at Δ = 3σ) through comparator
  chatter near the threshold; they are scored as duplicates, cost wakes, and need a re-arm rule.
* **Tolerances.** With untrimmed comparators (datasheet maximum offsets) the effective threshold can
  fall anywhere in ≈37–83 mV for a 60 mV design; the threshold must be set by measurement, not by
  resistor values (`results/tolerance.md`).

## What is not simulated

Comparator input offset and propagation delay in the transient, op-amp noise and slew, PCB leakage
on 10–20 MΩ nodes, MCU pin leakage on the trace nodes, supply ripple from the nRF52840 DC/DC
converter coupling into the thresholds, temperature, photodiode nonlinearity, the LED driver, and
anything about energy. None of these results may be cited as hardware behaviour.
