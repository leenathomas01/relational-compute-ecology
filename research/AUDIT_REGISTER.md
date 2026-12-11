# Methodological audit register

Consolidated 2026-12-11 for the v0.2.0 checkpoint. This register indexes known errata, changes made after a
preregistration, ambiguous criteria, approximations and limitations across the first numerical programme and the
HW01 design package. It points to the source document for each item. Historical verdicts are preserved as recorded;
where an alternative reading exists it is labelled as such and was **not** used to re-score anything. No new held-out
evaluation was run for this register.

Every item was checked against its source document or code at this checkpoint. Items marked *identified at
consolidation* were found while preparing this register; they are stated as observations about the code or
documents, with no claim about their effect unless one was computed from committed numbers.

**Item types**

| Type | Meaning |
| --- | --- |
| Erratum | A code or analysis defect, corrected, with a re-run or recomputation documented |
| Post-prereg change | A change made after the preregistration commit (fix, added script, re-run) |
| Interpretation | A criterion whose wording admits more than one scoring; the reading used is recorded |
| Approximation | A modelling simplification that is disclosed and may bias a comparison |
| Limitation | A scope or design limit that bounds what a result can show |
| Documentation | A discrepancy between documents with no effect on computed results |

## Cross-cutting limitations (all modules)

| ID | Type | Item |
| --- | --- | --- |
| X-1 | Limitation | All results are digital simulations of synthetic environments. Operation counts, stored values, messages, coupling interactions and integration steps are modeled counts, not energy or hardware performance. |
| X-2 | Limitation | Implementation, execution and reporting were AI-assisted (Claude). Mechanisms and their conventional comparators were built by the same process. No independent human review or independent reproduction is recorded in this repository. |
| X-3 | Limitation | Each module was designed after seeing the previous module's result. Modules were preregistered individually; the programme as a whole was not. No correction for multiple comparisons was made within or across modules. |
| X-4 | Limitation | Sample sizes (20–60 held-out worlds, pairs or episodes per condition, typically) are pilot to moderate scale; intervals are bootstraps over those units. |
| X-5 | Limitation | A negative result applies to the tested implementation, task family and parameter ranges. It does not refute physical computing, reservoir computing, oscillator computing, distributed systems or analog optimization in general. |

## G1 — minimal three-timescale model

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1-1 | Limitation (tuning) | Every arm received 24 random-search candidates. That covers the 4-D PID space far better than the 9–11-D adaptive and RCE spaces: equal budget is not equal coverage. | [MODEL.md §9](../simulations/docs/MODEL.md) | Could disadvantage RCE and the adaptive controller; not quantified in G1. |
| G1-2 | Limitation | Ablations reuse the tuned RCE parameters and change one flag without re-tuning. | [MODEL.md §6, §9](../simulations/docs/MODEL.md) | Ablation nulls are conditional on those parameters. |
| G1-3 | Limitation (representation and supervision) | RCE's readout learned online from its own closed-loop error with a gated filtered-x rule, so representation, supervision target and learning algorithm were confounded. | [G1 results](../simulations/results/README.md); [G1.1 report](../simulations/g11/results/REPORT.md) | Resolved by later modules: G1.1 localized the failure; G1.2 isolated the three factors. |
| G1-4 | Pre-result protocol change | Before any reported result: the tuning objective became a geometric mean (a plain mean selected a limit-cycling PID); dither headroom was added to both adaptive arms; the adaptive controller gained a second forgetting factor and the whole protocol was re-run. The last change made the comparison harder for RCE. | [MODEL.md §6a](../simulations/docs/MODEL.md) | None after results; disclosed. |
| G1-5 | Post-hoc analysis | The 100 ms actuator-delay configuration was added after the primary run as exploratory sensitivity. | [G1 results](../simulations/results/README.md) | Hypothesis-generating only; RCE still not lowest on any stage. |
| G1-6 | Limitation | One network realization in the primary run; three further draws were measured afterwards without re-tuning (RCE stage-1 RMS 0.047–0.053). The model document was corrected to say so. | [MODEL.md §9](../simulations/docs/MODEL.md); [seed sensitivity](../simulations/results/network_seed_sensitivity.md) | Conclusions do not depend on draw 7. |
| G1-7 | Limitation | 20 seeds per stage; no confirmatory power analysis; no preregistration in the later sense (the outline served as specification). | [MODEL.md §9](../simulations/docs/MODEL.md) | Pilot-scale evidence. |

