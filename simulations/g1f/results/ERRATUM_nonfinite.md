# G1F audit — non-finite decision handling in Experiment D

**Defect (disclosed in the G1F report, deviation 2).** The preregistration required non-finite state estimates or
rollouts to raise and fall back to no action, counted as failures. In Experiment D the open-loop propagation used by the
PERIODIC initialization had no finiteness check, and the rollout summary took `argmin` over expected losses that could
be NaN. In the double well, 14 of 1080 PERIODIC decisions (worlds 5, 7, 9, 10, 11) produced non-finite rollouts that were
silently turned into a choice.

**Correction.** `LagModel.propagate` raises on a non-finite state or covariance; the rollout summary raises on
non-finite expected losses; `decide.guarded` turns any such failure into the bounded no-action choice and the caller
counts it (`failure` column). Tests cover an infinite state, a divergent cubic propagation, divergent and NaN rollouts,
the guard itself, and the PERIODIC fallback path in `run_d.py`
(`test_nonfinite_propagation_and_rollout_raise`, `test_guarded_fallback_counts_failures`,
`test_run_d_periodic_falls_back_to_no_action`).

**Reproduction.** Only the PERIODIC variant, original seeds and settings (`scripts/audit_periodic.py` →
`D/d1_periodic_corrected.csv`, `audit_periodic.json`). The original `D/d1.csv` is unchanged.

| | linear | double well |
|---|---|---|
| decisions | 1080 | 1080 |
| explicit failures (fallback to no action) | 0 | 14 |
| finite decisions identical to the original | 1080/1080 | 1066/1066 |
| PERIODIC mean regret, original → corrected | 0.0723 → 0.0723 | 0.2554 → 0.2554 |

The original silent behaviour happened to coincide with the fallback (NumPy's `argmin` returns the first NaN, index 0 =
no action), so every number is unchanged. **No verdict changes**: PERIODIC is not part of D-1's criterion, and the
D-1 statements about it (worse than continuous synchronization) hold. Experiments B, C and E produced no non-finite
expected losses (checked: 0 of 7500 rows). The full G1F benchmark was not reopened.
