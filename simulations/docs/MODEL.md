# Minimal three-timescale model — implemented specification (G1)

Status: implemented and executed digital toy model (see `../results/`). It is not a hardware
model, it has not been validated against any physical system, and no quantity it computes is
energy. This document states exactly what the code in `../rce_sim/` integrates, and lists every
place where the [outline](../minimal-three-timescale-outline.md) was ambiguous or inconsistent
and how that was resolved. The outline itself is preserved unchanged as the historical
specification.

Units: time in seconds; plant output `y`, reference `y*`, command `u`, disturbance `d` in
normalized illumination units (n.u., a dimensionless deviation from an operating point);
reservoir states dimensionless in (−1, 1). Default values are in `../configs/default.toml`.

## 1. Time base and numerical integration

Sampled-data system. Controllers observe and act at `t_k = k·Ts` (`Ts = 0.01 s`). All exogenous
signals (disturbance, cues, observation noise, dither, actuator gain/delay schedules) are
generated on this grid and held constant over `[t_k, t_{k+1})` (zero-order hold). Within each
interval every continuous state (plant, reservoir units, fatigue, eligibility traces) is
integrated by classical fixed-step RK4 with `m` substeps (`m = 2` by default, `h = Ts/m`).
Because the inputs never depend on `m`, changing `m` changes only integration error; this is
what `scripts/convergence_check.py` measures. Learning laws, gates and estimators are defined
in discrete time at the sample instants (they act on sampled observations).

## 2. Plant

For `t ∈ [t_k, t_{k+1})`:

    τ_p · dy/dt = −y + g_k · sat(u_cmd[k − D_k]) + d_k,      sat(v) = clip(v, −u_max, u_max)
    y_obs[k]   = y(t_k) + n_k,                                n_k ~ N(0, σ_n²) i.i.d.

`u_cmd[j] = 0` for `j < 0`. Defaults: `τ_p = 0.1 s`, `u_max = 1`, nominal `g = +1`,
nominal delay `D0 = 3` samples (30 ms), `σ_n = 0.01`, `y* = 0`. Bound used by the monitors:
`|y(t)| ≤ max(|y_0|, max_k(|g_k|·u_max + |d_k|))`.

## 3. Exogenous signals and stages

`d_k = offset + Σ_j a_j(t_k)·sin(φ_{j,k}) + o_k + pulses_k`, with phase continuity
`φ_{j,k} = φ_{j,0} + 2π Σ_{i<k} f_j(t_i)·Ts`, `o` an exactly discretized Ornstein–Uhlenbeck
process, and raised-cosine pulses `A·½(1 − cos(2π(t − t_on)/W))` on `[t_on, t_on + W)`.
Cue channel 1 pulse (width 50 ms) starts `L1 = 0.2 s` before a positive pulse; channel 2 starts
`L2 = 0.3 s` before a negative dip. Both cue channels always carry additive Gaussian noise
(σ = 0.05) and are visible to every arm.

| Stage | Definition | Used in |
| --- | --- | --- |
| 1_stationary | offset + 2 sines + OU | dev, tune, eval |
| 2_shift | sine frequencies ×U(1.8, 2.5), amplitudes ×U(1.2, 1.5) at `t_sw` | dev, tune, eval |
| 3_cue | stage 1 + cued positive pulses | dev, tune, eval |
| 3_cue_shuffled | same pulses; cue times independent of pulses (same count) | eval only (control) |
| 3_no_cue | same pulses; no cue pulses (noise only) | eval only (control) |
| 4_polarity / 4_gain_up / 4_gain_down / 4_delay | `g → −g`, `g → 2.5g`, `g → 0.4g`, `D → D0 + 3` at `t_sw` | tune, eval |
| 5_disconnect | 3_cue; medium reservoir outputs removed at `t_sw` (RCE arms only; other arms see 3_cue) | eval only |
| 6_misleading_cue | 3_cue; after `t_sw` cues continue but pulses stop | eval only |
| 7_train | events with cue 1 only or cue 2 only, never both | dev only |
| 7a_additive | 50 % of events fire both cues; disturbance is the sum of both pulses | eval only |
| 7b_interaction | as 7a plus a joint term `+0.4·s1(t)·s2(t)` (normalized pulses) for joint events | eval only |

