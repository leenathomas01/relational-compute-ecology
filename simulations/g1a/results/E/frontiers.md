# G1A Experiment E — performance-resource frontiers

**System boundary.** Sensor front end (analog sensing, ADC, comparators, continuously evolving filter/baseline state, pre-trigger buffers) | link (messages and values transmitted) | downstream processing (feature updates, scorer multiply-accumulates, active-node time, storage) | overhead (monitoring, gating, learning, recruitment bookkeeping). A continuously evolving state is counted per update whether it is imagined as analog or digital: nothing is free. All quantities are modeled counts; none is energy. No single efficiency score is formed.

## A — detection architectures: quality vs resources (per hour)

Quality: recall at the held-out 4 FA/h operating point (FROC) for A-type events and for S (slow) events. Resources per hour. Downstream ops = feature updates + scorer MACs. Front-end ops = ADC + comparator + state updates.

### base

| arch | recall A | recall S | downstream ops/h | front-end ops/h | messages/h | payload/h | overhead ops/h | active fraction | frontier: A vs downstream | frontier: A vs (downstream+front-end+overhead) | frontier: all axes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSD | 0.51 | 0.66 | 1.14e+07 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 7.56e+05 | 1.000 | ● | ● | ● |
| ETD | 0.47 | 0.66 | 7.68e+06 | 3.6e+05 | 3.19e+04 | 1.04e+05 | 6.5e+05 | 0.884 | ● | ● | ● |
| TPD | 0.46 | 0.56 | 4.68e+05 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 | ● | ● | ● |
| MLB | 0.42 | 0.62 | 3.85e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 9.72e+05 | 1.000 |  |  | ● |
| TMB | 0.41 | 0.62 | 6.59e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 |  |  | ● |
| SRB | 0.42 | 0.71 | 3.39e+06 | 1.8e+05 | 3.6e+04 | 1.44e+05 | 1.04e+06 | 1.000 |  |  | ● |
| AHR | 0.46 | 0.71 | 2.23e+06 | 3.96e+05 | 2.64e+04 | 1.27e+05 | 5.76e+05 | 0.726 |  |  | ● |

**Break-even conditions (base condition).** X is cheaper than Y for unit prices c_k iff Σ_k c_k·Δn_k < 0, Δn_k = n_k(X) − n_k(Y) per hour. Prices are hypothetical and left symbolic; recall difference shown alongside.

| pair | Δ recall A | X cheaper iff |
| --- | --- | --- |
| ETD vs CSD | -0.04 | + 2.16e+05·c_fe − 4.1e+03·c_msg − 3.97e+04·c_val − 3.7e+06·c_ds − 1.06e+05·c_ov < 0 |
| AHR vs SRB | +0.04 | + 2.16e+05·c_fe − 9.63e+03·c_msg − 1.72e+04·c_val − 1.16e+06·c_ds − 4.68e+05·c_ov < 0 |
| TPD vs CSD | -0.05 | − 1.09e+07·c_ds − 2.52e+05·c_ov < 0 |
| SRB vs TMB | +0.01 | + 3.6e+04·c_fe − 3.2e+06·c_ds + 5.4e+05·c_ov < 0 |
| TMB vs MLB | -0.01 | + 2.74e+06·c_ds − 4.68e+05·c_ov < 0 |
| ETD vs TPD | +0.01 | + 2.16e+05·c_fe − 4.1e+03·c_msg − 3.97e+04·c_val + 7.21e+06·c_ds + 1.46e+05·c_ov < 0 |
| AHR vs TPD | +0.00 | + 2.52e+05·c_fe − 9.63e+03·c_msg − 1.72e+04·c_val + 1.76e+06·c_ds + 7.2e+04·c_ov < 0 |

### switch_B

