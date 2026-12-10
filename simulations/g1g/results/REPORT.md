# G1G — Environmental incorporation and borrowed physical computation: report

Preregistration: [`../PREREGISTRATION.md`](../PREREGISTRATION.md) (commit `5957ba1`, before any held-out run).
Mechanical verdicts: [`CRITERIA.md`](CRITERIA.md). Digital simulation. Actuation, observation, impairment and
calibration are modeled counts, and prices are illustrative. Nothing here establishes energy savings, hardware speed,
cost-free environmental computation or new physics. Preceded by the G1F non-finite audit (`d2c0051`), which found no
verdict change ([`../../g1f/results/ERRATUM_nonfinite.md`](../../g1f/results/ERRATUM_nonfinite.md)).

## Answer

Existing passive structures really do perform useful transformations. A transmission line delays; a thermal RC ladder
integrates to half order within 2 % from 10 to 500 samples. Borrowing them can cut a system's
*internal* storage or operations: the line replaces a 400-value buffer with about 50 values; the ladder replaces a
reduced-order filter of 16 operations and 8 values with 10 and 7. But the saving is narrow and mostly moves cost
outside the computer:
* Borrowing needs per-sample actuation and observation, a calibrated decoder (a datasheet decoder fails every task),
  calibration that takes hundreds of task executions to pay back at balanced prices, and verification against drift.
* It loads the structure (a sensor alone changes the ladder's response by 70 %), impairs its primary function, and
  leaves state that takes thousands of samples to release.
* As soon as access is intermittent or shared, a safe fallback needs the internal buffer back, and the storage saving
  is gone.
* Priced over 4000 sampled price vectors, borrowing is the cheapest eligible method in 23 % (delay) and 19 % (half-order
  integration) of price space when the structure is counted as free. It wins in 0 % and 3 % when the structure's own
  elements are counted.
* The resonator is a poor substitute for a 5-operation biquad: it cannot meet the floor within its admissible vibration
  budget at all.

The preregistered recommendation is internal computation (reduced order where it meets the floor) by default. Borrowing
is worth it only where stored values are expensive relative to actuation, observation and impairment, and where access
is exclusive, long-lived and verifiable.

## The six levels

| level | what G1G shows | where |
|---|---|---|
| 1 ordinary sensing | reading a structure's state loads it (sensor conductance changes the ladder's response by 70 %) | A-4, C-5 |
| 2 ordinary communication | offloading moves the work to another processor (2 values/sample each way); it meets the floor only where its 20-sample latency is hidden (delay task) | B-5 |
| 3 offloading to another processor | for the delay task it removes internal storage entirely but needs the same 400 values remotely | B-5, F |
| 4 passive physical transformation | exact: the line delays (within one sample), the unloaded ladder integrates to half order (ratio 0.98–1.00 at n = 10–500), the resonator is a bandpass at f₀ (0.05 %) | A-2, A-3 |
| 5 temporary incorporation | meets the floor for delay and half-order integration with a calibrated decoder; fails with the datasheet decoder; fails for the bandpass | B |
| 6 adaptive selection | choosing among three structures on a split calibration budget matches calibrating one; cost-aware selection is the only borrowing policy that never does worse than not borrowing | B, E |

## A — ground truth (all met)

The ladder's exact discretization agrees with RK4 to 4 × 10⁻⁹ and is linear to 10⁻¹⁵. Divided by the half-order
integration weights, its unloaded co-located response is 0.984, 0.996, 0.994, 0.993 and 0.976 at n = 10, 100, 300, 500
and 800: the structure performs the claimed transformation. The line's delay is recovered within one sample in 10/10
cases, and the resonator peaks within 0.05 % of f₀.

Passive is not free. At the design drive, the line uses half its admissible power budget, the ladder needs heat-flux
power 3.9 (impairing the occupied node at 0.35 of its band), and the resonator adds vibration at 0.45 of its limit.
Restoration takes 2156 samples (ladder), 370 (line) and 359 (resonator).

## B — does incorporation provide independent utility? (30 worlds per task; medians)

