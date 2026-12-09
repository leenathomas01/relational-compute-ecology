# G1D — Relational representation and cross-substrate capability transfer: report

Preregistration: [`../PREREGISTRATION.md`](../PREREGISTRATION.md) (commit `8a1be91`, before any held-out run).
Mechanical verdicts: [`CRITERIA.md`](CRITERIA.md) (preregistered run) and [`CRITERIA_rejfix.md`](CRITERIA_rejfix.md)
(Experiment E after the REJ erratum, [`ERRATUM_rej.md`](ERRATUM_rej.md)). Digital simulation; all resources are
modeled counts; no energy or hardware-speed claim; no functor is claimed.

## Answer

A single dimensionless relation — the damping ratio ζ of the source, one transmitted number — moved from an RLC circuit
to a mass-spring-damper (or back) lets the recipient predict better than identifying itself from the same 20
calibration samples (median 10-step NRMSE 0.18 vs 0.35; paired Δ −0.050, 95 % CI [−0.136, −0.016], 60 pairs), and the
benefit survives disconnection of the source. But it does not reach the quality floor at that budget (62 % of pairs
≤ 0.3 against the required 75 %), it does not lower the budget at which the floor is reached (40 samples for both), it
vanishes after 50 further samples of the recipient's own experience, and when the relation is not actually shared it
causes negative transfer that more data does not repair. A local validation check catches most harmful transfers but
also rejects about a quarter of good ones. **B-1 is not met, so the preregistered recommendation is conventional system
identification (SYSID).** If a shared dimensionless ratio is guaranteed by construction (same design, different
substrate), transmitting it is cheap and helps in the 12–20-sample regime; nothing here supports relying on it
otherwise.

## The five levels

| level | what was shown | where |
|---|---|---|
| signal transmission | raw (RAW) and amplitude-normalized (NORM) source waveforms are useless or harmful to a recipient of another substrate (median 1.15 and 0.77 vs SYSID 0.35) | B-6 |
| driven synchronization | replaying the live source through a learned time ratio and output map tracks the recipient only roughly (median 0.375, 43 % of pairs ≤ 0.3) and collapses to a persistence forecast (1.65) when disconnected | C-1 not met (fails already while connected) |
| dynamical correspondence | exact after normalization (error 5 × 10⁻¹⁴), α direction verified (α: 5 × 10⁻¹⁵; 1/α: 1.5), unit-invariant; learnable from data for compatible systems and rejected for incompatible ones | A-1, A-3 met |
| retained adaptation | LDO's transferred ζ stays in the recipient's model after disconnection; the advantage over SYSID holds at K = 0 and is gone at K ≥ 50 | C-2 met at K = 0 only |
| task capability | better 10-step prediction than SYSID at N = 20, not floor quality; no change in N* | B-1 not met (floor), B-3 |

## A — mathematical ground truth (A-1 met, A-3 met)

20 RLC/mass-spring pairs × 6 interventions × 3 initial states: normalized trajectories agree to 4.6 × 10⁻¹⁴. Driving B
with the input stretched by α reproduces A (4.8 × 10⁻¹⁵); stretching by 1/α does not (1.52), so the time map is
T∘Φ_A(t) = Φ_B(αt)∘T with α = ω₀ᴬ/ω₀ᴮ as declared. Changing the mechanical units to g/mm/ms leaves normalized
trajectories unchanged (3 × 10⁻¹⁵); the dimension algebra confirms ω₀ ~ s⁻¹ and ζ dimensionless. RK4 substep convergence
5 × 10⁻¹¹; exact ZOH vs RK4 2 × 10⁻¹². These are implementation checks, not learning results.

Approximate equivalence (A-2): the pendulum stays within 5 % of the linear map up to amplitude 0.4 rad at τ = 20
(error 0.03), 0.13 at 0.8, 0.30 at 1.2, 0.99 at 2.0. Learned correspondence (A-3): from data, α and a 2×2 state map are
recovered for the mass-spring (6/6 within 5 %, held-out error 0.006) and the small-amplitude pendulum (5/6, 0.010); the
sixth pendulum pair locked onto α̂ = 276 α (a quasi-static fit) with held-out error 3.4 — wrong, but detectably so.
First-order RC, van der Pol and an overdamped target give held-out errors 1.25, 0.99 and 1.15: no correspondence.

## B — what must be transferred (60 pairs per condition)