| arch | recall A | recall S | downstream ops/h | front-end ops/h | messages/h | payload/h | overhead ops/h | active fraction | frontier: A vs downstream | frontier: A vs (downstream+front-end+overhead) | frontier: all axes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSD | 0.40 | 0.64 | 1.14e+07 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 7.56e+05 | 1.000 |  |  |  |
| ETD | 0.49 | 0.64 | 7.81e+06 | 3.6e+05 | 3.24e+04 | 1.05e+05 | 6.5e+05 | 0.899 | ● | ● | ● |
| TPD | 0.48 | 0.53 | 4.68e+05 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 | ● | ● | ● |
| MLB | 0.39 | 0.66 | 3.85e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 9.72e+05 | 1.000 |  |  | ● |
| TMB | 0.40 | 0.66 | 6.59e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 |  |  | ● |
| SRB | 0.42 | 0.66 | 3.39e+06 | 1.8e+05 | 3.6e+04 | 1.44e+05 | 1.04e+06 | 1.000 |  |  | ● |
| AHR | 0.37 | 0.66 | 2.65e+06 | 3.96e+05 | 2.73e+04 | 1.29e+05 | 5.76e+05 | 0.751 |  |  | ● |

### late_S

| arch | recall A | recall S | downstream ops/h | front-end ops/h | messages/h | payload/h | overhead ops/h | active fraction | frontier: A vs downstream | frontier: A vs (downstream+front-end+overhead) | frontier: all axes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSD | 0.44 | 0.75 | 1.14e+07 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 7.56e+05 | 1.000 |  |  | ● |
| ETD | 0.52 | 0.75 | 7.29e+06 | 3.6e+05 | 3.04e+04 | 1.02e+05 | 6.5e+05 | 0.841 |  |  | ● |
| TPD | 0.55 | 0.43 | 4.68e+05 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 | ● | ● | ● |
| MLB | 0.45 | 0.71 | 3.85e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 9.72e+05 | 1.000 |  |  | ● |
| TMB | 0.43 | 0.71 | 6.59e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 |  |  | ● |
| SRB | 0.38 | 0.79 | 3.39e+06 | 1.8e+05 | 3.6e+04 | 1.44e+05 | 1.04e+06 | 1.000 |  |  | ● |
| AHR | 0.39 | 0.71 | 2.19e+06 | 3.6e+05 | 2.51e+04 | 1.26e+05 | 5.58e+05 | 0.691 |  |  | ● |

### weak_prec

| arch | recall A | recall S | downstream ops/h | front-end ops/h | messages/h | payload/h | overhead ops/h | active fraction | frontier: A vs downstream | frontier: A vs (downstream+front-end+overhead) | frontier: all axes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSD | 0.03 | 0.66 | 1.14e+07 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 7.56e+05 | 1.000 |  |  | ● |
| ETD | 0.03 | 0.67 | 7.67e+06 | 3.6e+05 | 3.19e+04 | 1.04e+05 | 6.5e+05 | 0.884 |  |  | ● |
| TPD | 0.06 | 0.49 | 4.68e+05 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 | ● | ● | ● |
| MLB | 0.03 | 0.71 | 3.85e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 9.72e+05 | 1.000 |  |  | ● |
| TMB | 0.02 | 0.70 | 6.59e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 |  |  | ● |
| SRB | 0.01 | 0.68 | 3.39e+06 | 1.8e+05 | 3.6e+04 | 1.44e+05 | 1.04e+06 | 1.000 |  |  | ● |
| AHR | 0.02 | 0.68 | 2.25e+06 | 3.96e+05 | 2.66e+04 | 1.28e+05 | 5.76e+05 | 0.733 |  |  | ● |

### hi_noise

| arch | recall A | recall S | downstream ops/h | front-end ops/h | messages/h | payload/h | overhead ops/h | active fraction | frontier: A vs downstream | frontier: A vs (downstream+front-end+overhead) | frontier: all axes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSD | 0.23 | 0.58 | 1.14e+07 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 7.56e+05 | 1.000 |  |  |  |
| ETD | 0.30 | 0.58 | 9.18e+06 | 3.6e+05 | 3.78e+04 | 1.1e+05 | 6.5e+05 | 1.050 | ● | ● | ● |
| TPD | 0.28 | 0.46 | 4.68e+05 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 | ● | ● | ● |
| MLB | 0.20 | 0.64 | 3.85e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 9.72e+05 | 1.000 |  |  | ● |
| TMB | 0.23 | 0.69 | 6.59e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 |  |  | ● |
| SRB | 0.17 | 0.64 | 3.39e+06 | 1.8e+05 | 3.6e+04 | 1.44e+05 | 1.04e+06 | 1.000 |  |  | ● |
| AHR | 0.17 | 0.64 | 2.47e+06 | 3.96e+05 | 3.48e+04 | 1.25e+05 | 5.76e+05 | 0.964 |  |  | ● |

