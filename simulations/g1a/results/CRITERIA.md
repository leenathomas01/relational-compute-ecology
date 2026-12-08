# G1A criterion verdicts (computed mechanically by `scripts/criteria.py`)

Rules as in `PREREGISTRATION.md`; [interp] marks an operational choice where the wording needed one. Paired 95 % bootstrap intervals over held-out episodes/streams. Modeled counts only — no energy.

## Experiment A

**A-1 (avoidance without loss, base): {'ETD vs CSD': 'not met', 'AHR vs SRB': 'not met'}**

| pair | downstream ops reduction | Δ recall A (paired) | Δ FA/h | verdict |
| --- | --- | --- | --- | --- |
| ETD vs CSD | 33 % | 0.01 [-0.02, 0.04] | +0.0 | not met |
| AHR vs SRB | 34 % | -0.02 [-0.04, 0.01] | -1.1 | not met |

**A-2 (relocation):** ETD vs CSD: relocates cost: front-end compare+state 0 → 2.16e+05/h; AHR vs SRB: relocates cost: front-end compare+state +600 %; feature updates +10 %; temporary buffers 124 → 400 values

**A-3 (gated architectures under noise): fails in 4/6 cells** (active fraction includes slow-path block evaluations)

| condition | pair | downstream active fraction | Δ recall A | verdict |
| --- | --- | --- | --- | --- |
| hi_noise | ETD vs CSD | 1.05 | -0.05 [-0.08, -0.01] | FAILS |
| hi_noise | AHR vs SRB | 0.96 | -0.04 [-0.06, -0.01] | FAILS |
| corr_noise | ETD vs CSD | 0.82 | 0.04 [0.02, 0.06] | FAILS |
| corr_noise | AHR vs SRB | 0.48 | -0.04 [-0.07, -0.01] | holds |
| heavy_tail | ETD vs CSD | 0.95 | 0.01 [-0.02, 0.04] | FAILS |
| heavy_tail | AHR vs SRB | 0.69 | -0.03 [-0.05, -0.00] | holds |

**A-4 (changing relevance, AHR vs SRB): late_S: holds; switch_B: holds**

| condition | type | events | Δ recall (AHR − SRB) | verdict |
| --- | --- | --- | --- | --- |
| late_S | S (after the switch) | 28 | -0.11 [-0.26, 0.00] | holds |
| switch_B | B (after the switch) | 123 | -0.10 [-0.15, -0.05] | holds |

**A-5 (simple threshold + persistence vs best learned by tune objective = MLB): TPD suffices** — Δ recall A 0.01 [-0.03, 0.06]; downstream ops 4.68e+05 vs 3.85e+06 per hour

**A-6 (bounded precursor memory vs fading traces, weak_prec weak-event recall): no advantage** — SRB − TMB 0.01 [-0.01, 0.02]; SRB weak recall 0.03 [0.02, 0.05]

## Experiment B

**B-1 (1 − q^N under its assumptions): not met (3/80 cells outside)** — max |sim − analytic| = 0.0071 over 80 cells (all ≤ 0.01) [interp: SE = max(batch-means SE, binomial SE)]

Post hoc diagnostic (labelled, not a criterion): the cells outside are those where the expected number of triggering samples in the entire simulation is about 1; with a Poisson error for clustered openings (N·√λ/K) they are within:

| C | θ/σ | N | analytic | simulated | expected triggers λ | |error| / (N·√λ/K) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 5.0 | 100 | 5.73e-05 | 0.00e+00 | 0.23 | 0.5 |
| 4 | 5.0 | 30 | 6.88e-05 | 0.00e+00 | 0.92 | 1.0 |
| 4 | 5.0 | 100 | 2.29e-04 | 0.00e+00 | 0.92 | 1.0 |

**B-2 (departures): met** — correlated noise: iid formula over-predicts in 15/15 cells, Markov approximation closer in 15/15; t3: Gaussian formula under-predicts at θ/σ ≥ 2.5: True, t3-marginal formula within tolerance: True; nonstationary: mixture formula within tolerance: True, rms-σ formula outside: True

