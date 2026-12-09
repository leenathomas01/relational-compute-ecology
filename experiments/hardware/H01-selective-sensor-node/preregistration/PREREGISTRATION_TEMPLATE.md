# H01 preregistration — TEMPLATE (not yet filled, not frozen)

Copy this file to `PREREGISTRATION.md`, fill every `<…>`, and commit it **before any
evaluation-split run**. Record the commit hash in every evaluation manifest. Characterization and
tuning runs may precede the freeze; their outcomes are reported, and nothing tuned after the freeze
may be used. Do not freeze until every mandatory item of `../docs/BENCH_CHECKLIST.md` has passed.
(Template revised by the pre-construction audit of 2026-12-09; original in commit `c050439`.)

## 0. Identity

* Commit of this preregistration: `<hash>` — date `<UTC>` — authors/operators `<names>`
* Hardware revision and serials: node DK `<>`, S-board `<>`, C-board `<>`, fixture DK `<>`
* Instrument chain: `<model, serial, firmware>`; second instrument for M4: `<>`
* Firmware: nrfx revision `<>`, toolchain `<>`, image names and SHA-256 for every configuration `<table>`
* Analysis code commit (score.py, stats.py, align.py, energy.py, sod.py): `<hash>`; test suite passing: `<yes, n tests>`

## 1. Questions and hypotheses

* **RQ1 (implementation):** for the matched detection rule, R₁ = E(C-matched) / E(B-matched).
* **RQ2 (system):** for the best configurations within the prospective budgets, R₂ = E(C-best) / E(B-best).
* H-E1 / H-E2 (primary per question): verdict "C practically lower" (upper 95 % bound < 0.80) in `base`.
* Secondary: the same per condition (`noise_x2`, `noise_bursts`, `drift`, `rare`, `idle`); R vs arm A.
* H-I (information): per configuration, pass/fail on each of I1–I5; energy–information frontier.
* H-PT: pre-trigger history trade-off (ring / analog trace / none), descriptive.
* H-SOD: SOD vs periodic at matched reconstruction RMSE, loss included, honest uncertainty flags.
* Stated prior (not evidence): `../estimates/ESTIMATES.md`, generated from commit `<>`.

## 2. Characterization results that fix the design (filled before the freeze)

| Item | Measured value | Step |
| --- | --- | --- |
| Meter: residuals, pulse-charge errors, M3 result, achieved difference uncertainty | `<>` (target ≤ `<>` µA) | M0–M3 |
| Supply path and pin map validated | `<yes / notes>` | checklist §2 |
| DK floor (flash DPD on/off; clock marker on/off) | `<>` µA | K0 |
| Charge per isolated SAADC conversion at 128/256/512/1024 Hz | `<>` nC | K2 |
| C-board static current; trip/release levels; τ_p; τ_b; DC/DC effect | `<>` | K1 |
| Trace pin-leakage offset (decides buffered vs direct traces) | `<>` mV | K1 |
| Wake overhead, per-sample and feature CPU time | `<>` | K4 |
| EasyDMA extra current between samples; RAM retention | `<>` µA | K3 |
| Detector timing: latency, persistence boundary, burst re-arm | `<>` | checklist §8 |
| LPCOMP: System-ON cost, UP→wake latency, trip vs REFSEL (no inclusion threshold: decided in tuning) | `<>` | K5 |
| Charge per ACKed packet, per retry; one-way latency via clock marker | `<>` | K6 |
| σ_S calibration and noise_white_gain; LED table | `<>` | S1–S2 |

## 3. Configurations (frozen)

