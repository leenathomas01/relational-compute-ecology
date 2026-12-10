# G1G preregistration — environmental incorporation and borrowed physical computation

Committed **before any held-out run** (splits `eval` = 2 of every experiment; Experiment A seed 606). Code,
configuration (`configs/base.toml`), price sets, tests and `scripts/criteria.py` are frozen by this commit. Development
used split `dev` = 9 and Experiment A seed 505 only. This is the last numerical gate before the v0.2.0 consolidation,
which is not started here.

Digital simulation. **No energy, hardware-speed, free-environmental-computation, autonomous-expansion, intelligence or
new-physics claim.** Actuation, observation, impairment and calibration are modeled counts; prices are illustrative and
F reports symbolic break-even conditions instead of a verdict on real prices. Earlier gates, errata (including the
G1F non-finite audit `d2c0051`), negative results and the H01 hardware design are not modified.

## Question and levels

Can a computational system temporarily exploit an existing passive structure's dynamics to perform a useful task with
less internal computation or storage than competent alternatives, once coupling, observation, calibration,
interference, maintenance, verification and release are counted? Levels kept apart: (1) ordinary sensing, (2) ordinary
communication, (3) offloading to another processor, (4) passive physical transformation, (5) temporary incorporation of
an existing external transformation, (6) adaptive selection among available structures.

## Structures (core/structures.py; linear, exactly discretized, one sample = one time unit)

| structure | state | ports | transformation | disturbance / noise | primary function and impairment | release |
|---|---|---|---|---|---|---|
| passive transmission line | delay buffer + dispersion pole | drive in, sensor out | delay D (366–374) with attenuation 0.6–1.0 and dispersion | traffic in 0.15–0.35 cycles/sample (s.d. 0.1), sensor 0.005 | carrying traffic; impairment = computational power / admissible power budget 0.05 | flush D samples |
| distributed RC (thermal) ladder, 60 nodes | node temperatures | heat-flux actuator and temperature sensor at node 0 | half-order integration of the flux (co-located diffusion) | ambient drift through the far boundary (OU, τ 3000), sensor 0.01; sensor loading conductance 0–0.2 changes the dynamics | comfort at node 15; impairment = RMS added deviation / 0.5 | slowest mode decay (thousands of samples) |
| damped resonator (structural member) | position, velocity | force actuator, velocity sensor | bandpass at f₀ (±5 % of 0.05), Q ≈ 7–17 | wind (s.d. 0.2), sensor 0.005 | added vibration / 0.5 | ring-down |

True parameters vary per world (section heterogeneity, coupling gain, loading, attenuation, length, resonance). Each
structure's drive gain is designed on its nominal model for impairment 0.5 (bounded, permitted interaction).

## Tasks and methods

Tasks: **DELAY** (y = x delayed 400 samples, x low-pass 0.05), **FRAC** (half-order integration over 512 samples:
Grünwald–Letnikov weights with a taper; x band 0.008–0.04), **BAND** (biquad bandpass at 0.05, Q = 10; x broadband).
Quality floor: NRMSE ≤ 0.1 in ≥ 75 % of worlds; deadline: no added latency.
Methods (equal objectives, observations, floor and deadline):
1. INT_OPT — optimized internal digital: ring buffer (2 ops, 400 values), exact FIR (512 ops, 512 values), biquad (5 ops, 2 values).
2. INT_ROM — reduced order: decimated buffer (every 4th sample, linear interpolation), 8 non-negative exponentials, biquad.
3. INT_ANALOG — an internally *constructed* copy of the same physics (shielded from the environment), calibrated with the
   same budget; its constructed elements are counted (line 370 stages, ladder 120 elements, resonator 3).
4. EXT_FIXED — the external structure with a decoder designed on its datasheet (nominal) model.
5. EXT_CAL — calibrated: 1024 calibration samples (task-like drive, exact target computed internally and counted), a
   least-squares decoder over observation lags (length 1/4/16/64 chosen on the last quarter of the record as the
   shortest within 0.8 × floor), input feed-through (2 taps), an alignment for the line (cross-correlation), a high-pass for
   the ladder's ambient drift. EXT_SELECT — calibrates three available structures with a third of the budget each and
   keeps the best on validation.
6. OFFLOAD — another processor computes the exact target from 12-bit samples (1 % loss, round trip 20 samples);
   OFFLOAD_RELAXED drops the deadline (labelled, not eligible).
Deployable methods never read a structure's hidden parameters, state, traffic or ambient (tested with a sealed proxy).

## Experiment A — ground truth (seed 606)
* **A-1** ladder exact discretization vs RK4 ≤ 10⁻⁸; superposition ≤ 10⁻¹².
* **A-2** the unloaded ladder performs a half-order integration: co-located impulse response / Grünwald–Letnikov weights
  within 5 % at n = 10, 100, 300, 500.
* **A-3** line delay recovered within one sample (10/10); resonator peak within 1 % of f₀.
* **A-4** sensor loading changes the ladder's response by ≥ 10 %; drive power and impairment are non-zero for every
  structure (passive is not free); restoration times reported.

## Experiment B — independent utility (30 worlds per task)
* **B-1** met if, in at least one task, a calibrated borrowing method (EXT_CAL or EXT_SELECT) meets the floor and deadline
  and uses fewer internal operations *and* less internal storage than every internal method meeting the floor
  (marginal accounting of internal resources; external costs are reported and priced in F).
