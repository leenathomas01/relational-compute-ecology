# G1.2 Experiment C — noise-robustness mechanism (results)

Open-loop probes, G1.1 experiment-A task with fresh seeds; held-out R² of the cue-triggered pulse 0.04 s and 0.2 s ahead; reservoir-type representations averaged over 5 realizations; hierarchical bootstrap 95% CI (realizations × test episodes).

| regime | cue noise σ | representation | R² pulse +0.04 s | R² pulse +0.2 s |
| --- | --- | --- | --- | --- |
| G1.1_code | 0.05 | g11_direct_all | 0.89 [0.88, 0.90] | 0.95 [0.94, 0.95] |
| G1.1_code | 0.05 | g11_rcb | 0.90 [0.89, 0.91] | 0.90 [0.89, 0.91] |
| G1.1_code | 0.2 | g11_direct_all | 0.64 [0.61, 0.66] | 0.82 [0.80, 0.83] |
| G1.1_code | 0.2 | g11_rcb | 0.42 [0.38, 0.45] | 0.42 [0.38, 0.45] |
| G1.1_code | 0.5 | g11_direct_all | 0.17 [0.13, 0.19] | 0.27 [0.23, 0.31] |
| G1.1_code | 0.5 | g11_rcb | 0.09 [0.07, 0.11] | 0.09 [0.07, 0.11] |
| tuned@0.05 | 0.05 | efb | 0.85 [0.83, 0.86] | 0.89 [0.88, 0.90] |
| tuned@0.05 | 0.05 | leaky_lin | 0.80 [0.78, 0.82] | 0.88 [0.87, 0.89] |
| tuned@0.05 | 0.05 | leaky_lin_1tau | 0.06 [0.05, 0.08] | 0.40 [0.35, 0.45] |
| tuned@0.05 | 0.05 | leaky_tanh | 0.82 [0.82, 0.83] | 0.94 [0.93, 0.94] |
| tuned@0.05 | 0.05 | lres | 0.87 [0.86, 0.88] | 0.90 [0.88, 0.90] |
| tuned@0.05 | 0.05 | nres | 0.90 [0.89, 0.90] | 0.95 [0.95, 0.96] |
| tuned@0.05 | 0.05 | nres_fat | 0.90 [0.89, 0.90] | 0.95 [0.94, 0.95] |
| tuned@0.05 | 0.05 | rcb | 0.90 [0.89, 0.91] | 0.90 [0.89, 0.91] |
| tuned@0.05 | 0.05 | refb | 0.87 [0.87, 0.88] | 0.94 [0.93, 0.94] |
| tuned@0.05 | 0.05 | sefb | 0.85 [0.84, 0.86] | 0.89 [0.88, 0.90] |
| tuned@0.05 | 0.05 | tdl | 0.81 [0.80, 0.82] | 0.81 [0.80, 0.82] |
| tuned@0.05 | 0.05 | trb | 0.97 [0.97, 0.98] | 0.97 [0.97, 0.98] |
| tuned@0.05 | 0.2 | efb | 0.38 [0.34, 0.41] | 0.41 [0.38, 0.45] |
| tuned@0.05 | 0.2 | leaky_lin | 0.36 [0.32, 0.39] | 0.41 [0.37, 0.44] |
| tuned@0.05 | 0.2 | leaky_lin_1tau | 0.03 [0.02, 0.04] | 0.19 [0.14, 0.23] |
| tuned@0.05 | 0.2 | leaky_tanh | 0.63 [0.61, 0.65] | 0.83 [0.82, 0.85] |
| tuned@0.05 | 0.2 | lres | 0.40 [0.36, 0.43] | 0.42 [0.37, 0.45] |
| tuned@0.05 | 0.2 | nres | 0.63 [0.61, 0.65] | 0.81 [0.79, 0.82] |
| tuned@0.05 | 0.2 | nres_fat | 0.61 [0.59, 0.64] | 0.80 [0.78, 0.81] |
| tuned@0.05 | 0.2 | rcb | 0.42 [0.38, 0.46] | 0.42 [0.38, 0.45] |
| tuned@0.05 | 0.2 | refb | 0.56 [0.53, 0.58] | 0.63 [0.60, 0.65] |
| tuned@0.05 | 0.2 | sefb | 0.39 [0.35, 0.42] | 0.42 [0.38, 0.45] |
| tuned@0.05 | 0.2 | tdl | 0.23 [0.21, 0.25] | 0.23 [0.21, 0.25] |
| tuned@0.05 | 0.2 | trb | 0.92 [0.91, 0.93] | 0.92 [0.91, 0.93] |
| tuned@0.05 | 0.5 | efb | 0.08 [0.06, 0.10] | 0.09 [0.06, 0.11] |
| tuned@0.05 | 0.5 | leaky_lin | 0.08 [0.05, 0.10] | 0.09 [0.06, 0.11] |
| tuned@0.05 | 0.5 | leaky_lin_1tau | 0.00 [-0.00, 0.01] | 0.04 [0.03, 0.06] |
| tuned@0.05 | 0.5 | leaky_tanh | 0.18 [0.14, 0.21] | 0.28 [0.24, 0.32] |
| tuned@0.05 | 0.5 | lres | 0.08 [0.06, 0.11] | 0.09 [0.06, 0.11] |
| tuned@0.05 | 0.5 | nres | 0.17 [0.14, 0.20] | 0.28 [0.24, 0.32] |
| tuned@0.05 | 0.5 | nres_fat | 0.16 [0.13, 0.19] | 0.27 [0.23, 0.31] |
| tuned@0.05 | 0.5 | rcb | 0.10 [0.07, 0.12] | 0.10 [0.07, 0.12] |
| tuned@0.05 | 0.5 | refb | 0.15 [0.12, 0.17] | 0.17 [0.14, 0.20] |
| tuned@0.05 | 0.5 | sefb | 0.09 [0.06, 0.11] | 0.09 [0.07, 0.12] |
| tuned@0.05 | 0.5 | tdl | 0.04 [0.03, 0.05] | 0.04 [0.03, 0.05] |
| tuned@0.05 | 0.5 | trb | 0.25 [0.22, 0.28] | 0.25 [0.22, 0.28] |
| tuned@0.2 | 0.2 | efb | 0.39 [0.36, 0.42] | 0.42 [0.38, 0.45] |
| tuned@0.2 | 0.2 | leaky_lin | 0.37 [0.33, 0.40] | 0.41 [0.37, 0.44] |
| tuned@0.2 | 0.2 | leaky_lin_1tau | 0.03 [0.02, 0.04] | 0.19 [0.14, 0.23] |
| tuned@0.2 | 0.2 | leaky_tanh | 0.64 [0.61, 0.65] | 0.83 [0.82, 0.85] |
| tuned@0.2 | 0.2 | lres | 0.40 [0.36, 0.43] | 0.42 [0.37, 0.45] |
| tuned@0.2 | 0.2 | nres | 0.64 [0.63, 0.65] | 0.83 [0.81, 0.84] |
| tuned@0.2 | 0.2 | nres_fat | 0.61 [0.59, 0.64] | 0.80 [0.78, 0.81] |
| tuned@0.2 | 0.2 | rcb | 0.42 [0.38, 0.46] | 0.42 [0.38, 0.45] |
| tuned@0.2 | 0.2 | refb | 0.60 [0.57, 0.63] | 0.64 [0.61, 0.66] |
| tuned@0.2 | 0.2 | sefb | 0.39 [0.35, 0.42] | 0.42 [0.38, 0.45] |
| tuned@0.2 | 0.2 | tdl | 0.23 [0.21, 0.25] | 0.23 [0.21, 0.25] |
| tuned@0.2 | 0.2 | trb | 0.95 [0.94, 0.95] | 0.94 [0.94, 0.95] |

