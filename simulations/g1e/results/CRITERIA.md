# G1E — preregistered criteria (mechanical verdicts)

## A — exact controls

* **A-1 met.** superposition, product and AM amplitudes/phases/leakage: max error 1.36e-13.
* **A-2 met.** colliding difference products, amplitude split and sign flip: max observation difference 1.38e-15; Jacobian rank of (a₁, a₂, φ₁, φ₂) → product 3/4, difference band 2/4.
* **A-3 met.** (a) difference frequency recovered exactly: True; (b) frequency-only prediction NRMSE 1.000 vs with amplitude and phase 1.41e-13; (d) irrelevant product feature: NRMSE 0.0389 without, 0.0390 with (worse in 76% of cases); (e) phase-blind observation identical (1.92e-14) while the target differs by 1.84.
* **A-4 met.** rank-one law from a pair curriculum: tree + 3 edges (odd cycle) Jacobian rank [8] of 8, held-out reconstruction error 2.07e-05; bipartite rank [7] (33% of held-out pairs identifiable); tree only rank [7] (39%).

## B — compositional generalization (median NRMSE, 30 worlds per family)

| cell | ORACLE | ADD | LIN | FNB | POLY | POLYRAW | MNL | CMP | PMIX | SPS |
|---|---|---|---|---|---|---|---|---|---|---|
| B2_disjoint | 0.045 | 0.361 | 0.361 | 0.494 | 0.361 | 0.362 | 0.340 | 0.052 | 0.053 | 0.361 |
| B3_heldout | 0.044 | 0.360 | 0.360 | 0.427 | 0.360 | 0.359 | 0.290 | 0.050 | 0.566 | 0.360 |
| B1_heldout | 0.047 | 0.052 | 0.052 | 0.249 | 0.053 | 0.055 | 0.053 | 0.053 | 0.052 | 0.052 |
| B2_cross | 0.044 | 0.371 | 0.371 | 0.463 | 0.372 | 0.375 | 0.305 | 0.050 | 0.051 | 0.371 |
| B3BIP_cross | 0.045 | 0.353 | 0.348 | 0.421 | 0.352 | 0.346 | 0.146 | 0.056 | 0.541 | 0.353 |
| B3BIP_within | 0.044 | 0.344 | 0.344 | 0.417 | 0.344 | 0.342 | 0.351 | 0.537 | 0.487 | 0.344 |
| B3U_heldout | 0.044 | 0.367 | 0.367 | 0.465 | 0.370 | 0.373 | 0.367 | 0.367 | 0.367 | 0.367 |
| B3_familiar | 0.045 | 0.365 | 0.364 | 0.396 | 0.050 | 0.050 | 0.137 | 0.051 | 0.171 | 0.169 |
| B2_familiar | 0.044 | 0.383 | 0.383 | 0.397 | 0.050 | 0.048 | 0.171 | 0.052 | 0.052 | 0.051 |
| B3_single | 0.066 | 0.074 | 0.072 | 0.194 | 0.074 | 0.073 | 0.077 | 0.076 | 0.078 | 0.074 |

* **B-0 met.** additive composition of independently acquired relations: ADD 0.052 on held-out pairs.
* **B-1 met.** the interaction is task-relevant (ADD above the floor): B2_disjoint 0.361, B3_heldout 0.360.
* **B-2.** shared rule on components never seen interacting (B2 disjoint), methods meeting the floor: ['CMP', 'PMIX'].
* **B-3.** structural rule on unfamiliar combinations (B3 held-out), methods meeting the floor: ['CMP'].
* **B-4 met.** CMP identifiability flag: B3U: mean identifiable 0.00, worlds flagged 1.00; B3BIP_within: mean identifiable 0.00, worlds flagged 1.00; B3_heldout: mean identifiable 1.00, worlds flagged 0.00; B3BIP_cross: mean identifiable 1.00, worlds flagged 0.00. Unidentifiable cells are reported, not scored.
* **P-1 not met (physical-style utility).** B2_disjoint: PMIX 0.053 vs best conventional CMP 0.052, Δ +0.000 [+0.000, +0.001] (n=30); B3_heldout: PMIX 0.566 vs best conventional CMP 0.050, Δ +0.515 [+0.432, +0.808] (n=30).

## C — persistence (30 worlds; median NRMSE after the teacher is removed)

