# G1.2 Experiment D — selective coupling (results)

Closed loop: fixed PID + feedforward ridge readout trained on the observable (S2) target; open-loop probe: held-out R² of the ideal corrective command. Reservoir policies average 5 realizations. Communication = modeled messages across the coupling (not energy).

## unit_cue_s0.05

| policy | probe R² (ideal) | pulse error | AI | pre-event error | RMS | comm-event fraction | channel msgs/s | missed cues | missed weak cues | detector ops/sample |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 0.503 | 0.079 [0.070, 0.091] | 0.60 [0.54, 0.64] | 0.027 [0.020, 0.033] | 0.106 [0.090, 0.120] | 0.000 | 0.0 | 1.000 | nan | 0 |
| continuous_direct | 0.585 | 0.070 [0.066, 0.074] | 0.64 [0.63, 0.66] | 0.025 [0.022, 0.027] | 0.081 [0.073, 0.089] | 1.000 | 200.0 | 0.000 | nan | 0 |
| continuous_sparse | 0.578 | 0.067 [0.064, 0.070] | 0.66 [0.64, 0.67] | 0.022 [0.020, 0.024] | 0.106 [0.086, 0.126] | 1.000 | 200.0 | 0.000 | nan | 0 |
| threshold_sparse | 0.534 | 0.074 [0.070, 0.078] | 0.63 [0.61, 0.64] | 0.026 [0.023, 0.030] | 0.110 [0.086, 0.134] | 0.087 | 17.3 | 0.000 | nan | 4 |
| sod_sparse | 0.518 | 0.122 [0.091, 0.154] | 0.38 [0.22, 0.54] | 0.033 [0.024, 0.042] | 0.075 [0.069, 0.081] | 0.024 | 4.8 | 0.000 | nan | 7 |
| surprise_sparse | 0.534 | 0.074 [0.070, 0.078] | 0.62 [0.61, 0.64] | 0.026 [0.023, 0.030] | 0.112 [0.087, 0.136] | 0.088 | 17.6 | 0.000 | nan | 132 |
| rcb_continuous | 0.933 | 0.025 [0.023, 0.027] | 0.87 [0.87, 0.88] | 0.004 [0.004, 0.004] | 0.071 [0.064, 0.077] | 1.000 | 200.0 | 0.000 | nan | 0 |
| rcb_threshold | 0.974 | 0.029 [0.027, 0.031] | 0.85 [0.84, 0.86] | 0.013 [0.012, 0.014] | 0.071 [0.064, 0.077] | 0.087 | 17.3 | 0.000 | nan | 4 |
| rcb_sod | 0.843 | 0.051 [0.049, 0.054] | 0.74 [0.73, 0.75] | 0.031 [0.030, 0.033] | 0.072 [0.066, 0.078] | 0.024 | 4.8 | 0.000 | nan | 7 |

| comparison | relative pulse-error difference |
| --- | --- |
| surprise_sparse vs threshold_sparse | +0% [-5%, +6%] |
| threshold_sparse vs continuous_sparse | +10% [+4%, +16%] |
| sod_sparse vs continuous_sparse | +81% [+35%, +133%] |
| continuous_sparse vs none | -15% [-26%, -4%] |
| continuous_direct vs continuous_sparse | +4% [-1%, +9%] |
| rcb_threshold vs threshold_sparse | -61% [-63%, -58%] |
| rcb_sod vs sod_sparse | -58% [-67%, -43%] |
| rcb_continuous vs continuous_direct | -64% [-66%, -62%] |

## unit_cue_s0.2