## Factor contrasts (difference in R², a − b)

| regime | σ | contrast | factor | Δ +0.04 s | Δ +0.2 s |
| --- | --- | --- | --- | --- | --- |
| tuned@0.05 | 0.05 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.03 [0.01, 0.05] | 0.05 [0.05, 0.07] |
| tuned@0.05 | 0.05 | nres − lres | nonlinearity (with recurrence) | 0.02 [0.02, 0.03] | 0.06 [0.05, 0.07] |
| tuned@0.05 | 0.05 | sefb − efb | nonlinearity after filtering (conventional) | 0.00 [-0.00, 0.01] | 0.00 [0.00, 0.01] |
| tuned@0.05 | 0.05 | trb − rcb | threshold before filtering (conventional) | 0.07 [0.06, 0.08] | 0.07 [0.06, 0.08] |
| tuned@0.05 | 0.05 | refb − efb | rectification before filtering (conventional) | 0.03 [0.02, 0.04] | 0.05 [0.04, 0.05] |
| tuned@0.05 | 0.05 | lres − leaky_lin | recurrence (linear) | 0.07 [0.06, 0.10] | 0.01 [0.01, 0.01] |
| tuned@0.05 | 0.05 | nres − leaky_tanh | recurrence (nonlinear) | 0.07 [0.06, 0.08] | 0.01 [0.01, 0.02] |
| tuned@0.05 | 0.05 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.74 [0.71, 0.76] | 0.48 [0.44, 0.53] |
| tuned@0.05 | 0.05 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.09 [0.09, 0.10] | 0.09 [0.09, 0.10] |
| tuned@0.05 | 0.05 | nres_fat − nres | fatigue | -0.00 [-0.01, 0.01] | -0.00 [-0.00, 0.00] |
| tuned@0.05 | 0.05 | nres − rcb | reservoir vs linear conventional | -0.01 [-0.01, 0.00] | 0.05 [0.04, 0.06] |
| tuned@0.05 | 0.05 | nres − trb | reservoir vs thresholded conventional | -0.08 [-0.08, -0.07] | -0.02 [-0.03, -0.02] |
| tuned@0.05 | 0.2 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.28 [0.24, 0.32] | 0.42 [0.39, 0.47] |
| tuned@0.05 | 0.2 | nres − lres | nonlinearity (with recurrence) | 0.23 [0.21, 0.27] | 0.39 [0.36, 0.43] |
| tuned@0.05 | 0.2 | sefb − efb | nonlinearity after filtering (conventional) | 0.01 [0.00, 0.01] | 0.00 [-0.00, 0.01] |
| tuned@0.05 | 0.2 | trb − rcb | threshold before filtering (conventional) | 0.49 [0.46, 0.54] | 0.49 [0.46, 0.53] |
| tuned@0.05 | 0.2 | refb − efb | rectification before filtering (conventional) | 0.18 [0.16, 0.19] | 0.22 [0.20, 0.23] |
| tuned@0.05 | 0.2 | lres − leaky_lin | recurrence (linear) | 0.04 [0.03, 0.05] | 0.01 [0.00, 0.01] |
| tuned@0.05 | 0.2 | nres − leaky_tanh | recurrence (nonlinear) | -0.00 [-0.02, 0.02] | -0.03 [-0.04, -0.01] |
| tuned@0.05 | 0.2 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.33 [0.29, 0.36] | 0.22 [0.18, 0.26] |
| tuned@0.05 | 0.2 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.19 [0.17, 0.20] | 0.19 [0.18, 0.21] |
| tuned@0.05 | 0.2 | nres_fat − nres | fatigue | -0.02 [-0.05, 0.00] | -0.01 [-0.03, 0.01] |
| tuned@0.05 | 0.2 | nres − rcb | reservoir vs linear conventional | 0.21 [0.19, 0.24] | 0.38 [0.35, 0.42] |
| tuned@0.05 | 0.2 | nres − trb | reservoir vs thresholded conventional | -0.28 [-0.31, -0.27] | -0.11 [-0.13, -0.10] |
| tuned@0.05 | 0.5 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.10 [0.08, 0.13] | 0.19 [0.16, 0.23] |
| tuned@0.05 | 0.5 | nres − lres | nonlinearity (with recurrence) | 0.09 [0.07, 0.11] | 0.19 [0.16, 0.22] |
| tuned@0.05 | 0.5 | sefb − efb | nonlinearity after filtering (conventional) | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.01] |
| tuned@0.05 | 0.5 | trb − rcb | threshold before filtering (conventional) | 0.15 [0.13, 0.17] | 0.15 [0.13, 0.17] |
| tuned@0.05 | 0.5 | refb − efb | rectification before filtering (conventional) | 0.06 [0.05, 0.08] | 0.08 [0.07, 0.09] |
| tuned@0.05 | 0.5 | lres − leaky_lin | recurrence (linear) | 0.01 [0.00, 0.01] | 0.00 [-0.00, 0.00] |
| tuned@0.05 | 0.5 | nres − leaky_tanh | recurrence (nonlinear) | -0.01 [-0.02, 0.01] | -0.00 [-0.02, 0.02] |
| tuned@0.05 | 0.5 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.07 [0.05, 0.09] | 0.04 [0.02, 0.06] |
| tuned@0.05 | 0.5 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.06 [0.04, 0.07] | 0.06 [0.04, 0.07] |
| tuned@0.05 | 0.5 | nres_fat − nres | fatigue | -0.01 [-0.03, 0.01] | -0.01 [-0.03, 0.03] |
| tuned@0.05 | 0.5 | nres − rcb | reservoir vs linear conventional | 0.07 [0.05, 0.10] | 0.18 [0.15, 0.21] |
| tuned@0.05 | 0.5 | nres − trb | reservoir vs thresholded conventional | -0.08 [-0.10, -0.06] | 0.03 [0.01, 0.05] |
| tuned@0.2 | 0.2 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.27 [0.23, 0.31] | 0.42 [0.39, 0.47] |
| tuned@0.2 | 0.2 | nres − lres | nonlinearity (with recurrence) | 0.24 [0.21, 0.28] | 0.41 [0.38, 0.45] |
| tuned@0.2 | 0.2 | sefb − efb | nonlinearity after filtering (conventional) | -0.01 [-0.01, -0.00] | -0.00 [-0.00, 0.00] |
| tuned@0.2 | 0.2 | trb − rcb | threshold before filtering (conventional) | 0.52 [0.49, 0.57] | 0.52 [0.49, 0.57] |
| tuned@0.2 | 0.2 | refb − efb | rectification before filtering (conventional) | 0.21 [0.20, 0.22] | 0.22 [0.21, 0.23] |
| tuned@0.2 | 0.2 | lres − leaky_lin | recurrence (linear) | 0.03 [0.02, 0.05] | 0.01 [0.00, 0.01] |
| tuned@0.2 | 0.2 | nres − leaky_tanh | recurrence (nonlinear) | 0.01 [-0.01, 0.03] | -0.01 [-0.02, 0.00] |
| tuned@0.2 | 0.2 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.34 [0.30, 0.37] | 0.22 [0.18, 0.26] |
| tuned@0.2 | 0.2 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.19 [0.17, 0.20] | 0.19 [0.18, 0.21] |
| tuned@0.2 | 0.2 | nres_fat − nres | fatigue | -0.03 [-0.05, -0.01] | -0.03 [-0.05, -0.01] |
| tuned@0.2 | 0.2 | nres − rcb | reservoir vs linear conventional | 0.22 [0.19, 0.25] | 0.40 [0.37, 0.44] |
| tuned@0.2 | 0.2 | nres − trb | reservoir vs thresholded conventional | -0.30 [-0.32, -0.29] | -0.12 [-0.14, -0.11] |
| G1.1_code | 0.05 | G1.1 reservoir − G1.1 rcb (replication) | replication | -0.01 [-0.02, 0.00] | 0.05 [0.04, 0.06] |
| G1.1_code | 0.2 | G1.1 reservoir − G1.1 rcb (replication) | replication | 0.22 [0.19, 0.25] | 0.40 [0.37, 0.44] |
| G1.1_code | 0.5 | G1.1 reservoir − G1.1 rcb (replication) | replication | 0.07 [0.05, 0.09] | 0.18 [0.15, 0.22] |
| capacity@0.2 | 0.2 | rcb with 20 features | capacity | 0.42 [0.38, 0.45] | 0.42 [0.38, 0.45] |
| capacity@0.2 | 0.2 | nres with 20 features | capacity | 0.36 [0.32, 0.40] | 0.50 [0.46, 0.55] |
| capacity@0.2 | 0.2 | rcb with 60 features | capacity | 0.42 [0.38, 0.45] | 0.42 [0.38, 0.45] |
| capacity@0.2 | 0.2 | nres with 60 features | capacity | 0.63 [0.61, 0.65] | 0.81 [0.79, 0.82] |
| capacity@0.2 | 0.2 | rcb with 120 features | capacity | 0.42 [0.38, 0.45] | 0.42 [0.38, 0.45] |
| capacity@0.2 | 0.2 | nres with 120 features | capacity | 0.65 [0.63, 0.66] | 0.83 [0.81, 0.85] |

