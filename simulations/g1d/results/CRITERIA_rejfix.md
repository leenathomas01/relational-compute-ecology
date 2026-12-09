# G1D — preregistered criteria (mechanical verdicts)

## A — ground truth

* **A-1 met.** max exact error 4.61e-14; time direction α 4.8e-15 vs 1/α 1.517; unit change 3.11e-15; dimensions True; RK4 substeps 4.97e-11; exact vs RK4 1.87e-12.
* **A-2 (descriptive).** pendulum validity amplitude (median error ≤ 0.05 at τ = 20): 0.4; 0.05: 0.000, 0.1: 0.002, 0.2: 0.008, 0.4: 0.032, 0.8: 0.128, 1.2: 0.299, 2.0: 0.994
* **A-3 met.** learned held-out median error: A1_mech 0.006, A2_pendulum_small 0.010, A3_overdamped 1.154, A3_rc 1.249, A3_vdp 0.991; α̂ within 5 %: A1_mech 1.00, A2_pendulum_small 0.83, A3_overdamped 0.00

## B — what must be transferred

Median 10-step NRMSE (shared ζ unless stated; 60 pairs per condition):

| method | N=8 | N=12 | N=20 | N=40 | N=80 | N=160 | mismatch N=20 |
|---|---|---|---|---|---|---|---|
| ORACLE | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| SYSID | 1.090 | 0.890 | 0.354 | 0.048 | 0.012 | 0.008 | 0.304 |
| NT4 | 1.110 | 14.713 | 0.676 | 0.210 | 0.117 | 0.090 | 0.617 |
| LDO | 1.033 | 0.856 | 0.183 | 0.028 | 0.011 | 0.008 | 0.508 |
| PHASE | 1.007 | 0.647 | 0.326 | 0.057 | 0.031 | 0.028 | 0.268 |
| LRM | 1.105 | 0.740 | 0.181 | 0.055 | 0.048 | 0.041 | 0.590 |
| TOT | 1.012 | 0.837 | 0.346 | 0.105 | 0.093 | 0.088 | 0.585 |
| CPT | 1.002 | 0.931 | 0.717 | 0.438 | 0.441 | 0.484 | 0.648 |
| FULLFT | 1.097 | 0.887 | 0.287 | 0.054 | 0.031 | 0.028 | 0.519 |
| NORM | 0.852 | 0.818 | 0.770 | 0.733 | 0.642 | 0.571 | 0.775 |
| RAW | 2.719 | 1.866 | 1.150 | 1.095 | 0.827 | 0.707 | 1.150 |

* **B-1 not met.** Δ(LDO − SYSID) at N = 20: -0.050 [-0.136, -0.016] (n=60); SYSID median 0.354, LDO 0.183 (floor not met); Δ(LDO − NT4) -0.307 [-0.467, -0.197] (n=60); Δ(PHASE − SYSID) -0.015 [-0.029, +0.003] (n=60); Δ(LRM − SYSID) -0.117 [-0.208, -0.042] (n=60).
* **B-2 met.** LDO 0.183 vs CPT 0.717, FULLFT 0.287, TOT 0.346.
* **B-3.** N* (shared): CPT None, FULLFT 40, LDO 40, LRM 40, NORM None, NT4 80, ORACLE 8, PHASE 40, RAW None, SYSID 40, TOT None; LDO more data-efficient than SYSID: False. N* (mismatch): CPT None, FULLFT 40, LDO None, LRM None, NORM None, NT4 80, ORACLE 8, PHASE 40, RAW None, SYSID 40, TOT None.
* **B-4.** mismatch Δ(LDO − SYSID): N=20: +0.142 [+0.078, +0.282] (n=60) → negative transfer True; N=40: +0.282 [+0.200, +0.416] (n=60) → negative transfer True; N=80: +0.318 [+0.258, +0.376] (n=60) → negative transfer True.
* **B-5.** median NRMSE, coordinate types differ − match (shared, N=20): PHASE +0.142 (21/39); TOT +0.566 (21/39); LDO -0.035 (21/39); SYSID -0.030 (21/39).
* **B-6.** RAW median 1.150, Δ vs SYSID +0.824 [+0.622, +1.541] (n=60); NORM median 0.770, Δ vs SYSID +0.330 [+0.176, +0.453] (n=60).

## C — disconnect the teacher (40 pairs per condition)

* **C-1 not met.** DRIVEN (live source through the learned map) median 0.375 while connected; after disconnection the best it can do is a persistence forecast, median 1.650.
* **C-2 met.** Δ(LDO − SYSID), shared, familiar: K=0: -0.074 [-0.112, -0.021] (n=40); K=50: -0.001 [-0.002, +0.001] (n=40); K=200: -0.000 [-0.001, +0.002] (n=40); K=800: +0.000 [-0.001, +0.003] (n=40). Retained (CI < 0) at K ∈ [0].
* **C-3.** Δ(LDO − DIRECT_LDO) (same total information as samples): K=0: -0.042 [-0.080, -0.012] (n=40); K=50: -0.001 [-0.004, +0.001] (n=40); K=200: -0.000 [-0.001, +0.002] (n=40); K=800: -0.000 [-0.001, +0.003] (n=40).
* **C-5.** mismatch Δ(LDO − SYSID): K=0: +0.052 [-0.014, +0.174] (n=40); K=50: +0.256 [+0.187, +0.311] (n=40); K=200: +0.239 [+0.192, +0.309] (n=40); K=800: +0.243 [+0.196, +0.313] (n=40).

C-4 (descriptive), shared, median NRMSE:

| scenario | SYSID K=0 | LDO K=0 | LRM K=0 | TOT K=0 | CPT K=0 | NT4 K=0 | LDO K=800 | SYSID K=800 |
|---|---|---|---|---|---|---|---|---|
| familiar | 0.308 | 0.114 | 0.240 | 0.159 | 0.757 | 0.714 | 0.007 | 0.007 |
| unseen_init | 0.289 | 0.091 | 0.183 | 0.147 | 0.647 | 0.618 | 0.007 | 0.006 |
| disturbance | 0.487 | 0.123 | 0.506 | 0.202 | 0.831 | 1.212 | 0.014 | 0.008 |
| time_const | 0.420 | 0.346 | 0.434 | 0.332 | 0.767 | 0.764 | 0.298 | 0.299 |
| scale | 0.307 | 0.113 | 0.239 | 0.157 | 0.752 | 0.712 | 0.008 | 0.006 |
| intervention | 0.403 | 0.296 | 0.361 | 0.315 | 0.801 | 0.746 | 0.181 | 0.181 |
| quiet | 0.315 | 0.118 | 0.232 | 0.164 | 0.745 | 0.699 | 0.008 | 0.006 |
| drift | 0.330 | 0.189 | 0.312 | 0.199 | 0.752 | 0.677 | 0.138 | 0.136 |

## D — economics (modeled counts; shared, N = 20; medians)

| method | NRMSE | tx values | map params | cal obs | src samples | src ops | rec ops | connected |
|---|---|---|---|---|---|---|---|---|
| ORACLE | 0.000 | 0 | 0 | 20 | 0 | 0 | 0 | 0 |
| SYSID | 0.354 | 0 | 0 | 20 | 0 | 0 | 5.9e+05 | 0 |
| NT4 | 0.676 | 0 | 0 | 20 | 0 | 0 | 1.3e+03 | 0 |
| LDO | 0.183 | 1 | 3 | 20 | 0 | 0 | 3e+04 | 0 |
| PHASE | 0.326 | 3 | 4 | 20 | 0 | 0 | 4.3e+05 | 0 |
| LRM | 0.181 | 1479 | 3 | 20 | 1478 | 1.2e+04 | 4.5e+03 | 1 |
| TOT | 0.346 | 64 | 2 | 20 | 0 | 0 | 3.8e+04 | 0 |
| CPT | 0.717 | 4 | 0 | 20 | 0 | 0 | 3.2e+02 | 0 |
| FULLFT | 0.287 | 4 | 4 | 20 | 0 | 0 | 4.3e+05 | 0 |
| NORM | 0.770 | 8000 | 0 | 20 | 0 | 0 | 6.4e+04 | 0 |
| RAW | 1.150 | 8000 | 0 | 20 | 0 | 0 | 6.4e+04 | 0 |

* **D-2.** {'cal_saved_per_recipient': 0, 'break_even_R': None, 'note': 'LDO does not reach the floor with fewer samples than SYSID'}
* **D-3.** LDO at 32 bits 0.108; quantized: 4 b: LDO 0.090, CPT 0.743, FULLFT 0.199, TOT 0.913; 8 b: LDO 0.108, CPT 0.631, FULLFT 0.203, TOT 0.409; 16 b: LDO 0.108, CPT 0.631, FULLFT 0.203, TOT 0.411; smallest bit width within 0.01: 8.
* **D-4.** library LIB-K median NRMSE: shared: K=4 0.339, K=8 0.301, K=16 0.326, K=32 0.340; mismatch: K=4 0.307, K=8 0.297, K=16 0.307, K=32 0.304; LDO on the same pairs: shared 0.108, mismatch 0.487.

## E — limits of correspondence (40 pairs per scenario; median NRMSE)

| scenario | CPT | LDO | LRM | NOTIME | PHO | SYSID | TOT | LDO+REJ |
|---|---|---|---|---|---|---|---|---|
| E0_shared | 0.285 | 0.044 | 0.108 | 0.642 | 0.988 | 0.148 | 0.157 | 0.067 |
| E1_phase_amp | 0.355 | 0.042 | 0.111 | 0.643 | 1.669 | 0.083 | 0.141 | 0.063 |
| E2_abs_time | 0.339 | 0.046 | 0.114 | 0.639 | 1.405 | 0.104 | 0.139 | 0.052 |
| E3_intervention | 1.087 | 1.994 | 3.211 | 0.990 | inf | 1.949 | 1.080 | nan |
| E4_hidden_mode | 0.783 | 0.665 | 0.659 | 1.284 | 1.815 | 0.883 | 0.987 | 0.687 |
| E5_validity | 1.374 | 1.490 | 1.365 | 1.540 | 1.439 | 1.565 | 1.496 | 1.563 |
| E6_mismatch | 0.409 | 0.363 | 0.537 | 0.669 | 1.047 | 0.189 | 0.708 | 0.212 |

* **E-1 met.** E1_phase_amp (PHO) 1.669 vs SYSID 0.083; E2_abs_time (NOTIME) 0.639 vs SYSID 0.104; E3_intervention (LDO) 1.994 vs SYSID 1.949; E4_hidden_mode (LDO) 0.665 vs SYSID 0.883; E5_validity (LDO) 1.490 vs SYSID 1.565.
* **E-2 not met.** PHO in E1: median correlation 0.731, NRMSE 1.669.
* **E-3 not met.** κ = 1.0; E6: 20/26 failing LDO transfers rejected; E0: rejection rate 0.23 (40 pairs). LDO+REJ medians E0 0.067, E6 0.212.
* **E-4.** confidently wrong (failure neither rejected nor flagged online) as a fraction of failures: E3_intervention: 21/40 (REJ not applicable) → True; E4_hidden_mode: 12/34 (REJ available) → False; E5_validity: 0/39 (REJ available) → False.

## Recommendation (preregistered rule)

SYSID (conventional system identification): the relational benefit criterion B-1 is not met.
