# Experiment B — residual semantics (results)

Held-out test episodes (split `eval`), 40 s each, first 10 s discarded (online readout warm-up). Pooled test R² with episode-bootstrap 95% CI. Targets: T1 = event amplitude 0.3 s ahead (requires remembering a weak precursor 0.5–0.8 s back), T2 = slow drift hidden under a fast nuisance, T3 = indicator that a weak precursor started within the last 1 s. `M+S` = probe on medium+slow states only (what downstream stages received); `rcb(rho1)` = probe on a 2 s raised-cosine history of the signal the fast stage transmits.

| condition | view | T1_event_in_0.3s | T2_slow_drift | T3_precursor_within_1s |
| --- | --- | --- | --- | --- |
| s_history | rcb(s) | 0.12 [0.11, 0.14] | 0.85 [0.81, 0.88] | 0.10 [0.07, 0.12] |
| predictive | M+S | 0.14 [0.12, 0.16] | 0.55 [0.42, 0.62] | 0.30 [0.26, 0.33] |
| predictive | all | 0.15 [0.13, 0.16] | 0.86 [0.82, 0.89] | 0.27 [0.23, 0.30] |
| predictive | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| predictive | rcb(rho1) | 0.12 [0.11, 0.14] | 0.20 [0.03, 0.29] | 0.10 [0.08, 0.12] |
| correction | M+S | 0.02 [0.01, 0.02] | 0.46 [0.24, 0.59] | 0.15 [0.13, 0.17] |
| correction | all | 0.07 [0.06, 0.08] | 0.88 [0.85, 0.90] | 0.20 [0.17, 0.22] |
| correction | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| correction | rcb(rho1) | 0.00 [-0.00, 0.00] | 0.22 [0.04, 0.32] | 0.09 [0.07, 0.11] |
| representation | M+S | 0.12 [0.10, 0.14] | 0.36 [0.23, 0.45] | 0.22 [0.18, 0.25] |
| representation | all | 0.13 [0.11, 0.14] | 0.85 [0.81, 0.88] | 0.22 [0.19, 0.25] |
| representation | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| representation | rcb(rho1) | 0.10 [0.09, 0.11] | 0.12 [-0.03, 0.17] | 0.08 [0.07, 0.09] |
| parallel | M+S | 0.14 [0.12, 0.16] | 0.87 [0.83, 0.89] | 0.24 [0.20, 0.27] |
| parallel | all | 0.16 [0.14, 0.18] | 0.87 [0.83, 0.89] | 0.25 [0.21, 0.29] |
| parallel | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| parallel | rcb(rho1) | 0.12 [0.11, 0.14] | 0.85 [0.81, 0.88] | 0.10 [0.07, 0.12] |
| frequency | M+S | 0.20 [0.17, 0.22] | 0.86 [0.82, 0.88] | 0.35 [0.31, 0.39] |
| frequency | all | 0.22 [0.20, 0.25] | 0.87 [0.83, 0.89] | 0.33 [0.29, 0.37] |
| frequency | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| frequency | rcb(rho1) | 0.12 [0.11, 0.14] | 0.21 [0.03, 0.32] | 0.10 [0.07, 0.12] |
| predictive_mu0.1 | M+S | 0.14 [0.12, 0.16] | 0.84 [0.80, 0.87] | 0.25 [0.20, 0.29] |
| predictive_mu0.1 | all | 0.16 [0.13, 0.18] | 0.87 [0.83, 0.89] | 0.25 [0.21, 0.30] |
| predictive_mu0.1 | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| predictive_mu0.1 | rcb(rho1) | 0.12 [0.10, 0.14] | 0.65 [0.53, 0.71] | 0.10 [0.07, 0.12] |
| predictive_mu10 | M+S | 0.16 [0.14, 0.19] | 0.03 [-0.17, 0.12] | 0.35 [0.30, 0.40] |
| predictive_mu10 | all | 0.16 [0.14, 0.19] | 0.87 [0.83, 0.89] | 0.34 [0.29, 0.39] |
| predictive_mu10 | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| predictive_mu10 | rcb(rho1) | 0.13 [0.11, 0.15] | -0.00 [-0.18, 0.07] | 0.11 [0.07, 0.14] |
| correction_mu0.1 | M+S | 0.01 [0.00, 0.02] | 0.92 [0.91, 0.94] | 0.13 [0.10, 0.15] |
| correction_mu0.1 | all | 0.09 [0.08, 0.10] | 0.94 [0.92, 0.95] | 0.35 [0.31, 0.37] |
| correction_mu0.1 | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| correction_mu0.1 | rcb(rho1) | 0.00 [-0.00, 0.01] | 0.66 [0.53, 0.73] | 0.09 [0.06, 0.12] |
| correction_mu10 | M+S | 0.02 [0.01, 0.02] | 0.17 [0.01, 0.26] | 0.18 [0.16, 0.20] |
| correction_mu10 | all | 0.09 [0.07, 0.10] | 0.86 [0.82, 0.89] | 0.20 [0.18, 0.22] |
| correction_mu10 | F | 0.06 [0.05, 0.07] | 0.83 [0.78, 0.85] | 0.12 [0.11, 0.13] |
| correction_mu10 | rcb(rho1) | 0.00 [-0.00, 0.00] | 0.07 [-0.11, 0.15] | 0.06 [0.05, 0.07] |