| arm | familiar | heldout | single | amp2 | freq110 | env_fast4 | time_stretch |
|---|---|---|---|---|---|---|---|
| STORE_CMP | 0.052 | 0.051 | 0.074 | 0.026 | 0.119 | 0.055 | 0.202 |
| STORE_POLY | 0.051 | 0.370 | 0.074 | 0.621 | 0.415 | 0.375 | 0.446 |
| STORE_PMIX | 0.157 | 0.644 | 0.080 | 1.087 | 0.756 | 0.712 | 0.705 |
| FADE_CMP_1000 | 0.369 | 0.363 | 0.073 | 0.608 | 0.410 | 0.367 | 0.439 |
| FADE_PMIX_1000 | 0.370 | 0.376 | 0.073 | 0.623 | 0.424 | 0.390 | 0.458 |
| FADE_CMP_4000 | 0.243 | 0.237 | 0.073 | 0.391 | 0.282 | 0.239 | 0.320 |
| FADE_PMIX_4000 | 0.266 | 0.424 | 0.073 | 0.730 | 0.526 | 0.491 | 0.511 |
| PRIOR | 0.411 | 0.432 | 0.074 | 0.720 | 0.479 | 0.441 | 0.479 |
| ADD | 0.375 | 0.369 | 0.073 | 0.619 | 0.417 | 0.374 | 0.445 |

* **C-0 acquisition.** component 0.073 (floor met); CMP 0.052 (floor met); POLY 0.051 (floor met); PMIX 0.157 (floor not met).
* **C-1 met.** stored parameters keep the familiar composite; fading traces after Q = 4000 samples: FADE_CMP_1000 0.369, FADE_PMIX_1000 0.370, FADE_CMP_4000 0.243, FADE_PMIX_4000 0.266.
* **C-2 met.** synchronization with the live teacher (one-step-late residual) 0.389; disconnected 0.375.
* **C-3 met.** held-out combinations after disconnection: CMP 0.051, POLY 0.370, PMIX 0.644.
* **C-5 met.** reuse with a separately acquired component: CMP with no paired example 0.324, with one 0.052; POLY with one 0.358; ADD 0.358.
* **C-6 met.** sequential contexts with conflicting rules (context A before: 0.051): FT A 0.555 / B 0.051; REG A 0.457 / B 0.381; REPLAY A 0.655 / B 0.512; MOD A 0.051 / B 0.051.
* **C-7.** unlearning a reversed interaction, held-out NRMSE after n new scenes: HARD 0.72/0.74/0.76/0.71/0.72 (floor at n = None); REVISE 0.72/0.67/0.69/0.58/0.56 (floor at n = None); FT 0.72/0.68/0.52/0.56/0.59 (floor at n = None); RESET 0.72/0.42/0.45/0.47/0.43 (floor at n = None).

## D — interaction discovery tax (30 worlds per K; interaction NRMSE, ✗ = floor 0.3 not met)

| policy | K=4 | K=8 | K=16 | K=32 | FD (K=32) | collisions (K=32) | generated (K=32) | ops (K=32) |
|---|---|---|---|---|---|---|---|---|
| FIXED | 0.080 | 0.826✗ | 1.003✗ | 1.008✗ | 8.0 | 7.2 | 8 | 2.6e+05 |
| RAND | 0.080 | 0.086 | 0.766✗ | 1.005✗ | 0.7 | 0.7 | 64 | 6.1e+05 |
| RESID | 0.080 | 0.878✗ | 1.003✗ | 1.007✗ | 8.0 | 6.9 | 8 | 9.2e+05 |
| CONF | 0.080 | 0.077 | 0.085 | 0.106 | 1.6 | 1.5 | 528 | 1.7e+06 |
| SPARSE | 0.080 | 0.077 | 0.085 | 0.106 | 0.3 | 0.2 | 528 | 6.6e+06 |
| UTIL | 0.080 | 0.077 | 0.085 | 0.106 | 0.6 | 0.5 | 528 | 7.3e+06 |
| PHYS1 | 0.976✗ | 0.993✗ | 1.004✗ | 1.009✗ | 0.0 | 0.0 | 1 | 4.5e+06 |
| PHYSFB | 0.808✗ | 0.906✗ | 0.979✗ | 1.007✗ | 1.5 | 1.5 | 496 | 2e+07 |
| ORACLE | 0.080 | 0.077 | 0.085 | 0.106 | 0.0 | 0.0 | 3 | 3.7e+04 |