## G1.1 — mechanism isolation

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G11-1 | Erratum | `max_abs_x` was the final-state value (0.27–0.29), not the trajectory maximum (0.48–0.50). One report sentence ("near-linear regime") was corrected in place. | [ERRATUM.md](../simulations/g11/results/ERRATUM.md) | No criterion used it; all verdicts stand. |
| G11-2 | Post-hoc analysis | The offline-readout diagnostic (anticipation index 0.63) and the D metric / B signal calibration were decided after initial looks at non-held-out data. | [G1.1 report, Limitations](../simulations/g11/results/REPORT.md) | Labelled exploratory; replicated on fresh seeds in G1.2 (0.63). |
| G11-3 | Limitation (tuning, representation, supervision) | G1-tuned parameters reused without re-tuning in C and E; linear probes only; the supervision target was not isolated from the learning rule. | [G1.1 report](../simulations/g11/results/REPORT.md) | G1.2 A-3 later showed the observable target was not the cause. |

## G1.2 — representation, supervision and learning

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G12-1 | Interpretation | A-4 was scored "met for rcb, lres, nres" by counting any validation-selected learner, including those trained on the privileged target. Under the stricter observable-supervision reading it is met for lres and nres and **not met for rcb** (best observable learner +27 % vs ridge). Both readings are recorded. | [ADDENDUM_A4.md](../simulations/g12/results/ADDENDUM_A4.md) | Recommendation unchanged under either reading. |
| G12-2 | Limitation (tuning) | Filtered-x step sizes were selected at the lower grid edge on a weakly discriminating objective; filtered-x learners may be under-tuned. | [G1.2 report, Deviations](../simulations/g12/results/REPORT.md) | Affects A-4/A-5 and B; not the A-1 representation verdict. |
| G12-3 | Post-hoc analysis | Start-up RMS analysis and privileged 3× re-tuning added after seeing A. | [`exploratory/`](../simulations/g12/results/exploratory/) | Neither changes a verdict; re-tuning shows the deficit is not a tuning artifact. |
| G12-4 | Limitation | The reservoirs follow the G1 equations; larger, spectrally tuned or input-learned reservoirs were not tested. | [G1.2 report](../simulations/g12/results/REPORT.md) | Negative result is for this reservoir family. |

## G1A — computational avoidance

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1A-1 | Interpretation (Monte Carlo resolution) | The analytic gate-opening formula was validated in 77/80 cells. The other 3 have about one expected trigger in 400 000 samples, which the simulation cannot resolve; B-1 is therefore mechanically "not met". The binomial SE floor was an [interp]; a post-hoc Poisson diagnostic is labelled. | [G1A report](../simulations/g1a/results/REPORT.md); [CRITERIA.md](../simulations/g1a/results/CRITERIA.md) | A resolution limit, not evidence against the formula. |
| G1A-2 | Limitation (incomplete memory-capacity stress) | The protected rare-event store never overflowed at the tuned threshold, so the protection test (C-3) was not exercised. Item stores missed 93 % of weak precursors; a rare cue seen about 4 times was retained but never learned. | [G1A report](../simulations/g1a/results/REPORT.md) | Retention under capacity pressure remains untested. |
| G1A-3 | Metric distinction | In Experiment B, `P(det)` counts an event as passed if the gate was open, or a value was sent, at any sample of the pulse. It measures transmission overlap with the event, not end-to-end detection by a downstream detector. End-to-end recall at a matched false-alarm rate is measured in Experiment A. | [`core/gates.py`](../simulations/g1a/core/gates.py) (`score_gate`); [B summary](../simulations/g1a/results/B/summary.md) | B's send-on-delta and gate comparisons are about what reaches downstream, not detection quality. |
| G1A-4 | Post-run change | `criteria.py`, `run_e.py` and the plot script were written after the runs; operational choices are marked [interp]. Two summary header labels were corrected after the runs without changing numbers. | [G1A report, Deviations](../simulations/g1a/results/REPORT.md) | Rules implement the preregistration as written. |
| G1A-5 | Metric note | The A-3 active fraction includes slow-path block evaluations and can exceed 1. A criteria use recall at the tune-fixed threshold; E uses recall at the matched held-out false-alarm rate. | [G1A report](../simulations/g1a/results/REPORT.md) | Read A and E numbers with their own definitions. |
| G1A-6 | Limitation | Weak events (amplitude 0.5–1.5) were undetectable by every architecture: a uniform failure, not a comparison. Utility estimation used simple context bins. | [G1A report](../simulations/g1a/results/REPORT.md) | A better utility estimator could change D. |

