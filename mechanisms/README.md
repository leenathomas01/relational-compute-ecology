# Mechanism catalogue

> **Historical v0.1.0 catalogue; content unchanged since `ce7ad32` apart from this note.** For each mechanism's evidence and current status see the [claim matrix](../research/CLAIM_MATRIX.md#5-proposed-mechanisms-from-the-mechanism-catalogue).

Each row is a proposed engineering option. Established ingredients do not establish the proposed integration.

| Mechanism | Intended benefit | Distinguishing test / failure |
| --- | --- | --- |
| Sensor-native analog/event front end | Avoid unnecessary ADC, memory traffic and wake-ups | Compare to an optimized hardware-interrupt MCU including analog idle and missed events |
| Physical reservoir transients | Nonlinear temporal features without simulating dynamics | Held-out temporal tasks; charge all drive/readout costs |
| Multiscale metabolic memory | Fast capacitive traces, slower ionic or conductance adaptation, selective decay | Retention and unlearning versus drift; passive relaxation dissipates energy |
| Three-factor gating | Reinforce activity linked to outcome instead of frequency | Delayed feedback, shuffled-feedback control and ablations |
| Fatigue / bounded exploration | Reduce dominance and test dependence | Matched intervention trials; compensation and confounding remain |
| Resonant / impedance-selective routing | Avoid explicit addresses for compatible signals | Novel inputs, overlapping spectra and wrong-specialist tests |
| Residual cascade with bypass | Recruit slow or extra reservoirs only as needed | Rare weak precursor that disappears in a strict cascade |
| Adaptive reciprocity | Balance retention and reorganization | Symmetric-only, asymmetric-only and gated variants; monitor limit cycles |
| Error-gated nonlinear mixing | Produce candidate composite modes | Novel interaction task and disabled-mixer control |
| Relational/topological representations | Robustness to selected transformations | Explicit perturbation class, recovery and decoder cost; topology is not absolute protection |
| Dimensionless transfer membrane | Reuse selected dynamics across media | Disconnect teacher, test new disturbances and timing |
| Closed-loop boundary feedback | Local objective without constant centralized reward | Independent target sensor, sign checks, resource constraints |
| Decoupled shadow dynamics | Selective internal prediction and intervention comparison | Calibrated horizon, independent predictions, false alarm rate |
| Incorporation | Borrow authorized ambient dynamics | Before/after energy and performance including external costs |
| Symbolic verifier/fallback | Exactness and accountability where physical approximation is inadequate | Count validation and translation; checking is not always cheap |

## Substrate palette

Electrical RC and oscillator networks are the recommended starting point for controllability, access and repeatable measurements. In-memory electrical crossbars, photonics, neuromorphic components, magnetic systems, mechanical bodies, microfluidic droplets and molecular circuits are research alternatives, not required building blocks. Molecular storage has very different latency and interface requirements from active computation. Energy-native scheduling is a complementary system policy, not a novel substrate.

## Autonomy is an ablation, not a slogan

Start with external sparse feedback if it makes debugging tractable. Then replace it with physically available local boundary error and compare. The independent observer may remain to assess results and enforce safety. If global optimization or frequent calibration remains necessary, say so. Physical analog circuits used for gating and normalization count as control infrastructure.