| policy | probe R² (ideal) | pulse error | AI | pre-event error | RMS | comm-event fraction | channel msgs/s | missed cues | missed weak cues | detector ops/sample |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 0.260 | 0.134 [0.129, 0.138] | 0.32 [0.30, 0.34] | 0.024 [0.019, 0.029] | 0.115 [0.102, 0.126] | 0.000 | 0.0 | 1.000 | nan | 0 |
| continuous_direct | 0.399 | 0.103 [0.098, 0.109] | 0.48 [0.45, 0.50] | 0.034 [0.030, 0.037] | 0.090 [0.079, 0.100] | 1.000 | 200.0 | 0.000 | nan | 0 |
| continuous_sparse | 0.393 | 0.102 [0.097, 0.107] | 0.48 [0.46, 0.51] | 0.032 [0.030, 0.034] | 0.104 [0.087, 0.122] | 1.000 | 200.0 | 0.000 | nan | 0 |
| threshold_sparse | 0.385 | 0.102 [0.097, 0.107] | 0.48 [0.46, 0.50] | 0.032 [0.030, 0.035] | 0.106 [0.090, 0.123] | 0.999 | 199.7 | 0.000 | nan | 4 |
| sod_sparse | 0.336 | 0.116 [0.109, 0.123] | 0.41 [0.38, 0.44] | 0.031 [0.027, 0.036] | 0.091 [0.078, 0.106] | 0.499 | 99.9 | 0.000 | nan | 7 |
| surprise_sparse | 0.393 | 0.102 [0.097, 0.107] | 0.48 [0.46, 0.51] | 0.032 [0.030, 0.034] | 0.104 [0.087, 0.122] | 1.000 | 199.9 | 0.000 | nan | 132 |
| rcb_continuous | 0.559 | 0.090 [0.087, 0.093] | 0.54 [0.54, 0.55] | 0.005 [0.005, 0.006] | 0.074 [0.068, 0.080] | 1.000 | 200.0 | 0.000 | nan | 0 |
| rcb_threshold | 0.559 | 0.090 [0.087, 0.093] | 0.54 [0.54, 0.55] | 0.005 [0.005, 0.006] | 0.074 [0.068, 0.080] | 0.999 | 199.7 | 0.000 | nan | 4 |
| rcb_sod | 0.477 | 0.105 [0.102, 0.107] | 0.47 [0.46, 0.48] | 0.004 [0.004, 0.004] | 0.075 [0.068, 0.080] | 0.499 | 99.9 | 0.000 | nan | 7 |

| comparison | relative pulse-error difference |
| --- | --- |
| surprise_sparse vs threshold_sparse | -0% [-5%, +5%] |
| threshold_sparse vs continuous_sparse | +0% [-5%, +6%] |
| sod_sparse vs continuous_sparse | +14% [+7%, +22%] |
| continuous_sparse vs none | -24% [-28%, -20%] |
| continuous_direct vs continuous_sparse | +1% [-4%, +8%] |
| rcb_threshold vs threshold_sparse | -12% [-15%, -8%] |
| rcb_sod vs sod_sparse | -10% [-14%, -5%] |
| rcb_continuous vs continuous_direct | -13% [-17%, -9%] |

## weak_cue_s0.05

| policy | probe R² (ideal) | pulse error | AI | pre-event error | RMS | comm-event fraction | channel msgs/s | missed cues | missed weak cues | detector ops/sample |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 0.366 | 0.120 [0.111, 0.129] | 0.39 [0.35, 0.43] | 0.016 [0.014, 0.019] | 0.120 [0.110, 0.130] | 0.000 | 0.0 | 1.000 | 1.000 | 0 |
| continuous_direct | 0.438 | 0.109 [0.102, 0.116] | 0.45 [0.42, 0.48] | 0.018 [0.015, 0.021] | 0.089 [0.078, 0.099] | 1.000 | 200.0 | 0.000 | 0.000 | 0 |
| continuous_sparse | 0.426 | 0.111 [0.104, 0.118] | 0.44 [0.41, 0.47] | 0.017 [0.013, 0.021] | 0.107 [0.083, 0.131] | 1.000 | 200.0 | 0.000 | 0.000 | 0 |
| threshold_sparse | 0.399 | 0.111 [0.102, 0.120] | 0.44 [0.40, 0.48] | 0.037 [0.033, 0.042] | 0.115 [0.088, 0.141] | 0.076 | 15.2 | 0.111 | 0.215 | 4 |
| sod_sparse | 0.382 | 0.119 [0.111, 0.127] | 0.40 [0.36, 0.43] | 0.026 [0.023, 0.028] | 0.094 [0.074, 0.117] | 0.023 | 4.7 | 0.092 | 0.177 | 7 |
| surprise_sparse | 0.404 | 0.107 [0.099, 0.115] | 0.46 [0.43, 0.49] | 0.037 [0.032, 0.041] | 0.114 [0.087, 0.140] | 0.081 | 16.2 | 0.072 | 0.139 | 132 |
| rcb_continuous | 0.697 | 0.083 [0.075, 0.092] | 0.58 [0.54, 0.62] | 0.003 [0.003, 0.004] | 0.073 [0.067, 0.079] | 1.000 | 200.0 | 0.000 | 0.000 | 0 |
| rcb_threshold | 0.720 | 0.090 [0.080, 0.100] | 0.55 [0.50, 0.59] | 0.011 [0.010, 0.012] | 0.073 [0.067, 0.079] | 0.076 | 15.2 | 0.111 | 0.215 | 4 |
| rcb_sod | 0.580 | 0.107 [0.099, 0.117] | 0.46 [0.41, 0.50] | 0.029 [0.026, 0.031] | 0.075 [0.068, 0.080] | 0.023 | 4.7 | 0.092 | 0.177 | 7 |

