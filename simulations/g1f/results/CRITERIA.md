# G1F — preregistered criteria (mechanical verdicts)

## A — causal ground truth

* **A-1 met.** factual = counterfactual of the taken action (max difference 0.000); RK4 4 vs 64 substeps 6.91e-07; exact ZOH vs RK4 4.42e-12; Monte Carlo within 3 SE of exact Gaussian moments in 100% of 150 cases.
* **A-2 met.** environments with opposite actuation give identical passive observations (max difference 0.000); passive data carry no input information; input gain from confounded operating data: median relative error 2.33; from randomized probes 0.042; decision regret with the confounded model minus randomized +0.6452 [+0.3778, +0.8301] (n=10).
* **A-3 met.** best action is not 'none' in 44% (linear) and 50% (double well) of decision points; mean available improvement 0.163 / 0.455; no action keeps the violation risk below 50 % in 4% / 0%.
* **A-4 (individual counterfactuals).** the interventionally optimal action is not the best under the realized disturbance in 23% / 14% of decisions (mean counterfactual regret 0.040 / 0.032): no deployable method can do better without knowing future disturbances.

## B — does the shadow earn its existence? (30 worlds per environment; mean interventional regret)

### lin

| method | regret | captured | violation | wrong intervention | activation | CF regret |
|---|---|---|---|---|---|---|
| ORACLE | 0.0000 | 1.000 | 0.039 | 0.000 | 1.00 | 0.0386 |
| ORACLE32 | 0.0029 | 0.970 | 0.040 | 0.042 | 1.00 | 0.0415 |
| REACT | 0.0616 | 0.533 | 0.053 | 0.113 | 0.00 | 0.1035 |
| ANALYTIC | 0.0049 | 0.950 | 0.040 | 0.025 | 0.00 | 0.0453 |
| FULL_ALWAYS_SYNC | 0.0069 | 0.926 | 0.040 | 0.038 | 1.00 | 0.0453 |
| FULL_ALWAYS_OD | 0.0071 | 0.932 | 0.040 | 0.032 | 1.00 | 0.0488 |
| FULL_FIXED_0.25 | 0.0450 | 0.645 | 0.049 | 0.095 | 0.25 | 0.0886 |
| FULL_EVENT_0.25 | 0.0431 | 0.684 | 0.048 | 0.093 | 0.24 | 0.0845 |
| FULL_UNC_0.25 | 0.0466 | 0.638 | 0.050 | 0.071 | 0.25 | 0.0900 |
| FULL_RESID_0.25 | 0.0459 | 0.640 | 0.050 | 0.092 | 0.27 | 0.0892 |
| FULL_VOC_0.25 | 0.0302 | 0.764 | 0.045 | 0.083 | 0.26 | 0.0788 |
| FULL_RAND_0.25 | 0.0483 | 0.632 | 0.050 | 0.094 | 0.25 | 0.0899 |
| ROM_ALWAYS_SYNC | 0.0072 | 0.928 | 0.040 | 0.034 | 1.00 | 0.0461 |
| ROM_ALWAYS_OD | 0.0068 | 0.937 | 0.040 | 0.033 | 1.00 | 0.0454 |
| ROM_FIXED_0.25 | 0.0446 | 0.648 | 0.049 | 0.094 | 0.25 | 0.0863 |
| ROM_EVENT_0.25 | 0.0430 | 0.686 | 0.048 | 0.094 | 0.24 | 0.0818 |
| ROM_UNC_0.25 | 0.0469 | 0.639 | 0.050 | 0.072 | 0.25 | 0.0889 |
| ROM_RESID_0.25 | 0.0457 | 0.643 | 0.050 | 0.092 | 0.27 | 0.0886 |
| ROM_VOC_0.25 | 0.0310 | 0.763 | 0.045 | 0.085 | 0.26 | 0.0747 |
| ROM_RAND_0.25 | 0.0478 | 0.643 | 0.050 | 0.088 | 0.25 | 0.0897 |
| SHADOW_ALWAYS_SYNC | 0.0086 | 0.914 | 0.041 | 0.045 | 1.00 | 0.0505 |
| SHADOW_ALWAYS_OD | 0.0071 | 0.931 | 0.041 | 0.041 | 1.00 | 0.0487 |
| SHADOW_FIXED_0.25 | 0.0449 | 0.645 | 0.049 | 0.098 | 0.25 | 0.0874 |
| SHADOW_EVENT_0.25 | 0.0438 | 0.679 | 0.048 | 0.098 | 0.24 | 0.0851 |
| SHADOW_UNC_0.25 | 0.0470 | 0.636 | 0.051 | 0.075 | 0.25 | 0.0899 |
| SHADOW_RESID_0.25 | 0.0457 | 0.643 | 0.050 | 0.093 | 0.27 | 0.0879 |
| SHADOW_VOC_0.25 | 0.0318 | 0.749 | 0.046 | 0.090 | 0.26 | 0.0792 |
| SHADOW_RAND_0.25 | 0.0512 | 0.618 | 0.051 | 0.093 | 0.25 | 0.0953 |

