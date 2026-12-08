# G1B criterion verdicts (computed mechanically by `scripts/criteria.py`)

Rules as in `PREREGISTRATION.md`; [interp] marks an operational choice. 95 % bootstrap intervals over held-out deployments (paired where architectures share deployments). Modeled counts only — no energy.

## Experiment A — information map (N = 32 unless stated)

**A-1 (observability)** — bound = analytical P_D (optimistic); recall at tune thresholds, observed events.

| type | events | bound P_D | REF_S | REF_L | LOCAL0 | best deployable | observable |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L | 706 | 1.00 | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | CC 1.00 [1.00, 1.00] | yes |
| CN | 698 | 0.92 | 0.62 [0.59, 0.65] | 0.62 [0.59, 0.65] | 0.00 [0.00, 0.00] | CC 0.62 [0.59, 0.65] | yes |
| CF | 1062 | 0.82 | 0.70 [0.68, 0.73] | 0.69 [0.67, 0.71] | 0.00 [0.00, 0.00] | CC 0.69 [0.67, 0.71] | yes |
| P | 358 | 1.00 | 0.65 [0.60, 0.70] | 0.65 [0.60, 0.70] | 0.00 [0.00, 0.00] | CC 0.65 [0.60, 0.70] | yes |
| W | 117 | 1.00 | 0.84 [0.77, 0.89] | 0.84 [0.77, 0.89] | 0.46 [0.37, 0.56] | HIER 0.88 [0.84, 0.92] | yes |
| X | 2232 | 0.87 | 0.51 [0.49, 0.53] | 0.50 [0.47, 0.52] | 0.12 [0.10, 0.14] | CC 0.50 [0.47, 0.52] | yes |


X precision ceiling from indistinguishable decoys: 0.952.


**A-2 (bottleneck map)**

| type | processing gap (bound − REF_S) | experience gap (REF_S − REF_L) | needs combination (REF_L − LOCAL0) | deployable gap (REF_L − best) | classification |
| --- | --- | --- | --- | --- | --- |
| L | -0.00 | 0.00 [0.00, 0.00] | +0.00 | 0.00 [0.00, 0.00] (CC) | none |
| CN | +0.30 | 0.00 [0.00, 0.00] | +0.62 | 0.00 [0.00, 0.00] (CC) | transformation-limited, needs combination |
| CF | +0.12 | 0.01 [0.00, 0.03] | +0.69 | 0.00 [0.00, 0.00] (CC) | needs combination |
| P | +0.35 | 0.00 [0.00, 0.00] | +0.65 | 0.00 [0.00, 0.01] (CC) | transformation-limited, needs combination |
| W | +0.16 | 0.00 [0.00, 0.00] | +0.38 | -0.04 [-0.10, 0.01] (HIER) | needs combination |
| X | +0.36 | 0.01 [0.01, 0.02] | +0.38 | 0.00 [0.00, 0.00] (CC) | transformation-limited, needs combination |


**A-3 (access vs processing)** — accessible fraction / recall given access, per type.

| arch | L | CN | CF | P | W | X |
| --- | --- | --- | --- | --- | --- | --- |
| CC | 1.00 / 1.00 | 0.99 / 0.62 | 0.98 / 0.71 | 0.99 / 0.65 | 1.00 / 0.83 | 0.95 / 0.52 |
| CET | 1.00 / 1.00 | 0.82 / 0.72 | 0.74 / 0.93 | 0.73 / 0.83 | 1.00 / 0.80 | 0.95 / 0.52 |
| FLN | 1.00 / 1.00 | 0.92 / 0.62 | 0.00 / 0.00 | 0.82 / 0.77 | 0.98 / 0.77 | 0.00 / 0.00 |
| DMP | 1.00 / 1.00 | 0.92 / 0.62 | 0.39 / 0.95 | 0.82 / 0.77 | 1.00 / 0.80 | 0.58 / 0.60 |
| HIER | 1.00 / 1.00 | 0.64 / 0.53 | 0.33 / 1.00 | 0.46 / 1.00 | 1.00 / 0.88 | 0.68 / 0.59 |
| CDIR | 1.00 / 1.00 | 0.92 / 0.62 | 0.94 / 0.71 | 0.82 / 0.77 | 0.98 / 0.77 | 0.92 / 0.51 |
| ADAPT | 1.00 / 1.00 | 0.92 / 0.62 | 0.66 / 0.79 | 0.82 / 0.77 | 0.98 / 0.77 | 0.37 / 0.56 |


## Experiment B — coordination architectures (N = 32, held-out, tune thresholds)

Evaluable types: L, CN, CF, P, W, X. Macro recall over these; CIs over 12 deployments.


