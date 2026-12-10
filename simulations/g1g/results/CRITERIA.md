# G1G — preregistered criteria (mechanical verdicts)

## A — ground truth

* **A-1 met.** ladder exact discretization vs RK4 4.23e-09; superposition 1.33e-15.
* **A-2 met.** the unloaded ladder's co-located response divided by the half-order integration weights at n = 10, 100, 300, 500, 800: [0.9838, 0.9956, 0.9944, 0.9927, 0.9762].
* **A-3 met.** line delay recovered within one sample in 10/10; resonator peak within 0.05% of f₀.
* **A-4 met.** a sensor's loading changes the ladder's response by 70%; restoration times (samples) {'ladder': 2156, 'line': 370, 'resonator': 359}; borrowing at the design drive: DELAY drive power 0.0251, impairment 0.50; FRAC drive power 3.88, impairment 0.35; BAND drive power 0.00219, impairment 0.45.
* **A-5.** internal realizations of the half-order integration: {'INT_FIR': 0.0, 'INT_OPT': 0.0, 'INT_ROM': 0.01760457131432957}.

## B — does incorporation provide independent utility? (30 worlds per task; medians)

| task | method | NRMSE | floor | int ops | int storage | drive power | impairment | cal samples | ports | constructed | comm | latency |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DELAY | INT_OPT | 0.000 | ✓ | 2 | 400 | 0 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| DELAY | INT_ROM | 0.085 | ✓ | 4 | 102 | 0 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| DELAY | INT_ANALOG | 0.041 | ✓ | 8 | 37 | 0.025 | 0.00 | 1024 | 2 | 370 | 0 | 0 |
| DELAY | EXT_FIXED | 0.449 | ✗ | 20 | 49 | 0.025 | 0.50 | 0 | 2 | 0 | 0 | 0 |
| DELAY | EXT_CAL | 0.046 | ✓ | 20 | 50 | 0.025 | 0.50 | 1024 | 2 | 0 | 0 | 0 |
| DELAY | EXT_SELECT | 0.045 | ✓ | 20 | 48 | 0.025 | 0.50 | 1023 | 6 | 0 | 0 | 0 |
| DELAY | OFFLOAD | 0.020 | ✓ | 2 | 0 | 0 | 0.00 | 0 | 0 | 0 | 2 | 0 |
| DELAY | OFFLOAD_RELAXED | 0.020 | ✓ | 2 | 0 | 0 | 0.00 | 0 | 0 | 0 | 2 | 0 |
| FRAC | INT_OPT | 0.000 | ✓ | 512 | 512 | 0 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| FRAC | INT_ROM | 0.018 | ✓ | 16 | 8 | 0 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| FRAC | INT_ANALOG | 0.054 | ✓ | 10 | 7 | 3.88 | 0.00 | 1024 | 2 | 120 | 0 | 0 |
| FRAC | EXT_FIXED | 0.258 | ✗ | 22 | 19 | 3.88 | 0.39 | 0 | 2 | 0 | 0 | 0 |
| FRAC | EXT_CAL | 0.053 | ✓ | 10 | 7 | 3.88 | 0.39 | 1024 | 2 | 0 | 0 | 0 |
| FRAC | EXT_SELECT | 0.058 | ✓ | 8 | 6 | 3.88 | 0.38 | 1023 | 6 | 0 | 0 | 0 |
| FRAC | OFFLOAD | 1.608 | ✗ | 2 | 0 | 0 | 0.00 | 0 | 0 | 0 | 2 | 20 |
| FRAC | OFFLOAD_RELAXED | 0.014 | ✓ | 2 | 0 | 0 | 0.00 | 0 | 0 | 0 | 2 | 0 |
| BAND | INT_OPT | 0.000 | ✓ | 5 | 2 | 0 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| BAND | INT_ROM | 0.000 | ✓ | 5 | 2 | 0 | 0.00 | 0 | 0 | 0 | 0 | 0 |
| BAND | INT_ANALOG | 0.105 | ✗ | 68 | 67 | 0.00219 | 0.00 | 1024 | 2 | 3 | 0 | 0 |
| BAND | EXT_FIXED | 0.463 | ✗ | 20 | 19 | 0.00219 | 0.54 | 0 | 2 | 0 | 0 | 0 |
| BAND | EXT_CAL | 0.175 | ✗ | 68 | 67 | 0.00219 | 0.54 | 1024 | 2 | 0 | 0 | 0 |
| BAND | EXT_SELECT | 0.167 | ✗ | 68 | 67 | 0.00219 | 0.54 | 1023 | 6 | 0 | 0 | 0 |
| BAND | OFFLOAD | 0.707 | ✗ | 2 | 0 | 0 | 0.00 | 0 | 0 | 0 | 2 | 20 |
| BAND | OFFLOAD_RELAXED | 0.037 | ✓ | 2 | 0 | 0 | 0.00 | 0 | 0 | 0 | 2 | 0 |

