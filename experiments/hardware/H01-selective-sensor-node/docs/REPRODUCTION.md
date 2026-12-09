# Reproduction instructions (for a builder)

Nothing below has been carried out yet. Each step says what it produces and how to know it worked.
Budget roughly: two evenings to build, one week of characterization and pilot, then automated runs
(≈ 1–4 h each).

## 0. Prerequisites

* Two nRF52840 DKs, a power meter with synchronous logic inputs (tier 1: PPK2; see
  `POWER_MEASUREMENT.md` §2), a 5.5- or 6.5-digit DMM, an oscilloscope, soldering equipment, parts
  from `bom.csv`.
* PC with Python ≥ 3.11 (`pip install numpy scipy pytest`; `numba` optional), `arm-none-eabi-gcc`,
  `make`, Nordic's command-line tools for flashing, ngspice (optional, simulations).
* Read `SAFETY.md`.

## 1. Software

```bash
cd experiments/hardware/H01-selective-sensor-node
python -m pytest tests                       # 63 tests, synthetic data only
cd firmware/node && make matrix NRFX_DIR=... CMSIS_DIR=...
cd ../../simulation && python3 analyze_frontend.py   # after: cd netlists && ngspice -b *.cir
```

Expected: all tests pass; 25 node images build; simulations reproduce `simulation/results/*.md`.

## 2. Build the boards

1. S-board and C-board per `CIRCUITS.md` (perfboard is acceptable for a pilot; a PCB with guard rings
   for the confirmatory runs). Clean with isopropyl alcohol; dry fully.
2. Node DK: cut SB40 (P22 in series with the nRF domain), per Nordic's DK guide; confirm the
   configuration for your DK revision.
3. Fixture: LED driver, reference photodiode, enclosure and diffuser; mount both photodiodes
   symmetrically behind the diffuser.
4. Wire per `ARMS_AND_BLOCK_DIAGRAMS.md` (bench diagram) and `POWER_MEASUREMENT.md` §3. Label J1, J1b,
   J2, J3.

Check: with power off, resistance from node VDD to anything in the fixture domain is open circuit.

## 3. Calibration and characterization (no comparisons yet)

Follow [`BENCH_CHECKLIST.md`](BENCH_CHECKLIST.md) in order; it is the authoritative list of
mandatory and optional first measurements and of the gate before confirmatory testing.

1. Meter M0–M3 (`POWER_MEASUREMENT.md` §4); save `calib/meter_<date>.json` with `h01.calib`.
2. Optical S1 (LED transfer table) and S2 (noise gain); save `calib/led_cal.json`.
3. Node K0–K6. Fill the characterization table of the preregistration template.
4. Set the arm-C threshold by measurement (`CIRCUITS.md`, "Setting the threshold"); record trip and
   release levels; convert to ADC counts for the digital arms.
5. Offline reference benchmark runs (S recorded directly) for each condition.

Stop and fix the design if: the DK floor exceeds the PS figure by > 2 µA after the flash power-down;
trace pin leakage offsets exceed 2 mV (switch to buffered traces); M3 integration error > 3 % (use a
tier-2/3 instrument); the delivered-event check fails for > 2 % of events.

## 4. Tuning split

Generate schedules with tuning seeds; run each arm's candidate settings (≤ 12); score; choose B and
C configurations by the rule in `METRICS_AND_CRITERIA.md`. Record every setting tried.

## 5. Freeze

Fill and commit `preregistration/PREREGISTRATION.md`. Note the commit hash.

## 6. Evaluation runs (per seed block)

For each seed and condition, for each configuration in the Latin-square order:

```bash
python -m h01.stimulus make --condition base --seed 2001 --deaf-per-hour 6 --out runs/R0101
python -m h01.stimulus header --schedule runs/R0101/schedule.json --calibration calib/led_cal.json \
       --out firmware/fixture/src/schedule_gen.h
(cd firmware/fixture && make) ; flash fixture
flash the node image for this configuration; unplug the node debugger
power-cycle the node from the meter; start meter recording (source 3.000 V, logic inputs on)
start fixture log capture (UART at 1 Mbaud to fixture.bin); reset fixture (starts the stimulus)
wait for the schedule duration + 30 s; stop the meter; stop the fixture log
attach the debugger; dump h01_runlog (tools/h01/readout.py docstring); export the meter trace
write manifest.json; hash the raw files; close the run
```

Then `h01.fixture_log`, `h01.readout`, alignment, scoring and energy with the frozen code.

## 7. Report

Report every run (valid and void), the characterization table, the gate results, the energy
verdicts per condition with intervals, the component ledger with closure residuals, the pre-trigger
trade-off table and the SOD results, separated from `estimates/` and `simulation/` material. A
negative or inconclusive result is a result.
