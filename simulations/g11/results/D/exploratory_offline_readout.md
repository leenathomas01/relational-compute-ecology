# Experiment D — exploratory diagnostic: offline-fitted readouts (post hoc, not preregistered)

PID (D-tuned) + linear feedforward from causal cue features, readout fitted offline by ridge on 20 development episodes to the ideal command −pulse(k+D)/g (alpha by validation). Same held-out stages and seeds as the preregistered arms. Fixed readout: it cannot unlearn a misleading cue.

| arm | alpha | validation R² of ideal command |
| --- | --- | --- |
| RESERVOIR_FF_OFFLINE | 1e-06 | 0.516 |
| RCB_FF_OFFLINE | 0.001 | 0.915 |

| arm | pulse-attributable peak (3_cue) | anticipation index | shuffle effect | RMS (3_cue) | cue-locked error after misleading switch |
| --- | --- | --- | --- | --- | --- |
| RESERVOIR_FF_OFFLINE | 0.072 [0.069, 0.075] | 0.633 [0.625, 0.642] | -0.025 [-0.041, -0.007] | 0.095 [0.091, 0.100] | 0.092 [0.086, 0.096] |
| RCB_FF_OFFLINE | 0.028 [0.027, 0.029] | 0.858 [0.852, 0.864] | -0.050 [-0.065, -0.037] | 0.076 [0.070, 0.081] | 0.091 [0.087, 0.096] |