## G1B — distributed coordination

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1B-1 | Post-run correction (verdict changed) | The first held-out run counted an X event as not involving an ablated node even when that node was the event's context source. With the bug, C-3 and C-1 were met; after the one-line fix and re-run, both are not met. Superseded output kept. | [G1B report, Deviations](../simulations/g1b/results/REPORT.md); `C/ablation_run1_superseded.csv` | Specialization-scoring correction; the corrected verdict stands. |
| G1B-2 | Interpretation | C-1's rule cannot distinguish functional specialization from random incomplete discovery; the report's reading of the history share is the authors' interpretation. | [G1B report](../simulations/g1b/results/REPORT.md) | Interpretive, not mechanical. |
| G1B-3 | Approximation (discovery-message timing) — *identified at consolidation* | In ADAPT, exploration beacons and context queries are scored as coinciding with the receiver's own exceedances in the originating block; their hop delay is not modelled ([`core/adapt.py`](../simulations/g1b/core/adapt.py)). Deciders, by contrast, see data messages delayed by hops ([DESIGN.md](../simulations/g1b/docs/DESIGN.md)). The report does not list this approximation. | Code reading | Affects ADAPT's discovery statistics; its effect on the ADAPT–CDIR comparison has not been quantified. |
| G1B-4 | Approximation (observability bounds) | The analytical bound is optimistic (it ignores nuisances, decoys and not knowing where or when an event occurs); its W formula is approximate under the slow common mode. Bounds under correlated and common-mode noise come from a script added after the runs. | [G1B report](../simulations/g1b/results/REPORT.md) | Bounds are upper references, not achievable targets. |
| G1B-5 | Approximation | Bandwidth loss uses per-node average Poisson load and ignores ADAPT/CDIR link and adaptation traffic (in their favour); correlated losses share one draw per source message; route repair takes a fixed 20 blocks; alarm deduplication is free. | [G1B report](../simulations/g1b/results/REPORT.md) | Disclosed; direction stated where known. |
| G1B-6 | Limitation (tuning asymmetry) | ADAPT had 12 tuning settings, CET/FLN/CDIR 3, CC none; send-on-delta levels and CDIR's survey and re-planning rates were fixed. | [G1B report](../simulations/g1b/results/REPORT.md) | Favours ADAPT. |
| G1B-7 | Limitation | D-5 (saturation) could not be evaluated as designed: tuned bands already acted on 89 % of items. REF_S in `structure_change` is not a bound. | [G1B report](../simulations/g1b/results/REPORT.md) | Criterion uninformative. |

## G1C — constraint solving

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1C-1 | Erratum (resource counter) | The `steps` counter was not multiplied by the batch size (31.2 instead of 2000 per run). Fixed; the criteria table derives steps as T / dt. | [G1C report, Deviations](../simulations/g1c/results/REPORT.md) | No other quantity used it; no verdict change. |
| G1C-2 | Erratum (rotation-aware rounding) | `round_xy` skipped some partitions when phases clustered. Corrected; only A-6 rounding columns re-run. One cell changed (sk, n = 16: 0.84 → 0.91); the quoted range became 88–100 %. | [ERRATUM_round_xy.md](../simulations/g1c/results/ERRATUM_round_xy.md); commit `b206902` | No verdict and nothing in B–E changes. |
| G1C-3 | Interpretation (recommendation rule) | The mechanical rule compared final-state success of the best reciprocal method by returned success (R1, whose final state is its last restart). R0 meets both conditions and is recommended on that basis [interp]. | [G1C report](../simulations/g1c/results/REPORT.md) | Recommendation wording only. |
| G1C-4 | Limitation | n ≤ 20 exact, ≤ 64 best-known; three families; the budget currency (coupling interactions) favours sequential digital methods and oscillator parallelism was not credited; tuned K sat at the lowest grid value. | [G1C report](../simulations/g1c/results/REPORT.md) | Larger or structured instances and other oscillator models could differ. |
| G1C-5 | Pre-prereg fix | A sign bug that ended exploration pulses early was found by a test and fixed before the preregistration commit. | [G1C report](../simulations/g1c/results/REPORT.md) | No held-out result affected. |