| | DELAY NRMSE · ops · storage | FRAC NRMSE · ops · storage | BAND NRMSE · ops · storage |
|---|---|---|---|
| INT_OPT (buffer / exact FIR / biquad) | 0 · 2 · 400 | 0 · 512 · 512 | 0 · 5 · 2 |
| INT_ROM (decimated / 8 exponentials / biquad) | 0.085 · 4 · 102 | 0.018 · 16 · 8 | 0 · 5 · 2 |
| INT_ANALOG (constructed copy; +370 / 120 / 3 elements) | 0.041 · 8 · 37 | 0.054 · 10 · 7 | 0.105 ✗ · 68 · 67 |
| EXT_FIXED (datasheet decoder) | 0.449 ✗ | 0.258 ✗ | 0.463 ✗ |
| EXT_CAL (1024 calibration samples) | 0.046 · 20 · 50 | 0.053 · 10 · 7 | 0.175 ✗ · 68 · 67 |
| EXT_SELECT (3 structures, same budget) | 0.045 · 20 · 48 | 0.058 · 8 · 6 | 0.167 ✗ |
| OFFLOAD (round trip 20) | 0.020 · 2 · 0 (+400 remote) | 1.608 ✗ (deadline) | 0.707 ✗ (deadline) |

Every borrowing row also carries one actuated and one observed sample per output, plus the impairment reported in A.

* **B-1 met, narrowly.** For the half-order integration, calibrated borrowing uses fewer internal operations (10 vs 16)
  and less storage (7 vs 8) than the best internal method that meets the floor — the eight-exponential realization.
  That internal method is 3× more accurate (0.018 vs 0.053). For the delay, borrowing is a trade, not a domination: 8×
  less storage (50 vs 400; 2× less than the decimated buffer), but 5–10× more operations.
* **B-2 met (negative control).** Borrowing a resonator for a bandpass misses the floor (0.175) and needs 68 internal
  operations against the biquad's 5.
* **B-3 (physics vs existence).** An internally constructed copy of the same physics achieves the same internal
  savings: delay 0.041 at 37 values, half-order integration 0.054 at 7 values. But it has to build 370 and 120 elements
  to do so. The external structure's advantage over the constructed copy is entirely that its elements already exist.
* **B-4 met.** A decoder designed on the datasheet fails every task (0.26–0.46), because real structures differ from
  nominal (length ±4 samples, coupling ±30 %, sensor loading). Calibration is not optional.
* **B-5.** Ordinary offloading meets the floor for the delay task with zero internal storage. It does so only because
  the remote side holds the 400 values and the latency hides inside the delay. It fails the deadline for the other two
  tasks.

## C — coupling, identification and release (20 worlds)

* **C-1.** Fresh identification reaches the floor with 64 calibration samples for the line and 1024 for the ladder. A
  revisable prior toward the datasheet decoder (weight of one record) and a library of 8 prior designs never meet the
  floor in 75 % of worlds (medians 0.07–0.16). Here a single strong prior pulled the decoder toward the wrong structure.
* **C-2 met (drift).** As the line's attenuation drifts to 0.6× and its length grows by 2 samples, a once-calibrated
  decoder ends at 0.475.
  * Verification needs a little storage: 41 sparse stored inputs, compared with the delayed outputs every 4096 samples.
    It raises an alarm before the error crosses the floor.
  * Verification plus recalibration ends at 0.076, but needs 7 recalibrations (8192 calibration samples).
  * Verification plus fallback to internal ends at 0 error, by giving up borrowing.
  * Revisable recalibration (ridge toward the previous decoder) lags the drift (0.141).
* **C-3 met (loss of access 20 %).** With no fallback the error is 0.471; a cold internal fallback, 0.181. Only a warm
  fallback — an internal 400-value buffer maintained all the time — meets the floor (0.050), and it then holds 446 values,
  more than computing internally. Safe borrowing under intermittent access has no storage saving.
* **C-4.** Switching to a second line cold gives 0.442 over the next 2048 samples. Pre-driving it for its delay first
  gives 0.092, at the cost of driving two structures (double impairment) during the overlap.
* **C-5.** Sensor loading defeats the fixed decoder (0.14 → 0.52 as loading grows); calibrating with the sensor attached
  absorbs it (0.03–0.08).
* **C-6 (release).** After use, the ladder's occupied node needs 2486 samples to return within 1 % of its in-use
  excursion (slowest-mode estimate 2322). During that time the structure is not back in its prior state.

## D — contention and environmental burden (20 worlds)

* **D-1 met.** Task error against impairment of the primary function (design impairment 0.1 → 4):
  * The line meets the floor at every admissible drive.
  * The ladder needs at least 0.5 of its admissible deviation.
  * The resonator never meets the floor within its limit: 0.161 at impairment 1.09, and still 0.152 at 4.36. Borrowing
    it would degrade the member's function more than allowed, and still fail.
  * Actuator saturation on the ladder raises the error from 0.07 (0.2 % clipped) to 0.25 (71 % clipped).
