# Minimal three-timescale dynamical outline

This is a specification for the first reproducible numerical model, not an implementation or a claim of performance. Units are explicit; time is in seconds; states are dimensionless or normalized voltages. All random seeds and integrator tolerances must be recorded.

## Plant and disturbance

The controlled quantity is target illumination error `e(t)`. The plant is a first-order lag with actuator saturation:

```
dy/dt = (1/τ_p) * (sat(u(t)) - y(t)) + d(t)
```

where `y` is the measured target, `u` is the actuator command, `sat` is a symmetric clip, and `d(t)` is the exogenous disturbance. Disturbance generators must support stationary noise, frequency shifts, a controllable predictive cue that precedes spikes by a fixed lag, polarity/gain inversion of the actuator mapping, and held-out linear combinations of previously seen components.

## Reservoirs

Three leaky nonlinear nodes with distinct time constants `τ_f < τ_m < τ_s`:

```
dx_i/dt = -x_i/τ_i + f( sum_j W_ij x_j + b_i u_local + noise )
```

`f` is a bounded odd nonlinearity (e.g. tanh). Couplings `W` are constrained to a fixed total strength budget per node. Residual routing is implemented by feeding only the uncancelled component of the fast residual into the medium node, and the medium residual into the slow node. A sparse raw-signal bypass is available but starts disabled.

## Adaptation

Eligibility traces:

```
de_i/dt = -e_i/τ_e + a_i(t)
```

Persistent weights update only when a global relevance pulse `r(t)` (derived from residual reduction or external outcome) coincides with a warm trace:

```
dw_i/dt = η * r(t) * e_i(t) - λ w_i
```

Temporary fatigue is modeled as a short-term multiplicative depression of activity after sustained high drive; it recovers passively. Non-reciprocal terms may be toggled by residual error magnitude for exploration.

## Comparators (must be matched)

- Fixed PID with anti-windup, tuned on a development set.
- Adaptive controller (e.g. recursive least-squares feedforward or simple MPC) given identical cue access and actuator limits.
- Static (non-adapting) reservoir with linear readout.

All arms see the same disturbance sequences, actuator authority, and observation latency. Tuning budget is fixed and reported.

## Metrics and falsification

Record integrated squared error, peak deviation, recovery time after polarity inversion, energy proxy (integral of |u| plus a small idle term), and number of adaptation updates. A useful first result is any configuration that reduces complete energy proxy relative to the best adaptive controller at equal or better tracking on stages 1–4, with the gap surviving removal of the adaptive terms. Stage 7 requires an explicit compositional disturbance (joint term of two independently observed cues) that is absent from training.

## Implementation notes

Use a fixed-step or adaptive integrator with documented tolerance. Freeze all comparator hyperparameters before the held-out evaluation. Report every seed. Do not treat simulation steps or arithmetic operations as joules; the energy proxy is only for relative ranking inside this model.

This outline is deliberately smaller than the full RCE architecture. Its purpose is to check whether residual routing plus three-factor adaptation can produce measurable specialization and recovery under the same interventions defined in `experiments/optical-benchmark.md` before any circuit is built.