## G1D — cross-substrate transfer

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1D-1 | Erratum (rejection check) | REJ's validation scored 5-step windows on a 5-sample block, returned NaN, and accepted every transfer. Corrected to one-step error; E re-run separately (all 1960 non-REJ rows identical). | [ERRATUM_rej.md](../simulations/g1d/results/ERRATUM_rej.md); [CRITERIA_rejfix.md](../simulations/g1d/results/CRITERIA_rejfix.md) | E-3 not met in both runs (now for a substantive reason: 23 % false rejection); one E-4 row changes. |
| G1D-2 | Limitation (coarse calibration-budget grid) | Budgets were 8, 12, 20, 40, 80, 160 samples. "N* = 40 for both" cannot resolve differences between 20 and 40. | [`configs/base.toml`](../simulations/g1d/configs/base.toml); [report](../simulations/g1d/results/REPORT.md) | B-3 ("no data-efficiency step") holds at this grid resolution only. |
| G1D-3 | Limitation (clean-history prediction) | Each 10-step prediction window starts from the recipient's clean output history, as declared in the preregistration; the score measures dynamics, not state estimation under noise. | [PREREGISTRATION.md](../simulations/g1d/PREREGISTRATION.md); [DESIGN.md](../simulations/g1d/docs/DESIGN.md) | Deployable errors would also include estimation error. |
| G1D-4 | Approximation (rejection overhead) | REJ's extra fits and validation are charged as a fixed `2 · n · 200` operations rather than counted operation by operation. | [`scripts/run_e.py`](../simulations/g1d/scripts/run_e.py) | Modeled-cost comparison for REJ is approximate. |
| G1D-5 | Pre-prereg / post-run changes | Experiment A's seed key changed before preregistration; `run_d.py` calibration draw changed before preregistration (disclosed); `criteria.py` gained options after the runs with verdict logic unchanged. | [G1D report, Deviations](../simulations/g1d/results/REPORT.md) | None. |
| G1D-6 | Limitation | "Samples to reach the floor after a change" (C-4) could not be computed: post-transfer experience is gathered before the change. | [G1D report](../simulations/g1d/results/REPORT.md) | Adaptation after a change not measured. |

## G1E — relational composition

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1E-1 | Post-prereg fix (candidate exhaustion) | The residual-triggered policy tried to generate a seventh pair when only six exist at K = 4 and crashed. The loop now stops when no pair remains; D was re-run in full; tuning reproduced byte for byte. | [G1E report, Deviations](../simulations/g1e/results/REPORT.md); `logs/d_crash.log` | Only K = 4 rows could change. |
| G1E-2 | Documentation | The preregistration text says 20 worlds per Experiment E cell; the frozen configuration and the run used 30. The criteria header was corrected to 30 after the run. | [G1E report](../simulations/g1e/results/REPORT.md) | No effect on computed results. |
| G1E-3 | Limitation (correct interaction-family prior) | Targets were generated with a rank-one interaction law Γ = λ c cᵀ, and CMP fits a rank-one shared law. Its success shows the value of a correct, compact, identifiable law form; it is not discovery of an unknown law form. An unfamiliar rule defeats every method (E-4), and choosing a law by familiar-combination validation picks the wrong form (E-6). | [PREREGISTRATION.md, World](../simulations/g1e/PREREGISTRATION.md); [report](../simulations/g1e/results/REPORT.md) | Bounds the compositional-generalization claim. |
| G1E-4 | Wording | "Absorbs a new component from one paired example" (C-5) means one supervised scene of 512 samples with one old component, not one scalar observation. | [PREREGISTRATION.md](../simulations/g1e/PREREGISTRATION.md) (3 scenes of 512 samples per item) | Clarification only. |
| G1E-5 | Limitation | CMP flags unidentifiable pairs correctly, but its unflagged use of an unidentified scale is harmful (0.537 vs additive 0.344); a deployable fallback to additive was noted, not scored. | [G1E report](../simulations/g1e/results/REPORT.md) | Architecture must act on the flag. |