| arch | macro recall | matched-FA macro | floor | tx / block | values / block | metadata share | tx / correct detection | setup tx / deployment-episode |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CC | 0.71 [0.70, 0.73] | 0.72 [0.70, 0.73] | yes | 31.00 | 236.3 | 0.70 | 674 | 0 |
| CET | 0.71 [0.69, 0.72] | 0.71 [0.69, 0.72] | yes | 5.98 | 29.9 | 0.80 | 131 | 0 |
| FLN | 0.50 [0.48, 0.52] | 0.50 [0.49, 0.52] | yes | 2.41 | 9.9 | 0.74 | 120 | 0 |
| DMP | 0.63 [0.60, 0.65] | 0.63 [0.61, 0.66] | yes | 31.03 | 186.2 | 0.83 | 853 | 0 |
| HIER | 0.58 [0.57, 0.59] | 0.56 [0.55, 0.57] | yes | 3.70 | 18.6 | 0.79 | 107 | 0 |
| CDIR | 0.69 [0.67, 0.71] | 0.68 [0.66, 0.70] | yes | 2.77 | 11.8 | 0.75 | 62 | 34186 |
| ADAPT | 0.63 [0.61, 0.65] | 0.63 [0.61, 0.65] | yes | 4.68 | 22.8 | 0.78 | 134 | 38925 |
| REF_S | 0.72 [0.70, 0.74] | 0.72 [0.71, 0.74] | yes | 0.00 | 0.0 | 0.00 | 0 | 0 |
| REF_L | 0.72 [0.70, 0.73] | 0.72 [0.70, 0.73] | yes | 0.00 | 0.0 | 0.00 | 0 | 0 |
| LOCAL0 | 0.26 [0.25, 0.28] | 0.26 [0.25, 0.28] | no | 0.05 | 0.3 | 0.67 | 4 | 0 |


Per-type recall (false alarms per node per 10⁵ blocks), and mean latency (arrival − onset, blocks):


| arch | L | CN | CF | P | W | X | latency |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CC | 1.00 (9) | 0.62 (9) | 0.69 (11) | 0.65 (8) | 0.83 (8) | 0.50 (12) | 6.1 |
| CET | 1.00 (9) | 0.60 (10) | 0.69 (11) | 0.65 (8) | 0.80 (9) | 0.50 (12) | 6.3 |
| FLN | 1.00 (9) | 0.58 (9) | 0.00 (0) | 0.65 (8) | 0.77 (10) | 0.00 (16) | 6.8 |
| DMP | 1.00 (9) | 0.58 (9) | 0.37 (15) | 0.65 (8) | 0.80 (9) | 0.35 (11) | 6.4 |
| HIER | 1.00 (9) | 0.35 (3) | 0.33 (3) | 0.51 (6) | 0.88 (15) | 0.40 (12) | 7.6 |
| CDIR | 1.00 (9) | 0.58 (9) | 0.66 (15) | 0.65 (8) | 0.77 (10) | 0.47 (12) | 7.1 |
| ADAPT | 1.00 (9) | 0.58 (9) | 0.53 (11) | 0.65 (8) | 0.77 (10) | 0.23 (9) | 7.2 |
| REF_S | 1.00 (9) | 0.62 (9) | 0.70 (11) | 0.65 (8) | 0.84 (8) | 0.51 (12) | 5.7 |
| REF_L | 1.00 (9) | 0.62 (9) | 0.69 (11) | 0.65 (8) | 0.84 (8) | 0.50 (12) | 5.7 |
| LOCAL0 | 1.00 (9) | 0.00 (0) | 0.00 (0) | 0.00 (0) | 0.46 (10) | 0.12 (11) | 5.6 |


**B-1 / B-2 (ADAPT vs each alternative)** — 'beats' rule as preregistered.


| vs | Δ macro (ADAPT − Y) | tx ratio ADAPT/Y | Y meets floor | ADAPT beats Y |
| --- | --- | --- | --- | --- |
| FLN | 0.13 [0.12, 0.13] | 1.95 | True | False |
| DMP | 0.00 [-0.02, 0.02] | 0.15 | True | True |
| HIER | 0.05 [0.03, 0.07] | 1.27 | True | False |
| CET | -0.08 [-0.10, -0.07] | 0.78 | True | False |
| CC | -0.09 [-0.10, -0.08] | 0.15 | True | False |
| CDIR | -0.06 [-0.07, -0.05] | 1.69 | True | False |


**B-1: not met**; **B-2 (local adaptation needed, i.e. ADAPT beats CDIR): not met**


**B-3 (recommendation): CDIR** (candidates within 0.03 of the best macro recall that meet the floor: CC, CET, CDIR)


**B-4 (coordination-limited types)** — recall and difference to REF_L.


| type | arch | recall | Δ vs REF_L |
| --- | --- | --- | --- |
| CF | CC | 0.69 [0.67, 0.71] | 0.00 [0.00, 0.00] |
| CF | CET | 0.69 [0.67, 0.71] | 0.00 [0.00, 0.00] |
| CF | FLN | 0.00 [0.00, 0.00] | -0.69 [-0.71, -0.67] |
| CF | DMP | 0.37 [0.28, 0.47] | -0.32 [-0.41, -0.23] |
| CF | HIER | 0.33 [0.30, 0.37] | -0.36 [-0.38, -0.34] |
| CF | CDIR | 0.66 [0.64, 0.68] | -0.03 [-0.04, -0.02] |
| CF | ADAPT | 0.53 [0.48, 0.58] | -0.16 [-0.22, -0.11] |
| X | CC | 0.50 [0.47, 0.52] | 0.00 [0.00, 0.00] |
| X | CET | 0.50 [0.47, 0.52] | 0.00 [0.00, 0.00] |
| X | FLN | 0.00 [0.00, 0.01] | -0.49 [-0.52, -0.47] |
| X | DMP | 0.35 [0.31, 0.40] | -0.14 [-0.18, -0.10] |
| X | HIER | 0.40 [0.38, 0.42] | -0.10 [-0.11, -0.08] |
| X | CDIR | 0.47 [0.45, 0.49] | -0.02 [-0.04, -0.01] |
| X | ADAPT | 0.23 [0.20, 0.26] | -0.27 [-0.30, -0.23] |