* **B-1 met (borrowing dominates every internal implementation that meets the floor, in internal ops and storage).** DELAY: internal meeting ['INT_OPT', 'INT_ROM'], external meeting ['EXT_CAL', 'EXT_SELECT'], dominates {'EXT_CAL': False, 'EXT_SELECT': False}, trade-off vs {'EXT_CAL': ['INT_OPT', 'INT_ROM'], 'EXT_SELECT': ['INT_OPT', 'INT_ROM']}; FRAC: internal meeting ['INT_OPT', 'INT_ROM'], external meeting ['EXT_CAL', 'EXT_SELECT'], dominates {'EXT_CAL': True, 'EXT_SELECT': True}, trade-off vs {'EXT_CAL': [], 'EXT_SELECT': []}; BAND: internal meeting ['INT_OPT', 'INT_ROM'], external meeting [], dominates {}, trade-off vs {}.
* **B-2 met (negative control: borrowing a resonator for a biquad).** INT_OPT NRMSE 0.000 with 5 internal ops, EXT_CAL NRMSE 0.175 with 68 internal ops, EXT_SELECT NRMSE 0.167 with 68 internal ops.
* **B-3 (physics vs existence).** an internally constructed copy of the same physics: DELAY floor True, 8 ops, 37 storage, 370 constructed elements; FRAC floor True, 10 ops, 7 storage, 120 constructed elements; BAND floor False, 68 ops, 67 storage, 3 constructed elements.
* **B-4 met (a datasheet decoder is not enough).** EXT_FIXED NRMSE DELAY 0.449, FRAC 0.258, BAND 0.463.
* **B-5 (ordinary offloading).** DELAY: floor True, deadline True, floor with relaxed deadline True; FRAC: floor False, deadline False, floor with relaxed deadline True; BAND: floor False, deadline False, floor with relaxed deadline True.
* calibrated borrowing minus the reduced-order internal implementation (NRMSE): DELAY -0.039 [-0.042, -0.036] (n=30); FRAC +0.035 [+0.024, +0.047] (n=30); BAND +0.175 [+0.159, +0.188] (n=30).

## C — coupling, identification and release (20 worlds)

* **C-1 (calibration budget, median NRMSE at 64/256/1024/4096 samples).** DELAY: FIXED 0.352, SYSID 0.057/0.045/0.044/0.044 (floor at 64), REVPRIOR 0.073/0.066/0.078/0.078 (floor at None), LIBRARY 0.155/0.155/0.155/0.155 (floor at None); FRAC: FIXED 0.280, SYSID 0.077/0.101/0.063/0.048 (floor at 1024), REVPRIOR 0.127/0.103/0.105/0.103 (floor at None), LIBRARY 0.130/0.130/0.130/0.130 (floor at None).
* **C-2 met (drift; verification by sparse stored samples).** CAL_ONCE: overall 0.342, last quarter 0.475, recalibrations 0, calibration samples 1024, verification 0 ops/sample + 0 stored; VERIFY_RECAL: overall 0.096, last quarter 0.076, recalibrations 7, calibration samples 8192, verification 0.0117 ops/sample + 41 stored; VERIFY_FALLBACK: overall 0.084, last quarter 0.000, recalibrations 0, calibration samples 1024, verification 0.00146 ops/sample + 41 stored; VERIFY_REVPRIOR: overall 0.128, last quarter 0.141, recalibrations 14, calibration samples 15360, verification 0.0117 ops/sample + 41 stored; first alarm minus first window above the floor (negative = early warning): -8192.0 samples.
* **C-3 met (loss of access 20 %: a safe fallback costs the storage saving).** NONE 0.471 (storage 46); COLD 0.181 (storage 400); WARM 0.050 (storage 446); INTERNAL 0.000 (storage 400).
* **C-4 (switching lines).** SWITCH_COLD 0.442, SWITCH_PREDRIVE 0.092 (NRMSE over 2048 samples after the switch).
* **C-5 (sensor loading g_s).** FIXED@0.0 0.137, FIXED@0.1 0.277, FIXED@0.3 0.522, CAL@0.0 0.030, CAL@0.1 0.079, CAL@0.3 0.044.
* **C-6 (release of the ladder).** the occupied node returns within 1 % of its in-use excursion after 2486 samples (slowest-mode estimate 2322); residual impairment after release 0.09.

