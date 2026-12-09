# H01 tools

Python ≥ 3.11 with NumPy and SciPy, plus a host C compiler (`cc`) for the modules that run the
firmware's own C code. Run from this directory as `python -m h01.<module>`.

| Module | Use |
| --- | --- |
| `h01.stimulus make` | Seeded schedule for a condition → `schedule.json` (ground truth) + `ground_truth_events.csv` |
| `h01.stimulus header` | Fixture firmware header (`firmware/fixture/src/schedule_gen.h`) from a schedule and the LED calibration |
| `h01.fixture_log` | Parse the fixture's binary UART log → sync, reference, received-packet and stimulus tables |
| `h01.align` | Pair meter-observed sync pulses with fixture sync frames (coded widths); node clock map from the hardware clock marker; one-way radio latency without arrival fitting |
| `h01.score` | One-to-one matching (primary "optimal", sensitivity "causal greedy"), recall, timely recall, recognition latency, false alarms, nuisance acceptance, duplicates, ambiguity; characterization (information) errors and summary |
| `h01.stats` | Mutually exclusive energy verdicts, boundary-targeted sample size, schedule-clustered intervals for proportions, paired differences and rates |
| `h01.energy` | Integrate the meter trace over the observation window, apply calibration, marker-based allocation |
| `h01.sod` | Decode packets; zero-order-hold reconstruction; loss, resynchronization, payload and latency metrics |
| `h01.calib` | Fit meter calibration from known loads; pulse-charge check |
| `h01.readout` | Decode the node's retained run log dumped by a debugger after the run |

The test suite (`../tests/`, `python -m pytest` from the experiment folder) uses synthetic data
generated inside the tests. Those numbers check code paths and are not H01 results.

Example (one run, after the hardware has produced its raw files):

```bash
python -m h01.stimulus make --condition base --seed 1001 --deaf-per-hour 6 --out runs/R0001
python -m h01.stimulus header --schedule runs/R0001/schedule.json \
       --calibration calib/led_cal.json --out ../firmware/fixture/src/schedule_gen.h
# ... build + flash fixture, flash node image, run, export meter trace, dump node run log ...
python -m h01.fixture_log runs/R0001/fixture.bin --out runs/R0001
python -m h01.readout runs/R0001/runlog.txt --out runs/R0001/runlog.json
python -m h01.energy runs/R0001/meter_trace.csv --t0 <aligned start> --t1 <aligned end> \
       --calib calib/meter_2026-xx-xx.json
```

A run-level pipeline script that chains alignment, scoring and energy per the preregistered
analysis plan is intentionally not provided yet: it should be written and frozen together with the
preregistration, after the characterization steps have fixed the file formats of the instruments
actually used.