**All sizes** (tune thresholds; tx = all transmissions incl. adaptation and alarms).


| N | arch | evaluable | macro recall | tx / block | tx / node-block | tx / event | tx / correct detection |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | CC | L,CN,CF,P,X | 0.67 [0.64, 0.70] | 7.00 | 0.875 | 382.7 | 674.7 |
| 8 | CET | L,CN,CF,P,X | 0.64 [0.61, 0.67] | 0.70 | 0.088 | 38.5 | 70.0 |
| 8 | FLN | L,CN,CF,P,X | 0.55 [0.52, 0.58] | 0.59 | 0.074 | 32.2 | 81.2 |
| 8 | DMP | L,CN,CF,P,X | 0.65 [0.62, 0.68] | 4.18 | 0.522 | 228.3 | 421.0 |
| 8 | HIER | L,CN,CF,P,X | 0.56 [0.54, 0.58] | 0.67 | 0.083 | 36.4 | 79.8 |
| 8 | CDIR | L,CN,CF,P,X | 0.67 [0.63, 0.70] | 0.63 | 0.078 | 34.2 | 61.1 |
| 8 | ADAPT | L,CN,CF,P,X | 0.64 [0.62, 0.67] | 0.82 | 0.102 | 44.8 | 91.8 |
| 8 | REF_L | L,CN,CF,P,X | 0.67 [0.64, 0.70] | 0.00 | 0.000 | 0.0 | 0.0 |
| 8 | LOCAL0 | L,CN,CF,P,X | 0.23 [0.22, 0.23] | 0.01 | 0.001 | 0.4 | 2.1 |
| 16 | CC | L,CN,CF,P,W,X | 0.70 [0.68, 0.72] | 15.00 | 0.938 | 409.2 | 675.4 |
| 16 | CET | L,CN,CF,P,W,X | 0.69 [0.66, 0.71] | 2.03 | 0.127 | 55.4 | 92.8 |
| 16 | FLN | L,CN,CF,P,W,X | 0.53 [0.50, 0.56] | 1.19 | 0.074 | 32.4 | 104.7 |
| 16 | DMP | L,CN,CF,P,W,X | 0.67 [0.63, 0.71] | 12.66 | 0.791 | 345.5 | 611.9 |
| 16 | HIER | L,CN,CF,P,W,X | 0.57 [0.55, 0.59] | 1.57 | 0.098 | 42.9 | 92.9 |
| 16 | CDIR | L,CN,CF,P,W,X | 0.69 [0.66, 0.71] | 1.31 | 0.082 | 35.7 | 60.8 |
| 16 | ADAPT | L,CN,CF,P,W,X | 0.66 [0.63, 0.69] | 1.95 | 0.122 | 53.2 | 100.7 |
| 16 | REF_L | L,CN,CF,P,W,X | 0.70 [0.68, 0.72] | 0.00 | 0.000 | 0.0 | 0.0 |
| 16 | LOCAL0 | L,CN,CF,P,W,X | 0.23 [0.22, 0.25] | 0.02 | 0.001 | 0.4 | 2.6 |
| 32 | CC | L,CN,CF,P,W,X | 0.71 [0.70, 0.73] | 31.00 | 0.969 | 431.5 | 673.9 |
| 32 | CET | L,CN,CF,P,W,X | 0.71 [0.69, 0.72] | 5.98 | 0.187 | 83.2 | 130.5 |
| 32 | FLN | L,CN,CF,P,W,X | 0.50 [0.48, 0.52] | 2.41 | 0.075 | 33.5 | 119.9 |
| 32 | DMP | L,CN,CF,P,W,X | 0.63 [0.60, 0.65] | 31.03 | 0.970 | 431.9 | 853.3 |
| 32 | HIER | L,CN,CF,P,W,X | 0.58 [0.57, 0.59] | 3.70 | 0.115 | 51.4 | 106.8 |
| 32 | CDIR | L,CN,CF,P,W,X | 0.69 [0.67, 0.71] | 2.77 | 0.087 | 38.5 | 62.4 |
| 32 | ADAPT | L,CN,CF,P,W,X | 0.63 [0.61, 0.65] | 4.68 | 0.146 | 65.2 | 134.2 |
| 32 | REF_L | L,CN,CF,P,W,X | 0.72 [0.70, 0.73] | 0.00 | 0.000 | 0.0 | 0.0 |
| 32 | LOCAL0 | L,CN,CF,P,W,X | 0.26 [0.25, 0.28] | 0.05 | 0.002 | 0.8 | 3.8 |
| 64 | CC | L,CN,CF,P,W,X | 0.67 [0.66, 0.69] | 63.00 | 0.984 | 443.2 | 736.5 |
| 64 | CET | L,CN,CF,P,W,X | 0.67 [0.65, 0.68] | 16.56 | 0.259 | 116.5 | 194.5 |
| 64 | FLN | L,CN,CF,P,W,X | 0.47 [0.45, 0.48] | 4.93 | 0.077 | 34.6 | 132.6 |
| 64 | DMP | L,CN,CF,P,W,X | 0.56 [0.54, 0.58] | 72.05 | 1.126 | 506.9 | 1164.5 |
| 64 | HIER | L,CN,CF,P,W,X | 0.53 [0.52, 0.55] | 8.57 | 0.134 | 60.3 | 137.0 |
| 64 | CDIR | L,CN,CF,P,W,X | 0.63 [0.62, 0.65] | 5.90 | 0.092 | 41.5 | 74.2 |
| 64 | ADAPT | L,CN,CF,P,W,X | 0.58 [0.57, 0.60] | 10.89 | 0.170 | 76.6 | 165.4 |
| 64 | REF_L | L,CN,CF,P,W,X | 0.68 [0.66, 0.69] | 0.00 | 0.000 | 0.0 | 0.0 |
| 64 | LOCAL0 | L,CN,CF,P,W,X | 0.25 [0.24, 0.26] | 0.15 | 0.002 | 1.1 | 5.7 |