### corr_noise

| arch | recall A | recall S | downstream ops/h | front-end ops/h | messages/h | payload/h | overhead ops/h | active fraction | frontier: A vs downstream | frontier: A vs (downstream+front-end+overhead) | frontier: all axes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSD | 0.34 | 0.55 | 1.14e+07 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 7.56e+05 | 1.000 |  |  | ● |
| ETD | 0.31 | 0.55 | 7.14e+06 | 3.6e+05 | 2.98e+04 | 1.04e+05 | 6.5e+05 | 0.825 |  |  | ● |
| TPD | 0.41 | 0.51 | 4.68e+05 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 | ● | ● | ● |
| MLB | 0.34 | 0.55 | 3.85e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 9.72e+05 | 1.000 |  |  | ● |
| TMB | 0.30 | 0.62 | 6.59e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 |  |  | ● |
| SRB | 0.28 | 0.47 | 3.39e+06 | 1.8e+05 | 3.6e+04 | 1.44e+05 | 1.04e+06 | 1.000 |  |  |  |
| AHR | 0.32 | 0.47 | 1.65e+06 | 3.96e+05 | 1.77e+04 | 9.92e+04 | 5.76e+05 | 0.485 |  |  | ● |

### heavy_tail

| arch | recall A | recall S | downstream ops/h | front-end ops/h | messages/h | payload/h | overhead ops/h | active fraction | frontier: A vs downstream | frontier: A vs (downstream+front-end+overhead) | frontier: all axes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CSD | 0.48 | 0.63 | 1.14e+07 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 7.56e+05 | 1.000 |  |  | ● |
| ETD | 0.46 | 0.63 | 8.25e+06 | 3.6e+05 | 3.42e+04 | 1.12e+05 | 6.5e+05 | 0.947 |  |  | ● |
| TPD | 0.63 | 0.59 | 4.68e+05 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 | ● | ● | ● |
| MLB | 0.35 | 0.63 | 3.85e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 9.72e+05 | 1.000 |  |  | ● |
| TMB | 0.33 | 0.65 | 6.59e+06 | 1.44e+05 | 3.6e+04 | 1.44e+05 | 5.04e+05 | 1.000 |  |  | ● |
| SRB | 0.25 | 0.67 | 3.39e+06 | 1.8e+05 | 3.6e+04 | 1.44e+05 | 1.04e+06 | 1.000 |  |  | ● |
| AHR | 0.33 | 0.67 | 2.22e+06 | 3.96e+05 | 2.5e+04 | 1.3e+05 | 5.76e+05 | 0.685 |  |  | ● |

### Gated detectors, every setting (held-out)