## G1F — intervention evaluation and shadows

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1F-1 | Erratum (non-finite decisions) | In D, the PERIODIC initialization's open-loop propagation diverged in 14 of 1080 double-well decisions and `argmin` silently chose an action. The audit implemented the preregistered raise-and-fallback and reproduced PERIODIC with the original seeds: identical numbers (NumPy's `argmin` returned index 0, the no-action choice). | [ERRATUM_nonfinite.md](../simulations/g1f/results/ERRATUM_nonfinite.md); commit `d2c0051` | No verdict change; B, C, E had 0 of 7500 non-finite rows. |
| G1F-2 | Post-prereg fix | Experiment E crashed when one action was never tried in 10 development decisions; the reactive regression now pools data for such an action; E re-run in full. | [G1F report, Deviations](../simulations/g1f/results/REPORT.md); `logs/e_crash.log` | Condition never occurs in A–D. |
| G1F-3 | Limitation (finite-sample intervention reference) | Interventional ground truth is a Monte Carlo expectation over 64 disturbance draws per action, shared by all actions and methods (`M_gt = 64`). Regret and "captured" are relative to that estimate; the privileged ORACLE32 captures 0.970 (linear) and 0.996 (double well), not 1. | [PREREGISTRATION.md](../simulations/g1f/PREREGISTRATION.md); [`configs/base.toml`](../simulations/g1f/configs/base.toml); [CRITERIA.md](../simulations/g1f/results/CRITERIA.md) | Very small regret differences are near the reference's resolution; paired comparisons share the same draws. |
| G1F-4 | Limitation (amortization horizon) | Identification and the value-of-computation trigger's training are amortized over the evaluated deployment (the preregistration states 100 decisions). In the committed ledger, ROM_VOC_0.25's monitoring term is 2.83 × 10⁵ of its 2.96 × 10⁵ modeled operations per decision, almost all of it amortized training. *Arithmetic on committed numbers, not a new run:* a deployment roughly ten times longer would bring its cost near always-on (4.4 × 10⁴), but its regret (0.031 vs 0.007, linear) would remain. | [CRITERIA.md, F table](../simulations/g1f/results/CRITERIA.md); [`core/analysis.py`](../simulations/g1f/core/analysis.py) | The cost comparison is horizon-dependent; the F-2 quality failure is not. |

## G1G — environmental incorporation

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| G1G-1 | Interpretation (B-1 comparator scope) | B-1 requires borrowing to use fewer internal operations and less storage than "every internal method meeting the floor". The criteria script compared the digital methods INT_OPT and INT_ROM. **Historical verdict: met (half-order task).** *Alternative reading:* if the internally constructed copy INT_ANALOG counts as internal (it meets the floor with 10 ops and 7 values, after building 120 elements), EXT_CAL (10 ops, 7 values) ties it and does not dominate; EXT_SELECT's lower reported median counts (8 ops, 6 values; NRMSE 0.058; 6 ports instead of 2) would still dominate. Under that reading B-1 would rest on EXT_SELECT alone. | [PREREGISTRATION.md](../simulations/g1g/PREREGISTRATION.md); [CRITERIA.md](../simulations/g1g/results/CRITERIA.md) | Not re-scored. Either way the margin is small, and the criterion does not weigh accuracy above the floor (INT_ROM is 3× more accurate). |
| G1G-2 | Limitation (price-distribution assumptions) | Price-space shares come from 4000 log-uniform price vectors with assumed ranges (stored value 10⁻³–10, actuation 0.1–100, observation tied to actuation/5, impairment 1–1000, communication 0.1–100, port 10²–10⁶, operation = 1) and one-off costs amortized over 100 records. | [PREREGISTRATION.md, Experiment F](../simulations/g1g/PREREGISTRATION.md) | Shares describe that distribution, not real prices. The symbolic break-even condition is the transferable result. |
| G1G-3 | Limitation (resonator) | The resonator failed the floor at every tested impairment, including beyond its admissible limit: 0.161 at 1.09 and 0.152 at 4.36. Drives beyond that were not tested. | [G1G report, D-1](../simulations/g1g/results/REPORT.md) | The failure is not an artefact of the impairment cap within the tested range. |
| G1G-4 | Disclosed development choices | Before preregistration and on the development split only: the line was made 30 samples shorter than the task delay; the ladder decoder gained a high-pass for ambient drift and an input feed-through; the half-order kernel was tapered and the reduced-order realization constrained to non-negative weights; traffic s.d. was reduced from 0.3 to 0.1; the datasheet decoder includes the datasheet's noise specification. | [PREREGISTRATION.md, Disclosed before evaluation](../simulations/g1g/PREREGISTRATION.md) | Shaped on development data only. |
| G1G-5 | Limitation | Structures are linear and exactly discretized; real media add nonlinearity, aging and unmodelled coupling. | [G1G report](../simulations/g1g/results/REPORT.md) | Physical behaviour unmeasured. |

