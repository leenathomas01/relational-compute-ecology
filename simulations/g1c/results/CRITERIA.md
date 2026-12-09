# G1C criterion verdicts (computed by `scripts/criteria.py`)

Rules as in `PREREGISTRATION.md`. 95 % bootstrap intervals over instances (paired where methods share instances). Modeled counts only — no energy, no hardware time.

## A — correctness

| check | passed |
| --- | --- |
| two_element | True |
| triangle | True |
| rings | True |
| dissipation | True |
| convergence | True |


Triangle: XY minimum -1.5, Ising minimum -1.0 (6 ground states), relaxation gap 0.50; binary state at K = 0 eigenvalues [-3.0, 0.0, 1.0]; SHIL threshold 0.500.


Rings: n=4: Ising -4, XY -4.000, gap 0.000, starts reaching XY min 1.00; n=5: Ising -3, XY -4.045, gap 1.045, starts reaching XY min 1.00; n=6: Ising -6, XY -6.000, gap 0.000, starts reaching XY min 0.87; n=7: Ising -5, XY -6.307, gap 1.307, starts reaching XY min 1.00; n=8: Ising -8, XY -8.000, gap 0.000, starts reaching XY min 0.77; n=9: Ising -7, XY -8.457, gap 1.457, starts reaching XY min 1.00


Dissipation: gradient identity rel. error 2.1e-10; max energy change along RK4 -6.1e-05; phase-sum drift symmetric 2.1e-14, non-reciprocal (a = 1) 6.14; Jacobian asymmetry 0.182.


A-5 convergence: pooled p at dt 0.1 = 0.444, dt 0.025 = 0.444; same decoded final state in 0.98 of runs.


Fixed non-reciprocal coupling at K = 0 (n = 12): sk a=0.5: nonstationary 0.00, descent violations 0.27; sk a=1: nonstationary 1.00, descent violations 0.35; sk a=2: nonstationary 1.00, descent violations 0.56; sk a=4: nonstationary 1.00, descent violations 0.53; sk a=8: nonstationary 1.00, descent violations 0.51; reg3 a=0.5: nonstationary 0.00, descent violations 0.46; reg3 a=1: nonstationary 0.62, descent violations 0.57; reg3 a=2: nonstationary 1.00, descent violations 0.55; reg3 a=4: nonstationary 1.00, descent violations 0.51; reg3 a=8: nonstationary 1.00, descent violations 0.51; torus a=0.5: nonstationary 0.00, descent violations 0.00; torus a=1: nonstationary 0.00, descent violations 0.21; torus a=2: nonstationary 1.00, descent violations 0.52; torus a=4: nonstationary 1.00, descent violations 0.52; torus a=8: nonstationary 1.00, descent violations 0.51


**A-6 relaxation and decoding** (eval instances, 32 runs each)


| family | n | observed XY gap (E* − min E₀) | rounding never below E* | p(rounded XY optimal) | p(SHIL decoded optimal) | Spearman ρ(E₀, H) | misordered pairs (SHIL) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sk | 12 | 1.77 | True | 1.00 | 0.36 | 0.30 | 0.00 |
| sk | 16 | 3.49 | True | 0.84 | 0.18 | 0.02 | 0.00 |
| sk | 20 | 6.08 | True | 0.93 | 0.07 | 0.42 | 0.00 |
| reg3 | 12 | 1.05 | True | 0.95 | 0.78 | 0.58 | 0.00 |
| reg3 | 16 | 1.11 | True | 0.88 | 0.58 | 0.64 | 0.00 |
| reg3 | 20 | 1.49 | True | 0.88 | 0.52 | 0.58 | 0.00 |
| torus | 12 | 1.41 | True | 0.99 | 0.80 | 0.51 | 0.00 |
| torus | 16 | 1.87 | True | 0.93 | 0.75 | 0.52 | 0.00 |
| torus | 20 | 3.14 | True | 0.94 | 0.63 | 0.46 | 0.00 |


**A-7** fraction of stable binary end states destabilized by W = S + aA (optimal vs non-optimal states)