## Experiment C — specialization, causal contribution, reorganization (N = 32)

**C-1 roles** — history share = within-node across-history variance / total; R² of node-mean roles on fixed properties.


| arch | role | mean per node | history share | R² all | R² sensor access | R² position |
| --- | --- | --- | --- | --- | --- | --- |
| ADAPT | prov_pair | 0.30 | 0.49 | 0.48 | 0.48 | 0.02 |
| ADAPT | hold_pair | 0.30 | 0.50 | 0.49 | 0.48 | 0.02 |
| ADAPT | prov_ctx | 0.21 | 0.26 | 0.90 | 0.90 | 0.00 |
| ADAPT | hold_ctx | 0.21 | 0.51 | 0.51 | 0.50 | 0.01 |
| CDIR | prov_pair | 0.49 | 0.03 | 0.99 | 0.99 | 0.03 |
| CDIR | hold_pair | 0.49 | 0.03 | 0.99 | 0.99 | 0.03 |
| CDIR | prov_ctx | 0.53 | 0.01 | 0.99 | 0.99 | 0.01 |
| CDIR | hold_ctx | 0.53 | 0.13 | 0.92 | 0.92 | 0.01 |


Link alignment with the hidden structure after development (all deployments):


| arch | history | pair links | context links |
| --- | --- | --- | --- |
| ADAPT | 0 | 60/81 correct of 128 true | 42/52 correct of 128 members |
| ADAPT | 1 | 63/79 correct of 128 true | 42/48 correct of 128 members |
| ADAPT | 2 | 66/73 correct of 128 true | 51/65 correct of 128 members |
| CDIR | 0 | 124/124 correct of 128 true | 124/136 correct of 128 members |
| CDIR | 1 | 126/126 correct of 128 true | 125/138 correct of 128 members |
| CDIR | 2 | 126/126 correct of 128 true | 125/133 correct of 128 members |


**C-2 (structure swap)** — Spearman ρ of provider roles after re-drawing the hidden structure on the same network.


| arch | pairs: ρ swapped | pairs: ρ original | context: ρ swapped | context: ρ original |
| --- | --- | --- | --- | --- |
| ADAPT | 0.56 | 0.01 | 0.83 | -0.08 |
| CDIR | 1.00 | 0.09 | 1.00 | -0.04 |


**C-2: roles follow sensor access: True**


**C-3 (causal contribution)** — detections lost (events not involving the ablated node as a sensor) per single-node ablation.


| arch | median node | mean node | max node | mean CF + X loss |
| --- | --- | --- | --- | --- |
| ADAPT | 2.0 | 3.60 | 45 | 0.78 |
| CDIR | 2.0 | 4.90 | 64 | 2.09 |
| CET | 2.0 | 5.08 | 62 | 2.11 |
| FLN | 2.0 | 2.85 | 19 | 0.03 |


Top-3 ADAPT providers: mean loss 3.33 vs median node 2.00 → dominant: False [interp: with a zero median, dominant if the top-3 mean loss ≥ 1 event]


**C-4 (removal of 3 nodes at T/3)** — CF + X recall of observed events before ([0, T/3)) and late after ([2T/3, T)).


| removed | arch | recall before | recall late after | late / before | ADAPT links formed after removal |
| --- | --- | --- | --- | --- | --- |
| providers | ADAPT | 0.33 | 0.29 | 0.88 [0.53, 1.26] | 2.6 |
| providers | CDIR | 0.57 | 0.51 | 0.89 [0.67, 1.10] |  |
| providers | CET | 0.60 | 0.49 | 0.83 [0.60, 1.02] |  |
| providers | FLN | 0.01 | 0.00 | 0.84 [0.00, 8928571.43] |  |
| relays | ADAPT | 0.33 | 0.27 | 0.81 [0.45, 1.32] | 3.6 |
| relays | CDIR | 0.57 | 0.45 | 0.79 [0.57, 1.03] |  |
| relays | CET | 0.60 | 0.44 | 0.74 [0.54, 0.95] |  |
| relays | FLN | 0.01 | 0.00 | 0.73 [0.00, 7633587.79] |  |
| random | ADAPT | 0.33 | 0.29 | 0.87 [0.58, 1.21] | 2.8 |
| random | CDIR | 0.57 | 0.48 | 0.84 [0.64, 1.04] |  |
| random | CET | 0.60 | 0.48 | 0.81 [0.61, 1.01] |  |
| random | FLN | 0.01 | 0.00 | 0.71 [0.00, 8130081.30] |  |


