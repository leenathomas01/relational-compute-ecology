# G1.2 criterion verdicts (computed mechanically by `scripts/criteria.py`)

Rules exactly as in `PREREGISTRATION.md`; [interp] marks an interpretation of a rule that was not fully explicit. Relative differences are (a − b)/b with 95 % hierarchical paired bootstrap CIs.

**Recommendation rule (§6):** A-1 not met; C-1 reproduced by conventional nonlinear features; D-3 no reservoir-specific benefit → **RECOMMEND THE SIMPLER ARCHITECTURE (fixed feedback + conventional feature bank + standard learner)**

## Experiment A (best conventional bank by validation: **trb**)

**A-1 (independent representation utility vs trb): NOT MET**

| reservoir | readout | pulse error (rel.) | shuffled false-cue (rel.) | stationary RMS (rel.) | verdict |
| --- | --- | --- | --- | --- | --- |
| nres | S1_ridge | +177% [+156%, +203%] | -24% [-26%, -23%] | +34% [+22%, +46%] | dominated |
| nres | S2_ridge | +176% [+155%, +204%] | -25% [-26%, -23%] | +31% [+11%, +52%] | dominated |
| lres | S1_ridge | +168% [+148%, +193%] | -24% [-25%, -22%] | +9% [+3%, +18%] | dominated |
| lres | S2_ridge | +157% [+138%, +181%] | -22% [-23%, -21%] | +24% [+9%, +44%] | dominated |

**A-2 (trb vs rcb, descriptive)**

| readout | trb vs rcb pulse error | verdict (trb) |
| --- | --- | --- |
| S1_ridge | -6% [-10%, -3%] | no detectable difference |
| S2_ridge | -10% [-16%, -5%] | advantage |

**A-3 (observable S2 supervision within 10 % of privileged S1, ridge): met for 6/6 representations**

| representation | S2 vs S1 pulse error | verdict |
| --- | --- | --- |
| tdl | +4% [+3%, +4%] | met |
| rcb | +5% [+4%, +6%] | met |
| efb | -5% [-6%, -5%] | met |
| trb | +1% [-1%, +3%] | met |
| lres | -3% [-7%, +0%] | met |
| nres | +1% [-3%, +5%] | met |

**A-4 (online learner within 20 % of S2 ridge and AI ≥ 0.5): met for rcb, lres, nres** [interp: met for a representation if at least one validation-selected learner satisfies both]

| representation | learner | pulse error vs S2 ridge | AI | satisfies |
| --- | --- | --- | --- | --- |
| rcb | S1_nlms | +58% [+47%, +69%] | 0.79 | no |
| rcb | S1_rls | -5% [-6%, -4%] | 0.87 | yes |
| rcb | S1_nlms_cuegate | -7% [-9%, -5%] | 0.87 | yes |
| rcb | S2_nlms | +74% [+68%, +81%] | 0.76 | no |
| rcb | S2_rls | +27% [+24%, +31%] | 0.83 | no |
| rcb | S2_nlms_cuegate | +37% [+31%, +42%] | 0.81 | no |
| rcb | S2_fx_open | +156% [+144%, +170%] | 0.65 | no |
| rcb | S2_fx_closed | +225% [+207%, +246%] | 0.56 | no |
| rcb | S2_fx_closed_cuegate | +111% [+102%, +120%] | 0.71 | no |
| lres | S1_nlms | +83% [+72%, +95%] | 0.42 | no |
| lres | S1_rls | -15% [-17%, -12%] | 0.73 | yes |
| lres | S1_nlms_cuegate | +69% [+64%, +75%] | 0.47 | no |
| lres | S2_nlms | +150% [+127%, +174%] | 0.21 | no |
| lres | S2_rls | -16% [-18%, -13%] | 0.73 | yes |
| lres | S2_nlms_cuegate | +86% [+74%, +100%] | 0.42 | no |
| lres | S2_fx_open | +94% [+86%, +102%] | 0.39 | no |
| lres | S2_fx_closed | +87% [+80%, +95%] | 0.41 | no |
| lres | S2_fx_closed_cuegate | +56% [+50%, +62%] | 0.51 | no |
| nres | S1_nlms | +38% [+28%, +48%] | 0.53 | no |
| nres | S1_rls | -3% [-7%, +1%] | 0.67 | yes |
| nres | S1_nlms_cuegate | +53% [+47%, +59%] | 0.48 | no |
| nres | S2_nlms | +98% [+84%, +113%] | 0.33 | no |
| nres | S2_rls | -1% [-4%, +3%] | 0.66 | yes |
| nres | S2_nlms_cuegate | +127% [+106%, +146%] | 0.23 | no |
| nres | S2_fx_open | +109% [+88%, +131%] | 0.29 | no |
| nres | S2_fx_closed | +70% [+63%, +78%] | 0.42 | no |
| nres | S2_fx_closed_cuegate | +58% [+46%, +70%] | 0.47 | no |