* **B-1 (lin).** best shadow SHADOW_ALWAYS_OD vs best conventional ANALYTIC: Δ +0.0011 [+0.0005, +0.0030] (n=30) → shadow worse.
* **B-2.** rollouts (ROM, synchronized) minus reactive: -0.0351 [-0.0627, -0.0198] (n=30). **B-3.** reduced order minus full order: +0.0002 [-0.0015, +0.0013] (n=30).
* **B-4.** physical-style integration minus the same model's map (on-demand): +0.0004 [-0.0009, +0.0018] (n=30).
* **B-5.** best conditional activation at 25 % (ROM_VOC_0.25) minus always-on (on-demand): +0.0121 [+0.0065, +0.0218] (n=30).
* **B-6.** analytic Gaussian rule and full-model Monte Carlo choose the same action in 94% of decisions.
* **B-7.** methods capturing ≥ 80% of the available improvement within the violation margin: ['ANALYTIC', 'FULL_ALWAYS_SYNC', 'FULL_ALWAYS_OD', 'ROM_ALWAYS_SYNC', 'ROM_ALWAYS_OD', 'SHADOW_ALWAYS_SYNC', 'SHADOW_ALWAYS_OD'].
* **B-8.** forecast NRMSE (passive, 4 time units) FULL 0.536, ROM 0.534, SHADOW 0.537 vs regret FULL 0.0069, ROM 0.0072, SHADOW 0.0086.

### nl

| method | regret | captured | violation | wrong intervention | activation | CF regret |
|---|---|---|---|---|---|---|
| ORACLE | 0.0000 | 1.000 | 0.024 | 0.000 | 1.00 | 0.0413 |
| ORACLE32 | 0.0026 | 0.996 | 0.025 | 0.020 | 1.00 | 0.0480 |
| REACT | 0.1042 | 0.841 | 0.046 | 0.143 | 0.00 | 0.1354 |
| ANALYTIC | 0.1207 | 0.820 | 0.035 | 0.047 | 0.00 | 0.1624 |
| FULL_ALWAYS_SYNC | 0.0230 | 0.966 | 0.036 | 0.047 | 1.00 | 0.0606 |
| FULL_ALWAYS_OD | 0.0229 | 0.967 | 0.036 | 0.043 | 1.00 | 0.0595 |
| FULL_FIXED_0.25 | 0.0850 | 0.871 | 0.043 | 0.118 | 0.25 | 0.1203 |
| FULL_EVENT_0.25 | 0.0958 | 0.853 | 0.047 | 0.144 | 0.28 | 0.1292 |
| FULL_UNC_0.25 | 0.0595 | 0.908 | 0.039 | 0.080 | 0.25 | 0.0945 |
| FULL_RESID_0.25 | 0.0772 | 0.882 | 0.043 | 0.115 | 0.28 | 0.1098 |
| FULL_VOC_0.25 | 0.0576 | 0.913 | 0.038 | 0.082 | 0.26 | 0.0949 |
| FULL_RAND_0.25 | 0.0819 | 0.874 | 0.043 | 0.120 | 0.25 | 0.1157 |
| ROM_ALWAYS_SYNC | 0.0216 | 0.969 | 0.035 | 0.043 | 1.00 | 0.0609 |
| ROM_ALWAYS_OD | 0.0218 | 0.968 | 0.035 | 0.042 | 1.00 | 0.0580 |
| ROM_FIXED_0.25 | 0.0846 | 0.872 | 0.043 | 0.117 | 0.25 | 0.1192 |
| ROM_EVENT_0.25 | 0.0961 | 0.853 | 0.047 | 0.144 | 0.28 | 0.1298 |
| ROM_UNC_0.25 | 0.0597 | 0.907 | 0.039 | 0.080 | 0.25 | 0.0947 |
| ROM_RESID_0.25 | 0.0761 | 0.883 | 0.043 | 0.113 | 0.28 | 0.1091 |
| ROM_VOC_0.25 | 0.0570 | 0.913 | 0.037 | 0.080 | 0.28 | 0.0938 |
| ROM_RAND_0.25 | 0.0816 | 0.876 | 0.042 | 0.113 | 0.25 | 0.1138 |
| SHADOW_ALWAYS_SYNC | 0.0316 | 0.954 | 0.039 | 0.060 | 1.00 | 0.0689 |
| SHADOW_ALWAYS_OD | 0.0324 | 0.952 | 0.040 | 0.063 | 1.00 | 0.0691 |
| SHADOW_FIXED_0.25 | 0.0867 | 0.869 | 0.044 | 0.122 | 0.25 | 0.1217 |
| SHADOW_EVENT_0.25 | 0.0970 | 0.852 | 0.047 | 0.145 | 0.28 | 0.1303 |
| SHADOW_UNC_0.25 | 0.0644 | 0.901 | 0.041 | 0.089 | 0.25 | 0.0976 |
| SHADOW_RESID_0.25 | 0.0792 | 0.879 | 0.044 | 0.118 | 0.28 | 0.1106 |
| SHADOW_VOC_0.25 | 0.0627 | 0.905 | 0.040 | 0.089 | 0.26 | 0.0989 |
| SHADOW_RAND_0.25 | 0.0842 | 0.870 | 0.045 | 0.123 | 0.25 | 0.1205 |