* **D-2 met (sharing).** Two or four users driving one line at the same time destroy each other's outputs (NRMSE ≈ 1–1.7)
  whether or not they split the power budget. Round-robin scheduling works only with warm internal fallbacks (0.081 /
  0.059), which hold 890 / 1780 values — more than all-internal (800 / 1600). Allocating the line to one user and keeping
  the rest internal is the only sharing arrangement that saves storage (445 vs 800; 1245 vs 1600).
* **D-3 (access windows).** If the line is available only half or a quarter of the time, a cold fallback fails the
  floor (0.31). A warm one meets it but keeps the full internal buffer.
* **D-4.** No borrowing in B exceeded its admissible impairment: the efficiency reported above was not obtained by
  degrading an uncounted external task.

## E — when should the system borrow? (delay task; 36 cells × 200 scenarios)

* **E-1.** One calibration (1488 driven samples, plus exact target computation and 400 values held during it) pays for
  itself after 3.8 executions when stored values are dear, 486 at balanced prices, and never when actuation and
  impairment are dear.
* **E-2.** Mean cost relative to never borrowing:

  | prices | ALWAYS | FIXED | THRESHOLD | COSTAWARE | ADAPTIVE | ORACLE (privileged) |
  |---|---|---|---|---|---|---|
  | memory dear | 2.13 | 4.42 | 1.78 | **0.91** | 1.09 | 0.77 |
  | balanced | 14.2 | 4.99 | 9.97 | **1.00** | 2.17 | 1.00 |
  | actuation dear | 16.6 | 6.14 | 11.9 | **1.00** | 2.26 | 1.00 |

  * Never borrowing is the best deployable policy in 30 of 36 cells. Under memory-dear prices, cost-aware selection
    saves 9 % on average; the oracle shows 23 % was available.
  * A cheap fixed mapping does not dominate adaptive discovery here. Both are worse than never borrowing: the fixed
    mapping runs expired relations unverified, and adaptive exploration pays calibrations on unusable structures.
  * Short-lived relations (2 executions) make every borrowing policy except cost-aware ones lose heavily.

## F — accounting and feasibility

**Boundary.** The computing system plus its ports on the borrowed structure. The structure's primary function lies
outside the computer but inside the accounting (impairment). The marginal perspective treats the structure as sunk;
the total perspective charges its elements like held values.

**Break-even (delay task, per output sample).** Borrowing the line beats the internal buffer iff

p_mem · 350 > p_op · 18 + p_act + p_obs + 0.5 · p_imp + [(p_act + p_obs) · 1488 + p_op · 3.8 × 10⁶ + 2 · p_port] / U

(+ p_mem · 370 / users under the total perspective), plus verification (41 values, 0.01 ops/sample) and, under
intermittent access, the warm fallback's 400 values, which cancel the left-hand side.

**Price space** (4000 log-uniform price vectors; eligible = floor, deadline, impairment ≤ 1; one-off costs over 100
records):

| task | marginal | total |
|---|---|---|
| DELAY | internal buffer 19 %, decimated buffer 58 %, borrowing 23 %, offloading 0 % | internal 19 %, decimated 81 %, borrowing 0 % |
| FRAC | 8 exponentials 71 %, constructed ladder 11 %, borrowing 18 % | 8 exponentials 86 %, constructed 11 %, borrowing 3 % |

**Feasibility of a physical experiment.** No hardware package is proposed. The only numerical reason to look further
is the delay line in the memory-dear corner. To test that corner physically, measure, on one real medium (an acoustic,
cable or thermal delay already installed):
* the energy per sample of driving and sensing it, against digital retention energy per stored value per sample;
* the impairment of the medium's own traffic;
* the drift rate that sets how often it must be recalibrated.

Digital simulation cannot settle those numbers.

## Deviations

None after the preregistration commit: every run completed on the first attempt, and no threshold, setting or method
changed. (The G1F audit that preceded G1G is documented separately and changed no verdict.)

## What this changes for the programme (input to v0.2.0)

* Borrowed physics is real but narrow. It saves internal storage or operations for transformations that are
  memory-heavy internally (delays, long kernels), not for those that already have compact internal realizations
  (biquads, sums of exponentials).
* The saving is conditional on exclusive, long-lived, verifiable access, which shared or intermittent structures do
  not provide. Safe fallback restores the internal cost.
* Calibration is mandatory and expensive, and must be amortized over many executions. Datasheet models, libraries and
  strong priors were not substitutes here.
* The accounting perspective decides most of the answer: counted as free infrastructure, borrowing wins a fifth of
  price space; counted honestly, almost none.
* No benchtop experiment is motivated beyond measuring the three quantities above, if the delay-line corner is ever
  pursued.