**A-5 (decomposition of the G1.1 online/offline gap, descriptive; AI on fresh held-out seeds)**

| arm | anticipation index |
| --- | --- |
| G1.1 RCE (integrated, own error, gated fx-NLMS) | 0.02 |
| separate FF branch, closed-loop error, fx (closed) | 0.42 |
| … fx (open-plant eligibility) | 0.29 |
| observable target, NLMS | 0.33 |
| observable target, RLS | 0.66 |
| observable target, ridge | 0.66 |
| privileged target, ridge | 0.66 |
| G1.1 offline reservoir FF (refit, fresh seeds) | 0.63 |
| best conventional (trb), observable, ridge | 0.88 |
| G1.1 offline RCB FF (refit, fresh seeds) | 0.86 |
| G1.1 adaptive predictive controller | 0.45 |

ORACLE (privileged S1 command) has pulse error 0 with and without cues, so its AI is undefined.

## Experiment B

**B-1 (base: some learner acquires in ≥ 75 % of streams, per representation): MET**

| rep | learner | fraction of streams acquiring |
| --- | --- | --- |
| rcb | S2_nlms | 1.00 |
| rcb | S2_rls | 1.00 |
| rcb | S2_fx_closed | 1.00 |
| nres | S2_nlms | 1.00 |
| nres | S2_rls | 1.00 |
| nres | S2_fx_closed | 1.00 |

**B-2 (fraction of streams that learned, retention r ≤ 0.75)**

| condition | rcb S2_nlms | rcb S2_rls | rcb S2_fx_closed | nres S2_nlms | nres S2_rls | nres S2_fx_closed |
| --- | --- | --- | --- | --- | --- | --- |
| base | 1.00 | 1.00 | 1.00 | 0.88 | 1.00 | 0.96 |
| delay_0.25 | 1.00 | 1.00 | 1.00 | 0.33 | 1.00 | 0.46 |
| delay_0.8 | 1.00 | 1.00 | 1.00 | 0.08 | 0.96 | 0.00 |
| delay_1.5 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| sparse_6s | 1.00 | 1.00 | 0.12 | 0.33 | 1.00 | 0.25 |
| sparse_15s | 0.25 | 0.38 | 0.00 | 0.00 | 0.38 | 0.00 |
| amp_variable | 0.88 | 0.88 | 1.00 | 0.42 | 0.75 | 0.38 |
| noisy_cue | 1.00 | 1.00 | 0.12 | 0.42 | 1.00 | 0.25 |
| incomplete_cue | 1.00 | 1.00 | 0.38 | 0.38 | 1.00 | 0.42 |
| misleading | 1.00 | 1.00 | 1.00 | 0.25 | 1.00 | 0.46 |
| quiet_gap | 1.00 | 1.00 | 1.00 | 0.62 | 1.00 | 0.58 |