| K | a | stable states | optimal destabilized | non-optimal destabilized |
| --- | --- | --- | --- | --- |
| 0.5 | 0.5 | 768 | 0.00 | 0.00 |
| 0.5 | 1 | 768 | 0.05 | 0.02 |
| 0.5 | 2 | 768 | 0.47 | 0.28 |
| 0.5 | 4 | 768 | 0.83 | 0.64 |
| 0.5 | 8 | 768 | 1.00 | 0.95 |
| 1.0 | 0.5 | 768 | 0.00 | 0.00 |
| 1.0 | 1 | 768 | 0.00 | 0.00 |
| 1.0 | 2 | 768 | 0.00 | 0.00 |
| 1.0 | 4 | 768 | 0.57 | 0.36 |
| 1.0 | 8 | 768 | 0.92 | 0.70 |
| 2.0 | 0.5 | 768 | 0.00 | 0.00 |
| 2.0 | 1 | 768 | 0.00 | 0.00 |
| 2.0 | 2 | 768 | 0.00 | 0.00 |
| 2.0 | 4 | 768 | 0.00 | 0.00 |
| 2.0 | 8 | 768 | 0.73 | 0.46 |


## B — reciprocity versus exploration (held-out)

Selected settings: R0 {'K_max': 0.06, 'anneal_frac': 0.5}; R1 {'K_max': 0.06, 'restarts': 4}; R2 {'K_max': 0.06, 'sigma0': 0.1}; N1 {'K_max': 0.06, 'mode': 'fixed', 'a': 0.1}; N2 {'K_max': 0.06, 'mode': 'trigger', 'a': 8.0, 'best_so_far': True}; N3 {'K_max': 0.06, 'mode': 'adaptive', 'a': 1.0, 'best_so_far': True}; SA {'T0': 0.25, 'T1': 0.02}; LS {'steepest': False}


