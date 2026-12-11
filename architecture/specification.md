# RCE architecture specification — draft 0.1

> **Historical v0.1.0 specification; content unchanged since `ce7ad32` apart from this note.** The evidence-informed revision is [v0.2.0.md](v0.2.0.md); what happened to each component is in the [claim matrix](../research/CLAIM_MATRIX.md).

Status: proposed, not implemented. Normative terms below describe desired prototype behavior, not proven properties.

## A. System boundary

A declared task specifies an environment, observable performance outputs, safety envelope, operating horizon, permissible actuators and resource budget. External physics may supply dynamics only through authorized interfaces. A physical implementation may be electrical, photonic, mechanical, ionic or hybrid; no particular material is required.

| Component | Responsibility | Candidate implementation |
| --- | --- | --- |
| Boundary membrane | Select coupling; preserve independent observation; translate units and admissible signal levels | Sensor, isolation stage, analog filter, gain/phase normalization |
| Reservoirs | Nonlinear transient processing; multiscale state | RC/oscillator networks, mechanical resonators |
| Persistent adaptation | Retain useful coupling changes | Variable conductance, bounded analog integrator, nonvolatile element |
| Residual mesh | Recruit extra capacity when error persists; allow sparse raw bypass | Summing/difference stages, comparators, fan-out |
| Resource guard | Limit energy, coupling, exploration and action | Current limits, saturation, watchdog, protected sensory path |
| Shadow reservoir | Explore isolated alternatives with finite horizon and confidence checks | Switchable surrogate circuit |
| Symbolic core | Exact reasoning, verification, compilation, fallback and audit | MCU or other conventional machine |

## B. Operational regimes

1. Coupled: follow and act on real environmental dynamics.
2. Local adaptation: modify bounded couplings from local activity and outcome feedback.
3. Recruitment: unresolved error activates additional capacity. Error magnitude alone is not a semantic address.
4. Exploration: residual persistence may activate non-reciprocal interactions or novel mixing; hysteresis and energy ceilings bound the excursion.
5. Decoupled: isolate a surrogate to evaluate candidate futures; no direct actuation from an unverified rollout.
6. Incorporation: couple to an authorized external physical resource with a defined transfer function, cost, timeout and release condition.
7. Escalation/fallback: transmit a task to a conventional solver when local uncertainty, resource limits or exactness demand it.

These are candidate distributed regimes, not an instruction sequence. Multiple regions may occupy different regimes simultaneously.

## C. Contracts

Each coupling declares physical variable and units, bandwidth, admissible amplitude, reference scale, transfer fidelity, energy source, directionality, authorization, fault behavior and isolation method. Each task declares success metric, maximum tracking error, latency and uncertainty tolerance, unsafe action set, and a timeout. Every irreversible action must have an independently enforced limit.

Cross-substrate communication may convey phase differences, dimensionless groups or other calibrated observables. It still carries information and incurs transduction costs. A simple resonance match is not evidence of capability. Learn or validate the correspondence between coupling and task utility.

Residual routing: pass the unhandled task-relevant discrepancy to additional regions; retain a protected raw observation path or occasional samples across timescales. Never equate a physically absorbed signal with a solved task without an independent measurement. Prevent dominance by bounded fan-out, energy budgets and minimum observation.

## D. Local constitution

- Bound state and parameter ranges; require stable or fail-safe dynamics over the tested operating envelope.
- Enforce maximum current, temperature, actuator amplitude and slew outside adaptive control.
- A non-adaptive observer must retain access to the task output and reference; it may log or interlock without supplying learning labels.
- A local error signal cannot be made smaller by disabling the measurement path.
- Exploration has a cap, refractory period and separate entry/exit thresholds. Reserve protected capacity for rare signals.
- Shadow rollouts expire, are isolated from actuators and are checked against held-out observations before recommendations influence action.
- Resource incorporation is explicitly authorized, limited, observable and disconnectable; no autonomous uncontrolled expansion.
- Provide rollback/reset or safe shutdown. Keep required durable records in conventional storage.

## E. Baseline architecture versus extension

The smallest hardware demonstrator needs a stimulus, sensor, nonlinear or multi-timescale network, bounded readout, comparator or actuator, independent measurement and power instrumentation. It does not need molecular storage, a new chip, topological memory or a shadow reservoir. Add mechanisms one at a time, ablate each, and record its incremental cost and benefit.

The full dual-regime ecology is a long-term hypothesis. Successful optical control does not establish general computation, language capability, consciousness or data-centre replacement.