Seeds: every stream is `SeedSequence(base_seed, spawn_key=(split, episode_index, component))`.
Splits `dev`, `tune`, `eval` are disjoint. Within a split all stages with the same index share
base disturbance, event times, observation noise and dither (matched/paired design).

## 4. RCE controller

### 4.1 Reservoirs

Three populations F (fast), M (medium), S (slow) of 20 units each; per-unit time constants
log-uniform in non-overlapping bands `[0.02, 0.05]`, `[0.1, 0.3]`, `[0.6, 2.0]` s. For every unit:

    τ_i dx_i/dt = −x_i + tanh( κ · Σ_j W_ij z_j + s_in · (B s_k + b_bp · B_bp s_k)_i + β_i )
    z_j = (1 − f_j) · x_j
    df_i/dt = c_f · α_f · [|x_i| − θ_f]_+ · (f_max − f_i) − f_i / τ_rec          (fatigue)

`W` is block-diagonal (no direct coupling between reservoirs), sparse (density 0.25), each block
normalized to unit spectral radius and then row-rescaled so `Σ_j |W_ij| ≤ 1.5` (bounded
coupling budget); `κ ∈ (0, 1]` is a tuned coupling multiplier. Exact-flow invariants:
`|x_i| < 1` and `0 ≤ f_i ≤ f_max` (checked at run time and in tests). Input channels
`s_k = [ρ0, c1, c2, ρ1, ρ2]`: F receives `ρ0, c1, c2`; M receives `ρ1` only; S receives `ρ2`
only. The raw-signal bypass `B_bp` routes `ρ0, c1, c2` to a random 25 % of M and S units and is
multiplied by the flag `b_bp ∈ {0, 1}` (default 0, "available but starts disabled").
`c_f ∈ {0, 1}` is the fatigue flag.

### 4.2 Residual propagation and local readouts

At each sample, with `ε_k = y*_k − y_obs[k]` (the independently grounded boundary residual) and
`h_F = [z_F; 1]` etc. evaluated at `t_k` (before the new sample enters the reservoirs):

    ρ0 = ε_k / ε_s                       (ε_s = 0.1 n.u.)
    ρ1 = ρ0 − c_c · v_F·h_F              uncancelled after the fast stage
    ρ2 = ρ1 − c_c · v_M·h_M              (ρ2 = ρ1 while M is disconnected)
    ρ3 = ρ2 − c_c · v_S·h_S

Each local readout is a one-step predictor of the residual entering its stage, so the
"uncancelled component" is the part that stage could not anticipate from its own state. Local
adaptation (normalized LMS on each stage's own output residual, gated as in 4.4):

    v_F ← Π_{C_v}( v_F + L_k c_c μ Ts ρ1 h_F / (δ + |h_F|²) )     (likewise v_M with ρ2, v_S with ρ3)

`Π_C(v)` rescales `v` onto `‖v‖₁ ≤ C` if outside (a budget map, not a Euclidean projection).
`c_c ∈ {0, 1}` is the cascade flag; with `c_c = 0` every reservoir receives the raw residual.

### 4.3 Eligibility traces and control readout

Features `φ_k = [z(t_k); 1]` (61 values). The eligibility trace is the response of a nominal
plant model to the features whose command is acting:

    τ_e de/dt = −e + φ_{k−D0} · ns_{k−D0}     on [t_k, t_{k+1}),   τ_e = τ_p,nominal

with `ns = 0` when the nominal command was saturated (no sensitivity through a saturated
actuator). Command, with boundary gain normalization and dither headroom:

    u_k = clip( w·φ_k / ĝ_eff , ±(u_max − σ_ξ) ) + σ_ξ ξ_k,      ξ_k = ±1 (PRBS)

Because the plant input is `g·u ≈ (g/ĝ) w·φ`, `∂y/∂w ≈ e` when `ĝ ≈ g`, and gradient descent on
`½ε²` gives the three-factor update applied at each sample:

    w ← Π_{C_w}( w + L_k Ts [ η ε_k e(t_k) / (δ + |e(t_k)|²) − λ w ] )

Factors: eligibility trace `e` (presynaptic, plant-filtered), signed boundary residual `ε`
(local outcome), relevance gate `L_k` (below). `δ = 0.1`.

### 4.4 Relevance gate (adaptation frequency)

    r̄_k = r̄_{k−1} + (1 − e^{−Ts/τ_r}) (|ε_k| − r̄_{k−1})
    gate_k = (r̄_k > θ_on) if not gate_{k−1} else (r̄_k > θ_off),   θ_off = ρ_off θ_on
    L_k = learn · (gate_k if gate flag else 1)

`learn = 1` during development training and `learn = learn_eval` during evaluation.
`adapt_frac` = fraction of samples with `L_k = 1`.

### 4.5 Boundary gain/polarity estimator (shared with ADAPT)

With `a = e^{−Ts/τ_p}` the exact discretization gives
`z_{k−1} = (y_obs[k] − a y_obs[k−1])/(1 − a) = g·u[k−1−D0] + d_{k−1} + noise`. Differencing and
correlating with the arm's own dither `ξ` (independent of disturbance and noise, hence
consistent in closed loop):

    S_zξ ← λ_g S_zξ + Δz Δξ,   S_uξ ← λ_g S_uξ + Δu Δξ,   ĝ = S_zξ / S_uξ  (if S_uξ > 0.1 S_0)
    ĝ_eff = sign(ĝ) · max(|ĝ|, g_min),  ĝ clipped to ±g_max