| n | method | p (returned, exact optimum) | p final state | median TTS99 at budget / visit-based (interactions) | median time-to-target | mean relative gap | lost | nonstationary | unlocked | instances never solved |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 12 | R0 | 0.936 [0.896, 0.972] | 0.936 | 1.2e+05 / 5.54e+04 | 1.12e+04 | 0.0075 | 0.009 | 0.06 | 0.78 | 0.00 |
| 12 | R1 | 0.972 [0.957, 0.985] | 0.740 | 1.2e+05 / 4.82e+04 | 1.03e+04 | 0.0029 | 0.236 | 0.80 | 0.91 | 0.00 |
| 12 | R2 | 0.936 [0.895, 0.971] | 0.936 | 1.2e+05 / 5.6e+04 | 1.09e+04 | 0.0081 | 0.012 | 0.08 | 0.78 | 0.00 |
| 12 | N1 | 0.901 [0.856, 0.939] | 0.901 | 1.84e+05 / 5.38e+04 | 1.3e+04 | 0.0141 | 0.043 | 0.15 | 0.82 | 0.00 |
| 12 | N2 | 0.966 [0.948, 0.982] | 0.674 | 1.2e+05 / 5.62e+04 | 1.14e+04 | 0.0037 | 0.293 | 0.82 | 0.94 | 0.00 |
| 12 | N3 | 0.948 [0.913, 0.977] | 0.774 | 1.2e+05 / 4.66e+04 | 1.06e+04 | 0.0061 | 0.174 | 0.72 | 0.83 | 0.00 |
| 12 | SA | 1.000 [1.000, 1.000] | 0.997 | 1.2e+05 / 289 | 80.8 | 0.0000 | nan | nan | nan | 0.00 |
| 12 | LS | 1.000 [1.000, 1.000] | 0.106 | 1.2e+05 / 702 | 176 | 0.0000 | nan | nan | nan | 0.00 |
| 16 | R0 | 0.869 [0.820, 0.915] | 0.869 | 2.45e+05 / 1.09e+05 | 3.17e+04 | 0.0140 | 0.011 | 0.10 | 0.89 | 0.00 |
| 16 | R1 | 0.923 [0.895, 0.950] | 0.626 | 1.85e+05 / 1.08e+05 | 2.43e+04 | 0.0064 | 0.295 | 0.85 | 0.96 | 0.00 |
| 16 | R2 | 0.863 [0.813, 0.909] | 0.863 | 3.01e+05 / 1.13e+05 | 2.57e+04 | 0.0151 | 0.014 | 0.16 | 0.91 | 0.00 |
| 16 | N1 | 0.830 [0.779, 0.878] | 0.830 | 3.25e+05 / 1.16e+05 | 2.62e+04 | 0.0192 | 0.049 | 0.25 | 0.91 | 0.00 |
| 16 | N2 | 0.883 [0.842, 0.923] | 0.560 | 2.03e+05 / 1.14e+05 | 3.57e+04 | 0.0099 | 0.323 | 0.86 | 0.98 | 0.00 |
| 16 | N3 | 0.890 [0.846, 0.932] | 0.702 | 1.65e+05 / 1.13e+05 | 2.9e+04 | 0.0103 | 0.190 | 0.72 | 0.85 | 0.00 |
| 16 | SA | 1.000 [1.000, 1.000] | 0.991 | 1.6e+05 / 602 | 142 | 0.0000 | nan | nan | nan | 0.00 |
| 16 | LS | 1.000 [1.000, 1.000] | 0.068 | 1.6e+05 / 1.49e+03 | 422 | 0.0000 | nan | nan | nan | 0.00 |
| 20 | R0 | 0.811 [0.766, 0.855] | 0.811 | 5.39e+05 / 2.03e+05 | 3.91e+04 | 0.0208 | 0.032 | 0.16 | 0.93 | 0.00 |
| 20 | R1 | 0.865 [0.824, 0.905] | 0.525 | 3.22e+05 / 2.04e+05 | 3.66e+04 | 0.0104 | 0.340 | 0.92 | 0.99 | 0.00 |
| 20 | R2 | 0.814 [0.771, 0.858] | 0.814 | 5.41e+05 / 2.29e+05 | 4.37e+04 | 0.0207 | 0.034 | 0.23 | 0.94 | 0.00 |
| 20 | N1 | 0.771 [0.710, 0.827] | 0.771 | 5.26e+05 / 2.27e+05 | 4.81e+04 | 0.0235 | 0.052 | 0.25 | 0.92 | 0.00 |
| 20 | N2 | 0.833 [0.789, 0.877] | 0.464 | 3.76e+05 / 2.33e+05 | 6.03e+04 | 0.0137 | 0.371 | 0.90 | 0.99 | 0.00 |
| 20 | N3 | 0.817 [0.763, 0.872] | 0.620 | 3.33e+05 / 2.09e+05 | 4.27e+04 | 0.0158 | 0.198 | 0.82 | 0.91 | 0.00 |
| 20 | SA | 1.000 [0.999, 1.000] | 0.982 | 2e+05 / 1.29e+03 | 268 | 0.0000 | nan | nan | nan | 0.00 |
| 20 | LS | 1.000 [1.000, 1.000] | 0.043 | 2e+05 / 3.07e+03 | 644 | 0.0000 | nan | nan | nan | 0.00 |


**B-1** descent violations R0/R1: {'R0': 0.0, 'R1': 0.0} → met


**B-2** N3 − best reciprocal (R1) at n = 20: -0.048 [-0.088, -0.012] over 60 instances → **not met**


**B-3** median visit-based TTS99 (best restart length) at n = 20: R0 2.03e+05, R1 2.04e+05, R2 2.29e+05, N1 2.27e+05, N2 2.33e+05, N3 2.09e+05, SA 1.29e+03, LS 3.07e+03; at the fixed budget: R0 5.39e+05, R1 3.22e+05, R2 5.41e+05, N1 5.26e+05, N2 3.76e+05, N3 3.33e+05, SA 2e+05, LS 2e+05; N3/SA = 162.1, N3/LS = 68.0 → competitive: **False**


**B-4** N1: returned 0.771, final 0.771, lost 0.052, nonstationary 0.25, E-increase rate 0.20, final ≥ best reciprocal − 0.02: False; N2: returned 0.833, final 0.464, lost 0.371, nonstationary 0.90, E-increase rate 0.11, final ≥ best reciprocal − 0.02: False; N3: returned 0.817, final 0.620, lost 0.198, nonstationary 0.82, E-increase rate 0.23, final ≥ best reciprocal − 0.02: False


**B-5** N1 − R0 at n = 20: -0.040 [-0.085, -0.002]


## E-1 — resources per run at n = 20 (means; modeled counts, separate categories)