Conditions where exactly one representation reaches 75 %: delay_0.25 (S2_nlms): rcb only; delay_0.25 (S2_fx_closed): rcb only; delay_0.8 (S2_nlms): rcb only; delay_0.8 (S2_fx_closed): rcb only; sparse_6s (S2_nlms): rcb only; amp_variable (S2_nlms): rcb only; amp_variable (S2_fx_closed): rcb only; noisy_cue (S2_nlms): rcb only; incomplete_cue (S2_nlms): rcb only; misleading (S2_nlms): rcb only; misleading (S2_fx_closed): rcb only; quiet_gap (S2_nlms): rcb only; quiet_gap (S2_fx_closed): rcb only

**B-3 (eligibility mismatch): sensitive in 4/8 mismatch variants**

| rep | variant | matched retention r | variant retention r | Δ | verdict |
| --- | --- | --- | --- | --- | --- |
| rcb | S2_fx_closed_tau_x0.25 | 0.58 | 0.84 | +0.25 | sensitive |
| rcb | S2_fx_closed_tau_x4 | 0.58 | 0.49 | -0.09 | insensitive |
| rcb | S2_fx_closed_D-5 | 0.58 | 0.68 | +0.09 | insensitive |
| rcb | S2_fx_closed_D+5 | 0.58 | 0.56 | -0.02 | insensitive |
| nres | S2_fx_closed_tau_x0.25 | 0.62 | 0.99 | +0.37 | sensitive |
| nres | S2_fx_closed_tau_x4 | 0.62 | 0.91 | +0.30 | sensitive |
| nres | S2_fx_closed_D-5 | 0.62 | 0.72 | +0.10 | sensitive |
| nres | S2_fx_closed_D+5 | 0.62 | 0.64 | +0.02 | insensitive |

**B-4 (unlearning after cues become misleading; only streams that learned and then acted falsely)**

| rep | learner | learned before switch | eligible | fraction unlearned |
| --- | --- | --- | --- | --- |
| nres | S2_fx_closed | 11/24 | 11 | 0.00 |
| nres | S2_nlms | 6/24 | 6 | 0.00 |
| nres | S2_nlms_mu_x0.3 | 13/24 | 13 | 0.00 |
| nres | S2_nlms_mu_x3.0 | 3/24 | 3 | 0.00 |
| nres | S2_rls | 24/24 | 24 | 0.00 |
| nres | S2_rls_lam0.99 | 24/24 | 24 | 0.08 |
| nres | S2_rls_lam0.999 | 24/24 | 24 | 0.17 |
| rcb | S2_fx_closed | 8/8 | 8 | 0.00 |
| rcb | S2_nlms | 8/8 | 8 | 0.62 |
| rcb | S2_nlms_mu_x0.3 | 8/8 | 8 | 0.25 |
| rcb | S2_nlms_mu_x3.0 | 8/8 | 8 | 0.12 |
| rcb | S2_rls | 8/8 | 8 | 0.88 |
| rcb | S2_rls_lam0.99 | 1/8 | 1 | not evaluable |
| rcb | S2_rls_lam0.999 | 8/8 | 8 | 0.75 |
| rcb | S2_rls_lam1.0 | 8/8 | 8 | 0.00 |

**B-5 (retention across an 80 s quiet gap: r after − r before ≤ 0.10, learned streams)**

| rep | learner | learned streams | Δr | verdict |
| --- | --- | --- | --- | --- |
| nres | S2_fx_closed | 14 | +0.05 | met |
| nres | S2_nlms | 15 | -0.06 | met |
| nres | S2_rls | 24 | -0.00 | met |
| rcb | S2_fx_closed | 8 | -0.01 | met |
| rcb | S2_nlms | 8 | +0.14 | not met |
| rcb | S2_rls | 8 | +0.19 | not met |

## Experiment C

**C-0 (replication of the G1.1 high-noise reservoir advantage, fresh seeds): MET**