* **D-2 met.** residual-triggered generation minus sparse selection: K=4 +0.000 [+0.000, +0.000] (n=30); K=8 +0.818 [+0.763, +0.908] (n=30); K=16 +0.920 [+0.910, +0.928] (n=30); K=32 +0.904 [+0.886, +0.911] (n=30).
* **D-3 met.** physical mixer + filter bank minus sparse selection: K=4 +0.721 [+0.604, +0.782] (n=30), ops ×1.8; K=8 +0.825 [+0.794, +0.866] (n=30), ops ×2.7; K=16 +0.898 [+0.890, +0.904] (n=30), ops ×3.1; K=32 +0.900 [+0.886, +0.907] (n=30), ops ×3.0; single global mixer meets floor: {4: False, 8: False, 16: False, 32: False}.
* **D-4.** largest K meeting the floor: FIXED 4, RAND 8, RESID 4, CONF 32, SPARSE 32, UTIL 32, PHYS1 None, PHYSFB None, ORACLE 32.
* **D-5.** recommended deployable policy at K = 32 (floor met, ≤ 1 false discovery on average, cheapest within 10 % of the best): SPARSE (eligible: ['SPARSE', 'UTIL']).

## E — depth, limits and economics (30 worlds per cell; median NRMSE on held-out triples)

| depth / curriculum | method | nominal | noise | calib | timescale | shift | unfamiliar_rule |
|---|---|---|---|---|---|---|---|
| 1 / nominal | CMP_HARD | 0.044 | 0.092 | 0.098 | 0.214 | 0.029 | 0.676 |
| 1 / nominal | CMP_REV | 0.043 | 0.091 | 0.098 | 0.199 | 0.027 | 0.676 |
| 1 / nominal | DIRECT | 0.043 | 0.091 | 0.099 | 0.198 | 0.034 | 0.676 |
| 1 / nominal | MNL | 0.043 | 0.091 | 0.097 | 0.200 | 0.026 | 0.676 |
| 1 / nominal | LIB | 0.042 | 0.091 | 0.098 | 0.198 | 0.022 | 0.676 |
| 2 / nominal | CMP_HARD | 0.039 | 0.104 | 0.102 | 0.213 | 0.019 | 0.797 |
| 2 / nominal | CMP_REV | 0.039 | 0.104 | 0.102 | 0.213 | 0.019 | 0.797 |
| 2 / nominal | DIRECT | 0.375 | 0.382 | 0.379 | 0.406 | 0.544 | 0.722 |
| 2 / nominal | MNL | 0.301 | 0.307 | 0.292 | 0.370 | 0.617 | 0.709 |
| 2 / nominal | LIB | 0.376 | 0.381 | 0.379 | 0.406 | 0.542 | 0.722 |
| 3 / nominal | CMP_HARD | 0.039 | 0.111 | 0.106 | 0.218 | 0.022 | 0.865 |
| 3 / nominal | CMP_REV | 0.039 | 0.110 | 0.105 | 0.220 | 0.022 | 0.864 |
| 3 / nominal | DIRECT | 0.433 | 0.442 | 0.425 | 0.468 | 0.709 | 0.769 |
| 3 / nominal | MNL | 0.356 | 0.369 | 0.350 | 0.402 | 0.747 | 0.750 |
| 3 / nominal | LIB | 0.039 | 0.111 | 0.106 | 0.218 | 0.022 | 0.865 |
| wide / nominal | CMP_HARD | 0.030 | 0.062 | 0.094 | 0.197 | 0.025 | nan |
| wide / nominal | CMP_REV | 0.029 | 0.062 | 0.093 | 0.197 | 0.022 | nan |
| wide / nominal | DIRECT | 0.037 | 0.066 | 0.095 | 0.197 | 0.067 | nan |
| wide / nominal | MNL | 0.031 | 0.061 | 0.092 | 0.202 | 0.026 | nan |
| wide / nominal | LIB | 0.029 | 0.061 | 0.092 | 0.196 | 0.016 | nan |
| 3 / few | CMP_HARD | 0.040 | 0.114 | 0.105 | 0.246 | 0.023 | 0.779 |
| 3 / few | CMP_REV | 0.041 | 0.114 | 0.105 | 0.246 | 0.024 | 0.776 |
| 3 / few | DIRECT | 0.385 | 0.401 | 0.387 | 0.489 | 0.682 | 0.723 |
| 3 / few | MNL | 0.311 | 0.328 | 0.344 | 0.421 | 0.741 | 0.687 |
| 3 / few | LIB | 0.040 | 0.114 | 0.105 | 0.246 | 0.023 | 0.779 |
| 2 / inherit | CMP_HARD | 0.208 | 0.231 | 0.221 | 0.262 | 0.156 | 0.793 |
| 2 / inherit | CMP_REV | 0.042 | 0.111 | 0.102 | 0.151 | 0.023 | 0.768 |
| 2 / inherit | DIRECT | 0.302 | 0.306 | 0.296 | 0.329 | 0.476 | 0.711 |
| 2 / inherit | MNL | 0.254 | 0.271 | 0.259 | 0.325 | 0.580 | 0.686 |
| 2 / inherit | LIB | 0.305 | 0.308 | 0.296 | 0.328 | 0.476 | 0.710 |
| 3 / inherit | CMP_HARD | 0.203 | 0.236 | 0.224 | 0.272 | 0.145 | 0.819 |
| 3 / inherit | CMP_REV | 0.044 | 0.119 | 0.104 | 0.174 | 0.024 | 0.808 |
| 3 / inherit | DIRECT | 0.357 | 0.383 | 0.368 | 0.406 | 0.638 | 0.739 |
| 3 / inherit | MNL | 0.297 | 0.310 | 0.304 | 0.382 | 0.703 | 0.708 |
| 3 / inherit | LIB | 0.333 | 0.328 | 0.316 | 0.390 | 0.612 | 0.750 |