## HW01 — selective sensor node (design package; not built)

The hardware directory keeps its original name (`experiments/hardware/H01-selective-sensor-node/`). "HW01" is used
in v0.2.0 documents to distinguish it from claim H01 in the claim ledger.

| ID | Type | Item | Source | Effect |
| --- | --- | --- | --- | --- |
| HW-1 | Erratum (event matching) | The first scorer let one detection credit every event whose window contained it (two detections credited four items). Replaced by one-to-one optimal matching (Hungarian, per cluster) with a causal greedy sensitivity policy; 11 adversarial and 25 randomized tests. | [AUDIT_2026-12-09.md §1](../experiments/hardware/H01-selective-sensor-node/docs/AUDIT_2026-12-09.md) | Design-stage correction; no data exist. |
| HW-2 | Erratum (sparse baseline) | The B-LP digital arm's 1 Hz sparse baseline had about 13× the noise of the analog arm's continuous baseline (4.47 mV vs 0.35 mV), and its firmware coefficient was hard-wired to 1 Hz. Rate made configurable (1/4/16 Hz); the matched-rule arm must reach baseline SD ≤ 0.06σ. | same, §2 | Prevents an unfair digital comparator. |
| HW-3 | Erratum (clock alignment) | Mapping node timestamps by fitting radio arrival times absorbs the mean one-way delay into the clock offset. Replaced by a hardware clock marker recorded by the meter; a synthetic test recovers a 2 ms delay the arrival fit reduced to ≈ 0. | same, §4 | Latency becomes identifiable. |
| HW-4 | Statistical corrections | Energy verdict categories overlapped and are now mutually exclusive (margins 0.80 / 1.25); sample size re-based on clearing the preregistered boundary; schedule-clustered intervals; "reference ceiling" renamed "offline reference benchmark". | same, §4 | Design-stage correction. |
| HW-5 | Design changes | Separate research questions for matched rule (RQ1) and best system (RQ2) with prospective tuning budgets; a separate information gate; on-chip LPCOMP made a measured variant. | same, §2–3 | — |
| HW-6 | Unresolved | Unverified specifications (ADC charge per conversion, DMA idle current, wake charge, pin leakage, development-kit overhead, radio timing, LPCOMP cost); matching ambiguity under dense windows; unjustified information-gate tolerances; few degrees of freedom with 10 schedules; RQ2 budgets are judgment calls; clock-marker cost; LPCOMP drift; nothing exercised on hardware. | same, "Unresolved risks"; [README](../experiments/hardware/H01-selective-sensor-node/README.md) | Must be resolved by bench characterization. |

## How to add to this register

Open an issue that names the item ID (or proposes a new one), the source document, and the evidence (a failing test, a
reproduction, a code reference). A suspected problem is recorded as *suspected* until it is reproduced. Corrections
follow the existing practice: keep the original output, add an erratum, re-run only what the defect touches, and state
whether a verdict changes.