| median NRMSE (shared ζ) | N=8 | 12 | 20 | 40 | 80 | 160 | mismatch, N=20 |
|---|---|---|---|---|---|---|---|
| SYSID (no transfer, correct order) | 1.09 | 0.89 | 0.354 | 0.048 | 0.012 | 0.008 | 0.304 |
| NT4 (no transfer, generic ARX(4,4)) | 1.11 | 14.7 | 0.676 | 0.210 | 0.117 | 0.090 | 0.617 |
| **LDO** (ζ, 1 value) | 1.03 | 0.86 | **0.183** | 0.028 | 0.011 | 0.008 | 0.508 |
| LRM (learned map, source connected during calibration) | 1.11 | 0.74 | 0.181 | 0.055 | 0.048 | 0.041 | 0.590 |
| PHASE (3 phase lags) | 1.01 | 0.65 | 0.326 | 0.057 | 0.031 | 0.028 | 0.268 |
| TOT (64-sample impulse template) | 1.01 | 0.84 | 0.346 | 0.105 | 0.093 | 0.088 | 0.585 |
| FULLFT (dimensional model as soft prior) | 1.10 | 0.89 | 0.287 | 0.054 | 0.031 | 0.028 | 0.519 |
| CPT (standardized ARX coefficients as ridge prior) | 1.00 | 0.93 | 0.717 | 0.438 | 0.441 | 0.484 | 0.648 |