| comparison | relative pulse-error difference |
| --- | --- |
| surprise_sparse vs threshold_sparse | -4% [-9%, +2%] |
| threshold_sparse vs continuous_sparse | -0% [-5%, +4%] |
| sod_sparse vs continuous_sparse | +7% [+3%, +12%] |
| continuous_sparse vs none | -8% [-13%, -2%] |
| continuous_direct vs continuous_sparse | -2% [-5%, +1%] |
| rcb_threshold vs threshold_sparse | -19% [-24%, -14%] |
| rcb_sod vs sod_sparse | -10% [-14%, -5%] |
| rcb_continuous vs continuous_direct | -24% [-28%, -20%] |

## weak_cue_s0.2

| policy | probe R² (ideal) | pulse error | AI | pre-event error | RMS | comm-event fraction | channel msgs/s | missed cues | missed weak cues | detector ops/sample |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 0.117 | 0.170 [0.166, 0.174] | 0.14 [0.13, 0.15] | 0.010 [0.008, 0.012] | 0.121 [0.104, 0.136] | 0.000 | 0.0 | 1.000 | 1.000 | 0 |
| continuous_direct | 0.187 | 0.159 [0.153, 0.164] | 0.19 [0.17, 0.22] | 0.013 [0.011, 0.014] | 0.091 [0.081, 0.100] | 1.000 | 200.0 | 0.000 | 0.000 | 0 |
| continuous_sparse | 0.182 | 0.157 [0.151, 0.162] | 0.20 [0.18, 0.23] | 0.012 [0.011, 0.014] | 0.104 [0.088, 0.121] | 1.000 | 200.0 | 0.000 | 0.000 | 0 |
| threshold_sparse | 0.177 | 0.157 [0.151, 0.162] | 0.20 [0.18, 0.23] | 0.012 [0.011, 0.014] | 0.106 [0.090, 0.122] | 0.999 | 199.7 | 0.000 | 0.000 | 4 |
| sod_sparse | 0.149 | 0.165 [0.159, 0.170] | 0.16 [0.14, 0.19] | 0.012 [0.010, 0.014] | 0.087 [0.077, 0.100] | 0.498 | 99.7 | 0.000 | 0.000 | 7 |
| surprise_sparse | 0.182 | 0.157 [0.151, 0.162] | 0.20 [0.18, 0.23] | 0.012 [0.011, 0.014] | 0.104 [0.088, 0.121] | 1.000 | 199.9 | 0.000 | 0.000 | 132 |
| rcb_continuous | 0.248 | 0.150 [0.145, 0.155] | 0.24 [0.22, 0.25] | 0.007 [0.006, 0.007] | 0.076 [0.071, 0.082] | 1.000 | 200.0 | 0.000 | 0.000 | 0 |
| rcb_threshold | 0.248 | 0.150 [0.145, 0.155] | 0.24 [0.22, 0.25] | 0.007 [0.006, 0.007] | 0.076 [0.071, 0.082] | 0.999 | 199.7 | 0.000 | 0.000 | 4 |
| rcb_sod | 0.191 | 0.159 [0.155, 0.163] | 0.19 [0.18, 0.21] | 0.005 [0.005, 0.005] | 0.077 [0.071, 0.082] | 0.498 | 99.7 | 0.000 | 0.000 | 7 |

| comparison | relative pulse-error difference |
| --- | --- |
| surprise_sparse vs threshold_sparse | -0% [-2%, +2%] |
| threshold_sparse vs continuous_sparse | +0% [-2%, +2%] |
| sod_sparse vs continuous_sparse | +5% [+2%, +8%] |
| continuous_sparse vs none | -8% [-10%, -6%] |
| continuous_direct vs continuous_sparse | +1% [-1%, +4%] |
| rcb_threshold vs threshold_sparse | -4% [-6%, -3%] |
| rcb_sod vs sod_sparse | -3% [-6%, -1%] |
| rcb_continuous vs continuous_direct | -6% [-8%, -4%] |