| method | sim time | steps | coupling interactions | objective evals | global monitoring values | local monitoring | decode ops | switches | adaptation ops | init/reset | readout |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R0 | 200 | 2000 | 3.87e+05 | 0 | 0 | 0 | 20 | 0 | 0 | 20 | 20 |
| R1 | 200 | 2000 | 3.87e+05 | 4 | 60 | 0 | 80 | 0 | 0 | 80 | 20 |
| R2 | 200 | 2000 | 3.87e+05 | 0 | 0 | 0 | 20 | 0 | 0 | 20 | 20 |
| N1 | 200 | 2000 | 3.87e+05 | 0 | 0 | 0 | 20 | 0 | 0 | 20 | 20 |
| N2 | 200 | 2000 | 4.04e+05 | 201 | 4e+03 | 0 | 2.02e+03 | 4.19 | 0 | 20 | 20 |
| N3 | 200 | 2000 | 4.04e+05 | 201 | 4e+03 | 0 | 2.02e+03 | 10.3 | 100 | 20 | 20 |
| SA | nan | nan | 3.87e+05 | 0 | 0 | nan | nan | nan | nan | 20 | 20 |
| LS | nan | nan | 3.87e+05 | 0 | 0 | nan | nan | nan | nan | 20 | 20 |


Discrete methods: interactions are the budget (they run to the same budget); their first-visit counts are the time-to-target column in B.


## C — can exploration remain local?

Selected: L {'K_max': 0.06, 'mode': 'local', 'a': 1.0, 'theta_on': 0.5}; P {'K_max': 0.06, 'mode': 'periodic', 'a': 1.0, 'duty': 0.1}; LN {'K_max': 0.06, 'mode': 'local_noise', 'theta_on': 0.5, 'burst': 1.0}; RND {'K_max': 0.06, 'mode': 'random', 'a': 1.0, 'p_random': 0.0002}; G {'K_max': 0.06, 'mode': 'adaptive', 'a': 1.0}; NONE {'K_max': 0.06, 'anneal_frac': 0.9}; RND activation fraction 0.0009 vs L target 0.0010


| n | arm | p final state | p returned | lost | ON fraction | switches /node/100t | enrichment | starts on aligned nodes | nonstationary | unlocked | init sensitivity | global / local monitoring per run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | G | 0.639 [0.554, 0.727] | 0.639 | 0.188 | 0.2527 | 5.15 | nan | nan | 0.82 | 0.91 | 0.000 | 2000 / 0 |
| 20 | L | 0.818 [0.773, 0.863] | 0.818 | 0.029 | 0.0010 | 0.01 | 2.99 | 0.39 | 0.20 | 0.94 | 0.000 | 0 / 17333 |
| 20 | P | 0.802 [0.747, 0.854] | 0.802 | 0.040 | 0.0800 | 8.00 | nan | nan | 0.43 | 0.92 | 0.000 | 0 / 0 |
| 20 | RND | 0.824 [0.780, 0.866] | 0.824 | 0.028 | 0.0009 | 0.02 | 1.05 | 0.89 | 0.22 | 0.94 | 0.000 | 0 / 0 |
| 20 | LN | 0.821 [0.776, 0.865] | 0.821 | 0.029 | 0.0010 | 0.01 | 2.97 | 0.40 | 0.20 | 0.94 | 0.000 | 0 / 17333 |
| 20 | NONE | 0.819 [0.774, 0.862] | 0.819 | 0.029 | 0.0000 | 0.00 | nan | nan | 0.36 | 0.94 | 0.000 | 0 / 0 |
| 16 | G | 0.713 [0.638, 0.789] | 0.713 | 0.186 | 0.2569 | 5.22 | nan | nan | 0.72 | 0.86 | 0.000 | 1600 / 0 |
| 16 | L | 0.868 [0.822, 0.911] | 0.868 | 0.012 | 0.0007 | 0.01 | 3.58 | 0.28 | 0.15 | 0.91 | 0.000 | 0 / 11733 |
| 16 | P | 0.862 [0.816, 0.905] | 0.862 | 0.031 | 0.0800 | 8.00 | nan | nan | 0.37 | 0.91 | 0.000 | 0 / 0 |
| 16 | RND | 0.873 [0.828, 0.915] | 0.873 | 0.013 | 0.0009 | 0.02 | 1.06 | 0.89 | 0.16 | 0.91 | 0.000 | 0 / 0 |
| 16 | LN | 0.872 [0.827, 0.914] | 0.872 | 0.012 | 0.0007 | 0.01 | 3.58 | 0.28 | 0.15 | 0.91 | 0.000 | 0 / 11733 |
| 16 | NONE | 0.861 [0.814, 0.904] | 0.861 | 0.012 | 0.0000 | 0.00 | nan | nan | 0.25 | 0.93 | 0.000 | 0 / 0 |