* **B-1 (nl).** best shadow SHADOW_ALWAYS_SYNC vs best conventional ROM_ALWAYS_SYNC: Δ +0.0104 [+0.0055, +0.0141] (n=30) → shadow worse.
* **B-2.** rollouts (ROM, synchronized) minus reactive: -0.0763 [-0.1013, -0.0393] (n=30). **B-3.** reduced order minus full order: -0.0008 [-0.0034, +0.0002] (n=30).
* **B-4.** physical-style integration minus the same model's map (on-demand): +0.0098 [+0.0036, +0.0135] (n=30).
* **B-5.** best conditional activation at 25 % (ROM_VOC_0.25) minus always-on (on-demand): +0.0148 [+0.0080, +0.0264] (n=30).

* **B-7.** methods capturing ≥ 80% of the available improvement within the violation margin: ['ANALYTIC', 'FULL_ALWAYS_SYNC', 'FULL_ALWAYS_OD', 'FULL_FIXED_0.25', 'FULL_UNC_0.25', 'FULL_RESID_0.25', 'FULL_VOC_0.25', 'FULL_RAND_0.25', 'ROM_ALWAYS_SYNC', 'ROM_ALWAYS_OD', 'ROM_FIXED_0.25', 'ROM_UNC_0.25', 'ROM_RESID_0.25', 'ROM_VOC_0.25', 'ROM_RAND_0.25', 'SHADOW_ALWAYS_SYNC', 'SHADOW_ALWAYS_OD', 'SHADOW_FIXED_0.25', 'SHADOW_UNC_0.25', 'SHADOW_RESID_0.25', 'SHADOW_VOC_0.25'].
* **B-8.** forecast NRMSE (passive, 4 time units) FULL 0.994, ROM 0.993, SHADOW 1.028 vs regret FULL 0.0230, ROM 0.0216, SHADOW 0.0316.

* **B-1 overall not met.**

## C — when should a model be activated?

* **C-1 (lin) decision types.** reactive_sufficient 78%, rollout_helps 18%, model_fails 4%, decision_irrelevant 0%, no_action_resolves 3%.
* **C-2 (lin) activation at a 25 % budget (ROM).** FIXED 0.0446 (act 0.25), EVENT 0.0430 (act 0.24), UNC 0.0469 (act 0.25), RESID 0.0457 (act 0.27), VOC 0.0310 (act 0.26), RAND 0.0478 (act 0.25); always-on 0.0068; reactive 0.0616. Residual-triggered minus random: -0.0007 [-0.0026, +0.0022] (n=30).
* **C-3 (lin) perfect activation knowledge** (privileged): regret 0.0028 activating 22% of decisions.
* frontier (regret at budgets 10 / 25 / 50 %): FIXED 0.0557/0.0446/0.0314; EVENT 0.0526/0.0430/0.0306; UNC 0.0533/0.0469/0.0372; RESID 0.0575/0.0457/0.0285; VOC 0.0455/0.0310/0.0194; RAND 0.0568/0.0478/0.0355.
* **C-6 (lin) abstention** (act only if the advantage over no action exceeds 2 Monte Carlo SE): wrong interventions 0.033 → 0.007; regret 0.0068 → 0.0151 (Δ +0.0062 [+0.0042, +0.0095] (n=30)).

* **C-1 (nl) decision types.** reactive_sufficient 79%, rollout_helps 16%, model_fails 5%, decision_irrelevant 0%, no_action_resolves 0%.
* **C-2 (nl) activation at a 25 % budget (ROM).** FIXED 0.0846 (act 0.25), EVENT 0.0961 (act 0.28), UNC 0.0597 (act 0.25), RESID 0.0761 (act 0.28), VOC 0.0570 (act 0.28), RAND 0.0816 (act 0.25); always-on 0.0218; reactive 0.1042. Residual-triggered minus random: -0.0012 [-0.0086, +0.0046] (n=30).
* **C-3 (nl) perfect activation knowledge** (privileged): regret 0.0167 activating 18% of decisions.
* frontier (regret at budgets 10 / 25 / 50 %): FIXED 0.0925/0.0846/0.0584; EVENT 0.0981/0.0961/0.0717; UNC 0.0812/0.0597/0.0374; RESID 0.0915/0.0761/0.0603; VOC 0.0746/0.0570/0.0354; RAND 0.0969/0.0816/0.0667.
* **C-6 (nl) abstention** (act only if the advantage over no action exceeds 2 Monte Carlo SE): wrong interventions 0.042 → 0.020; regret 0.0218 → 0.0192 (Δ -0.0014 [-0.0043, +0.0011] (n=30)).