| σ | G1.1 reservoir − G1.1 rcb, R² +0.04 s | … +0.2 s |
| --- | --- | --- |
| 0.05 | -0.01 [-0.02, 0.00] | 0.05 [0.04, 0.06] |
| 0.2 | 0.22 [0.19, 0.25] | 0.40 [0.37, 0.44] |
| 0.5 | 0.07 [0.05, 0.09] | 0.18 [0.15, 0.22] |

**C-1 (competent nonlinear conventional banks, primary regime tuned@0.05): REPRODUCED BY CONVENTIONAL NONLINEAR FEATURES**

| regime | σ | target | nres R² | best nonlinear conventional | best linear conventional | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| tuned@0.05 | 0.2 | pulse+0.04 | 0.63 | trb 0.92 | 0.42 | reproduced by conventional nonlinear |
| tuned@0.05 | 0.2 | pulse+0.2 | 0.81 | trb 0.92 | 0.42 | reproduced by conventional nonlinear |
| tuned@0.05 | 0.5 | pulse+0.04 | 0.17 | trb 0.25 | 0.10 | reproduced by conventional nonlinear |
| tuned@0.05 | 0.5 | pulse+0.2 | 0.28 | trb 0.25 | 0.10 | reproduced by conventional nonlinear |
| tuned@0.2 | 0.2 | pulse+0.04 | 0.64 | trb 0.95 | 0.42 | reproduced by conventional nonlinear |
| tuned@0.2 | 0.2 | pulse+0.2 | 0.83 | trb 0.94 | 0.42 | reproduced by conventional nonlinear |

**C-2 (factor contrasts: contributes if |Δ| ≥ 0.05 R² and CI excludes 0; capacity rows are levels, not contrasts)**