Prior `S_0 = p_g · 2σ_ξ² / (1 − λ_g)`, `S_zξ(0) = g_nom S_0`. Off when `σ_ξ = 0`.

### 4.6 Static reservoir comparator

Same network and equations, separately tuned, trained on the development curriculum, then
frozen (`learn_eval = 0`), with no gain estimator and no dither.

## 5. Comparators

**PID** (fixed): `u = sat(Kp ε + I + D)`, derivative on measurement with first-order filter
(`τ_d = 0.01 s`), back-calculation anti-windup `I ← I + Ts(Ki ε + (u − u_unsat)/T_t)`.
No cue pathway.

**ADAPT** (competent adaptive/predictive, identical observations and cues, same actuator
limits and nominal plant knowledge `τ_p, D0` as RCE):

    d̂_{k−1} = z_{k−1} − ĝ_eff u[k−1−D0]                                   disturbance observer
    d̃ ← d̃ + (1 − e^{−Ts/τ_q}) (d̂ − d̃)
    ψ_k = [d̃ lags (6, spacing 2), 8 cue-1 basis, 8 cue-2 basis, 8 products, 1]   (raised-cosine
          basis over cue lags 0–0.8 s; products give interaction features for stage 7)
    RLS with multiple forgetting factors (λ_θ for AR lags and bias, λ_c for cue and product
    coefficients; forgetting step P ← Λ^{−1/2} P Λ^{−1/2}, then the standard update):
        d̂_{k−1} ≈ θ·ψ_{k−1−D0};  d_pred = clip(θ·ψ_k, ±u_max g_max)
    u_k = clip((y* − ff·d_pred + Kp ε + I)/ĝ_eff, ±(u_max − σ_ξ)) + σ_ξ ξ_k
    I ← I + Ts(Ki ε + (u_nom − u_nom,unsat) ĝ_eff / T_t)

## 6. Protocol

1. Tuning: every tuned arm (PID, STATIC, ADAPT, RCE) gets 24 random-search candidates
   (candidate 0 = designer default) over the ranges in the config. Learning arms are first
   trained on the development curriculum. Objective: geometric mean of per-episode true-error
   RMS on the tuning split (stages 1, 2, 3, 4_polarity, 4_gain_up, 4_gain_down, 4_delay; 2
   seeds each). Any boundedness violation → +∞.
2. Development training: 3 rounds of (1, 2, 3, 7_train), 30 s each, learning on; plant and
   transient controller state reset between episodes; learned state persists.