| arch | setting | cond | recall A | recall S | downstream active fraction | messages/h | payload/h | front-end ops/h |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ETD | {"theta_w": 1.0, "hold": 3.0} | base | 0.45 | 0.66 | 0.796 | 2.88e+04 | 1.13e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.0, "hold": 3.0} | hi_noise | 0.29 | 0.58 | 1.045 | 3.76e+04 | 1.14e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.0, "hold": 3.0} | late_S | 0.47 | 0.75 | 0.748 | 2.71e+04 | 1.08e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.0, "hold": 6.0} | base | 0.47 | 0.66 | 0.884 | 3.19e+04 | 1.04e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.0, "hold": 6.0} | hi_noise | 0.30 | 0.58 | 1.050 | 3.78e+04 | 1.1e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.0, "hold": 6.0} | late_S | 0.52 | 0.75 | 0.841 | 3.04e+04 | 1.02e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.5, "hold": 3.0} | base | 0.43 | 0.66 | 0.534 | 1.94e+04 | 9.3e+04 | 3.6e+05 |
| ETD | {"theta_w": 1.5, "hold": 3.0} | hi_noise | 0.27 | 0.58 | 0.907 | 3.28e+04 | 1.19e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.5, "hold": 3.0} | late_S | 0.47 | 0.75 | 0.523 | 1.91e+04 | 9.05e+04 | 3.6e+05 |
| ETD | {"theta_w": 1.5, "hold": 6.0} | base | 0.50 | 0.66 | 0.666 | 2.41e+04 | 9.03e+04 | 3.6e+05 |
| ETD | {"theta_w": 1.5, "hold": 6.0} | hi_noise | 0.29 | 0.58 | 0.982 | 3.54e+04 | 1.13e+05 | 3.6e+05 |
| ETD | {"theta_w": 1.5, "hold": 6.0} | late_S | 0.44 | 0.75 | 0.650 | 2.35e+04 | 8.77e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.0, "hold": 3.0} | base | 0.38 | 0.66 | 0.323 | 1.18e+04 | 6.92e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.0, "hold": 3.0} | hi_noise | 0.30 | 0.58 | 0.751 | 2.72e+04 | 1.08e+05 | 3.6e+05 |
| ETD | {"theta_w": 2.0, "hold": 3.0} | late_S | 0.35 | 0.75 | 0.330 | 1.21e+04 | 6.98e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.0, "hold": 6.0} | base | 0.49 | 0.66 | 0.467 | 1.69e+04 | 7.22e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.0, "hold": 6.0} | hi_noise | 0.26 | 0.58 | 0.839 | 3.03e+04 | 9.96e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.0, "hold": 6.0} | late_S | 0.45 | 0.75 | 0.471 | 1.71e+04 | 7.18e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.5, "hold": 3.0} | base | 0.47 | 0.66 | 0.185 | 6.79e+03 | 3.84e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.5, "hold": 3.0} | hi_noise | 0.26 | 0.58 | 0.601 | 2.18e+04 | 9.51e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.5, "hold": 3.0} | late_S | 0.46 | 0.75 | 0.198 | 7.24e+03 | 4.1e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.5, "hold": 6.0} | base | 0.36 | 0.66 | 0.279 | 1.01e+04 | 4.49e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.5, "hold": 6.0} | hi_noise | 0.29 | 0.58 | 0.715 | 2.58e+04 | 9.22e+04 | 3.6e+05 |
| ETD | {"theta_w": 2.5, "hold": 6.0} | late_S | 0.33 | 0.75 | 0.296 | 1.08e+04 | 4.79e+04 | 3.6e+05 |
| ETD | {"theta_w": 3.0, "hold": 3.0} | base | 0.44 | 0.66 | 0.121 | 4.43e+03 | 2.14e+04 | 3.6e+05 |
| ETD | {"theta_w": 3.0, "hold": 3.0} | hi_noise | 0.28 | 0.58 | 0.471 | 1.71e+04 | 7.9e+04 | 3.6e+05 |
| ETD | {"theta_w": 3.0, "hold": 3.0} | late_S | 0.42 | 0.75 | 0.132 | 4.84e+03 | 2.4e+04 | 3.6e+05 |
| ETD | {"theta_w": 3.0, "hold": 6.0} | base | 0.25 | 0.66 | 0.174 | 6.33e+03 | 2.63e+04 | 3.6e+05 |
| ETD | {"theta_w": 3.0, "hold": 6.0} | hi_noise | 0.26 | 0.58 | 0.573 | 2.07e+04 | 7.47e+04 | 3.6e+05 |
| ETD | {"theta_w": 3.0, "hold": 6.0} | late_S | 0.43 | 0.75 | 0.190 | 6.92e+03 | 2.89e+04 | 3.6e+05 |
| AHR | {"theta0": 0.5, "hold": 3.0} | base | 0.40 | 0.71 | 0.839 | 3.04e+04 | 1.25e+05 | 3.96e+05 |
| AHR | {"theta0": 0.5, "hold": 3.0} | hi_noise | 0.18 | 0.64 | 1.004 | 3.62e+04 | 1.13e+05 | 3.96e+05 |
| AHR | {"theta0": 0.5, "hold": 3.0} | late_S | 0.42 | 0.71 | 0.813 | 2.95e+04 | 1.27e+05 | 3.6e+05 |
| AHR | {"theta0": 0.5, "hold": 6.0} | base | 0.44 | 0.71 | 0.929 | 3.35e+04 | 1.12e+05 | 3.96e+05 |
| AHR | {"theta0": 0.5, "hold": 6.0} | hi_noise | 0.18 | 0.64 | 1.009 | 3.63e+04 | 1.09e+05 | 3.96e+05 |
| AHR | {"theta0": 0.5, "hold": 6.0} | late_S | 0.36 | 0.71 | 0.914 | 3.3e+04 | 1.13e+05 | 3.6e+05 |
| AHR | {"theta0": 0.75, "hold": 3.0} | base | 0.39 | 0.71 | 0.778 | 2.82e+04 | 1.26e+05 | 3.96e+05 |
| AHR | {"theta0": 0.75, "hold": 3.0} | hi_noise | 0.18 | 0.64 | 0.986 | 3.56e+04 | 1.19e+05 | 3.96e+05 |
| AHR | {"theta0": 0.75, "hold": 3.0} | late_S | 0.41 | 0.71 | 0.747 | 2.71e+04 | 1.27e+05 | 3.6e+05 |
| AHR | {"theta0": 0.75, "hold": 6.0} | base | 0.43 | 0.71 | 0.889 | 3.21e+04 | 1.11e+05 | 3.96e+05 |
| AHR | {"theta0": 0.75, "hold": 6.0} | hi_noise | 0.18 | 0.64 | 1.007 | 3.62e+04 | 1.1e+05 | 3.96e+05 |
| AHR | {"theta0": 0.75, "hold": 6.0} | late_S | 0.36 | 0.71 | 0.870 | 3.14e+04 | 1.12e+05 | 3.6e+05 |
| AHR | {"theta0": 1.0, "hold": 3.0} | base | 0.38 | 0.71 | 0.747 | 2.71e+04 | 1.27e+05 | 3.96e+05 |
| AHR | {"theta0": 1.0, "hold": 3.0} | hi_noise | 0.17 | 0.64 | 0.975 | 3.52e+04 | 1.22e+05 | 3.96e+05 |
| AHR | {"theta0": 1.0, "hold": 3.0} | late_S | 0.40 | 0.71 | 0.715 | 2.6e+04 | 1.27e+05 | 3.6e+05 |
| AHR | {"theta0": 1.0, "hold": 6.0} | base | 0.42 | 0.71 | 0.868 | 3.14e+04 | 1.1e+05 | 3.96e+05 |
| AHR | {"theta0": 1.0, "hold": 6.0} | hi_noise | 0.18 | 0.64 | 1.004 | 3.62e+04 | 1.1e+05 | 3.96e+05 |
| AHR | {"theta0": 1.0, "hold": 6.0} | late_S | 0.36 | 0.71 | 0.847 | 3.06e+04 | 1.11e+05 | 3.6e+05 |
| AHR | {"theta0": 1.5, "hold": 3.0} | base | 0.46 | 0.71 | 0.726 | 2.64e+04 | 1.27e+05 | 3.96e+05 |
| AHR | {"theta0": 1.5, "hold": 3.0} | hi_noise | 0.17 | 0.64 | 0.964 | 3.48e+04 | 1.25e+05 | 3.96e+05 |
| AHR | {"theta0": 1.5, "hold": 3.0} | late_S | 0.39 | 0.71 | 0.691 | 2.51e+04 | 1.26e+05 | 3.6e+05 |
| AHR | {"theta0": 1.5, "hold": 6.0} | base | 0.42 | 0.71 | 0.852 | 3.08e+04 | 1.09e+05 | 3.96e+05 |
| AHR | {"theta0": 1.5, "hold": 6.0} | hi_noise | 0.18 | 0.64 | 1.001 | 3.61e+04 | 1.11e+05 | 3.96e+05 |
| AHR | {"theta0": 1.5, "hold": 6.0} | late_S | 0.36 | 0.71 | 0.827 | 2.99e+04 | 1.09e+05 | 3.6e+05 |
| AHR | {"theta0": 2.0, "hold": 3.0} | base | 0.36 | 0.71 | 0.719 | 2.61e+04 | 1.26e+05 | 3.96e+05 |
| AHR | {"theta0": 2.0, "hold": 3.0} | hi_noise | 0.17 | 0.64 | 0.960 | 3.47e+04 | 1.26e+05 | 3.96e+05 |
| AHR | {"theta0": 2.0, "hold": 3.0} | late_S | 0.38 | 0.71 | 0.684 | 2.49e+04 | 1.25e+05 | 3.6e+05 |
| AHR | {"theta0": 2.0, "hold": 6.0} | base | 0.41 | 0.71 | 0.846 | 3.05e+04 | 1.09e+05 | 3.96e+05 |
| AHR | {"theta0": 2.0, "hold": 6.0} | hi_noise | 0.18 | 0.64 | 1.000 | 3.6e+04 | 1.11e+05 | 3.96e+05 |
| AHR | {"theta0": 2.0, "hold": 6.0} | late_S | 0.35 | 0.71 | 0.821 | 2.97e+04 | 1.09e+05 | 3.6e+05 |