| regime | σ | contrast | factor | Δ +0.04 s | Δ +0.2 s |
| --- | --- | --- | --- | --- | --- |
| tuned@0.05 | 0.05 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.03 [0.01, 0.05] | 0.05 [0.05, 0.07] **contributes** |
| tuned@0.05 | 0.05 | nres − lres | nonlinearity (with recurrence) | 0.02 [0.02, 0.03] | 0.06 [0.05, 0.07] **contributes** |
| tuned@0.05 | 0.05 | sefb − efb | nonlinearity after filtering (conventional) | 0.00 [-0.00, 0.01] | 0.00 [0.00, 0.01] |
| tuned@0.05 | 0.05 | trb − rcb | threshold before filtering (conventional) | 0.07 [0.06, 0.08] **contributes** | 0.07 [0.06, 0.08] **contributes** |
| tuned@0.05 | 0.05 | refb − efb | rectification before filtering (conventional) | 0.03 [0.02, 0.04] | 0.05 [0.04, 0.05] |
| tuned@0.05 | 0.05 | lres − leaky_lin | recurrence (linear) | 0.07 [0.06, 0.10] **contributes** | 0.01 [0.01, 0.01] |
| tuned@0.05 | 0.05 | nres − leaky_tanh | recurrence (nonlinear) | 0.07 [0.06, 0.08] **contributes** | 0.01 [0.01, 0.02] |
| tuned@0.05 | 0.05 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.74 [0.71, 0.76] **contributes** | 0.48 [0.44, 0.53] **contributes** |
| tuned@0.05 | 0.05 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.09 [0.09, 0.10] **contributes** | 0.09 [0.09, 0.10] **contributes** |
| tuned@0.05 | 0.05 | nres_fat − nres | fatigue | -0.00 [-0.01, 0.01] | -0.00 [-0.00, 0.00] |
| tuned@0.05 | 0.05 | nres − rcb | reservoir vs linear conventional | -0.01 [-0.01, 0.00] | 0.05 [0.04, 0.06] |
| tuned@0.05 | 0.05 | nres − trb | reservoir vs thresholded conventional | -0.08 [-0.08, -0.07] **contributes** | -0.02 [-0.03, -0.02] |
| tuned@0.05 | 0.2 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.28 [0.24, 0.32] **contributes** | 0.42 [0.39, 0.47] **contributes** |
| tuned@0.05 | 0.2 | nres − lres | nonlinearity (with recurrence) | 0.23 [0.21, 0.27] **contributes** | 0.39 [0.36, 0.43] **contributes** |
| tuned@0.05 | 0.2 | sefb − efb | nonlinearity after filtering (conventional) | 0.01 [0.00, 0.01] | 0.00 [-0.00, 0.01] |
| tuned@0.05 | 0.2 | trb − rcb | threshold before filtering (conventional) | 0.49 [0.46, 0.54] **contributes** | 0.49 [0.46, 0.53] **contributes** |
| tuned@0.05 | 0.2 | refb − efb | rectification before filtering (conventional) | 0.18 [0.16, 0.19] **contributes** | 0.22 [0.20, 0.23] **contributes** |
| tuned@0.05 | 0.2 | lres − leaky_lin | recurrence (linear) | 0.04 [0.03, 0.05] | 0.01 [0.00, 0.01] |
| tuned@0.05 | 0.2 | nres − leaky_tanh | recurrence (nonlinear) | -0.00 [-0.02, 0.02] | -0.03 [-0.04, -0.01] |
| tuned@0.05 | 0.2 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.33 [0.29, 0.36] **contributes** | 0.22 [0.18, 0.26] **contributes** |
| tuned@0.05 | 0.2 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.19 [0.17, 0.20] **contributes** | 0.19 [0.18, 0.21] **contributes** |
| tuned@0.05 | 0.2 | nres_fat − nres | fatigue | -0.02 [-0.05, 0.00] | -0.01 [-0.03, 0.01] |
| tuned@0.05 | 0.2 | nres − rcb | reservoir vs linear conventional | 0.21 [0.19, 0.24] **contributes** | 0.38 [0.35, 0.42] **contributes** |
| tuned@0.05 | 0.2 | nres − trb | reservoir vs thresholded conventional | -0.28 [-0.31, -0.27] **contributes** | -0.11 [-0.13, -0.10] **contributes** |
| tuned@0.05 | 0.5 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.10 [0.08, 0.13] **contributes** | 0.19 [0.16, 0.23] **contributes** |
| tuned@0.05 | 0.5 | nres − lres | nonlinearity (with recurrence) | 0.09 [0.07, 0.11] **contributes** | 0.19 [0.16, 0.22] **contributes** |
| tuned@0.05 | 0.5 | sefb − efb | nonlinearity after filtering (conventional) | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.01] |
| tuned@0.05 | 0.5 | trb − rcb | threshold before filtering (conventional) | 0.15 [0.13, 0.17] **contributes** | 0.15 [0.13, 0.17] **contributes** |
| tuned@0.05 | 0.5 | refb − efb | rectification before filtering (conventional) | 0.06 [0.05, 0.08] **contributes** | 0.08 [0.07, 0.09] **contributes** |
| tuned@0.05 | 0.5 | lres − leaky_lin | recurrence (linear) | 0.01 [0.00, 0.01] | 0.00 [-0.00, 0.00] |
| tuned@0.05 | 0.5 | nres − leaky_tanh | recurrence (nonlinear) | -0.01 [-0.02, 0.01] | -0.00 [-0.02, 0.02] |
| tuned@0.05 | 0.5 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.07 [0.05, 0.09] **contributes** | 0.04 [0.02, 0.06] |
| tuned@0.05 | 0.5 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.06 [0.04, 0.07] **contributes** | 0.06 [0.04, 0.07] **contributes** |
| tuned@0.05 | 0.5 | nres_fat − nres | fatigue | -0.01 [-0.03, 0.01] | -0.01 [-0.03, 0.03] |
| tuned@0.05 | 0.5 | nres − rcb | reservoir vs linear conventional | 0.07 [0.05, 0.10] **contributes** | 0.18 [0.15, 0.21] **contributes** |
| tuned@0.05 | 0.5 | nres − trb | reservoir vs thresholded conventional | -0.08 [-0.10, -0.06] **contributes** | 0.03 [0.01, 0.05] |
| tuned@0.2 | 0.2 | leaky_tanh − leaky_lin | nonlinearity (no recurrence) | 0.27 [0.23, 0.31] **contributes** | 0.42 [0.39, 0.47] **contributes** |
| tuned@0.2 | 0.2 | nres − lres | nonlinearity (with recurrence) | 0.24 [0.21, 0.28] **contributes** | 0.41 [0.38, 0.45] **contributes** |
| tuned@0.2 | 0.2 | sefb − efb | nonlinearity after filtering (conventional) | -0.01 [-0.01, -0.00] | -0.00 [-0.00, 0.00] |
| tuned@0.2 | 0.2 | trb − rcb | threshold before filtering (conventional) | 0.52 [0.49, 0.57] **contributes** | 0.52 [0.49, 0.57] **contributes** |
| tuned@0.2 | 0.2 | refb − efb | rectification before filtering (conventional) | 0.21 [0.20, 0.22] **contributes** | 0.22 [0.21, 0.23] **contributes** |
| tuned@0.2 | 0.2 | lres − leaky_lin | recurrence (linear) | 0.03 [0.02, 0.05] | 0.01 [0.00, 0.01] |
| tuned@0.2 | 0.2 | nres − leaky_tanh | recurrence (nonlinear) | 0.01 [-0.01, 0.03] | -0.01 [-0.02, 0.00] |
| tuned@0.2 | 0.2 | leaky_lin − leaky_lin_1tau | temporal diversity | 0.34 [0.30, 0.37] **contributes** | 0.22 [0.18, 0.26] **contributes** |
| tuned@0.2 | 0.2 | rcb − tdl | smoothing (bump vs single-tap delay features) | 0.19 [0.17, 0.20] **contributes** | 0.19 [0.18, 0.21] **contributes** |
| tuned@0.2 | 0.2 | nres_fat − nres | fatigue | -0.03 [-0.05, -0.01] | -0.03 [-0.05, -0.01] |
| tuned@0.2 | 0.2 | nres − rcb | reservoir vs linear conventional | 0.22 [0.19, 0.25] **contributes** | 0.40 [0.37, 0.44] **contributes** |
| tuned@0.2 | 0.2 | nres − trb | reservoir vs thresholded conventional | -0.30 [-0.32, -0.29] **contributes** | -0.12 [-0.14, -0.11] **contributes** |
| capacity@0.2 | 0.2 | rcb with 20 features | capacity | 0.42 [0.38, 0.45] | 0.42 [0.38, 0.45] |
| capacity@0.2 | 0.2 | nres with 20 features | capacity | 0.36 [0.32, 0.40] | 0.50 [0.46, 0.55] |
| capacity@0.2 | 0.2 | rcb with 60 features | capacity | 0.42 [0.38, 0.45] | 0.42 [0.38, 0.45] |
| capacity@0.2 | 0.2 | nres with 60 features | capacity | 0.63 [0.61, 0.65] | 0.81 [0.79, 0.82] |
| capacity@0.2 | 0.2 | rcb with 120 features | capacity | 0.42 [0.38, 0.45] | 0.42 [0.38, 0.45] |
| capacity@0.2 | 0.2 | nres with 120 features | capacity | 0.65 [0.63, 0.66] | 0.83 [0.81, 0.85] |