## Instrumentation over complete test trajectories (tuned@0.05; mean over realizations)

| rep | σ | traj_max_abs_x | mean_abs_x | mean_abs_preact | frac_preact_gt1 | mean_local_derivative | saturation_frac | participation_ratio | entropy_rank | mean_abs_corr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| efb | 0.05 | nan | nan | nan | nan | nan | nan | 3.633 | 4.547 | 0.359 |
| efb | 0.2 | nan | nan | nan | nan | nan | nan | 3.708 | 4.648 | 0.343 |
| efb | 0.5 | nan | nan | nan | nan | nan | nan | 3.717 | 4.659 | 0.338 |
| leaky_lin | 0.05 | 0.937 | 0.080 | 0.091 | 0.001 | 1.000 | 0.000 | 3.474 | 4.403 | 0.440 |
| leaky_lin | 0.2 | 1.118 | 0.087 | 0.157 | 0.001 | 1.000 | 0.000 | 3.446 | 4.336 | 0.443 |
| leaky_lin | 0.5 | 1.526 | 0.112 | 0.332 | 0.033 | 1.000 | 0.000 | 3.388 | 4.212 | 0.448 |
| leaky_lin_1tau | 0.05 | 0.277 | 0.078 | 0.079 | 0.000 | 1.000 | 0.000 | 1.980 | 1.990 | 0.624 |
| leaky_lin_1tau | 0.2 | 0.288 | 0.078 | 0.083 | 0.000 | 1.000 | 0.000 | 1.981 | 1.990 | 0.624 |
| leaky_lin_1tau | 0.5 | 0.311 | 0.079 | 0.101 | 0.000 | 1.000 | 0.000 | 1.975 | 1.987 | 0.626 |
| leaky_tanh | 0.05 | 0.556 | 0.078 | 0.085 | 0.000 | 0.988 | 0.000 | 3.569 | 4.546 | 0.430 |
| leaky_tanh | 0.2 | 0.607 | 0.080 | 0.121 | 0.000 | 0.977 | 0.000 | 3.515 | 4.475 | 0.436 |
| leaky_tanh | 0.5 | 0.695 | 0.089 | 0.230 | 0.004 | 0.925 | 0.000 | 3.428 | 4.340 | 0.444 |
| lres | 0.05 | 2.125 | 0.103 | 0.130 | 0.007 | 1.000 | 0.000 | 4.304 | 5.767 | 0.388 |
| lres | 0.2 | 2.488 | 0.124 | 0.283 | 0.018 | 1.000 | 0.000 | 4.296 | 5.736 | 0.389 |
| lres | 0.5 | 3.403 | 0.191 | 0.646 | 0.214 | 1.000 | 0.000 | 4.218 | 5.589 | 0.393 |
| nres | 0.05 | 0.347 | 0.094 | 0.096 | 0.000 | 0.986 | 0.000 | 4.803 | 6.157 | 0.337 |
| nres | 0.2 | 0.364 | 0.094 | 0.100 | 0.000 | 0.985 | 0.000 | 4.886 | 6.335 | 0.341 |
| nres | 0.5 | 0.419 | 0.094 | 0.116 | 0.000 | 0.979 | 0.000 | 4.763 | 6.309 | 0.356 |
| nres_fat | 0.05 | 0.365 | 0.102 | 0.105 | 0.000 | 0.983 | 0.000 | 4.984 | 6.331 | 0.318 |
| nres_fat | 0.2 | 0.375 | 0.102 | 0.107 | 0.000 | 0.982 | 0.000 | 5.128 | 6.559 | 0.319 |
| nres_fat | 0.5 | 0.404 | 0.102 | 0.117 | 0.000 | 0.979 | 0.000 | 5.170 | 6.741 | 0.331 |
| rcb | 0.05 | nan | nan | nan | nan | nan | nan | 34.385 | 40.402 | 0.031 |
| rcb | 0.2 | nan | nan | nan | nan | nan | nan | 50.124 | 54.348 | 0.018 |
| rcb | 0.5 | nan | nan | nan | nan | nan | nan | 55.503 | 57.586 | 0.013 |
| refb | 0.05 | nan | nan | nan | nan | nan | nan | 2.599 | 3.098 | 0.440 |
| refb | 0.2 | nan | nan | nan | nan | nan | nan | 2.613 | 3.117 | 0.432 |
| refb | 0.5 | nan | nan | nan | nan | nan | nan | 2.619 | 3.127 | 0.430 |
| sefb | 0.05 | nan | nan | nan | nan | nan | nan | 3.026 | 3.717 | 0.399 |
| sefb | 0.2 | nan | nan | nan | nan | nan | nan | 3.086 | 3.803 | 0.386 |
| sefb | 0.5 | nan | nan | nan | nan | nan | nan | 3.089 | 3.808 | 0.384 |
| tdl | 0.05 | nan | nan | nan | nan | nan | nan | 47.002 | 51.744 | 0.019 |
| tdl | 0.2 | nan | nan | nan | nan | nan | nan | 59.110 | 59.550 | 0.009 |
| tdl | 0.5 | nan | nan | nan | nan | nan | nan | 59.699 | 59.849 | 0.007 |
| trb | 0.05 | nan | nan | nan | nan | nan | nan | 37.723 | 42.809 | 0.028 |
| trb | 0.2 | nan | nan | nan | nan | nan | nan | 39.691 | 45.158 | 0.025 |
| trb | 0.5 | nan | nan | nan | nan | nan | nan | 54.187 | 56.806 | 0.015 |

## Audit of the G1.1 `max_abs_x` diagnostic

G1.1 `exp_a.reservoir_states` returned `np.abs(res.x).max()` after the last step, i.e. the final state, not the trajectory maximum. Recomputed on the same G1.1 configuration, seeds, parameters and held-out split:

| configuration | regime | logged (final state) | trajectory max | 99th pct of per-sample max | 99.9th pct |
| --- | --- | --- | --- | --- | --- |
| fast_only | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| fast_only | retuned | 0.281 | 0.477 | 0.350 | 0.448 |
| direct_all | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| direct_all | retuned | 0.286 | 0.477 | 0.350 | 0.448 |
| fixed_bypass | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| fixed_bypass | retuned | 0.284 | 0.477 | 0.350 | 0.448 |
| adaptive_bypass | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| adaptive_bypass | retuned | 0.281 | 0.477 | 0.350 | 0.448 |