* **C-4 (degraded sensor, double well).** mean regret: BASE 0.0937, MORE 0.0900, OBSERVE 0.1845, VOI 0.0877, REACT 0.1673, BEST_IMMEDIATE 0.0351. More rollouts minus base -0.0003 [-0.0018, +0.0011] (n=15); observe-then-decide minus base +0.1135 [+0.0533, +0.1358] (n=15); value-of-information deferral minus base -0.0080 [-0.0131, +0.0034] (n=15) (defers 14%).
* **C-5 (twice the disturbance).** ROM minus reactive -0.1449 [-0.1967, -0.1132] (n=15); captured: ROM 0.95, reactive 0.71, privileged planner 0.98.

## D — decoupling and accelerated dynamics

### lin

| initialization / shadow variant | regret | forecast NRMSE | extra |
|---|---|---|---|
| SYNC | 0.0093 | 0.498 | err_p 0.003 |
| OD | 0.0093 | 0.498 | err_p 0.003 |
| PERIODIC | 0.0723 | 0.846 | err_p 0.239 |
| RETAINED | 0.1116 | 0.900 | err_p 0.288 |
| WARM | 0.0091 | 0.498 | err_p 0.003 |
| COLD | 0.3534 | 1.071 | err_p 0.003 |
| LONG | 0.2451 | 1.209 | err_p 0.430 |
| shadow_a1 | 0.0107 | 0.489 | dEL_max 0.000, dV_max 0.000 |
| shadow_a10 | 0.0107 | 0.489 | dEL_max 1.78e-15, dV_max 0.000 |
| shadow_a100 | 0.0107 | 0.489 | dEL_max 8.88e-16, dV_max 0.000 |
| shadow_a1000 | 0.0107 | 0.489 | dEL_max 1.78e-15, dV_max 0.000 |
| shadow_lag_a1 | 0.0107 | 0.489 | dEL_max 0.127, dV_max 0.062 |
| shadow_lag_a100 | 0.0078 | 0.482 | dEL_max 1.246, dV_max 0.469 |
| shadow_lag_a1000 | 0.1482 | 1.042 | dEL_max 17.906, dV_max 1.000 |
| shadow_unscaled_a100 | 0.0079 | 0.481 | dEL_max 1.408, dV_max 0.594 |
| shadow_unscaled_a1000 | 0.0084 | 0.481 | dEL_max 1.595, dV_max 0.719 |
| shadow_tol_0.05 | 0.0104 | 0.495 | dEL_max 0.499, dV_max 0.188 |
| shadow_tol_0.2 | 0.0103 | 0.587 | dEL_max 2.640, dV_max 0.531 |
| shadow_naive | 0.0105 | 0.487 | dEL_max 0.626, dV_max 0.281 |
| shadow_map | 0.0090 | 0.489 | dEL_max 0.375, dV_max 0.156 |

* vs continuous synchronization (regret Δ): OD +0.0000 [+0.0000, +0.0000] (n=12); PERIODIC +0.0559 [+0.0415, +0.0811] (n=12); RETAINED +0.0792 [+0.0588, +0.1441] (n=12); WARM +0.0000 [+0.0000, +0.0000] (n=12); COLD +0.3172 [+0.2236, +0.4188] (n=12); LONG +0.2026 [+0.0905, +0.3530] (n=12).

### nl