**C-3 (audit of G1.1 max_abs_x): G1.1 logged final-state values; trajectory maximum up to 0.50**

| configuration | regime | logged (final state) | trajectory max | 99th pct | 99.9th pct |
| --- | --- | --- | --- | --- | --- |
| fast_only | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| fast_only | retuned | 0.281 | 0.477 | 0.350 | 0.448 |
| direct_all | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| direct_all | retuned | 0.286 | 0.477 | 0.350 | 0.448 |
| fixed_bypass | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| fixed_bypass | retuned | 0.284 | 0.477 | 0.350 | 0.448 |
| adaptive_bypass | G1_params | 0.269 | 0.496 | 0.348 | 0.468 |
| adaptive_bypass | retuned | 0.281 | 0.477 | 0.350 | 0.448 |

## Experiment D

**D-1 (sparse policy within 10 % of continuous sparse coupling, ≤ 30 % communication): sufficient in 2/12 policy × condition cells**

| condition | policy | pulse error vs continuous_sparse | comm-event fraction | verdict |
| --- | --- | --- | --- | --- |
| unit_cue_s0.05 | threshold_sparse | +10% [+4%, +16%] | 0.087 | not sufficient |
| unit_cue_s0.05 | sod_sparse | +81% [+34%, +131%] | 0.024 | not sufficient |
| unit_cue_s0.05 | surprise_sparse | +10% [+4%, +16%] | 0.088 | not sufficient |
| weak_cue_s0.05 | threshold_sparse | -0% [-5%, +4%] | 0.076 | sufficient |
| weak_cue_s0.05 | sod_sparse | +7% [+3%, +12%] | 0.023 | not sufficient |
| weak_cue_s0.05 | surprise_sparse | -4% [-8%, +0%] | 0.081 | sufficient |
| unit_cue_s0.2 | threshold_sparse | +0% [-5%, +6%] | 0.999 | not sufficient |
| unit_cue_s0.2 | sod_sparse | +14% [+7%, +22%] | 0.499 | not sufficient |
| unit_cue_s0.2 | surprise_sparse | +0% [-5%, +6%] | 1.000 | not sufficient |
| weak_cue_s0.2 | threshold_sparse | +0% [-2%, +2%] | 0.999 | not sufficient |
| weak_cue_s0.2 | sod_sparse | +5% [+3%, +8%] | 0.498 | not sufficient |
| weak_cue_s0.2 | surprise_sparse | -0% [-2%, +2%] | 1.000 | not sufficient |

