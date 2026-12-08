# G1.1 design notes

Exact equations live in the module docstrings; this page collects the definitions a reader needs
and the reasoning behind each experiment. Units and the base model are those of
[`../../docs/MODEL.md`](../../docs/MODEL.md).

## Shared building blocks (`mech/common.py`)

* **Network variants.** `fast_only` is the G1 network. `direct_all` adds cue input weights
  U(−1, 1) for every medium and slow unit, drawn from a separate seed (991), leaving the G1 matrices
  untouched. The G1 sparse bypass (`Bbp`, 25 % of M and S units) is reused unchanged.
* **Open-loop reservoir.** Same unit equations, fatigue and RK4 integration as G1, with an
  externally computed held drive and an optional per-unit activity mask (frozen units have
  `dx = dfat = 0`).
* **Causality convention.** Every feature at sample k uses inputs up to k−1 (the reservoir state
  z(t_k) has integrated inputs up to k−1; conventional banks are given the same one-sample
  latency). Targets are aligned so that an event becomes "visible" at k = onset sample + 1.
* **Probes.** Ridge regression on standardized features (training statistics only), unpenalized
  intercept, penalty α·N·I, α chosen per target by validation R². Pooled test R² is recomputed on
  episode-level bootstrap resamples.

## A — representation

Adaptive bypass: the fast region carries a one-step cue predictor q_k = V·[z_F(t_k); 1] (NLMS at the
G1 local rate). Surprise σ_k = |c_k − q_k|₁. The bypass to the sparse M/S units is open while
σ exceeded 0.3 (≈ 6 × the cue-noise σ) within the last 0.3 s. The input to the medium and slow
reservoirs in `fast_only` is zero in open loop: in G1 they receive only residual signals, which do
not exist without a task. The *deployed* condition records the G1 controller's states in closed
loop, where residual routing does carry cue-correlated signals.

## B — residual semantics

The five definitions differ only in what the medium and slow stages receive:

| definition | ρ1 (to M) | ρ2 (to S) |
| --- | --- | --- |
| predictive | s_k − v_F·h_F(t_k) | ρ1_k − v_M·h_M(t_k) |
| correction | o_k − a_F·h_F(t_{k−H}) | ρ1_k − a_M·h_M(t_{k−H}) |
| representation | s_{k−1} − r_F·h_F(t_k) | ρ1_{k−1} − r_M·h_M(t_k) |
| parallel | s_k | s_k |
| frequency | LP₀.₁(s) − LP₁.₀(s) | LP₁.₀(s) |

The predictive residual removes whatever the upstream state can predict one step ahead; a slow
drift or a smooth precursor is highly predictable one step ahead, so it is a natural candidate for
removal even though it is task-relevant. The correction residual only removes what the upstream
stage has already *handled for the task* (measured after the fact). The representation residual
removes what the upstream state preserved, passing on what it lost.

## C — gain policies

The IV estimate ĝ = S_zξ/S_uξ is unchanged from G1. Policies only change how ĝ is turned into the
normalizing gain. Fixed constants: bounds [0.25, 4]·|g_nom|, magnitude time constant 1 s, prior SD
0.5·|g_nom|, sign flip at |ĝ|/se > 3, fallback authority |g_eff| ≥ 3·|g_nom| while the estimate
contradicts the held sign without confidence. The oracle uses the gain that will multiply the
command when it reaches the actuator (k + D0).

## D — timing argument

With actuator delay D·Ts, a feedback controller first observes a pulse that starts at t_on at the
next sample and its command reaches the plant D samples later, so nothing it does can change the
plant input before t_on + (D+1)·Ts = 0.16 s. A raised-cosine pulse of width 0.12 s is over by then;
the open-loop output peak (first-order plant, τ = 0.1 s) occurs before 0.16 s as well
(`results/D/timing.json`). A cue 0.40 s ahead leaves 0.24 s in which a predictive command can be
issued, so a perfect predictor (the oracle) can cancel the pulse at the plant input exactly.

## E — recruitment

Dormant regions are a *modeled* low-cost state: the simulation skips their integration, messages
and updates, and counts what was skipped. Nothing here assigns physical cost to an active or a
dormant unit. The learning gate of G1 (which stops weight updates) is a different mechanism: it
never stops the reservoir dynamics.