## D — contention and environmental burden (20 worlds)

* **D-1 (task error vs impairment of the primary function, design impairment 0.1 → 4).** DELAY: 0.1: 0.066/0.10, 0.25: 0.055/0.25, 0.5: 0.046/0.50, 1.0: 0.039/1.00, 2.0: 0.034/2.00, 4.0: 0.031/4.00 → feasible within the admissible limit at [0.1, 0.25, 0.5, 1.0]; FRAC: 0.1: 0.087/0.08, 0.25: 0.058/0.19, 0.5: 0.068/0.39, 1.0: 0.060/0.78, 2.0: 0.058/1.56, 4.0: 0.060/3.12 → feasible within the admissible limit at [0.5, 1.0]; BAND: 0.1: 0.335/0.11, 0.25: 0.232/0.27, 0.5: 0.188/0.55, 1.0: 0.161/1.09, 2.0: 0.154/2.18, 4.0: 0.152/4.36 → feasible within the admissible limit at []. **met**: the resonator needs impairment ≥ 1 to meet the floor.
* **saturation (ladder actuator limited to 3× the design drive s.d.).** design 0.5: NRMSE 0.070, clipped 0.002, design 1.0: NRMSE 0.135, clipped 0.134, design 2.0: NRMSE 0.220, clipped 0.456, design 4.0: NRMSE 0.254, clipped 0.707.
* **D-2 met (sharing one line among M users).** M=2 SIMULTANEOUS: NRMSE 1.000, impairment 1.00, users at floor 0, internal storage 90; M=2 SPLIT_POWER: NRMSE 1.000, impairment 0.50, users at floor 0, internal storage 92; M=2 SCHEDULED_COLD: NRMSE 0.445, impairment 0.50, users at floor 0, internal storage 890; M=2 SCHEDULED_WARM: NRMSE 0.081, impairment 0.50, users at floor 2, internal storage 890; M=2 ALLOCATED: NRMSE 0.023, impairment 0.50, users at floor 2, internal storage 445; M=2 INTERNAL: NRMSE 0.000, impairment 0.00, users at floor 2, internal storage 800; M=4 SIMULTANEOUS: NRMSE 1.733, impairment 2.00, users at floor 0, internal storage 180; M=4 SPLIT_POWER: NRMSE 1.730, impairment 0.50, users at floor 0, internal storage 224; M=4 SCHEDULED_COLD: NRMSE 0.443, impairment 0.50, users at floor 0, internal storage 1780; M=4 SCHEDULED_WARM: NRMSE 0.059, impairment 0.50, users at floor 4, internal storage 1780; M=4 ALLOCATED: NRMSE 0.012, impairment 0.50, users at floor 4, internal storage 1245; M=4 INTERNAL: NRMSE 0.000, impairment 0.00, users at floor 4, internal storage 1600.
* **D-3 (access windows φ).** 1.0:COLD: NRMSE 0.048, storage 45, borrowed 1.00; 1.0:WARM: NRMSE 0.048, storage 445, borrowed 1.00; 0.5:COLD: NRMSE 0.310, storage 445, borrowed 0.45; 0.5:WARM: NRMSE 0.052, storage 445, borrowed 0.45; 0.25:COLD: NRMSE 0.309, storage 445, borrowed 0.23; 0.25:WARM: NRMSE 0.036, storage 445, borrowed 0.23.
* **D-4 (no uncounted burden).** share of B worlds where calibrated borrowing exceeded the admissible impairment: DELAY 0.00, FRAC 0.00, BAND 0.00.