**D-2 (surprise predictor vs simple threshold detector): NOT JUSTIFIED**

| condition | surprise vs threshold pulse error | fewer missed weak cues | verdict |
| --- | --- | --- | --- |
| weak_cue_s0.05 | -4% [-8%, +1%] | +0.076 | not justified |
| weak_cue_s0.2 | -0% [-2%, +2%] | +0.000 | not justified |

**D-3 (reservoir coupling vs event-triggered conventional bank): NO RESERVOIR-SPECIFIC BENEFIT**

| condition | comparison (reservoir vs conventional) | relative pulse error | verdict |
| --- | --- | --- | --- |
| unit_cue_s0.05 | threshold_sparse vs rcb_threshold | +154% [+139%, +172%] | conventional better |
| unit_cue_s0.05 | sod_sparse vs rcb_sod | +137% [+75%, +201%] | conventional better |
| unit_cue_s0.05 | continuous_direct vs rcb_continuous | +181% [+166%, +197%] | conventional better |
| weak_cue_s0.05 | threshold_sparse vs rcb_threshold | +24% [+17%, +32%] | conventional better |
| weak_cue_s0.05 | sod_sparse vs rcb_sod | +11% [+5%, +16%] | conventional better |
| weak_cue_s0.05 | continuous_direct vs rcb_continuous | +31% [+25%, +39%] | conventional better |
| unit_cue_s0.2 | threshold_sparse vs rcb_threshold | +14% [+9%, +17%] | conventional better |
| unit_cue_s0.2 | sod_sparse vs rcb_sod | +11% [+5%, +16%] | conventional better |
| unit_cue_s0.2 | continuous_direct vs rcb_continuous | +15% [+9%, +20%] | conventional better |
| weak_cue_s0.2 | threshold_sparse vs rcb_threshold | +5% [+3%, +6%] | no detectable difference |
| weak_cue_s0.2 | sod_sparse vs rcb_sod | +4% [+1%, +6%] | no detectable difference |
| weak_cue_s0.2 | continuous_direct vs rcb_continuous | +6% [+4%, +8%] | no detectable difference |