**B-3 (G1.2 operating point): met** — simulated 0.99983, analytic 0.99982

**B-4 (noise ×2 after tuning): fixed saturates: True; normalized adapts: False** — fixed transmitted fraction 0.192 → 0.999; normalized 0.180 → 0.157 with P(det) 0.37

**B-5 (savings only at P(det) ≥ 0.85): {'savings': 50, 'desensitized': 6}**

| variation | policy | transmitted fraction vs fixed | payload vs fixed | held-out P(det) | verdict |
| --- | --- | --- | --- | --- | --- |
| base | normalized | 0.180 vs 0.192 | 0.359 vs 0.384 | 0.95 | saving |
| base | send_on_delta | 0.151 vs 0.192 | 0.157 vs 0.384 | 0.95 | saving |
| base | event_window | 0.187 vs 0.192 | 0.375 vs 0.384 | 0.96 | saving |
| C1 | normalized | 0.112 vs 0.130 | 0.112 vs 0.130 | 0.91 | saving |
| C1 | persistence2 | 0.110 vs 0.130 | 0.110 vs 0.130 | 0.93 | saving |
| C1 | send_on_delta | 0.080 vs 0.130 | 0.080 vs 0.130 | 0.92 | saving |
| C1 | event_window | 0.127 vs 0.130 | 0.127 vs 0.130 | 0.94 | saving |
| C4 | normalized | 0.168 vs 0.172 | 0.672 vs 0.688 | 0.89 | saving |
| C4 | send_on_delta | 0.276 vs 0.172 | 0.310 vs 0.688 | 0.97 | saving |
| C4 | event_window | 0.168 vs 0.172 | 0.673 vs 0.688 | 0.90 | saving |
| C8 | normalized | 0.280 vs 0.281 | 2.243 vs 2.250 | 0.90 | saving |
| C8 | send_on_delta | 0.246 vs 0.281 | 0.278 vs 2.250 | 0.95 | saving |
| C8 | event_window | 0.273 vs 0.281 | 2.183 vs 2.250 | 0.91 | saving |
| snr2 | normalized | 0.779 vs 0.783 | 1.558 vs 1.565 | 0.91 | saving |
| snr2 | send_on_delta | 0.496 vs 0.783 | 0.579 vs 1.565 | 0.97 | saving |
| snr2 | event_window | 0.739 vs 0.783 | 1.479 vs 1.565 | 0.90 | saving |
| snr3 | normalized | 0.535 vs 0.543 | 1.070 vs 1.087 | 0.92 | saving |
| snr3 | send_on_delta | 0.289 vs 0.543 | 0.314 vs 1.087 | 0.96 | saving |
| snr3 | event_window | 0.516 vs 0.543 | 1.032 vs 1.087 | 0.92 | saving |
| snr6 | persistence2 | 0.053 vs 0.057 | 0.107 vs 0.115 | 0.87 | saving |
| snr6 | refractory | 0.056 vs 0.057 | 0.113 vs 0.115 | 0.91 | saving |
| snr6 | send_on_delta | 0.014 vs 0.057 | 0.015 vs 0.115 | 0.93 | saving |
| snr6 | event_window | 0.057 vs 0.057 | 0.113 vs 0.115 | 0.93 | saving |
| hold10 | normalized | 0.066 vs 0.072 | 0.131 vs 0.143 | 0.93 | saving |
| hold10 | event_window | 0.070 vs 0.072 | 0.140 vs 0.143 | 0.94 | saving |
| hold100 | normalized | 0.309 vs 0.333 | 0.617 vs 0.667 | 0.90 | saving |
| hold100 | send_on_delta | 0.153 vs 0.333 | 0.160 vs 0.667 | 0.95 | saving |
| hold100 | event_window | 0.321 vs 0.333 | 0.642 vs 0.667 | 0.92 | saving |
| corr3 | normalized | 0.259 vs 0.277 | 0.517 vs 0.553 | 0.92 | saving |
| corr3 | send_on_delta | 0.066 vs 0.277 | 0.067 vs 0.553 | 0.91 | saving |
| corr3 | event_window | 0.265 vs 0.277 | 0.530 vs 0.553 | 0.94 | saving |
| corr10 | normalized | 0.174 vs 0.190 | 0.348 vs 0.380 | 0.91 | saving |
| corr10 | send_on_delta | 0.030 vs 0.190 | 0.030 vs 0.380 | 0.91 | saving |
| corr10 | event_window | 0.178 vs 0.190 | 0.357 vs 0.380 | 0.92 | saving |
| rare | refractory | 0.032 vs 0.032 | 0.063 vs 0.065 | 0.73 | desensitized (not a saving) |
| rare | event_window | 0.032 vs 0.032 | 0.065 vs 0.065 | 0.79 | desensitized (not a saving) |
| frequent | normalized | 0.288 vs 0.345 | 0.576 vs 0.689 | 0.91 | saving |
| frequent | send_on_delta | 0.162 vs 0.345 | 0.169 vs 0.689 | 0.94 | saving |
| frequent | event_window | 0.332 vs 0.345 | 0.663 vs 0.689 | 0.94 | saving |
| bw3 | normalized_frozen | 0.060 vs 0.063 | 0.121 vs 0.126 | 0.93 | saving |
| bw3 | send_on_delta | 0.023 vs 0.063 | 0.024 vs 0.126 | 0.91 | saving |
| bw3 | event_window | 0.061 vs 0.063 | 0.121 vs 0.126 | 0.94 | saving |
| bw8 | persistence2 | 0.113 vs 0.197 | 0.226 vs 0.393 | 0.71 | desensitized (not a saving) |
| bw8 | refractory | 0.169 vs 0.197 | 0.338 vs 0.393 | 0.72 | desensitized (not a saving) |
| bw8 | send_on_delta | 0.161 vs 0.197 | 0.169 vs 0.393 | 0.99 | saving |
| bw8 | event_window | 0.183 vs 0.197 | 0.365 vs 0.393 | 0.94 | saving |
| t3 | normalized_frozen | 0.489 vs 0.514 | 0.978 vs 1.029 | 0.92 | saving |
| t3 | persistence2 | 0.142 vs 0.514 | 0.283 vs 1.029 | 0.92 | saving |
| t3 | send_on_delta | 0.117 vs 0.514 | 0.121 vs 1.029 | 0.96 | saving |
| t3 | event_window | 0.489 vs 0.514 | 0.978 vs 1.029 | 0.94 | saving |
| nonstat | send_on_delta | 0.259 vs 0.384 | 0.308 vs 0.768 | 0.96 | saving |
| nonstat | event_window | 0.381 vs 0.384 | 0.761 vs 0.768 | 0.93 | saving |
| noise_x2 | normalized | 0.157 vs 0.999 | 0.314 vs 1.997 | 0.37 | desensitized (not a saving) |
| noise_x2 | normalized_frozen | 0.171 vs 0.999 | 0.342 vs 1.997 | 0.39 | desensitized (not a saving) |
| noise_x2 | send_on_delta | 0.611 vs 0.999 | 0.754 vs 1.997 | 0.99 | saving |
| noise_x2 | event_window | 0.998 vs 0.999 | 1.996 vs 1.997 | 1.00 | saving |