## B — gates: detection vs transmitted fraction (held-out sweep, nondominated settings)

| variation | policy | nondominated settings | min payload/sample with P(det) ≥ 0.9 | max P(det) |
| --- | --- | --- | --- | --- |
| base | fixed | 20 | 0.228 (param 3.25) | 1.00 |
| base | normalized | 20 | 0.372 (param 3) | 1.00 |
| base | normalized_frozen | 11 | 0.434 (param 3) | 1.00 |
| base | hysteresis | 10 | 1.666 (param 3) | 1.00 |
| base | persistence2 | 23 | 0.467 (param 2) | 1.00 |
| base | refractory | 12 | 1.995 (param 1.5) | 1.00 |
| base | send_on_delta | 14 | 0.069 (param 3) | 1.00 |
| base | event_window | 19 | 0.385 (param 3) | 1.00 |
| noise_x2 | fixed | 14 | 1.746 (param 4.25) | 1.00 |
| noise_x2 | normalized | 22 | 1.539 (param 2.25) | 1.00 |
| noise_x2 | normalized_frozen | 12 | 1.961 (param 2) | 1.00 |
| noise_x2 | hysteresis | 5 | 1.930 (param 5.5) | 1.00 |
| noise_x2 | persistence2 | 19 | 1.831 (param 2.75) | 1.00 |
| noise_x2 | refractory | 9 | 1.923 (param 3.5) | 1.00 |
| noise_x2 | send_on_delta | 12 | 0.433 (param 3.5) | 1.00 |
| noise_x2 | event_window | 15 | 1.457 (param 4.5) | 1.00 |
| corr10 | fixed | 22 | 0.580 (param 2.5) | 1.00 |
| corr10 | normalized | 22 | 0.563 (param 2.5) | 1.00 |
| corr10 | normalized_frozen | 11 | 0.920 (param 2.5) | 1.00 |
| corr10 | hysteresis | 11 | 1.227 (param 2.5) | 1.00 |
| corr10 | persistence2 | 24 | 1.248 (param 1.75) | 1.00 |
| corr10 | refractory | 12 | 1.993 (param 1) | 1.00 |
| corr10 | send_on_delta | 14 | 0.030 (param 2.5) | 1.00 |
| corr10 | event_window | 22 | 0.537 (param 2.5) | 1.00 |
| C8 | fixed | 19 | 3.936 (param 3) | 1.00 |
| C8 | normalized | 19 | 3.943 (param 3) | 1.00 |
| C8 | normalized_frozen | 10 | 4.246 (param 3) | 1.00 |
| C8 | hysteresis | 8 | 7.892 (param 3.5) | 1.00 |
| C8 | persistence2 | 21 | 4.675 (param 2.25) | 1.00 |
| C8 | refractory | 10 | 8.000 (param 2) | 1.00 |
| C8 | send_on_delta | 13 | 0.271 (param 3) | 1.00 |
| C8 | event_window | 19 | 2.099 (param 3.25) | 1.00 |
| snr2 | fixed | 22 | 1.568 (param 2.25) | 1.00 |
| snr2 | normalized | 21 | 1.559 (param 2.25) | 1.00 |
| snr2 | normalized_frozen | 11 | 1.959 (param 2) | 1.00 |
| snr2 | hysteresis | 11 | 1.991 (param 2.5) | 1.00 |
| snr2 | persistence2 | 25 | 1.591 (param 1.5) | 1.00 |
| snr2 | refractory | 13 | 1.994 (param 1.5) | 1.00 |
| snr2 | send_on_delta | 15 | 0.579 (param 1.5) | 1.00 |
| snr2 | event_window | 22 | 1.809 (param 2) | 1.00 |
| nonstat | fixed | 18 | 0.964 (param 3.25) | 1.00 |
| nonstat | normalized | 22 | 1.379 (param 2.25) | 0.99 |
| nonstat | normalized_frozen | 9 | 1.313 (param 3.5) | 0.99 |
| nonstat | hysteresis | 10 | 1.301 (param 3) | 1.00 |
| nonstat | persistence2 | 20 | 0.963 (param 2.25) | 1.00 |
| nonstat | refractory | 11 | 0.994 (param 3) | 0.96 |
| nonstat | send_on_delta | 13 | 0.278 (param 3) | 1.00 |
| nonstat | event_window | 18 | 0.957 (param 3.25) | 1.00 |