* **E-1.** depth 3 (7 terms) minus wide depth 1 (7 terms), CMP_REV: +0.010 [+0.006, +0.013] (n=30); under 5× sensor noise by depth: 1: 0.091, 2: 0.104, 3: 0.110.
* **E-2 met.** revisable minus immutable inheritance (component 0 inherited with a 0.6 gain error): depth 2: -0.165 [-0.169, -0.153] (n=30); depth 3: -0.158 [-0.165, -0.152] (n=30).
* **E-3 met.** composition minus direct training, depth 3 held-out: vs DIRECT -0.391 [-0.430, -0.372] (n=30); vs MNL -0.317 [-0.355, -0.290] (n=30); vs LIB -0.000 [-0.000, +0.000] (n=30).
* **E-4 met.** an unfamiliar interaction rule defeats every method: ADD 0.702, CMP_HARD 0.865, CMP_REV 0.864, DIRECT 0.769, MNL 0.750, LIB 0.865; sampling-timescale change: ADD 0.615, CMP_HARD 0.218, CMP_REV 0.220, DIRECT 0.468, MNL 0.402, LIB 0.218.
* **E-5.** law parameters / modeled ops (depth 3): ADD 0 / 0; CMP_HARD 9 / 9.5e+05; CMP_REV 17 / 2.3e+08; DIRECT 92 / 3.4e+08; MNL 329 / 2.3e+10; LIB 9 / 1.5e+08; composite development scenes 42.
* **E-6.** library choices: 2/nominal: {'additive': 0, 'per_pair': 30, 'rank1_pair': 0, 'rank1_pair_triple': 0, 'shared_pair': 0}; 3/nominal: {'additive': 0, 'per_pair': 0, 'rank1_pair': 0, 'rank1_pair_triple': 30, 'shared_pair': 0}; 2/inherit: {'additive': 0, 'per_pair': 30, 'rank1_pair': 0, 'rank1_pair_triple': 0, 'shared_pair': 0}; 3/inherit: {'additive': 0, 'per_pair': 24, 'rank1_pair': 0, 'rank1_pair_triple': 6, 'shared_pair': 0}.

## Recommendation (preregistered rule)

* P-1 not met: recommend the conventional method that wins each cell ({'B2_disjoint': 'CMP', 'B3_heldout': 'CMP'}) over physical-style mixing.
* Interaction discovery: SPARSE (D-5).
* Treat inherited relations as revisable priors (E-2 met).