## Paired difference vs parallel access (negative = information lost relative to parallel)

| condition | view | T1_event_in_0.3s | T2_slow_drift | T3_precursor_within_1s |
| --- | --- | --- | --- | --- |
| correction | M+S | -0.12 [-0.14, -0.11] | -0.41 [-0.62, -0.27] | -0.08 [-0.12, -0.05] |
| correction | rcb(rho1) | -0.12 [-0.14, -0.10] | -0.64 [-0.81, -0.52] | -0.00 [-0.04, 0.03] |
| correction_mu0.1 | M+S | -0.13 [-0.14, -0.11] | 0.06 [0.03, 0.09] | -0.11 [-0.15, -0.07] |
| correction_mu0.1 | rcb(rho1) | -0.12 [-0.14, -0.10] | -0.20 [-0.31, -0.12] | -0.00 [-0.05, 0.03] |
| correction_mu10 | M+S | -0.12 [-0.14, -0.10] | -0.69 [-0.85, -0.60] | -0.05 [-0.09, -0.03] |
| correction_mu10 | rcb(rho1) | -0.12 [-0.14, -0.10] | -0.79 [-0.95, -0.69] | -0.03 [-0.06, -0.01] |
| frequency | M+S | 0.06 [0.05, 0.07] | -0.01 [-0.01, -0.01] | 0.11 [0.08, 0.14] |
| frequency | rcb(rho1) | -0.00 [-0.00, 0.00] | -0.64 [-0.82, -0.52] | 0.00 [-0.00, 0.00] |
| predictive | M+S | -0.00 [-0.02, 0.01] | -0.32 [-0.43, -0.24] | 0.06 [0.04, 0.08] |
| predictive | rcb(rho1) | -0.00 [-0.01, 0.00] | -0.65 [-0.82, -0.55] | 0.01 [0.00, 0.02] |
| predictive_mu0.1 | M+S | 0.00 [-0.00, 0.01] | -0.02 [-0.04, -0.01] | 0.01 [-0.01, 0.03] |
| predictive_mu0.1 | rcb(rho1) | -0.00 [-0.00, 0.00] | -0.21 [-0.31, -0.14] | -0.00 [-0.00, 0.00] |
| predictive_mu10 | M+S | 0.02 [0.00, 0.04] | -0.84 [-1.03, -0.74] | 0.12 [0.09, 0.14] |
| predictive_mu10 | rcb(rho1) | 0.00 [-0.01, 0.01] | -0.86 [-1.02, -0.77] | 0.01 [0.00, 0.02] |
| representation | M+S | -0.02 [-0.03, -0.01] | -0.51 [-0.61, -0.43] | -0.02 [-0.05, 0.01] |
| representation | rcb(rho1) | -0.02 [-0.03, -0.01] | -0.73 [-0.87, -0.68] | -0.02 [-0.04, 0.00] |

## Paired difference vs the predictive definition, M+S view (criterion B-2; positive = preserves more)

| condition | view | T1_event_in_0.3s | T2_slow_drift | T3_precursor_within_1s |
| --- | --- | --- | --- | --- |
| correction | M+S | -0.12 [-0.14, -0.10] | -0.09 [-0.24, 0.03] | -0.14 [-0.18, -0.11] |
| representation | M+S | -0.02 [-0.03, -0.00] | -0.19 [-0.30, -0.09] | -0.08 [-0.10, -0.05] |
| parallel | M+S | 0.00 [-0.01, 0.02] | 0.32 [0.24, 0.43] | -0.06 [-0.08, -0.04] |
| frequency | M+S | 0.06 [0.04, 0.08] | 0.31 [0.24, 0.42] | 0.05 [0.01, 0.09] |

## Transmitted residual variance relative to the observation

| condition | mu scale | var(rho1)/var(s) | var(rho2)/var(s) | max |x| |
| --- | --- | --- | --- | --- |
| predictive | 1.0 | 0.350 | 0.344 | 0.536 |
| correction | 1.0 | 0.218 | 0.186 | 0.536 |
| representation | 1.0 | 0.208 | 0.197 | 0.536 |
| parallel | 1.0 | 1.000 | 1.000 | 0.536 |
| frequency | 1.0 | 0.175 | 0.413 | 0.536 |
| predictive | 0.1 | 0.560 | 0.478 | 0.536 |
| predictive | 10.0 | 0.326 | 0.334 | 0.536 |
| correction | 0.1 | 0.372 | 0.304 | 0.536 |
| correction | 10.0 | 0.099 | 0.077 | 0.536 |