## C — memory: retained usefulness vs storage

| policy | event AUC (all) | memory values | learned values | audited coverage | frontier: AUC vs memory |
| --- | --- | --- | --- | --- | --- |
| raw_buffer | 0.584 | 60 | 134 | 0.00 |  |
| exp_single | 0.618 | 6 | 14 | nan | ● |
| multi_trace | 0.622 | 60 | 122 | nan |  |
| event_fifo | 0.659 | 60 | 134 | 0.48 |  |
| reinforced | 0.607 | 60 | 134 | 0.17 |  |
| protected | 0.657 | 66 | 134 | 0.47 |  |
| reservoir_sample | 0.576 | 61 | 134 | 0.12 |  |
| raw_full_REF | 0.652 | 18000 | 134 | 1.00 |  |
| multi_trace|lam0.999 | 0.653 | 60 | 122 | nan |  |
| multi_trace|lam1.0 | 0.615 | 60 | 122 | nan |  |
| event_fifo|lam0.999 | 0.690 | 60 | 134 | 0.48 | ● |
| event_fifo|lam1.0 | 0.643 | 60 | 134 | 0.48 |  |
| event_fifo|slots5 | 0.639 | 15 | 134 | 0.33 | ● |
| event_fifo|slots40 | 0.657 | 120 | 134 | 0.52 |  |
| event_fifo|slots80 | 0.657 | 240 | 134 | 0.52 |  |
| protected|slots5 | 0.662 | 21 | 134 | 0.36 | ● |
| protected|slots40 | 0.660 | 126 | 134 | 0.52 |  |
| protected|slots80 | 0.659 | 246 | 134 | 0.52 |  |
| reinforced|slots5 | 0.619 | 20 | 134 | 0.17 |  |
| reinforced|slots40 | 0.613 | 160 | 134 | 0.21 |  |
| reinforced|slots80 | 0.641 | 320 | 134 | 0.27 |  |