**C-1** L 0.818 vs G 0.639 (Δ +0.179 [+0.100, +0.261]) → met


**C-2** L − RND -0.006 [-0.011, -0.001]; L − NONE -0.001 [-0.008, +0.007] → **not met**


**C-3** enrichment 2.99 → met


**C-4** lost rate vs NONE (0.029): L 0.029 harms=False; P 0.040 harms=False; G 0.188 harms=True


**C-5** L − LN (non-reciprocity vs noise burst, same trigger): -0.003 [-0.007, +0.002]


## D — reuse rather than repeated reconstruction

sa_warm starting temperature 0.25 (tune scores [0.9342447916666666, 0.9977213541666666, 1.0]).


| condition | arm | p (exact optimum) | median time-to-target | overlap previous → new optimum | overlap returned → new optimum | fraction of spins moved | nodes reset | identification ops |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rho05 | cold | 0.460 [0.395, 0.522] | 3.98e+04 | 0.66 | 0.74 | 0.27 | 0.00 | 0 |
| rho05 | warm | 0.661 [0.571, 0.746] | 3.6e+03 | 0.70 | 0.85 | 0.11 | 0.00 | 0 |
| rho05 | persist | 0.616 [0.524, 0.704] | 2.6e+03 | 0.69 | 0.84 | 0.10 | 0.00 | 0 |
| rho05 | select | 0.575 [0.504, 0.645] | 4.4e+04 | 0.68 | 0.82 | 0.17 | 0.42 | 115 |
| rho05 | persist_nr | 0.637 [0.546, 0.725] | 4.35e+03 | 0.69 | 0.83 | 0.10 | 0.00 | 0 |
| rho05 | sa_cold | 1.000 [1.000, 1.000] | 567 | 0.74 | 1.00 | 0.19 | 0.00 | 0 |
| rho05 | sa_warm | 1.000 [1.000, 1.000] | 76 | 0.74 | 1.00 | 0.15 | 0.00 | 0 |
| rho20 | cold | 0.466 [0.406, 0.525] | 3.7e+04 | 0.43 | 0.73 | 0.35 | 0.00 | 0 |
| rho20 | warm | 0.456 [0.370, 0.552] | 3.66e+04 | 0.42 | 0.71 | 0.23 | 0.00 | 0 |
| rho20 | persist | 0.455 [0.365, 0.553] | 2.86e+04 | 0.43 | 0.72 | 0.22 | 0.00 | 0 |
| rho20 | select | 0.470 [0.408, 0.534] | 4.08e+04 | 0.43 | 0.74 | 0.33 | 0.80 | 115 |
| rho20 | persist_nr | 0.453 [0.366, 0.552] | 3.41e+04 | 0.41 | 0.70 | 0.21 | 0.00 | 0 |
| rho20 | sa_cold | 1.000 [1.000, 1.000] | 773 | 0.44 | 1.00 | 0.34 | 0.00 | 0 |
| rho20 | sa_warm | 1.000 [1.000, 1.000] | 462 | 0.44 | 1.00 | 0.33 | 0.00 | 0 |
| gauge | cold | 0.439 [0.370, 0.510] | 4.82e+04 | 0.42 | 0.71 | 0.36 | 0.00 | 0 |
| gauge | warm | 0.495 [0.405, 0.579] | 3.51e+04 | 0.44 | 0.73 | 0.28 | 0.00 | 0 |
| gauge | persist | 0.488 [0.396, 0.580] | 2.76e+04 | 0.44 | 0.73 | 0.27 | 0.00 | 0 |
| gauge | select | 0.458 [0.387, 0.530] | 4.72e+04 | 0.42 | 0.71 | 0.35 | 0.91 | 115 |
| gauge | persist_nr | 0.478 [0.383, 0.569] | 2.14e+04 | 0.43 | 0.71 | 0.27 | 0.00 | 0 |
| gauge | sa_cold | 1.000 [1.000, 1.000] | 1.02e+03 | 0.53 | 1.00 | 0.29 | 0.00 | 0 |
| gauge | sa_warm | 1.000 [1.000, 1.000] | 812 | 0.53 | 1.00 | 0.29 | 0.00 | 0 |
| unrelated | cold | 0.464 [0.404, 0.525] | 5.42e+04 | 0.26 | 0.73 | 0.41 | 0.00 | 0 |
| unrelated | warm | 0.425 [0.341, 0.510] | 3.21e+04 | 0.27 | 0.73 | 0.36 | 0.00 | 0 |
| unrelated | persist | 0.421 [0.339, 0.505] | 4.51e+04 | 0.26 | 0.72 | 0.35 | 0.00 | 0 |
| unrelated | select | 0.460 [0.398, 0.522] | 5.08e+04 | 0.26 | 0.73 | 0.41 | 0.97 | 115 |
| unrelated | persist_nr | 0.433 [0.350, 0.517] | 4.56e+04 | 0.26 | 0.70 | 0.35 | 0.00 | 0 |
| unrelated | sa_cold | 1.000 [1.000, 1.000] | 606 | 0.26 | 1.00 | 0.41 | 0.00 | 0 |
| unrelated | sa_warm | 1.000 [1.000, 1.000] | 374 | 0.26 | 1.00 | 0.41 | 0.00 | 0 |