**C-4: ADAPT reorganizes (ratio ≥ 0.8 and ≥ CDIR + 0.05 for relays and random): False**


**C-1: learned specialization: False** (requires history share ≥ 0.25 and 1 − R² ≥ 0.5 for some role, and C-3 dominance)


**C-5 (selectivity)** — 1 − normalized entropy of each node's true-alarm types (mean over nodes), and true alarms by type.


| arch | selectivity | true alarms by type (ablation base runs) |
| --- | --- | --- |
| ADAPT | 0.56 | L:125 CN:137 CF:108 P:70 W:72 X:66 |
| CDIR | 0.50 | L:125 CN:137 CF:185 P:70 W:72 X:148 |
| CET | 0.52 | L:125 CN:144 CF:107 P:70 W:116 X:160 |
| FLN | 0.64 | L:125 CN:137 CF:0 P:70 W:72 X:2 |


## Experiment D — recruitment versus observation

**D-1 (forced actions, decision loss only, pure-class streams)**


| class | none | wait | request | recruit | escalate |
| --- | --- | --- | --- | --- | --- |
| T | 1.37 | 1.39 | 1.38 | 0.91 | 1.10 |
| O | 1.46 | 1.46 | 0.45 | 1.46 | 1.46 |
| W | 1.16 | 0.52 | 1.16 | 1.16 | 1.16 |
| E | 1.39 | 1.40 | 1.40 | 1.29 | 1.10 |
| N | 1.50 | 1.50 | 1.50 | 1.50 | 1.50 |


D-1 checks: {'O': True, 'T': True, 'W': True, 'E': True, 'N': True} → **met** (verifies the construction)


**Mixed stream (held-out, 16 streams)** — objective = loss + λ·resources + delay price; privileged rows labelled.


| λ | policy | objective | resources / item | abstain rate | action rates (w r r e) |
| --- | --- | --- | --- | --- | --- |
| 0.02 | counterfactual | 1.038 [1.030, 1.046] |  |  | bound |
| 0.02 | oracle_class | 1.373 [1.364, 1.381] | 1.19 | 0.71 | w0.17 r0.20 r0.20 e0.00 |
| 0.02 | none | 1.477 [1.468, 1.486] | 0.00 | 0.86 | w0.00 r0.00 r0.00 e0.00 |
| 0.02 | band_recruit | 1.526 [1.515, 1.536] | 3.55 | 0.82 | w0.00 r0.00 r0.89 e0.00 |
| 0.02 | always_recruit | 1.533 [1.522, 1.543] | 4.00 | 0.83 | w0.00 r0.00 r1.00 e0.00 |
| 0.02 | band_request | 1.582 [1.566, 1.597] | 1.78 | 0.66 | w0.00 r0.89 r0.00 e0.00 |
| 0.02 | always_request | 1.591 [1.575, 1.605] | 2.00 | 0.67 | w0.00 r1.00 r0.00 e0.00 |
| 0.02 | learned | 1.654 [1.648, 1.661] | 1.39 | 0.81 | w0.05 r0.12 r0.18 e0.04 |
| 0.02 | band_wait | 1.843 [1.831, 1.854] | 0.00 | 0.77 | w0.89 r0.00 r0.00 e0.00 |
| 0.02 | always_wait | 1.875 [1.866, 1.883] | 0.00 | 0.79 | w1.00 r0.00 r0.00 e0.00 |
| 0.02 | band_escalate | 1.879 [1.865, 1.892] | 8.89 | 0.78 | w0.00 r0.00 r0.00 e0.89 |
| 0.02 | always_escalate | 1.931 [1.918, 1.942] | 10.00 | 0.80 | w0.00 r0.00 r0.00 e1.00 |
| 0.02 | cascade | 2.190 [2.170, 2.208] | 8.96 | 0.42 | w0.89 r0.79 r0.59 e0.50 |
| 0.1 | counterfactual | 1.106 [1.098, 1.114] |  |  | bound |
| 0.1 | oracle_class | 1.425 [1.416, 1.433] | 0.39 | 0.74 | w0.17 r0.20 r0.00 e0.00 |
| 0.1 | none | 1.477 [1.468, 1.486] | 0.00 | 0.86 | w0.00 r0.00 r0.00 e0.00 |
| 0.1 | band_request | 1.724 [1.708, 1.739] | 1.78 | 0.66 | w0.00 r0.89 r0.00 e0.00 |
| 0.1 | always_request | 1.751 [1.735, 1.765] | 2.00 | 0.67 | w0.00 r1.00 r0.00 e0.00 |
| 0.1 | band_recruit | 1.811 [1.800, 1.821] | 3.55 | 0.82 | w0.00 r0.00 r0.89 e0.00 |
| 0.1 | band_wait | 1.843 [1.831, 1.854] | 0.00 | 0.77 | w0.89 r0.00 r0.00 e0.00 |
| 0.1 | always_recruit | 1.853 [1.842, 1.863] | 4.00 | 0.83 | w0.00 r0.00 r1.00 e0.00 |
| 0.1 | always_wait | 1.875 [1.866, 1.883] | 0.00 | 0.79 | w1.00 r0.00 r0.00 e0.00 |
| 0.1 | learned | 2.230 [2.216, 2.246] | 0.72 | 0.84 | w0.06 r0.08 r0.08 e0.02 |
| 0.1 | band_escalate | 2.590 [2.575, 2.604] | 8.89 | 0.78 | w0.00 r0.00 r0.00 e0.89 |
| 0.1 | always_escalate | 2.731 [2.718, 2.742] | 10.00 | 0.80 | w0.00 r0.00 r0.00 e1.00 |
| 0.1 | cascade | 2.907 [2.884, 2.928] | 8.96 | 0.42 | w0.89 r0.79 r0.59 e0.50 |
| 0.3 | counterfactual | 1.201 [1.194, 1.207] |  |  | bound |
| 0.3 | none | 1.477 [1.468, 1.486] | 0.00 | 0.86 | w0.00 r0.00 r0.00 e0.00 |
| 0.3 | oracle_class | 1.479 [1.470, 1.487] | 0.00 | 0.82 | w0.17 r0.00 r0.00 e0.00 |
| 0.3 | band_wait | 1.843 [1.831, 1.854] | 0.00 | 0.77 | w0.89 r0.00 r0.00 e0.00 |
| 0.3 | always_wait | 1.875 [1.866, 1.883] | 0.00 | 0.79 | w1.00 r0.00 r0.00 e0.00 |
| 0.3 | band_request | 2.079 [2.063, 2.095] | 1.78 | 0.66 | w0.00 r0.89 r0.00 e0.00 |
| 0.3 | always_request | 2.151 [2.135, 2.165] | 2.00 | 0.67 | w0.00 r1.00 r0.00 e0.00 |
| 0.3 | band_recruit | 2.521 [2.509, 2.532] | 3.55 | 0.82 | w0.00 r0.00 r0.89 e0.00 |
| 0.3 | always_recruit | 2.653 [2.642, 2.663] | 4.00 | 0.83 | w0.00 r0.00 r1.00 e0.00 |
| 0.3 | learned | 3.603 [3.583, 3.625] | 0.45 | 0.84 | w0.10 r0.06 r0.03 e0.02 |
| 0.3 | band_escalate | 4.367 [4.348, 4.385] | 8.89 | 0.78 | w0.00 r0.00 r0.00 e0.89 |
| 0.3 | cascade | 4.700 [4.669, 4.729] | 8.96 | 0.42 | w0.89 r0.79 r0.59 e0.50 |
| 0.3 | always_escalate | 4.731 [4.718, 4.742] | 10.00 | 0.80 | w0.00 r0.00 r0.00 e1.00 |