3. Held-out evaluation: 13 stages × 20 seeds from the disjoint `eval` split, starting each
   episode from the same dev-trained state. RCE and ADAPT keep adapting; PID and STATIC do not.
4. Ablations reuse the tuned RCE parameters and change one flag (not re-tuned).

## 6a. Protocol history (disclosed post-hoc changes)

Everything below happened before the results in `../results/` were produced; nothing was
changed after those results.

1. Smoke pilot: with a plain-mean tuning objective the PID search selected a candidate that
   limit-cycles on every stage (the saturating 4_polarity episodes dominated the mean). The
   objective was changed to the geometric mean (section 6) before any full run.
2. Smoke pilot: with the dither added *after* the nominal command, a saturated command clipped
   the dither and the gain estimator saw no excitation, so neither ADAPT nor RCE could detect a
   polarity inversion. Dither headroom (section 4.3) was added to both arms identically.
3. First full run: ADAPT used one RLS forgetting factor for both the fast AR terms and the cue
   terms. The tuner chose ~1 s memory, which forgets the cue→pulse mapping between events
   (~3 s apart), so ADAPT barely used the cue. This is a weak-baseline defect, so ADAPT was
   given a second forgetting factor for the cue block and the whole protocol was re-run from
   scratch. In that first run PID, STATIC and RCE results were identical to the published ones
   (deterministic), and ADAPT had lower RMS on stage 1 (0.018 vs 0.020) but worse cue use and
   polarity recovery (6/20 vs 19/20 episodes recovered). The change made the comparison harder
   for RCE, not easier. The first-run files were not kept.
4. After the primary run, `configs/sensitivity_long_delay.toml` was added as an exploratory
   sensitivity analysis (it was not part of the original design), because the primary stage 3
   could not discriminate cue use. Treat its results as hypothesis-generating.

## 7. Metrics (reported separately; none is energy)

Computed on the true output after a 2 s burn-in: RMS and ISE of `y* − y`, peak deviation,
observed-error RMS, pre/post-switch RMS, recovery time (first time after the switch from
which the 1 s rolling RMS stays below `max(1.5·RMS_pre, RMS_pre + 0.02)` for 2 s; NaN if
never), pulse peak error, cue-locked error, actuator effort (mean `|u|`, mean `u²`), slew
(total variation per second), saturation fraction, adaptation frequency, analytic operation
counts (reservoir emulation and readout/adaptation separately), and reservoir state-change rate.
Operation counts describe a digital emulation; the reservoir emulation count scales with the
integrator substeps and would not exist as digital operations in a physical reservoir.

## 8. Corrections to the outline