| condition | persist − warm | warm − cold | select − warm | persist − cold | sa_warm − sa_cold |
| --- | --- | --- | --- | --- | --- |
| rho05 | -0.044 [-0.084, -0.011] | +0.201 [+0.128, +0.273] | -0.086 [-0.143, -0.030] | +0.156 [+0.088, +0.229] | +0.000 [+0.000, +0.000] |
| rho20 | -0.001 [-0.052, +0.053] | -0.010 [-0.083, +0.067] | +0.014 [-0.060, +0.085] | -0.011 [-0.080, +0.063] | +0.000 [+0.000, +0.000] |
| gauge | -0.006 [-0.037, +0.024] | +0.055 [+0.003, +0.107] | -0.037 [-0.088, +0.017] | +0.049 [-0.002, +0.099] | +0.000 [+0.000, +0.000] |
| unrelated | -0.004 [-0.044, +0.033] | -0.040 [-0.100, +0.023] | +0.036 [-0.025, +0.095] | -0.044 [-0.107, +0.018] | +0.000 [+0.000, +0.000] |


**D-1 (persist beyond warm): not met**; D-2 reuse benefit by condition: {'rho05': True, 'rho20': False, 'gauge': True, 'unrelated': False}; D-3 best oscillator reuse arm warm: p 0.558, median time-to-target 1.68e+04 vs sa_warm p 1.000, 160


## E-2 — sensitivity (n = 20; returned p / final-state p)


