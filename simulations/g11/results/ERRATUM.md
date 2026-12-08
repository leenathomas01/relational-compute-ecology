# G1.1 erratum — `max_abs_x`

Found and quantified by the G1.2 audit (`../../g12/results/C/audit_max_abs_x.csv`, criterion C-3).

**What was wrong.** `mech/exp_a.reservoir_states` and `mech/exp_b.run_cascade` returned
`np.abs(res.x).max()` after the last integration step: the maximum over units of the **final
state**, not the maximum over the trajectory. The value appears as `max_abs_x` in `A/main.csv`
and as the "max |x|" column of `B/summary.md`, and it supported the report statement "open-loop
states stay within |x| < 0.29 (near-linear regime)".

**Corrected values (experiment A).** Recomputed with the unchanged G1.1 code path, configuration,
network (seed 7), parameters and held-out episodes (20, cue noise σ = 0.05):

| configuration | parameters | logged (final state) | trajectory max | 99th pct of per-sample max | 99.9th pct |
| --- | --- | --- | --- | --- | --- |
| all four access modes | G1 parameters | 0.269 | 0.496 | 0.348 | 0.468 |
| all four access modes | G1.1 re-tuned | 0.281–0.286 | 0.477 | 0.350 | 0.448 |

The trajectory maximum is identical across access modes because it is reached by a fast-region
unit at a cue event (t ≈ 23.6 s in the audited set), and the fast region receives the cue in every
mode; medium/slow maxima are 0.28–0.34 and 0.19–0.21.

**Corrected statement.** Open-loop states reach |x| ≈ 0.48–0.50 at cue events (99.9th percentile
of the per-sample maximum ≈ 0.45–0.47) and are smaller elsewhere: the tanh is mildly engaged at
cue peaks (local slope ≈ 0.75–0.8 there) and near-linear on average. G1.2 instrumentation of the
G1.2 nonlinear reservoir over complete trajectories gives the same picture (mean local derivative
0.98; fraction of samples with |tanh(pre-activation)| > 0.9 below 0.0005), and G1.2 C shows that this mild nonlinearity is nevertheless
what makes the reservoir more noise-robust than a linear reservoir.

**Experiment B "max |x|" column.** Also final-state values; not recomputed. Read it as an
end-of-episode snapshot, not a bound.

**Unaffected.** No G1.1 criterion used `max_abs_x`; all verdicts stand. The G1.1 code is left
unchanged (a comment marks the semantics) so committed results remain reproducible.