**D-2 (adaptive routing earns its overhead): not met** [False, False, False]; **D-3 (recruit-by-default is worse than the best policy at every price): met** [True, True, True]; D-4 fraction of the class-oracle headroom captured: {0.02: 0.0, 0.1: 0.0, 0.3: nan}


**D-5 (saturation: noise × 1.5 after tuning)**


| λ | policy | actions / item (base) | actions / item (shifted) | objective (shifted) | none (shifted) |
| --- | --- | --- | --- | --- | --- |
| 0.02 | band_recruit | 0.89 | 0.80 | 1.719 | 1.596 |
| 0.02 | band_request | 0.89 | 0.80 | 1.800 | 1.596 |
| 0.02 | band_wait | 0.89 | 0.80 | 2.010 | 1.596 |
| 0.02 | cascade | 2.77 | 2.28 | 2.469 | 1.596 |
| 0.1 | band_recruit | 0.89 | 0.80 | 1.974 | 1.596 |
| 0.1 | band_request | 0.89 | 0.80 | 1.928 | 1.596 |
| 0.1 | band_wait | 0.89 | 0.80 | 2.010 | 1.596 |
| 0.1 | cascade | 2.77 | 2.28 | 3.016 | 1.596 |
| 0.3 | band_recruit | 0.89 | 0.80 | 2.613 | 1.596 |
| 0.3 | band_request | 0.89 | 0.80 | 2.247 | 1.596 |
| 0.3 | band_wait | 0.89 | 0.80 | 2.010 | 1.596 |
| 0.3 | cascade | 2.77 | 2.28 | 4.384 | 1.596 |


Saturating cells (actions ≥ 1.5× and worse than none): 0/12


## Experiment E — scaling and failure

**E-1 (N = 64): tx per correct detection vs CET**


| arch | tx / correct | CET tx / correct | Δ macro vs CET | more efficient at scale |
| --- | --- | --- | --- | --- |
| FLN | 132.6 | 194.5 | -0.20 [-0.21, -0.19] | False |
| DMP | 1164.5 | 194.5 | -0.10 [-0.12, -0.09] | False |
| HIER | 137.0 | 194.5 | -0.13 [-0.14, -0.12] | False |
| CDIR | 74.2 | 194.5 | -0.03 [-0.04, -0.03] | False |
| ADAPT | 165.4 | 194.5 | -0.08 [-0.09, -0.07] | False |
| CC | 736.5 | 194.5 | 0.01 [-0.00, 0.02] | False |


**E-2 conditions** — matched-FA macro recall / tune-threshold macro recall / tx per block.