| condition | R0 | R2 | N3 | L | SA |
| --- | --- | --- | --- | --- | --- |
| base | 0.69 / 0.69 | 0.69 / 0.69 | 0.68 / 0.50 | 0.69 / 0.69 | 1.00 |
| bits3 | 0.59 / 0.59 | 0.58 / 0.58 | 0.59 / 0.44 | 0.58 / 0.58 | 0.71 |
| bits4 | 0.67 / 0.67 | 0.66 / 0.66 | 0.65 / 0.47 | 0.66 / 0.66 | 0.83 |
| bits6 | 0.67 / 0.67 | 0.67 / 0.67 | 0.66 / 0.49 | 0.67 / 0.67 | 0.94 |
| noise0.02 | 0.69 / 0.69 | 0.69 / 0.69 | 0.68 / 0.51 | 0.69 / 0.69 | – |
| noise0.05 | 0.68 / 0.68 | 0.70 / 0.70 | 0.67 / 0.51 | 0.69 / 0.69 | – |
| noise0.1 | 0.68 / 0.68 | 0.67 / 0.67 | 0.70 / 0.52 | 0.67 / 0.67 | – |
| noise0.2 | 0.62 / 0.62 | 0.60 / 0.60 | 0.72 / 0.48 | 0.61 / 0.61 | – |
| omega0.01 | 0.68 / 0.68 | 0.68 / 0.68 | 0.67 / 0.51 | 0.67 / 0.67 | – |
| omega0.03 | 0.61 / 0.61 | 0.61 / 0.61 | 0.67 / 0.48 | 0.61 / 0.61 | – |
| omega0.1 | 0.32 / 0.32 | 0.31 / 0.31 | 0.63 / 0.30 | 0.31 / 0.31 | – |
| mismatch0.05 | 0.66 / 0.66 | 0.67 / 0.67 | 0.65 / 0.49 | 0.67 / 0.67 | – |
| mismatch0.1 | 0.64 / 0.64 | 0.64 / 0.64 | 0.64 / 0.44 | 0.64 / 0.64 | – |
| mismatch0.2 | 0.52 / 0.52 | 0.53 / 0.53 | 0.60 / 0.38 | 0.52 / 0.52 | – |
| mismatch0.4 | 0.31 / 0.31 | 0.31 / 0.31 | 0.53 / 0.27 | 0.31 / 0.31 | – |
| drift0.003 | 0.59 / 0.59 | 0.57 / 0.57 | 0.69 / 0.48 | 0.58 / 0.58 | – |
| drift0.01 | 0.20 / 0.20 | 0.22 / 0.22 | 0.64 / 0.20 | 0.22 / 0.22 | – |
| drift0.03 | 0.02 / 0.02 | 0.02 / 0.02 | 0.40 / 0.02 | 0.02 / 0.02 | – |
| ceilK0.03 | 0.63 / 0.63 | 0.62 / 0.62 | 0.68 / 0.45 | 0.61 / 0.61 | – |
| ceil_a0.5 | 0.69 / 0.69 | 0.69 / 0.69 | 0.70 / 0.63 | 0.70 / 0.70 | – |


## E-3 — scaling (p of reaching the exact optimum for n ≤ 20, the labelled best-known value beyond)


| n | reference | R0 p (visit TTS99) | R1 p (visit TTS99) | R2 p (visit TTS99) | N1 p (visit TTS99) | N2 p (visit TTS99) | N3 p (visit TTS99) | SA p (visit TTS99) | LS p (visit TTS99) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 12 | exact | 0.94 (5.9e+04) | 0.98 (5.3e+04) | 0.94 (5.1e+04) | 0.87 (5.8e+04) | 0.96 (6e+04) | 0.93 (5.4e+04) | 1.00 (2.9e+02) | 1.00 (7.4e+02) |
| 16 | exact | 0.85 (1.5e+05) | 0.90 (1.5e+05) | 0.84 (1.7e+05) | 0.82 (1.8e+05) | 0.87 (1.5e+05) | 0.89 (1.5e+05) | 1.00 (9.9e+02) | 1.00 (1.8e+03) |
| 20 | exact | 0.82 (2.3e+05) | 0.84 (2.1e+05) | 0.82 (2.1e+05) | 0.74 (2.4e+05) | 0.83 (2.5e+05) | 0.82 (2.6e+05) | 1.00 (1.5e+03) | 1.00 (3.2e+03) |
| 32 | best-known | 0.57 (1e+06) | 0.60 (7.9e+05) | 0.58 (1e+06) | 0.50 (1.2e+06) | 0.57 (1.1e+06) | 0.61 (8.8e+05) | 1.00 (4.9e+03) | 1.00 (1.5e+04) |
| 48 | best-known | 0.27 (4.4e+06) | 0.32 (3.7e+06) | 0.29 (3.8e+06) | 0.26 (5.2e+06) | 0.28 (5e+06) | 0.30 (4.3e+06) | 0.97 (1.7e+04) | 0.92 (1.8e+05) |
| 64 | best-known | 0.27 (5.6e+06) | 0.29 (5.7e+06) | 0.25 (7.3e+06) | 0.24 (7.1e+06) | 0.27 (7.8e+06) | 0.32 (5.3e+06) | 0.99 (2.5e+04) | 0.87 (3.9e+05) |


## Recommendation (mechanical)

SA; ordinary warm start over persistent state