**B-6 (contamination at event rate 0.03): met** — σ̂ contaminated 1.112 (P(det) 0.88), frozen 1.007 (P(det) 0.95)

## Experiment C

**C-1 (complete history unnecessary): met** — best 60-value policy event_fifo AUC 0.659 vs complete history 0.652

**C-2 (fading traces vs explicit store): different** — multi_trace − event_fifo AUC -0.037 [-0.057, -0.016]; event_fifo lag-600 coverage 0.44

**C-3 (protected rare-event memory): no detectable protection benefit** — Δ rare AUC -0.017 [-0.051, 0.019], Δ rare coverage -0.014 [-0.042, 0.000]; P3 false response protected -0.055 vs fifo -0.066

**C-4 (audit vs self-assessment): self-assessment overstates retention for 4/4 item stores**

| store | self-assessed usefulness | audited coverage | verdict |
| --- | --- | --- | --- |
| event_fifo | 0.89 | 0.48 | overstates |
| reinforced | 0.89 | 0.17 | overstates |
| protected | 0.89 | 0.47 | overstates |
| reservoir_sample | 0.94 | 0.12 | overstates |

**C-5 (unlearning a misleading cue; learned-parameter forgetting λ; default λ = 0.9999)**

| policy | acquired streams | fraction unlearned | median time to unlearn (s) |
| --- | --- | --- | --- |
| multi_trace|lam0.999 | 8/12 | 1.00 | 3203 |
| multi_trace | 11/12 | 0.91 | 4708 |
| multi_trace|lam1.0 | 8/12 | 0.75 | 4896 |
| event_fifo|lam0.999 | 9/12 | 1.00 | 2339 |
| event_fifo | 9/12 | 0.78 | 3227 |
| event_fifo|lam1.0 | 8/12 | 0.62 | 3272 |