| # | Outline text | Problem | Resolution in this model |
| --- | --- | --- | --- |
| 1 | "controlled quantity is target illumination error e(t)"; "y is the measured target" | True and measured output conflated; `e(t)` never used | True `y`, noisy `y_obs`, controller residual `ε = y* − y_obs`; all scores use true `y` (independent observer) |
| 2 | `dy/dt = (1/τ_p)(sat(u) − y) + d` | `d` is a rate [1/s]; its steady effect scales with `τ_p`, inconsistent with an illumination disturbance | `τ_p dy/dt = −y + g sat(u) + d`: `d` in output units, steady state `y = g u + d` |
| 3 | gain, polarity and delay listed as disturbance features | absent from the plant equation | explicit schedules `g_k`, `D_k` acting on the actuator path |
| 4 | `dx_i/dt = −x_i/τ_i + f(·)` | steady state `|x| ≤ τ_i`: slow nodes ~100× larger than fast nodes; gain and timescale confounded | `τ_i dx_i/dt = −x_i + f(·)` (as in `mathematics/formal-model.md`), `|x| < 1` |
| 5 | "three leaky nonlinear nodes" | three scalars give a 3-dimensional feature space | three populations of 20 units with per-unit τ in non-overlapping bands (`n_units = [1,1,1]` recovers the literal outline) |
| 6 | `b_i u_local`, "+ noise" | input and noise undefined | explicit channel routing (4.1); reservoir intrinsic noise set to zero; stochasticity enters through observation, cue and disturbance processes |
| 7 | "uncancelled component of the fast residual" | undefined | one-step predictive local readouts, `ρ_{i+1} = ρ_i − q_i` (4.2) |
| 8 | "W constrained to a fixed total strength budget"; separate adaptive `w_i` | which couplings adapt is unclear | `W` fixed with row-L1 budget; adaptive couplings are the readouts `w`, `v`, each with an L1 budget |
| 9 | `dw_i/dt = η r(t) e_i(t) − λ w_i`, `r` = relevance pulse from residual reduction | an unsigned or reduction-based pulse times an activity trace is not a gradient estimate without injected perturbation, and the actuator polarity never enters the sign | three explicit factors: plant-filtered eligibility trace × signed residual × binary relevance gate (filtered-x NLMS) |
| 10 | `de_i/dt = −e_i/τ_e + a_i(t)` | activity `a_i` undefined | `a = φ_{k−D0}·ns/τ_e`: delayed, saturation-masked features (4.3) |
| 11 | `−λ w_i` always active | with sparse gated updates, continuous decay erodes learned weights during quiet periods | leak applied only while the gate is open |
| 12 | fatigue "after sustained high drive" | no equation | fatigue ODE driven by `|x|` above threshold, bounded by `f_max`, passive recovery (4.1) |
| 13 | non-reciprocal exploration terms | no equation | **not implemented** in this G1 model (open) |
| 14 | stage-4 recovery | no mechanism for sign detection; a fixed-sign gradient rule diverges after polarity inversion | boundary gain/polarity estimator with dither (4.5), identical algorithm in ADAPT; ablated (`RCE_NO_GAIN_ESTIMATOR`) |
| 15 | "energy proxy (integral of |u| plus a small idle term)" | command magnitude is not energy; idle term has no basis in this model | reported as actuator effort; operation counts and state-change rates reported as separate activity proxies; no energy estimate |
| 16 | "reduces complete energy proxy ... at equal or better tracking" | combines non-energy quantities into an energy claim | evaluated as two separate facts: non-inferior RMS and lower effort (results, outline decision rule) |
| 17 | "adaptive controller (e.g. RLS feedforward or simple MPC)" | unspecified | DOB + RLS predictor + gain-normalized PI (section 5) |
| 18 | "tuning budget is fixed and reported" | no budget or objective | 24 candidates per arm, geometric-mean RMS objective (a plain mean let saturating stage-4 episodes select a limit-cycling PID in a pilot) |
| 19 | "fixed-step or adaptive integrator" | unspecified | ZOH inputs + fixed-step RK4; convergence study |
| 20 | "recovery after polarity inversion" | undefined | rolling-RMS criterion (section 7) |
| 21 | stage 7 "joint term of two cues" | form unspecified | `+0.4·s1(t)·s2(t)` for co-occurring cues, absent from all dev/tune data |

## 9. Unresolved assumptions

* "Uncancelled component" as one-step prediction error is one of several readings (alternatives:
  band-limited reconstruction, closed-loop cancellation attribution). Results may differ.
* "Bypass starts disabled" is read as a static default; a residual-gated bypass that opens
  during the run is not implemented.
* Reservoir units are noise-free; intrinsic device noise would change memory and learning.
* The primary run uses a single network realization (`network_seed = 7`, not selected).
  Sensitivity to three further draws was measured afterwards without re-tuning
  (`results/network_seed_sensitivity.md`): RCE stage-1 RMS 0.047–0.053 and STATIC 0.028–0.034
  across draws, so the conclusions do not depend on draw 7. *(Corrected 2026-12-08; the earlier
  text said this was not yet measured.)*
* The fatigue term is only continuous (not smooth) at `|x| = θ_f`, which reduces the observed
  RK4 order at very small steps (see `results/convergence.md`).
* The gain estimator and both learning rules assume nominal `τ_p` and `D0`; the 4_delay stage
  therefore tests robustness to model mismatch, not identification of the new delay.
* Random search with 24 candidates covers 4-D (PID) far better than 9–11-D (ADAPT, RCE)
  spaces; equal budget is not equal coverage.
* Ablations are not re-tuned.
* 20 seeds per stage is a pilot sample, not a powered confirmatory design.