## D — recruitment: decision loss vs specialist calls (held-out sweep)

| policy|param | loss/item | calls/item | bookkeeping ops/item | label messages/item | deployable frontier |
| --- | --- | --- | --- | --- | --- |
| never|0 | 0.714 | 0.000 | 0.00 | 0.00 | ● |
| always|0 | 0.668 | 0.762 | 0.00 | 0.00 |  |
| fixed_hier|0.02 | 0.669 | 0.750 | 0.00 | 0.00 |  |
| fixed_hier|0.05 | 0.675 | 0.685 | 0.00 | 0.00 |  |
| fixed_hier|0.09 | 0.695 | 0.577 | 0.00 | 0.00 |  |
| fixed_hier|0.15 | 0.716 | 0.437 | 0.00 | 0.00 |  |
| fixed_hier|0.3 | 0.721 | 0.216 | 0.00 | 0.00 |  |
| fixed_hier|0.5 | 0.716 | 0.077 | 0.00 | 0.00 |  |
| error|0.05 | 0.669 | 0.756 | 1.49 | 0.49 |  |
| error|0.1 | 0.669 | 0.756 | 1.49 | 0.49 |  |
| error|0.15 | 0.669 | 0.756 | 1.49 | 0.49 |  |
| error|0.2 | 0.669 | 0.756 | 1.49 | 0.49 |  |
| error|0.3 | 0.669 | 0.755 | 1.49 | 0.49 |  |
| error|0.5 | 0.674 | 0.583 | 1.49 | 0.49 |  |
| confidence|0.25 | 0.690 | 0.118 | 0.00 | 0.00 | ● |
| confidence|0.5 | 0.676 | 0.221 | 0.00 | 0.00 | ● |
| confidence|1 | 0.662 | 0.410 | 0.00 | 0.00 | ● |
| confidence|1.5 | 0.662 | 0.553 | 0.00 | 0.00 | ● |
| confidence|2 | 0.664 | 0.653 | 0.00 | 0.00 |  |
| confidence|3 | 0.668 | 0.743 | 0.00 | 0.00 |  |
| budgeted|0.02 | 0.711 | 0.020 | 2.00 | 0.00 | ● |
| budgeted|0.05 | 0.708 | 0.049 | 2.00 | 0.00 | ● |
| budgeted|0.1 | 0.705 | 0.087 | 2.00 | 0.00 | ● |
| budgeted|0.2 | 0.701 | 0.162 | 2.00 | 0.00 |  |
| budgeted|0.3 | 0.692 | 0.237 | 2.00 | 0.00 |  |
| budgeted|0.5 | 0.683 | 0.387 | 2.00 | 0.00 |  |
| utility|0.005 | 0.677 | 0.181 | 3.36 | 0.49 | ● |
| utility|0.01 | 0.677 | 0.162 | 3.32 | 0.49 | ● |
| utility|0.02 | 0.685 | 0.123 | 3.24 | 0.49 | ● |
| utility|0.05 | 0.708 | 0.067 | 3.13 | 0.49 | ● |
| utility|0.1 | 0.709 | 0.065 | 3.13 | 0.49 |  |
| utility|0.2 | 0.709 | 0.065 | 3.12 | 0.49 |  |
| oracle|0 | 0.564 | 0.120 | 0.00 | 0.00 | (oracle) |
| oracle|0.01 | 0.564 | 0.120 | 0.00 | 0.00 | (oracle) |
| oracle|0.02 | 0.564 | 0.120 | 0.00 | 0.00 | (oracle) |
| oracle|0.05 | 0.673 | 0.004 | 0.00 | 0.00 | (oracle) |
| oracle|0.1 | 0.673 | 0.004 | 0.00 | 0.00 | (oracle) |
| oracle|0.2 | 0.673 | 0.004 | 0.00 | 0.00 | (oracle) |

**Is the utility estimator dominated by a simpler fixed policy (≤ loss and ≤ calls, point estimates)?**

| utility setting | loss/item | calls/item | dominated by |
| --- | --- | --- | --- |
| utility|0.005 | 0.677 | 0.181 | not dominated |
| utility|0.01 | 0.677 | 0.162 | not dominated |
| utility|0.02 | 0.685 | 0.123 | not dominated |
| utility|0.05 | 0.708 | 0.067 | not dominated |
| utility|0.1 | 0.709 | 0.065 | budgeted|0.05 |
| utility|0.2 | 0.709 | 0.065 | budgeted|0.05 |

