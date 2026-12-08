# H01 — selective sensor node: first physical demonstrator (design package)

> **Status (2026-12-08): DESIGNED, NOT BUILT, NOT EXECUTED.** This folder is a proposed engineering
> package for human review and construction. It contains no measurements and is not evidence that
> any hardware works. Circuits are candidates (simulated only with idealized models), firmware is
> compiled but has never run, and every energy number in it is a datasheet-based estimate or a
> simulation, labelled as such.

*Naming note:* "H01" here is the first **hardware experiment** ID (`experiments/hardware/H01-…`). It
is unrelated to claim **H01** ("multiscale residual mesh") in [`RESEARCH_STATUS.md`](../../../RESEARCH_STATUS.md).

## Question

Does a physically implemented selective sensor front end reduce complete measured energy
consumption at equivalent detection quality, compared with a competent event-driven digital
implementation?

This is the one benchtop question G1A said was worth asking ([G1A report](../../../simulations/g1a/results/REPORT.md)):
whether a comparator + persistence (+ send-on-delta) front end costs less than the downstream work
it avoids, once ADC duty for pre-trigger buffers and everything else is counted. It does **not**
build the original nonlinear reservoir architecture.

## Design in one paragraph

One node, three ways to decide that an event is happening. A reverse-biased photodiode behind a
diffuser watches an IR LED that the fixture drives with a seeded, deterministic waveform
(strong, nominal, weak, slow, very slow, burst and nuisance events; base, doubled, bursty and drifting
noise; rare-event and idle horizons). The sensor chain (1 MΩ load, nanopower buffer, two-pole filter,
67.5 Hz simulated bandwidth) is shared by every arm and metered with the node. **Arm A** samples at
1024 Hz and processes every sample. **Arm B** is the best of several competent event-driven digital
designs on the nRF52840 (PPI-driven single-sample SAADC with hardware limit wakes, or a DMA ring
with block processing, at 128–1024 Hz). **Arm C** uses two nanopower comparators: a threshold against
an AC-coupled baseline, then an RC persistence stage, which wakes the MCU only for sustained
excursions; the MCU then captures and characterizes the event. All arms run identical post-detection
code, and the digital detector is the sampled form of the analog rule. Energy is the integral of
V·I at the node's single supply entry point over identical observation windows, after a quality gate
(including an absolute recall anchor against an offline reference ceiling) has been passed.

## Contents (mapped to the request)

| Requested item | Where |
| --- | --- |
| System block diagrams | [`docs/ARMS_AND_BLOCK_DIAGRAMS.md`](docs/ARMS_AND_BLOCK_DIAGRAMS.md) |
| Three comparison arms, matching rules, excluded alternatives | same |
| Candidate circuit schematics with stated assumptions | [`docs/CIRCUITS.md`](docs/CIRCUITS.md); netlists in [`simulation/netlists/`](simulation/netlists/) |
| Bill of materials with candidates and alternatives | [`docs/BOM.md`](docs/BOM.md), [`docs/bom.csv`](docs/bom.csv) |
| Datasheet references for power and timing | [`docs/datasheet_register.csv`](docs/datasheet_register.csv) (value, source URL, verification status) |
| Firmware architecture and prototype firmware | [`firmware/`](firmware/README.md) — node arms A/B/C, send-on-delta, floor; fixture |
| Low-voltage safety limits | [`docs/SAFETY.md`](docs/SAFETY.md) |
| Stimulus generation | [`docs/STIMULUS_AND_GROUND_TRUTH.md`](docs/STIMULUS_AND_GROUND_TRUTH.md), [`tools/h01/stimulus.py`](tools/h01/stimulus.py), `firmware/common/stim_synth.c` |
| Independent event ground truth | same document |
| Power measurement and calibration procedure | [`docs/POWER_MEASUREMENT.md`](docs/POWER_MEASUREMENT.md) §2–5 |
| Complete-system energy accounting procedure | same, §1 and §6 (component checklist) |
| Pre-trigger information study (buffer / analog trace / none) | [`docs/PRETRIGGER_AND_SOD.md`](docs/PRETRIGGER_AND_SOD.md) Part 1 |
| Send-on-delta as a separate option (identity, payload, timestamp, reconstruction, latency, loss, resync) | same, Part 2; [`tools/h01/sod.py`](tools/h01/sod.py) |
| Detection and latency metrics; quality-before-energy criteria | [`docs/METRICS_AND_CRITERIA.md`](docs/METRICS_AND_CRITERIA.md) |
| Raw data schema | [`data-schema/`](data-schema/SCHEMA.md) |
| Experimental preregistration template | [`preregistration/PREREGISTRATION_TEMPLATE.md`](preregistration/PREREGISTRATION_TEMPLATE.md) |
| Reproduction instructions | [`docs/REPRODUCTION.md`](docs/REPRODUCTION.md) |
| Analysis tools and tests | [`tools/`](tools/README.md), [`tests/`](tests/test_tools.py) |

