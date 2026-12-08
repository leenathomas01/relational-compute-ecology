# EXPLORATORY — Experiment A with privileged (S1) representation tuning

Representation hyperparameters selected by validation R² of the ideal command (S1) instead of the preregistered observable S2 objective; budgets 12 (preregistered candidate list) and 36. Held-out evaluation identical to A (same seeds; reservoirs over 5 realizations).

| rep | budget | selected hyperparameters | val R² (S1) | readout | pulse error (3_cue) | AI |
| --- | --- | --- | --- | --- | --- | --- |
| rcb | 12 | span=0.714 | 0.932 | S1_ridge | 0.026 [0.024, 0.028] | 0.87 [0.86, 0.88] |
| rcb | 12 | span=0.714 | 0.932 | S2_ridge | 0.027 [0.025, 0.029] | 0.86 [0.86, 0.87] |
| rcb | 36 | span=0.566 | 0.933 | S1_ridge | 0.026 [0.024, 0.028] | 0.87 [0.86, 0.88] |
| rcb | 36 | span=0.566 | 0.933 | S2_ridge | 0.027 [0.025, 0.029] | 0.87 [0.86, 0.87] |
| trb | 12 | span=0.902, theta=0.175 | 0.977 | S1_ridge | 0.024 [0.022, 0.026] | 0.88 [0.87, 0.89] |
| trb | 12 | span=0.902, theta=0.175 | 0.977 | S2_ridge | 0.024 [0.022, 0.026] | 0.88 [0.87, 0.89] |
| trb | 36 | span=0.624, theta=0.278 | 0.977 | S1_ridge | 0.024 [0.022, 0.026] | 0.88 [0.87, 0.89] |
| trb | 36 | span=0.624, theta=0.278 | 0.977 | S2_ridge | 0.024 [0.022, 0.026] | 0.88 [0.87, 0.89] |
| lres | 12 | in_scale=2.18, coupling=0.939 | 0.607 | S1_ridge | 0.065 [0.062, 0.068] | 0.67 [0.66, 0.69] |
| lres | 12 | in_scale=2.18, coupling=0.939 | 0.607 | S2_ridge | 0.063 [0.060, 0.065] | 0.69 [0.68, 0.70] |
| lres | 36 | in_scale=2.18, coupling=0.939 | 0.607 | S1_ridge | 0.065 [0.062, 0.068] | 0.67 [0.66, 0.69] |
| lres | 36 | in_scale=2.18, coupling=0.939 | 0.607 | S2_ridge | 0.063 [0.060, 0.065] | 0.69 [0.68, 0.70] |
| nres | 12 | in_scale=0.3, coupling=0.957 | 0.587 | S1_ridge | 0.067 [0.064, 0.070] | 0.66 [0.65, 0.68] |
| nres | 12 | in_scale=0.3, coupling=0.957 | 0.587 | S2_ridge | 0.068 [0.065, 0.070] | 0.66 [0.65, 0.67] |
| nres | 36 | in_scale=0.293, coupling=0.956 | 0.587 | S1_ridge | 0.067 [0.064, 0.070] | 0.66 [0.65, 0.68] |
| nres | 36 | in_scale=0.293, coupling=0.956 | 0.587 | S2_ridge | 0.067 [0.065, 0.070] | 0.66 [0.65, 0.67] |
