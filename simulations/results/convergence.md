# Integration-step convergence

Reference: RK4 with m = 32 substeps per 0.01 s sample. Episodes: stages 1_stationary, 3_cue, 4_polarity x 2 seeds (split `convergence`). Controllers dev-trained once at the configured m = 2, then evaluated with each m. `order` = log2 of successive short-horizon errors (4 expected for RK4 until round-off).

| arm | m | max|dy| 0-3 s | order | max|du| 0-3 s | max|dy| full | max|du| full | max|Δrms| | gate mismatch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PID | 1 | 1.05e-07 | nan | 4.17e-07 | 6.32e-07 | 1.37e-06 | 1.10e-08 | nan |
| PID | 2 | 6.29e-09 | 4.06 | 2.50e-08 | 3.79e-08 | 8.23e-08 | 6.57e-10 | nan |
| PID | 4 | 3.85e-10 | 4.03 | 1.53e-09 | 2.32e-09 | 5.04e-09 | 4.02e-11 | nan |
| PID | 8 | 2.37e-11 | 4.02 | 9.43e-11 | 1.43e-10 | 3.10e-10 | 2.48e-12 | nan |
| PID | 16 | 1.39e-12 | 4.09 | 5.52e-12 | 8.36e-12 | 1.82e-11 | 1.45e-13 | nan |
| STATIC | 1 | 1.39e-04 | nan | 3.79e-04 | 6.74e-04 | 1.87e-03 | 3.86e-05 | 0.0003 |
| STATIC | 2 | 6.61e-06 | 4.39 | 1.77e-05 | 2.79e-05 | 7.64e-05 | 1.93e-06 | 0.0000 |
| STATIC | 4 | 6.54e-07 | 3.34 | 1.75e-06 | 2.27e-06 | 6.22e-06 | 1.09e-07 | 0.0000 |
| STATIC | 8 | 9.46e-08 | 2.79 | 2.80e-07 | 1.57e-06 | 4.33e-06 | 1.37e-08 | 0.0000 |
| STATIC | 16 | 2.48e-08 | 1.93 | 6.86e-08 | 2.11e-07 | 6.11e-07 | 1.18e-09 | 0.0000 |
| ADAPT | 1 | 6.36e-08 | nan | 1.36e-07 | 3.57e-03 | 2.05e-02 | 4.74e-06 | nan |
| ADAPT | 2 | 3.81e-09 | 4.06 | 8.13e-09 | 2.08e-04 | 1.20e-03 | 2.81e-07 | nan |
| ADAPT | 4 | 2.33e-10 | 4.03 | 4.98e-10 | 1.27e-05 | 7.31e-05 | 1.72e-08 | nan |
| ADAPT | 8 | 1.44e-11 | 4.02 | 3.07e-11 | 7.83e-07 | 4.50e-06 | 1.06e-09 | nan |
| ADAPT | 16 | 8.41e-13 | 4.09 | 1.79e-12 | 4.54e-08 | 2.61e-07 | 6.14e-11 | nan |
| RCE | 1 | 1.13e-05 | nan | 3.22e-05 | 1.54e+00 | 1.96e+00 | 2.57e-02 | 0.0001 |
| RCE | 2 | 6.00e-07 | 4.24 | 1.70e-06 | 1.45e-02 | 4.24e-02 | 5.21e-05 | 0.0000 |
| RCE | 4 | 3.47e-08 | 4.11 | 9.80e-08 | 1.07e-03 | 3.10e-03 | 3.85e-06 | 0.0000 |
| RCE | 8 | 2.08e-09 | 4.06 | 5.86e-09 | 5.36e-05 | 1.55e-04 | 1.94e-07 | 0.0000 |
| RCE | 16 | 1.20e-10 | 4.11 | 3.38e-10 | 1.28e-05 | 3.73e-05 | 4.63e-08 | 0.0000 |

## RCE development training vs substeps

Relative L2 difference of learned control-readout weights after the full development curriculum, against m = 8.

| m | rel. L2 diff of w | L1 norm of w |
| --- | --- | --- |
| 1 | 8.44e-04 | 1.458 |
| 2 | 4.75e-06 | 1.459 |
| 4 | 4.22e-07 | 1.459 |
| 8 | 0.00e+00 | 1.459 |