* **B-1 not met.** LDO beats SYSID in 77 % of pairs at N = 20 (Δ −0.050 [−0.136, −0.016], larger than the required 10 %
  of SYSID's median) but meets the floor in only 62 % of pairs (SYSID 40 %). LRM gives a similar gain
  (Δ −0.117 [−0.208, −0.042]; 70 % of pairs ≤ 0.3) at the cost of ~1480 source samples and a live source during
  calibration; PHASE does not (Δ −0.015 [−0.029, +0.003]). Against NT4, which does not know the model order, every
  correct-order method wins by far: knowing "second order" is itself the most valuable transferred structure here.
* **B-2 met.** Among transfer methods LDO is the best per transmitted value; dimensional (FULLFT) and coefficient (CPT)
  transfer are worse at N = 20, and CPT is worse than no transfer at every budget ≥ 20 because standardized coefficients
  depend on the sampling ratio ω₀Δt, which differs between substrates.
* **B-3.** N* (floor) is 40 for LDO, LRM, PHASE, FULLFT and SYSID alike; TOT and CPT never reach it. No data-efficiency
  step was gained.
* **B-4 met at every tested budget (negative transfer).** Under ζ mismatch, Δ(LDO − SYSID) = +0.14, +0.28, +0.32 at
  N = 20, 40, 80, all CIs above 0. LDO fixes ζ as a hard constraint, so its error stays at ~0.33 however much data
  arrives; the soft-prior methods (FULLFT, PHASE) recover by N = 40.
* **B-5 (dimensionless ≠ coordinate-free).** When the source and recipient measure different coordinate types (e.g.
  charge vs velocity), the template method loses 0.57 and PHASE 0.14 of median NRMSE relative to matching types; LDO
  and SYSID are unaffected (−0.04, −0.03). A waveform-shaped relation carries the measurement coordinate with it; a pole
  does not.

## C — disconnect the teacher (40 pairs per condition)

* **C-1 not met.** The driven arm is not a good predictor even while connected (0.375), so the contrast between
  synchronization and retained transfer is shown only one way: disconnected, it has nothing left (1.65), while LDO
  without a source predicts at 0.114.
* **C-2 met at K = 0.** Shared, familiar inputs: Δ(LDO − SYSID) −0.074 [−0.112, −0.021]; at K = 50, 200, 800 extra own
  samples Δ ≈ 0 (CI includes 0). C-3: LDO also beats SYSID given the transmitted value's worth of extra samples
  (Δ −0.042 [−0.080, −0.012] at K = 0), trivially, since one value buys less than one sample pair.
* **C-4.** At K = 0 the LDO advantage holds under unseen initial conditions (0.091 vs 0.289), new disturbance mixtures
  (0.123 vs 0.487), a ×20 input scale (identical to familiar: both models are linear) and a 2000-sample quiet interval
  (no state to lose). It shrinks under a 15 % time-constant change (0.346 vs 0.420), unmodelled kicks (0.296 vs 0.403)
  and drift (0.189 vs 0.330). In those three, neither method recovers with more pre-change data (K = 800: 0.30, 0.18,
  0.14 for both); adaptation after the change was not measured.
* **C-5.** Under mismatch the K = 0 difference is uncertain (+0.052 [−0.014, +0.174]), and with experience it becomes
  persistent harm: LDO 0.25 vs SYSID 0.005 at K = 800.

## D — economics (modeled counts; shared, N = 20)

| method | NRMSE | transmitted values | map params | source samples | recipient ops | source connected |
|---|---|---|---|---|---|---|
| SYSID | 0.354 | 0 | 0 | 0 | 5.9 × 10⁵ | no |
| LDO | 0.183 | 1 | 3 | 0 (4000 for the source's own learning, amortizable) | 3.0 × 10⁴ | no |
| LRM | 0.181 | ~1480 | 3 | ~1480 | 4.5 × 10³ | during calibration |
| FULLFT | 0.287 | 4 | 4 | 0 | 4.3 × 10⁵ | no |
| TOT | 0.346 | 64 | 2 | 0 | 3.8 × 10⁴ | no |
| CPT | 0.717 | 4 | 0 | 0 | 3.2 × 10² | no |
| RAW / NORM | 1.150 / 0.770 | 8000 | 0 | 0 | 6.4 × 10⁴ | no |

* **D-2.** Because N* does not move, no calibration samples are saved at the floor and there is no break-even number of
  recipients. LDO's recipient search is ~20× cheaper in modeled operations than SYSID's two-parameter grid, but that is
  a property of the search, not of transfer.
* **D-3.** LDO is insensitive to precision: 8 bits reproduce the 32-bit median exactly (0.108 on the D pairs); 4 bits
  gave 0.090 (within noise, but outside the preregistered ±0.01 band, so the verdict is 8 bits). TOT and CPT degrade
  at 4 bits.
* **D-4 (shared library).** A recipient that stores 8 normalized models and selects by calibration fit (nothing
  transmitted, no source) scores 0.301 shared and 0.297 mismatch, versus LDO 0.108 and 0.487 on the same pairs. The
  library is worse when the relation really is shared and much safer when it is not — an ordinary prior over the
  design space is the robust alternative to a transmitted relation.

## E — limits of correspondence (40 pairs per scenario)

* **E-1 met.** Each targeted correspondence fails: identical relative phase without amplitude (PHO) 1.67; identical
  frequency ratio without absolute time (NOTIME) 0.64; free-decay calibration that cannot see the input coupling (E3)
  1.99; a hidden mode invisible to the calibration probe (E4) 0.67; a pendulum map used at large amplitude (E5) 1.49.
  In E3–E5 SYSID fails too (1.95, 0.88, 1.57): these are limits of 20-sample identification, which transfer does not
  remove.
* **E-2 not met.** Phase-only transfer reproduces the shape only partly (median prediction–target correlation 0.73,
  below 0.9) while getting the scale wrong.
* **E-3 not met.** As preregistered, REJ rejected nothing — because of a bug (empty validation windows, see the
  erratum). Corrected post hoc: REJ rejects 20 of 26 failing mismatch transfers but also 9 of 40 good shared ones (0.23 >
  0.20). LDO+REJ then scores 0.212 under mismatch (plain LDO 0.363, SYSID 0.189) and 0.067 when shared (plain 0.044,
  SYSID 0.148).
* **E-4.** The online residual monitor flags every large-amplitude pendulum failure (E5: 0/39 confidently wrong) but
  only about half of the free-decay failures (E3: 21/40 confidently wrong, REJ not applicable). Hidden-mode failures are
  confidently wrong in 18/34 cases in the preregistered run and 12/34 with the corrected REJ.

## Deviations and errata

1. **REJ validation bug** (above; [`ERRATUM_rej.md`](ERRATUM_rej.md)): preregistered outputs kept in `E/`, corrected
   re-run in `rejfix/E/` (all non-REJ rows identical). Affects E-3 and one row of E-4 only.
2. Experiment A's seed key was changed from 101 (used in development) to 102 before the preregistration commit.
3. Between development and preregistration, `run_d.py` was changed to draw calibration data with B's maximum budget so
   that D pairs are identical to B's; disclosed in the preregistration.
4. `criteria.py` gained `--edir/--tag` options after the runs (to score the erratum re-run); verdict logic unchanged.
5. C-4's "samples to reach the floor after a change" could not be computed: post-transfer experience K is gathered
   before the change (declared in the preregistration).

## What this changes for the programme

* "Task equivalence survives heterogeneous transfer" holds in its narrowest form: an exact dimensionless invariant
  crosses substrates and carries a modest, short-lived, unverifiable-in-advance benefit. Waveforms, coefficient vectors
  and impulse templates do not cross well; a pole does.
* The practical risk is negative transfer, not lack of benefit: a hard relational constraint is never corrected by
  data. Any future transfer mechanism should be a soft prior with a detection step, and should be compared against an
  on-board model library and plain identification.
* No benchtop experiment is motivated by G1D.