## E — when should the system borrow? (36 cells × 200 scenarios; mean cost relative to never borrowing)

* **E-1 (executions to amortize one calibration).** memory_dear: 3.8; balanced: 485.6; actuation_dear: never (borrowing costs more per execution).
* **E-2.** memory_dear: NEVER 1.000, ALWAYS 2.130, FIXED 4.416, THRESHOLD 1.784, COSTAWARE 0.907, ADAPTIVE 1.086, ORACLE 0.767; best deployable per cell {'NEVER': 6, 'ALWAYS': 3, 'FIXED': 0, 'THRESHOLD': 0, 'COSTAWARE': 3, 'ADAPTIVE': 0}; never borrowing is best in 6/12 cells; balanced: NEVER 1.000, ALWAYS 14.206, FIXED 4.988, THRESHOLD 9.967, COSTAWARE 1.000, ADAPTIVE 2.167, ORACLE 0.997; best deployable per cell {'NEVER': 12, 'ALWAYS': 0, 'FIXED': 0, 'THRESHOLD': 0, 'COSTAWARE': 0, 'ADAPTIVE': 0}; never borrowing is best in 12/12 cells; actuation_dear: NEVER 1.000, ALWAYS 16.586, FIXED 6.137, THRESHOLD 11.931, COSTAWARE 1.000, ADAPTIVE 2.259, ORACLE 1.000; best deployable per cell {'NEVER': 12, 'ALWAYS': 0, 'FIXED': 0, 'THRESHOLD': 0, 'COSTAWARE': 0, 'ADAPTIVE': 0}; never borrowing is best in 12/12 cells.

## F — full accounting and feasibility

System boundary: the computing system plus the borrowed structure's ports; the structure's primary function is outside the computer but inside the accounting (impairment). Perspectives: *marginal* (the structure exists; its construction is sunk) and *total* (its components are charged like held values, shared over its users).

* **Break-even, delay task (per output sample; one-off costs over U samples of use).** Borrowing the line beats the internal buffer iff p_mem·350 > p_op·18 + (p_act + p_obs)·1 + p_imp·0.50 + [(p_act + p_obs)·1488 + p_op·3.8e+06 + p_port·2]/U (+ p_mem·370/users under the total perspective).
* **Price-space shares (4000 log-uniform price vectors; methods meeting floor, deadline and admissible impairment; U = 100 records).** DELAY marginal: INT_OPT 19%, INT_ROM 58%, INT_ANALOG 0%, EXT_CAL 1%, EXT_SELECT 22%, OFFLOAD 0%; DELAY total: INT_OPT 19%, INT_ROM 81%, INT_ANALOG 0%, EXT_CAL 0%, EXT_SELECT 0%, OFFLOAD 0%; FRAC marginal: INT_OPT 0%, INT_ROM 71%, INT_ANALOG 11%, EXT_CAL 0%, EXT_SELECT 18%; FRAC total: INT_OPT 0%, INT_ROM 86%, INT_ANALOG 11%, EXT_CAL 0%, EXT_SELECT 3%.

## Recommendation (preregistered rule)

* B-1 met: calibrated borrowing uses fewer internal operations and less storage than every internal implementation meeting the floor in ['FRAC']; counting actuation, observation, impairment and calibration, it is the cheapest eligible method in DELAY 23%, FRAC 19% of sampled price space (marginal perspective) and DELAY 0%, FRAC 3% (total perspective).
* Recommend internal computation (reduced-order where it meets the floor) by default; borrow an existing structure only in the price regions where it wins (stored values expensive relative to actuation, observation and impairment), with exclusive, long-lived access, verification and an affordable fallback.