* **B-2 (negative control)** BAND: no borrowing method meets the floor with fewer internal operations than the biquad → met.
* **B-3** physics vs existence: INT_ANALOG's quality and constructed elements (descriptive).
* **B-4** EXT_FIXED fails the floor in every task → met. **B-5** offloading: floor and deadline per task.

## Experiment C — coupling, identification and release (20 worlds)
* **C-1** calibration budget 64/256/1024/4096 (below 400 samples no decoder-length selection: fixed length 16, declared):
  SYSID (fresh), REVPRIOR (ridge toward the datasheet decoder), LIBRARY (8 decoders designed on prior draws, chosen on
  the calibration record), FIXED; smallest budget meeting the floor.
* **C-2** drift (attenuation → 0.6×, +2 samples of line length at mid-run, 65 536 samples): CAL_ONCE vs verification
  every 4096 samples by sparse stored inputs (every 16th, compared with the delayed output) with recalibration, revisable
  recalibration, or fallback to internal. Met if CAL_ONCE fails the floor in the last quarter and a verifying strategy meets it.
* **C-3** loss of access 20 % (2048-sample blocks) and reconnection: NONE, COLD (internal buffer started at the outage),
  WARM (internal buffer always maintained), INTERNAL. Met if NONE and COLD fail the floor and WARM meets it with
  internal storage ≥ INTERNAL's (a safe fallback removes the storage saving).
* **C-4** switching lines (cold vs pre-driving the second line for its delay). **C-5** sensor loading 0/0.1/0.3: fixed
  vs calibrated with the sensor attached. **C-6** release: samples for the occupied node to return within 1 % of its
  in-use excursion after the drive stops, and residual impairment.

## Experiment D — contention and environmental burden (20 worlds)
* **D-1** task error vs impairment (design impairment 0.1–4) per structure; feasible region = floor met with impairment
  ≤ 1 in ≥ 75 % of worlds. Met if the resonator has no feasible design below impairment 1 (borrowing more disruptive than
  computing internally). Saturation of the ladder actuator (3 × design s.d.; calibration through the same actuator).
* **D-2** M = 1, 2, 4 users of one line: SIMULTANEOUS (each at the design power), SPLIT_POWER (total held at the design
  impairment), SCHEDULED (round-robin slots; cold or warm internal fallback), ALLOCATED (one borrows), INTERNAL. Met if
  simultaneous sharing fails the floor for M ≥ 2 and warm scheduling needs at least the all-internal storage.
* **D-3** access windows φ = 1, 0.5, 0.25 with cold or warm fallback. **D-4** share of worlds whose borrowing exceeded the
  admissible impairment (no apparent efficiency from an uncounted external burden).

## Experiment E — when to borrow (delay task; 3 price sets × 3 relation lifetimes (2, 20, 200 executions) × availability 0.5/1 × calibration price ×1/×10; 200 scenarios, 400 executions of 4096 samples)
Policies: NEVER, ALWAYS (when available), FIXED (pre-assigned structure, calibrated once, never verified), THRESHOLD
(availability ≥ 0.6 and last verification passed), COSTAWARE (expected availability × lifetime × saving > calibration
cost), ADAPTIVE (realized net utility per candidate, optimistic exploration), ORACLE (privileged). Three of each
scenario's candidates are usable with probability 0.6, with cost multipliers 0.8–1.5; undetected bad executions cost
10 internal executions. Price sets (op, stored value per sample, actuated sample, observed sample, unit impairment per
sample): memory_dear (1, 1, 5, 1, 10), balanced (1, 0.1, 5, 1, 10), actuation_dear (1, 0.1, 50, 5, 100).
* **E-1** executions to amortize one calibration. **E-2** mean relative cost; best deployable policy per cell; cells where
  never borrowing is best; FIXED vs ADAPTIVE (does a cheap fixed mapping dominate adaptive discovery?).

## Experiment F — accounting
Ledgers per task and method (internal ops and storage; actuation; drive power; observation; impairment; calibration
samples and operations; ports; constructed elements; communication; remote ops and storage; latency; restoration).
Symbolic break-even for the delay task. Price-space shares: 4000 log-uniform price vectors (stored value 10⁻³–10,
actuation 0.1–100, observation = actuation/5, impairment 1–1000, communication 0.1–100, port 10²–10⁶, per op = 1); one-off
costs amortized over 100 evaluation records; *marginal* (structure sunk) and *total* (the borrowed structure's elements
charged like held values) perspectives; eligible methods meet floor, deadline and impairment ≤ 1.

## Recommendation rule
Borrowing is recommended only for a task where B-1 is met and borrowing is the cheapest eligible method in ≥ 50 % of
sampled price space under the marginal perspective; otherwise internal computation (reduced order where it meets the
floor) or offloading, with the price region where borrowing wins stated. A physical experiment is proposed only if a
specific numerical reason emerges.

## Disclosed before evaluation
Development (split 9) shaped the design: the line was made 30 samples shorter than the task delay because a zero-slack
alignment left no room for the decoder to reject traffic; the ladder decoder gained a high-pass for ambient drift and an
input feed-through because the structure's first coefficient differs from the Grünwald–Letnikov weight; the half-order
task window was tapered so that a sum of exponentials could represent it, and the reduced-order realization uses
non-negative weights (an unconstrained fit was numerically unstable); traffic s.d. was reduced from 0.3 to 0.1 (at 0.3
the line could not meet the floor within its power budget); the datasheet decoder includes the datasheet's noise
specification. Development suggested: borrowing the line trades storage for operations; the reduced-order internal
half-integrator rivals the ladder; the resonator is a poor substitute for a biquad; sharing and access windows erase the
storage saving; calibration costs dominate short-lived relations.