| initialization / shadow variant | regret | forecast NRMSE | extra |
|---|---|---|---|
| SYNC | 0.0162 | 1.004 | err_p 0.003 |
| OD | 0.0162 | 1.004 | err_p 0.003 |
| PERIODIC | 0.2554 | nan | err_p 0.237 |
| RETAINED | 0.2621 | 3.018 | err_p 0.366 |
| WARM | 0.0162 | 1.004 | err_p 0.003 |
| COLD | 0.4390 | 2.737 | err_p 0.003 |
| LONG | 0.5019 | 4.392 | err_p 1.148 |
| shadow_a1 | 0.0264 | 1.026 | dEL_max 0.000, dV_max 0.000 |
| shadow_a10 | 0.0264 | 1.026 | dEL_max 8.88e-16, dV_max 0.000 |
| shadow_a100 | 0.0264 | 1.026 | dEL_max 1.78e-15, dV_max 0.000 |
| shadow_a1000 | 0.0264 | 1.026 | dEL_max 1.78e-15, dV_max 0.000 |
| shadow_lag_a1 | 0.0260 | 1.025 | dEL_max 0.064, dV_max 0.031 |
| shadow_lag_a100 | 0.0194 | 0.987 | dEL_max 1.496, dV_max 0.625 |
| shadow_lag_a1000 | 0.1786 | 1.783 | dEL_max 6.676, dV_max 1.000 |
| shadow_unscaled_a100 | 0.0280 | 1.074 | dEL_max 1.088, dV_max 0.531 |
| shadow_unscaled_a1000 | 0.0280 | 1.075 | dEL_max 1.151, dV_max 0.562 |
| shadow_tol_0.05 | 0.0250 | 1.045 | dEL_max 1.324, dV_max 0.594 |
| shadow_tol_0.2 | 0.0387 | 1.242 | dEL_max 3.555, dV_max 1.000 |
| shadow_naive | 0.0159 | 0.966 | dEL_max 1.172, dV_max 0.594 |
| shadow_map | 0.0172 | 0.979 | dEL_max 0.986, dV_max 0.438 |

* vs continuous synchronization (regret Δ): OD +0.0000 [+0.0000, +0.0000] (n=12); PERIODIC +0.2078 [+0.1832, +0.2941] (n=12); RETAINED +0.2344 [+0.1703, +0.3429] (n=12); WARM +0.0000 [+0.0000, +0.0000] (n=12); COLD +0.4373 [+0.3470, +0.5319] (n=12); LONG +0.4875 [+0.3804, +0.5595] (n=12).

* **D-1 met.** on-demand estimation (40 samples) matches continuous synchronization: True; cold start and a long autonomous interval are worse: True.
* **D-2 met.** time compression up to 1000× with no device time constant changes the expected losses by ≤ 10⁻⁹: True; a fixed 10⁻³ device lag breaks it at 1000×: True; unscaled injected noise changes the estimated violation probabilities by up to 0.72 / 0.56.
* **D-3 (numerics, error at horizons 40 / 640).** 1.0@0.08/h40 6.9e-07; 1.0@0.08/h640 2.9e-06; 2.0@0.08/h40 4.2e-08; 2.0@0.08/h640 1.8e-07; 4.0@0.08/h40 2.6e-09; 4.0@0.08/h640 1.1e-08; 16.0@0.08/h40 1e-11; 16.0@0.08/h640 4.2e-11; map@0.08/h40 0.0059; map@0.08/h640 0.084; 1.0@0.12/h40 4.2e-06; 1.0@0.12/h640 1.4e-06; 2.0@0.12/h40 2.5e-07; 2.0@0.12/h640 8.7e-08; 4.0@0.12/h40 1.6e-08; 4.0@0.12/h640 5.5e-09; 16.0@0.12/h40 6e-11; 16.0@0.12/h640 2.2e-11; map@0.12/h40 0.054; map@0.12/h640 0.02; 1.0@0.35/h40 0.00054; 1.0@0.35/h640 9.5e-05; 2.0@0.35/h40 3.3e-05; 2.0@0.35/h640 6.7e-06; 4.0@0.35/h40 2.1e-06; 4.0@0.35/h640 4.4e-07; 16.0@0.35/h40 8e-09; 16.0@0.35/h640 1.8e-09; map@0.35/h40 0.14; map@0.35/h640 0.014.
* **D-4 (independent safety filter on shadow proposals).** lin: violation 0.041 → 0.041, regret 0.0070 → 0.0071, vetoes 0.000; nl: violation 0.040 → 0.040, regret 0.0307 → 0.0324, vetoes 0.003.

## E — stale models, false confidence and reconciliation (10 worlds per condition; mean regret before / after the change)

| condition | STALE | RESID | EXPIRE | REV | REV_UNC | REACT |
|---|---|---|---|---|---|---|
| E1_drift | 0.008 / 0.002 | 0.009 / 0.008 | 0.008 / 0.005 | 0.007 / 0.002 | 0.011 / 0.005 | 0.051 / 0.014 |
| E2_reversal | 0.007 / 1.067 | 0.009 / 0.601 | 0.012 / 0.260 | 0.015 / 0.125 | 0.030 / 0.120 | 0.046 / 1.000 |
| E3_hidden_mode | 0.013 / 0.028 | 0.019 / 0.021 | 0.018 / 0.025 | 0.016 / 0.017 | 0.020 / 0.022 | 0.091 / 0.164 |
| E4_transfer | 0.016 / 0.019 | 0.016 / 0.019 | 0.013 / 0.013 | 0.010 / 0.012 | 0.021 / 0.019 | 0.235 / 0.257 |
| E5_missing_actions | 0.012 / 0.004 | 0.016 / 0.004 | 0.011 / 0.004 | 0.015 / 0.005 | 0.014 / 0.007 | 0.080 / 0.017 |

