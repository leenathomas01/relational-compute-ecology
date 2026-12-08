# H01 preregistration — TEMPLATE (not yet filled, not frozen)

Copy this file to `PREREGISTRATION.md`, fill every `<…>`, and commit it **before any
evaluation-split run**. Record the commit hash in every evaluation manifest. Characterization and
tuning runs may precede the freeze; their outcomes are reported, and nothing tuned after the freeze
may be used.

## 0. Identity

* Commit of this preregistration: `<hash>` — date `<UTC>` — authors/operators `<names>`
* Hardware revision and serials: node DK `<>`, S-board `<>`, C-board `<>`, fixture DK `<>`
* Instrument chain: `<model, serial, firmware>`; second instrument for M4: `<>`
* Firmware: nrfx revision `<>`, toolchain `<>`, image names and SHA-256 for every configuration `<table>`

## 1. Question and hypotheses

Question: does a physically implemented selective sensor front end (arm C) reduce complete
measured node energy at equivalent detection quality, compared with the most energy-efficient
event-driven digital implementation (arm B) that passes the same quality gate?

* H-E (primary): R = E_C / E_B < 0.80 in condition `base` (upper 95 % bound).
* H-E′ (secondary, per condition): same for `noise_x2`, `noise_bursts`, `drift`, `rare`, `idle`.
* H-PT: pre-trigger information retained vs energy for ring / trace / none (descriptive, §7).
* H-SOD: SOD lowers complete node energy vs periodic transmission at matched reconstruction RMSE,
  including loss and retransmission, with honest uncertainty flags (§8).
* Stated prior (not evidence): `../estimates/ESTIMATES.md`, generated from commit `<>`.

## 2. Characterization results that fix the design (filled before the freeze)

| Item | Measured value | Step |
| --- | --- | --- |
| DK floor (flash DPD on/off) | `<>` µA | K0 |
| C-board static current; comparator-1 trip/release; τ_p; τ_b | `<>` | K1 |
| Trace pin-leakage offset (decides buffered vs direct traces) | `<>` mV | K1 |
| Charge per isolated SAADC conversion at 128/256/512/1024 Hz | `<>` nC | K2 |
| EasyDMA extra current between samples | `<>` µA | K3 |
| Wake overhead, per-sample and feature CPU time | `<>` | K4 |
| LPCOMP System-ON adder (adds a B variant if < 1 µA) | `<>` µA | K5 |
| Charge per ACKed packet, per retry | `<>` µC | K6 |
| Meter calibration and achieved difference uncertainty | `<>` µA (target ≤ `<>`) | M1–M4 |
| σ_S calibration and noise_white_gain | `<>` | S2 |

## 3. Configurations (frozen)

| Arm | Image | Tuned parameters (from tuning split) | Settings tried |
| --- | --- | --- | --- |
| A | `<>` | `<>` | `<>` |
| B (chosen: lowest energy passing the gate) | `<>` | f_s `<>`, variant `<lp/ring/protected>` | `<all, with gate results>` |
| C | `<ARM_C hist=…>` | Δ trim `<>` mV, J3 `<on/off>` | `<>` |
| Pre-trigger variants | `<>` | | |
| SOD / periodic | `<>` | δ `<>`; periodic rates `<>` | |

Tuning budget: ≤ 12 settings per arm on seeds `<range>`; selection rule as in
`../docs/METRICS_AND_CRITERIA.md`.

## 4. Conditions, seeds, sample size, order

* Conditions: `<list>`; evaluation seeds `<list>` (disjoint from tuning `<range>`).
* Number of seeds per condition `<n>` from pilot log-ratio SD `<>` for 80 % power at R = 0.80; min 10.
* Order: Latin square `<table>` rotated per seed; one power cycle per run.
* Loss injection for runs with radio: `<0/6/60>` deaf windows per hour.

## 5. Outcomes

Primary: R (complete node energy per hour, C vs chosen B) in `base`. Secondary: R per condition;
R vs arm A; absolute µA differences; energy per timely detection; component ledger with closure
residual; all quality metrics.

## 6. Quality gate and decision rules

Copy and freeze the values of `../docs/METRICS_AND_CRITERIA.md` (Q1–Q9, verdict table), with any
changes justified here: `<>`.

* Minimum practically useful energy improvement: `<20 %>`.
* Non-inferiority margins: `<>`. Reference-ceiling margin: `<0.10>`.
* If both arms fail the gate in a condition: "quality not achieved — energy not interpreted".

## 7. Pre-trigger analysis plan

Per history type: baseline error, amplitude error, onset error, slow/fast accuracy, precursor AUC,
fraction unknown, energy. Descriptive with bootstrap intervals; no single winner is declared.

## 8. Send-on-delta analysis plan

δ values `<>`; matched-RMSE periodic rates `<>`; metrics per `../docs/PRETRIGGER_AND_SOD.md`;
decision: SOD saves energy iff `<criterion>`.

## 9. Exclusions, voids, stopping

* Void run conditions: meter gaps > 0.1 %, fixture underrun, sync decode failure, calibration
  drift > 1 %, temperature excursion > `<>` °C, undelivered-event rate > `<>` %.
* Voided runs are repeated with the same seed; no outcome-based exclusion.
* Stopping: `<all planned seeds run | safety | instrument failure>`; no early stopping for efficacy.

## 10. Deviations

Any deviation after the freeze is recorded in `DEVIATIONS.md` with date, reason and the analyses it
affects, and is reported in the results.

## 11. Data and code availability

Raw run directories, manifests, calibration files and the frozen analysis code at commit `<>` are
published in this repository (Apache-2.0) or an archive linked here: `<>`.