| condition | CC | CET | FLN | DMP | HIER | CDIR | ADAPT | REF_L | REF_S |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | 0.71 / 0.71 / 31.0 | 0.71 / 0.70 / 5.8 | 0.51 / 0.50 / 2.4 | 0.63 / 0.62 / 32.0 | 0.57 / 0.58 / 3.6 | 0.68 / 0.69 / 2.7 | 0.63 / 0.62 / 4.7 | 0.71 / 0.71 / 0.0 | 0.72 / 0.72 / 0.0 |
| rare_events | 0.71 / 0.69 / 31.0 | 0.69 / 0.68 / 5.5 | 0.45 / 0.44 / 2.2 | 0.60 / 0.59 / 29.5 | 0.52 / 0.53 / 3.1 | 0.67 / 0.67 / 2.4 | 0.60 / 0.58 / 3.9 | 0.71 / 0.70 / 0.0 | 0.72 / 0.71 / 0.0 |
| node_fail | 0.70 / 0.68 / 31.0 | 0.70 / 0.68 / 5.5 | 0.49 / 0.48 / 2.2 | 0.62 / 0.60 / 30.1 | 0.53 / 0.54 / 3.3 | 0.67 / 0.66 / 2.6 | 0.62 / 0.60 / 4.3 | 0.71 / 0.69 / 0.0 | 0.71 / 0.69 / 0.0 |
| link_fail | 0.71 / 0.71 / 31.0 | 0.71 / 0.70 / 5.8 | 0.48 / 0.44 / 2.4 | 0.61 / 0.58 / 31.9 | 0.57 / 0.58 / 3.6 | 0.65 / 0.63 / 2.7 | 0.60 / 0.57 / 4.6 | 0.71 / 0.71 / 0.0 | 0.72 / 0.72 / 0.0 |
| drift | 0.65 / 0.72 / 31.0 | 0.64 / 0.72 / 5.9 | 0.43 / 0.51 / 2.5 | 0.57 / 0.64 / 32.6 | 0.50 / 0.58 / 3.8 | 0.60 / 0.70 / 2.8 | 0.55 / 0.63 / 4.8 | 0.65 / 0.73 / 0.0 | 0.66 / 0.73 / 0.0 |
| partition | 0.58 / 0.55 / 31.0 | 0.57 / 0.55 / 5.8 | 0.41 / 0.40 / 2.4 | 0.51 / 0.49 / 31.9 | 0.46 / 0.46 / 3.6 | 0.55 / 0.54 / 2.7 | 0.49 / 0.47 / 4.1 | 0.71 / 0.71 / 0.0 | 0.72 / 0.72 / 0.0 |
| saturation | 0.41 / 0.70 / 31.0 | 0.40 / 0.69 / 12.7 | 0.34 / 0.54 / 5.9 | 0.39 / 0.64 / 69.7 | 0.35 / 0.52 / 8.9 | 0.36 / 0.67 / 7.1 | 0.36 / 0.65 / 19.7 | 0.41 / 0.70 / 0.0 | 0.41 / 0.71 / 0.0 |
| structure_change | 0.66 / 0.66 / 31.0 | 0.66 / 0.65 / 5.8 | 0.51 / 0.50 / 2.4 | 0.61 / 0.60 / 32.0 | 0.55 / 0.56 / 3.6 | 0.64 / 0.64 / 2.7 | 0.59 / 0.58 / 4.6 | 0.66 / 0.66 / 0.0 | 0.66 / 0.66 / 0.0 |
| topo_grid | 0.69 / 0.64 / 31.0 | 0.69 / 0.66 / 7.5 | 0.45 / 0.42 / 2.4 | 0.59 / 0.56 / 21.5 | 0.51 / 0.58 / 4.8 | 0.61 / 0.60 / 2.8 | 0.56 / 0.53 / 4.4 | 0.70 / 0.64 / 0.0 | 0.70 / 0.64 / 0.0 |
| topo_smallworld | 0.71 / 0.71 / 31.0 | 0.70 / 0.72 / 6.4 | 0.49 / 0.50 / 2.4 | 0.68 / 0.70 / 38.2 | 0.54 / 0.55 / 3.8 | 0.68 / 0.69 / 2.8 | 0.63 / 0.64 / 4.9 | 0.72 / 0.72 / 0.0 | 0.72 / 0.72 / 0.0 |
| latency_1 | 0.70 / 0.70 / 31.0 | 0.69 / 0.69 / 5.8 | 0.49 / 0.48 / 2.4 | 0.59 / 0.58 / 32.0 | 0.53 / 0.54 / 3.6 | 0.61 / 0.62 / 2.7 | 0.56 / 0.55 / 4.7 | 0.71 / 0.71 / 0.0 | 0.72 / 0.72 / 0.0 |
| latency_2 | 0.51 / 0.51 / 31.0 | 0.51 / 0.50 / 5.8 | 0.38 / 0.37 / 2.4 | 0.42 / 0.40 / 32.0 | 0.37 / 0.38 / 3.6 | 0.41 / 0.40 / 2.7 | 0.39 / 0.38 / 4.7 | 0.67 / 0.67 / 0.0 | 0.67 / 0.67 / 0.0 |
| bandwidth | 0.41 / 0.35 / 31.0 | 0.71 / 0.70 / 5.8 | 0.51 / 0.50 / 2.4 | 0.62 / 0.61 / 32.0 | 0.57 / 0.58 / 3.6 | 0.68 / 0.69 / 2.7 | 0.63 / 0.62 / 4.7 | 0.71 / 0.71 / 0.0 | 0.72 / 0.72 / 0.0 |
| starvation | 0.12 / 0.05 / 31.0 | 0.18 / 0.10 / 5.8 | 0.33 / 0.26 / 2.3 | 0.36 / 0.31 / 31.9 | 0.33 / 0.26 / 3.5 | 0.40 / 0.31 / 2.6 | 0.37 / 0.29 / 4.6 | 0.71 / 0.71 / 0.0 | 0.72 / 0.72 / 0.0 |
| noise_corr | 0.66 / 0.72 / 31.0 | 0.66 / 0.71 / 5.8 | 0.49 / 0.52 / 2.5 | 0.60 / 0.64 / 32.2 | 0.56 / 0.60 / 3.6 | 0.64 / 0.70 / 2.9 | 0.59 / 0.64 / 5.3 | 0.66 / 0.73 / 0.0 | 0.69 / 0.73 / 0.0 |
| common_mode | 0.71 / 0.72 / 31.0 | 0.69 / 0.71 / 5.2 | 0.46 / 0.51 / 2.4 | 0.59 / 0.63 / 30.4 | 0.56 / 0.59 / 3.6 | 0.68 / 0.72 / 2.7 | 0.59 / 0.63 / 3.8 | 0.71 / 0.73 / 0.0 | 0.72 / 0.73 / 0.0 |