* **E-1 met.** actuator reversal: the stale model's regret rises 143×; residual alarm after a median of 5.0 decisions; residual-triggered re-identification minus stale (after) -0.2744 [-1.0712, +0.0363] (n=10); revisable (RLS) minus stale -0.9082 [-1.4537, -0.5559] (n=10).
* **E-2 not met.** a transferred relation with a 0.4× input gain, used as a revisable prior vs immutable: -0.0022 [-0.0135, +0.0003] (n=10); vs a fit on the short local data -0.0052 [-0.0142, -0.0003] (n=10).
* **E-3 met.** two contexts with identical passive behaviour and opposite actuation: residual alarm rate 0.01; passive-likelihood context choice correct 50%; the single (stale) model's regret in the other context 0.366 vs 0.0076 with the right model.
* **E-4 not met.** a small targeted push (0.5 U for 5 samples) identifies the context in 76% of decisions; probe minus guess -0.0484 [-0.0887, -0.0198] (n=10); probe minus abstain +0.0370 [+0.0311, +0.0634] (n=10).
* **E-5 (conservative fallback).** decisions with regret > 0.1: GUESS 0.16, ABSTAIN 0.18, PROBE 0.22, LIB_RESID 0.15, ORACLE_CTX 0.02; abstain minus guess -0.0996 [-0.1591, -0.0555] (n=10).
* other conditions: E1_drift: STALE 0.002, RESID 0.008, EXPIRE 0.005, REV 0.002, REV_UNC 0.005, REACT 0.014 (alarms before/after 0.66/0.28, failures 0); E3_hidden_mode: STALE 0.028, RESID 0.021, EXPIRE 0.025, REV 0.017, REV_UNC 0.022, REACT 0.164 (alarms before/after 0.87/0.74, failures 0); E4_transfer: STALE 0.019, RESID 0.019, EXPIRE 0.013, REV 0.012, REV_UNC 0.019, REACT 0.257, IMMUTABLE 0.021, SCRATCH 0.019, REV_PRIOR 0.011, REV_SCRATCH 0.012 (alarms before/after 0.08/0.01, failures 0); E5_missing_actions: STALE 0.004, RESID 0.004, EXPIRE 0.004, REV 0.005, REV_UNC 0.007, REACT 0.017 (alarms before/after 0.54/0.17, failures 0).

## F — resource accounting (modeled operations per decision; not energy or time)

### lin

