# Detection metrics, quality gates and decision criteria (proposed values)

All thresholds below are **proposals** to be reviewed and frozen in the preregistration before any
evaluation-split run. Scoring code: `tools/h01/score.py`.

## Scoring rules

* A DET rising edge in [onset − 50 ms, end + LATE] of a must-detect event detects it
  (LATE = 1 s for strong/nominal/weak, 0.3 s for burst members, 2 s slow, 4 s very slow). The first such
  edge gives the latency; later edges in the same window are **duplicates** (costed, reported).
* A DET edge in [onset − 50 ms, end + 0.5 s] of a nuisance pulse is a **nuisance acceptance**.
* Any other DET edge is a **false alarm**.
* **Timely** = latency ≤ 100 ms (fast classes, from onset) or ≤ 1 s after the commanded signal
  reaches half amplitude (slow classes).
* Events not delivered (reference-sensor check failed) are excluded for every arm of that schedule.

## Metrics reported for every run

Recall and timely recall per class with Wilson 95 % intervals; latency median, p95 and maximum;
false alarms/h with Poisson interval; nuisance acceptance; duplicates/h; characterization errors
(baseline, amplitude, onset, slow/fast, precursor AUC); and the energy quantities of
`POWER_MEASUREMENT.md` §6.

## Reference ceiling (absolute-quality anchor)

To avoid declaring success because two arms are equally poor, a **reference ceiling** run is made
per condition: S is recorded directly at ≥ 8 kHz by a bench DAQ (characterization only), and an
offline detector with access to the whole record (matched filter per class, threshold set for the
same false-alarm rate) is scored with the same rules. Its recall is the best achievable with this
sensor and noise; it is not an arm and its energy is irrelevant.

## Quality gate (all must hold on the evaluation split before energy is interpreted)

| ID | Criterion (base condition unless stated) |
| --- | --- |
| Q1 | Strong: recall ≥ 0.98 and Wilson lower bound ≥ 0.90 (pooled over seeds); timely recall ≥ 0.95 |
| Q2 | Nominal: recall ≥ 0.90 (lower bound ≥ 0.80); timely recall ≥ 0.85 |
| Q3 | Slow: recall ≥ 0.90 |
| Q4 | Nuisance acceptance ≤ 0.05 |
| Q5 | False alarms ≤ 2 /h (upper bound ≤ 4 /h) |
| Q6 | Fast-class latency p95 ≤ 100 ms |
| Q7 | Non-inferiority of C to the chosen B per class (strong, nominal, slow, bursts): Δ recall ≥ −0.03 with lower bound ≥ −0.05; Δ false alarms ≤ +1 /h |
| Q8 | Absolute anchor: nominal recall ≥ reference ceiling − 0.10 for every arm compared |
| Q9 | Weak and very-slow classes: no floor, but recall, its interval and the ceiling are reported; a design is not "equivalent" if it beats the other only by detecting more weak events at a higher false-alarm rate |

Under `noise_x2`, `noise_bursts` and `drift` the thresholds stay at the base tuning (deployment
shift is part of the test, as in G1A). Gates Q1–Q8 are evaluated per condition; a condition in
which **both** arms fail is reported as "quality not achieved — energy not interpreted", never as a tie.

## Energy criteria (only for configurations passing the gate)

Let R = E_C / E_B (complete node energy per hour, chosen C configuration vs chosen B
configuration), estimated per schedule seed and summarized as the mean of paired log-ratios with a
95 % bootstrap interval over seeds.

| Verdict | Condition |
| --- | --- |
| C reduces complete energy | upper bound of R < 0.80 (≥ 20 % saving, the minimum practically useful effect) |
| No practically useful difference | interval of R entirely inside [0.80, 1.25] |
| C increases complete energy | lower bound of R > 1.0 |
| Inconclusive | otherwise, or if the instrument chain misses the uncertainty target |

Reported alongside, always: absolute difference in µA, the shared floor in µA, R against arm A,
and the same verdicts per condition (no averaging across conditions). A saving that exists only
in `idle`/`rare` or only at base noise is reported as exactly that.

## Statistics and design

* Unit of replication: an independent schedule (seed). Within a seed every configuration runs once,
  order counterbalanced (Latin square over the configurations, rotated per seed). Repeated time
  points are not independent trials.
* Pilot: 3 seeds × all configurations × `base` and `noise_x2` (≈ 15–20 h of runs); pilot variance of
  log-ratios sets the confirmatory number of seeds for 80 % power at the 20 % effect, minimum 10.
* Tuning: on the tuning split only, ≤ 12 settings per arm (sample rate, block length, Δ trim within
  ± 1 σ of the measured trip level, refractory), selected by the lowest energy among settings that
  pass the gate. The same budget for every arm. All tried settings are reported.
* Exclusions: void runs (instrument gaps, fixture underruns, calibration drift) are listed with the
  reason and repeated with the same seed; no run is excluded for its outcome.
* Bench temperature is logged; a session whose temperature moves by > 3 °C is flagged.