| condition | best conventional | Δ ADAPT − best (matched) | ADAPT more robust |
| --- | --- | --- | --- |
| base | CC | -0.08 [-0.09, -0.06] | False |
| rare_events | CC | -0.10 [-0.13, -0.08] | False |
| node_fail | CC | -0.09 [-0.10, -0.07] | False |
| link_fail | CC | -0.10 [-0.12, -0.09] | False |
| drift | CC | -0.10 [-0.12, -0.08] | False |
| partition | CC | -0.09 [-0.10, -0.08] | False |
| saturation | CC | -0.05 [-0.06, -0.05] | False |
| structure_change | CET | -0.06 [-0.07, -0.06] | False |
| topo_grid | CC | -0.13 [-0.16, -0.11] | False |
| topo_smallworld | CC | -0.09 [-0.12, -0.06] | False |
| latency_1 | CC | -0.13 [-0.15, -0.11] | False |
| latency_2 | CC | -0.12 [-0.14, -0.10] | False |
| bandwidth | CET | -0.08 [-0.09, -0.07] | False |
| starvation | CDIR | -0.03 [-0.04, -0.03] | False |
| noise_corr | CC | -0.07 [-0.08, -0.06] | False |
| common_mode | CC | -0.12 [-0.13, -0.10] | False |


**E-2: ADAPT more robust in 0/12 failure conditions → not met**


**E-3 (new partner pairs at T/2): CF recall after the change**


| arch | detected / events | recall |
| --- | --- | --- |
| ADAPT | 19.0/373.0 | 0.05 |
| CDIR | 28.0/373.0 | 0.08 |
| CET | 14.0/373.0 | 0.04 |
| CC | 14.0/373.0 | 0.04 |
| REF_L | 14.0/373.0 | 0.04 |
| REF_S | 14.0/373.0 | 0.04 |
| Δ ADAPT − CDIR |  | -0.02 [-0.05, -0.00] |
| Δ ADAPT − CET |  | 0.01 [0.00, 0.03] |
| Δ ADAPT − CC |  | 0.01 [0.00, 0.03] |


**E-3: ADAPT advantage vs CDIR, CET, CC: False**


**E-4 (saturation: noise × 1.5 after tuning)**


| arch | tx ratio vs base | mean false alarms / node / 10⁵ blocks | saturates |
| --- | --- | --- | --- |
| CC | 1.00 | 154 | True |
| CET | 2.19 | 156 | True |
| FLN | 2.45 | 133 | True |
| DMP | 2.18 | 152 | True |
| HIER | 2.49 | 101 | True |
| CDIR | 2.59 | 177 | True |
| ADAPT | 4.21 | 194 | True |


**E-5 (partition, latency 2 blocks/hop)** — delivered vs locally detected macro recall (tune thresholds).


| condition | arch | delivered | locally detected |
| --- | --- | --- | --- |
| partition | CC | 0.55 | 0.55 |
| partition | CET | 0.55 | 0.55 |
| partition | FLN | 0.40 | 0.48 |
| partition | DMP | 0.49 | 0.58 |
| partition | HIER | 0.46 | 0.54 |
| partition | CDIR | 0.54 | 0.63 |
| partition | ADAPT | 0.47 | 0.56 |
| latency_2 | CC | 0.51 | 0.51 |
| latency_2 | CET | 0.50 | 0.50 |
| latency_2 | FLN | 0.37 | 0.50 |
| latency_2 | DMP | 0.40 | 0.56 |
| latency_2 | HIER | 0.38 | 0.49 |
| latency_2 | CDIR | 0.40 | 0.56 |
| latency_2 | ADAPT | 0.38 | 0.52 |