| method | observation | identification | storage | maintenance | monitoring | initialization | rollout | alternatives | decision | safety | communication | experiments | total | regret |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REACT | 80 | 192 | 24 | 0 | 0 | 0 | 0 | 0 | 48 | 4 | 0 | 0 | 348 | 0.0616 |
| ANALYTIC | 80 | 3.02e+03 | 12 | 1.82e+04 | 0 | 0 | 0 | 0 | 2.4e+04 | 4 | 0 | 0 | 4.54e+04 | 0.0049 |
| FULL_ALWAYS_SYNC | 80 | 3.22e+03 | 36 | 1.82e+04 | 0 | 0 | 7.68e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 1.02e+05 | 0.0069 |
| FULL_ALWAYS_OD | 80 | 3.22e+03 | 36 | 0 | 0 | 1.82e+04 | 7.68e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 1.02e+05 | 0.0071 |
| FULL_EVENT_0.25 | 80 | 3.22e+03 | 36 | 0 | 8 | 4.41e+03 | 1.86e+04 | 0.726 | 977 | 4 | 0 | 0 | 2.73e+04 | 0.0431 |
| FULL_UNC_0.25 | 80 | 3.22e+03 | 36 | 0 | 8 | 4.65e+03 | 1.96e+04 | 0.765 | 1.03e+03 | 4 | 0 | 0 | 2.86e+04 | 0.0466 |
| FULL_RESID_0.25 | 80 | 3.22e+03 | 36 | 0 | 560 | 4.94e+03 | 2.08e+04 | 0.813 | 1.09e+03 | 4 | 0 | 0 | 3.07e+04 | 0.0459 |
| FULL_VOC_0.25 | 80 | 3.22e+03 | 36 | 0 | 2.83e+05 | 4.68e+03 | 1.97e+04 | 0.769 | 1.03e+03 | 4 | 0 | 0 | 3.12e+05 | 0.0302 |
| FULL_FIXED_0.25 | 80 | 3.22e+03 | 36 | 0 | 0 | 4.56e+03 | 1.92e+04 | 0.75 | 1.01e+03 | 4 | 0 | 0 | 2.81e+04 | 0.0450 |
| ROM_ALWAYS_SYNC | 80 | 1.24e+03 | 29 | 3.68e+03 | 0 | 0 | 3.46e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 4.35e+04 | 0.0072 |
| ROM_ALWAYS_OD | 80 | 1.24e+03 | 29 | 0 | 0 | 3.68e+03 | 3.46e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 4.35e+04 | 0.0068 |
| ROM_EVENT_0.25 | 80 | 1.24e+03 | 29 | 0 | 8 | 891 | 8.36e+03 | 0.726 | 977 | 4 | 0 | 0 | 1.16e+04 | 0.0430 |
| ROM_UNC_0.25 | 80 | 1.24e+03 | 29 | 0 | 8 | 938 | 8.81e+03 | 0.765 | 1.03e+03 | 4 | 0 | 0 | 1.21e+04 | 0.0469 |
| ROM_RESID_0.25 | 80 | 1.24e+03 | 29 | 0 | 560 | 997 | 9.37e+03 | 0.813 | 1.09e+03 | 4 | 0 | 0 | 1.34e+04 | 0.0457 |
| ROM_VOC_0.25 | 80 | 1.24e+03 | 29 | 0 | 2.83e+05 | 952 | 8.94e+03 | 0.776 | 1.04e+03 | 4 | 0 | 0 | 2.96e+05 | 0.0310 |
| ROM_FIXED_0.25 | 80 | 1.24e+03 | 29 | 0 | 0 | 920 | 8.64e+03 | 0.75 | 1.01e+03 | 4 | 0 | 0 | 1.19e+04 | 0.0446 |
| SHADOW_ALWAYS_SYNC | 80 | 1.24e+03 | 29 | 3.68e+03 | 0 | 0 | 7.37e+05 | 3 | 3.89e+03 | 4 | 9 | 0 | 7.46e+05 | 0.0086 |
| SHADOW_ALWAYS_OD | 80 | 1.24e+03 | 29 | 0 | 0 | 3.68e+03 | 7.37e+05 | 3 | 3.89e+03 | 4 | 9 | 0 | 7.46e+05 | 0.0071 |
| SHADOW_EVENT_0.25 | 80 | 1.24e+03 | 29 | 0 | 8 | 891 | 1.78e+05 | 0.726 | 977 | 4 | 2.18 | 0 | 1.82e+05 | 0.0438 |
| SHADOW_UNC_0.25 | 80 | 1.24e+03 | 29 | 0 | 8 | 938 | 1.88e+05 | 0.765 | 1.03e+03 | 4 | 2.3 | 0 | 1.91e+05 | 0.0470 |
| SHADOW_RESID_0.25 | 80 | 1.24e+03 | 29 | 0 | 560 | 997 | 2e+05 | 0.813 | 1.09e+03 | 4 | 2.44 | 0 | 2.04e+05 | 0.0457 |
| SHADOW_VOC_0.25 | 80 | 1.24e+03 | 29 | 0 | 2.83e+05 | 952 | 1.91e+05 | 0.776 | 1.04e+03 | 4 | 2.33 | 0 | 4.78e+05 | 0.0318 |
| SHADOW_FIXED_0.25 | 80 | 1.24e+03 | 29 | 0 | 0 | 920 | 1.84e+05 | 0.75 | 1.01e+03 | 4 | 2.25 | 0 | 1.88e+05 | 0.0449 |

* **F-1 (lin).** cheapest conditional ROM policy within 10 % of always-on regret: None — none matches always-on quality.

### nl