**C-6 (quiet-gap retention, lag-30 AUC after vs before the 3000 s gap): retained for 10/10 policies**

| policy | before gap | after gap | Δ | verdict |
| --- | --- | --- | --- | --- |
| raw_buffer | 0.726 | 0.752 | +0.026 | retained |
| exp_single | 0.669 | 0.730 | +0.061 | retained |
| multi_trace | 0.727 | 0.773 | +0.045 | retained |
| event_fifo | 0.741 | 0.772 | +0.030 | retained |
| reinforced | 0.708 | 0.749 | +0.041 | retained |
| protected | 0.748 | 0.776 | +0.028 | retained |
| reservoir_sample | 0.620 | 0.636 | +0.015 | retained |
| raw_full_REF | 0.725 | 0.778 | +0.053 | retained |
| multi_trace|lam1.0 | 0.729 | 0.760 | +0.030 | retained |
| event_fifo|lam1.0 | 0.739 | 0.767 | +0.028 | retained |

## Experiment D

**D-1 (utility-sensitive recruitment vs best simple policy): utility beats the best simple policy at 0/4 prices (not met)**

| λ | best simple policy | its objective | utility objective | relative difference | verdict | utility overhead (bookkeeping ops + label messages)/item | break-even overhead price (objective units per op) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.002 | confidence | 0.6786 | 0.6839 | +0.8 % [-0.4, +1.9] | does not beat | 3.85 | – |
| 0.01 | confidence | 0.7134 | 0.7128 | -0.1 % [-0.9, +0.7] | does not beat | 3.85 | 0.00016 |
| 0.03 | never | 0.7137 | 0.7480 | +4.8 % [+4.6, +5.1] | does not beat | 3.62 | – |
| 0.1 | never | 0.7137 | 0.8397 | +17.7 % [+17.2, +18.1] | does not beat | 3.62 | – |

**D-2: error-magnitude recruitment rejected** — λ 0.002: error 0.6970 vs confidence 0.6786; λ 0.01: error 0.7903 vs confidence 0.7134; λ 0.03: error 1.0235 vs confidence 0.7605; λ 0.1: error 1.8396 vs confidence 0.9254

**D-3 (frontier dominance): 2/6 utility settings dominated by a simple policy**

**D-4 (changing usefulness): utility reduces calls by ≥ 50 % when the specialist degrades at 2/4 prices**

| λ | utility calls/item nominal → degraded | confidence calls/item nominal → degraded | utility harmful-call fraction | verdict |
| --- | --- | --- | --- | --- |
| 0.002 | 0.275 → 0.188 | 0.581 → 0.583 | 0.01 → 0.07 | not met |
| 0.01 | 0.275 → 0.188 | 0.158 → 0.158 | 0.01 → 0.07 | not met |
| 0.03 | 0.128 → 0.051 | 0.158 → 0.158 | 0.01 → 0.03 | met |
| 0.1 | 0.123 → 0.051 | 0.158 → 0.158 | 0.01 → 0.03 | met |