## Three kinds of evidence, kept apart

| Folder | Kind | May be cited as |
| --- | --- | --- |
| [`estimates/`](estimates/ESTIMATES.md) | **Datasheet estimate**: typical vendor values + stated assumptions → predicted average current per arm | a prior; never as a property of hardware |
| [`simulation/`](simulation/README.md) | **Simulation**: ngspice with idealized behavioral models; discrete-time behavioral models; analytic tolerance analysis | intended circuit behaviour under stated assumptions |
| [`measurements/`](measurements/README.md) | **Hardware measurement** | nothing yet: the folder is empty |

## What the pre-build work found (simulation and estimates only)

* The simulated arm-C front end rejects +200 mV pulses up to 15 ms, wakes ≈ 23 ms after the onset of
  longer ones, and — by design of an un-protected 10 s baseline — misses a +100 mV event that rises
  over 10 s. The digital arms use the same baseline by rule, so this loss is matched; the very-slow
  class exists to expose it.
* Simulation caught a design error before any hardware: returning the AC-coupling resistor to the
  threshold ladder made the effective baseline time constant ≈ 0.9 s instead of 10 s. Fixed.
* Behavioral models of the analog and digital rules agree on 93.5–100 % of event decisions at base
  noise. Under doubled noise with base-tuned thresholds, raw threshold crossings (what wakes a
  limit-event digital design) rise from hundreds to tens of thousands per hour while persistence
  wakes stay near 100 per hour; 128 Hz sampling breaks the digital persistence rule.
* Untrimmed comparator offsets move the analog threshold by up to about ±23 mV around a 60 mV
  design value; thresholds must be set by measurement and the digital arms matched to the
  measured trip level.
* The datasheet estimate puts the shared floor (photodiode, buffer, MCU idle) near 2.8 µA. With an
  assumed 15 nC per isolated SAADC conversion it predicts arm C 33–82 % below the cheaper digital
  variant at 128–1024 Hz (60 events/h, base noise), but the prediction flips to a slight loss if a
  conversion costs only 1–2 nC and 128 Hz sampling survives the quality gate. No datasheet gives that charge; it is the first thing the bench must measure (step K2).

## Known limitations and open risks

* **Unverified specifications:** charge per isolated SAADC conversion; EasyDMA current between
  samples; wake and clock start-up charges; radio exchange timing; nRF52840 pin leakage; the DK's
  overhead on the measured rail; the LPCOMP System-ON figure (forum, not datasheet); TLV7032 per-channel
  current; Joulescope accuracy table. Each has a characterization step.
* **Not executed:** no vendor-model SPICE simulation (vendor models could not be downloaded here);
  no firmware run; no pin map checked against a board.
* **Instrument adequacy:** the PPK2's stated accuracy (±10 %, ±2 % offset) is too coarse for the
  primary claim without calibration; the protocol says when to report "not resolvable".
* **Development-kit floor** dilutes relative savings; a custom module board is the obvious revision 2.
* **Single channel:** the two-sensor coincidence detector G1A favoured is deferred (H01-X2).
* **Scope:** one sensor type, one MCU family, one event model. A result says nothing about other
  substrates, data centres, or the reservoir architecture.

## Provenance

Designed with AI assistance (Claude, Anthropic) at the maintainer's request, 2026-12-08, from the
G1A findings. Datasheet values were looked up online on that date where stated; everything else is
marked as an assumption. The maintainer and human builders are responsible for review, construction
and any claim made from results. Apache-2.0, as the rest of the repository.