| method | observation | identification | storage | maintenance | monitoring | initialization | rollout | alternatives | decision | safety | communication | experiments | total | regret |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REACT | 80 | 192 | 24 | 0 | 0 | 0 | 0 | 0 | 48 | 4 | 0 | 0 | 348 | 0.1042 |
| ANALYTIC | 80 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 10 | 4 | 0 | 0 | 97 | 0.1207 |
| FULL_ALWAYS_SYNC | 80 | 3.76e+03 | 37 | 1.82e+04 | 0 | 0 | 8.06e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 1.07e+05 | 0.0230 |
| FULL_ALWAYS_OD | 80 | 3.76e+03 | 37 | 0 | 0 | 1.82e+04 | 8.06e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 1.07e+05 | 0.0229 |
| FULL_EVENT_0.25 | 80 | 3.76e+03 | 37 | 0 | 8 | 5.11e+03 | 2.26e+04 | 0.841 | 1.12e+03 | 4 | 0 | 0 | 3.27e+04 | 0.0958 |
| FULL_UNC_0.25 | 80 | 3.76e+03 | 37 | 0 | 8 | 4.49e+03 | 1.99e+04 | 0.739 | 994 | 4 | 0 | 0 | 2.92e+04 | 0.0595 |
| FULL_RESID_0.25 | 80 | 3.76e+03 | 37 | 0 | 560 | 5.02e+03 | 2.22e+04 | 0.825 | 1.1e+03 | 4 | 0 | 0 | 3.27e+04 | 0.0772 |
| FULL_VOC_0.25 | 80 | 3.76e+03 | 37 | 0 | 2.86e+05 | 4.68e+03 | 2.07e+04 | 0.77 | 1.03e+03 | 4 | 0 | 0 | 3.16e+05 | 0.0576 |
| FULL_FIXED_0.25 | 80 | 3.76e+03 | 37 | 0 | 0 | 4.56e+03 | 2.02e+04 | 0.75 | 1.01e+03 | 4 | 0 | 0 | 2.96e+04 | 0.0850 |
| ROM_ALWAYS_SYNC | 80 | 1.7e+03 | 30 | 3.68e+03 | 0 | 0 | 3.84e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 4.78e+04 | 0.0216 |
| ROM_ALWAYS_OD | 80 | 1.7e+03 | 30 | 0 | 0 | 3.68e+03 | 3.84e+04 | 3 | 3.89e+03 | 4 | 0 | 0 | 4.78e+04 | 0.0218 |
| ROM_EVENT_0.25 | 80 | 1.7e+03 | 30 | 0 | 8 | 1.03e+03 | 1.08e+04 | 0.841 | 1.12e+03 | 4 | 0 | 0 | 1.47e+04 | 0.0961 |
| ROM_UNC_0.25 | 80 | 1.7e+03 | 30 | 0 | 8 | 907 | 9.46e+03 | 0.739 | 994 | 4 | 0 | 0 | 1.32e+04 | 0.0597 |
| ROM_RESID_0.25 | 80 | 1.7e+03 | 30 | 0 | 560 | 1.01e+03 | 1.06e+04 | 0.825 | 1.1e+03 | 4 | 0 | 0 | 1.51e+04 | 0.0761 |
| ROM_VOC_0.25 | 80 | 1.7e+03 | 30 | 0 | 2.86e+05 | 1.04e+03 | 1.08e+04 | 0.846 | 1.13e+03 | 4 | 0 | 0 | 3.01e+05 | 0.0570 |
| ROM_FIXED_0.25 | 80 | 1.7e+03 | 30 | 0 | 0 | 920 | 9.6e+03 | 0.75 | 1.01e+03 | 4 | 0 | 0 | 1.33e+04 | 0.0846 |
| SHADOW_ALWAYS_SYNC | 80 | 1.7e+03 | 30 | 3.68e+03 | 0 | 0 | 7.37e+05 | 3 | 3.89e+03 | 4 | 9 | 0 | 7.47e+05 | 0.0316 |
| SHADOW_ALWAYS_OD | 80 | 1.7e+03 | 30 | 0 | 0 | 3.68e+03 | 7.37e+05 | 3 | 3.89e+03 | 4 | 9 | 0 | 7.47e+05 | 0.0324 |
| SHADOW_EVENT_0.25 | 80 | 1.7e+03 | 30 | 0 | 8 | 1.03e+03 | 2.07e+05 | 0.841 | 1.12e+03 | 4 | 2.52 | 0 | 2.11e+05 | 0.0970 |
| SHADOW_UNC_0.25 | 80 | 1.7e+03 | 30 | 0 | 8 | 907 | 1.82e+05 | 0.739 | 994 | 4 | 2.22 | 0 | 1.85e+05 | 0.0644 |
| SHADOW_RESID_0.25 | 80 | 1.7e+03 | 30 | 0 | 560 | 1.01e+03 | 2.03e+05 | 0.825 | 1.1e+03 | 4 | 2.48 | 0 | 2.07e+05 | 0.0792 |
| SHADOW_VOC_0.25 | 80 | 1.7e+03 | 30 | 0 | 2.86e+05 | 940 | 1.88e+05 | 0.766 | 1.03e+03 | 4 | 2.3 | 0 | 4.78e+05 | 0.0627 |
| SHADOW_FIXED_0.25 | 80 | 1.7e+03 | 30 | 0 | 0 | 920 | 1.84e+05 | 0.75 | 1.01e+03 | 4 | 2.25 | 0 | 1.88e+05 | 0.0867 |

* **F-1 (nl).** cheapest conditional ROM policy within 10 % of always-on regret: None — none matches always-on quality.

* **F-2 not met.** conditional activation reduces total modeled work by more than half at matched decision quality in both environments.

## Recommendation (preregistered rule)

* B-1 not met: recommend the conventional winner in each environment (lin: ANALYTIC, nl: ROM_ALWAYS_SYNC) over the physical-style shadow.
* Activation: keep the model always on (or use the reactive rule where it suffices); conditional activation did not cut total work at matched quality in both environments.
* Interventions with unidentified actuation: use a targeted probe (E-4) or abstain; never re-identify the intervention law from passive data.