| Role | Image | Tuned parameters | Settings tried (with gate results) |
| --- | --- | --- | --- |
| A (reference) | `<>` | `<>` | `<>` |
| B-matched (RQ1; baseline SD ≤ 0.06σ: B-LP at 16 Hz or B-ring) | `<>` | f_s `<>`, baseline rate `<>` | `<>` |
| C-matched (RQ1) | `<ARM_C hist=…>` | Δ trim `<>` mV, J3 `<>` | `<>` |
| B-best (RQ2, from the digital menu) | `<>` | `<>` | `<all ≤ 12>` |
| C-best (RQ2, from the mixed-signal menu) | `<>` | `<>` | `<all ≤ 12>` |
| Pre-trigger variants | `<>` | | |
| SOD / periodic | `<>` | δ `<>`; periodic rates `<>` | |

Budgets: exactly the menus in `../docs/ARMS_AND_BLOCK_DIAGRAMS.md`, ≤ 12 settings per side, tuning
seeds `<range>`, selection = lowest measured energy among gate-passing settings.

## 4. Conditions, seeds, sample size, order

* Conditions: `<list>`; evaluation seeds `<list>` (disjoint from tuning `<range>`).
* Pilot: s (SD of per-schedule log R) = `<>`, upper 80 % bound `<>`; pilot R̂ = `<>`; r_plan = R̂
  moved halfway to 0.80 = `<>`.
* Schedules per condition: n = max(10, `stats.n_for_margin(s_upper, r_plan)`) = `<>` — sized so the
  **upper bound clears the 0.80 boundary** with 80 % power, not to detect R ≠ 1. If no finite or
  feasible n exists: stated reduced aim `<equivalence via n_for_equivalence | descriptive>`.
* Order: Latin square `<table>` rotated per seed; one power cycle per run.
* Loss injection for runs with radio: `<0/6/60>` deaf windows per hour.

## 5. Outcomes

Primary: R₁ and R₂ in `base`. Secondary: per condition; vs arm A; absolute µA differences; energy per
timely detection; component ledger with closure residual; detection metrics; information metrics.

## 6. Gates and decision rules

* Matching: one-to-one, primary policy "optimal", sensitivity "causal greedy" (`score.py`), windows,
  anchors and deadlines as in `../docs/METRICS_AND_CRITERIA.md` §1 — changes: `<none | …>`.
* Detection gate Q1–Q9 with schedule-clustered intervals — values frozen: `<copy or changes>`.
* Information gate I1–I5 (common-hit set, reference = arm A ring) — values frozen: `<copy or changes>`.
* Energy verdicts: the four mutually exclusive categories of §7 (margin `<20 %>`, log-symmetric
  boundaries 0.80 / 1.25).
* Non-inferiority margins `<>`; offline-reference-benchmark margin `<0.10>`.
* If both compared configurations fail the detection gate in a condition: "quality not achieved —
  energy not interpreted".

## 7. Pre-trigger analysis plan

Per history type: I1–I5 metrics with clustered intervals, fraction unknown, energy; plotted on the
energy–information frontier. Descriptive; no single winner is declared. Trace limitations are those
documented in `../docs/PRETRIGGER_AND_SOD.md`.

## 8. Send-on-delta analysis plan

δ values `<>`; matched-RMSE periodic rates `<>`; node clock mapped by clock marker + sync (never by
arrival fits); metrics per `../docs/PRETRIGGER_AND_SOD.md`; decision: SOD saves energy iff `<criterion>`.

## 9. Exclusions, voids, stopping

* Void run conditions: meter gaps > 0.1 %, fixture underrun, sync or clock-marker decode failure,
  calibration drift > 1 %, temperature excursion > `<>` °C, undelivered-event rate > `<>` %.
* Voided runs are repeated with the same seed; no outcome-based exclusion.
* Stopping: `<all planned seeds run | safety | instrument failure>`; no early stopping for efficacy.

## 10. Deviations

Any deviation after the freeze is recorded in `DEVIATIONS.md` with date, reason and the analyses it
affects, and is reported in the results.

## 11. Data and code availability

Raw run directories, manifests, calibration files and the frozen analysis code at commit `<>` are
published in this repository (Apache-2.0) or an archive linked here: `<>`.
