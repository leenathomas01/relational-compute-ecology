# G1D erratum — the REJ validation check was inoperative in the preregistered run

Found after the held-out runs, while diagnosing why REJ rejected nothing at every κ (all three tuning scores were equal).

**Defect.** `with_rej` (scripts/run_e.py) holds back 25 % of the calibration data for validation. At N_cal = 20 that is
5 samples (+2 history). The preregistered `val_err` scored 5-step-ahead windows on it; no 5-step window fits, so
`nrmse()` averaged an empty set and returned NaN for both the transferred and the no-transfer model. `NaN > κ·NaN` is
False, so every transfer was accepted. The preregistered E-3 verdict ("0/26 failing LDO transfers rejected") therefore
measures the bug, not the method. The test suite did not cover the validation block length.

**Correction.** `val_err` now scores one-step-ahead error on the held-back block (4 windows) and raises if the result is
not finite. The preregistered function is kept as `val_err_superseded` and is reproduced with
`run_e.py --superseded-rej`. A test (`test_rej_validation_is_finite_and_rejects_a_wrong_model`) documents the NaN and
checks that a model with wrong poles scores worse. κ was re-tuned on the tune pairs with the same protocol (κ = 1.0
again; tuning scores 0.164 / 0.182 / 0.186).

**Re-run.** Experiment E only, same held-out split (`evalE`) and seeds, written to `results/rejfix/E/`; the
preregistered outputs in `results/E/` are kept. All 1960 non-REJ rows are identical (0 mismatches); only the REJ rows
change. Criteria on the corrected run: `results/CRITERIA_rejfix.md`.

| | preregistered (inoperative) | corrected |
|---|---|---|
| E6 mismatch: failing LDO transfers rejected | 0 / 26 | 20 / 26 (0.77) |
| E0 shared: transfers rejected | 0 / 40 | 9 / 40 (0.23) |
| LDO+REJ median NRMSE, E0 / E6 | 0.044 / 0.363 | 0.067 / 0.212 |
| E-3 (≥ 0.5 detected and ≤ 0.20 false rejection) | not met | **not met** (false rejection 0.23) |
| E-4 E4 hidden mode, confidently wrong | 18 / 34 → flagged | 12 / 34 → not flagged |

E-3 remains not met, now for a substantive reason: a 15-versus-5-sample validation split detects most harmful transfers
but also rejects about a quarter of good ones, which costs a third of the shared-condition benefit. Only E-3 and the E4
row of E-4 depend on REJ; no other criterion or the recommendation changes. The corrected numbers are post-hoc and are
reported as such.
