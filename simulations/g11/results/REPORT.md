# G1.1 scientific report — where the first model failed and why

> **Erratum (added by G1.2, 2026-12-08):** the `max_abs_x` diagnostic reported in A and B was the
> final-state value, not the trajectory maximum. One statement below is corrected in place; details
> in [`ERRATUM.md`](ERRATUM.md). No other G1.1 number or verdict depends on it.

2026-12-08. Digital toy model; no hardware, **no energy**. Preregistration: `../PREREGISTRATION.md`
(committed as `bb5665b` before any held-out G1.1 run; deviations listed there). Every criterion
verdict below is computed mechanically in [`CRITERIA.md`](CRITERIA.md); per-experiment tables are in
`A/ … E/summary.md`. All held-out numbers are means over 20 new-seed episodes with bootstrap
95 % CIs; implementation and analysis were AI-assisted (Claude).

![Diagnosis](figures/diagnosis.png)

## Summary

G1's negative result has two main proximate causes and two contributing ones:

1. **Learning, not representation, blocks anticipation.** On a benchmark where feedback is
   provably too late (D: pulses end before any feedback can act; validity checks passed), every
   reservoir arm (online-learning or frozen after online training) used the cue weakly (anticipation index 0.03–0.07; adaptive
   controller 0.51). Yet the same states contain the needed information: in open loop, direct-access
   reservoirs predict the cue-triggered pulse at R² 0.84–0.91 (A-1 met). A post-hoc diagnostic in
   which the identical reservoir drove a feedforward with an *offline-fitted* readout reached an
   anticipation index of 0.63. The gated filtered-x NLMS readout is the bottleneck.
2. **In the deployed G1 configuration the information was also missing.** The states of the G1
   controller as deployed predicted the pulse at R² 0.24 / 0.41 (A-1 not met). Cues reached only
   the fast reservoir, whose memory ends near 0.1 s; medium and slow reservoirs received only
   one-step residuals. Giving the cue to all timescales — directly, through the fixed sparse bypass,
   or through a surprise-gated bypass open 9.5 % of the time — restored it.
3. **One-step predictive routing censors slow information** (B-1 met for the slow drift: −0.32 R²
   downstream vs parallel access), but did not remove the weak transient precursor (no loss for the
   event target, +0.06 for precursor detection). Fixed frequency splitting preserved the most;
   "correction" and "representation" residuals preserved less than the predictive one.
4. **Gain-normalization noise costs RCE about a quarter of its stationary error.** On a known gain
   the dither costs ~0.001 RMS while estimation noise costs RCE 0.009 (C-1 met for RCE only).
   Even with the oracle gain RCE's error (0.029) stays well above the adaptive controller's (0.019)
   and a gain-scheduled PID's (0.016) — the readout itself is the larger deficit.

The medium and slow regions are functionally almost unused by the G1-tuned controller: switching
them off permanently changed RMS by +1.3 % to +2.7 % (E-2 met). This explains why cascade,
bypass, fatigue and recruitment ablations change little: they act on regions the readout does not
rely on.

## Mechanism-by-mechanism diagnosis

| Mechanism | Evidence | Diagnosis |
| --- | --- | --- |
| Reservoir representation | A: direct/bypass access → pulse prediction R² 0.84–0.91 (A-1 met); memory capacity 0.40–0.44, below a raised-cosine delay bank's 0.60 (A-3 "falls short"); at cue noise σ = 0.2 direct-access and bypass reservoirs predict the pulse better than linear banks (0.79–0.83 vs ≤ 0.49); ~~open-loop states stay within \|x\| < 0.29 (near-linear regime)~~ *[erratum: 0.29 was the final-state value; the trajectory maximum is ≈ 0.48–0.50, reached by fast units at cue events — mildly nonlinear; see `ERRATUM.md`]* | Sufficient for anticipation when the cue reaches slow units. Worse at exact lag reconstruction, more noise-robust on the task target. Not the primary failure. |
| Cue routing / access | A: G1 deployed states R² 0.24 at +40 ms; fast-only open loop 0.32; adding access to M/S fixes it; A-2 not met because direct access reconstructs the exact 0.3 s-old pulse at only R² 0.29 even though it predicts the task target well | **Primary cause of the G1 cue failure**, compounded by learning |
| Online readout learning | D: AI ≤ 0.07 for all reservoir arms incl. re-tuned reduced architecture and 4× tuning budget; offline readout of the same reservoir AI 0.63 (exploratory) | **Primary cause of the anticipation failure** |
| Residual semantics | B: predictive removes slow drift downstream (−0.32), not the weak precursor; correction/representation lose more; frequency split keeps most (B-2 met for slow drift) | Contributing: the G1 residual definition suits transient novelty, not slow accumulation |
| Boundary gain estimation | C: unbiased, within-episode SD 0.14 (RCE); estimation cost 0.009 RMS (RCE) vs dither 0.001; ADAPT nearly immune; bounded/confidence policies (EB, EC, EFULL) remove 23–45 % of RCE's estimation penalty (hysteresis alone: 0 %), eliminate catastrophic sign errors across the dither × forgetting grid, and fix delay-mismatch instability, but hysteresis slows polarity detection; C-2 not met by any policy for any controller | Contributing for RCE; a conventional identification problem, not RCE-specific |
| Medium/slow regions | E-2 met (removal ≤ +2.7 % RMS); G1 cascade/fatigue/bypass ablations null | Unused by the readout as trained |
| Computational recruitment | E: dormant regions, messages and integration skipped correctly (tests); active-node fraction 0.84–0.93 (E-1 not met) because RCE's own residual keeps regions awake; latency 0.2 s; event-triggered PID updates on 24 % of samples at RMS 0.020 vs RCE 0.038 | Mechanism works; savings small and uninformative while regions are unused |
| Unlearning | D-3: the adaptive controller keeps acting on a cue that became misleading (cue-locked error 1.46 × PID); reservoir arms pass only because they never learned the cue | Open problem for any predictor, including the conventional one |

## Which hypotheses G1 and G1.1 actually tested

* **Negative evidence from G1** (for that implementation): G1-a matched performance, G1-b one-step
  residual cascade, G1-c fixed bypass (cue path), G1-d fatigue, G1-g in-episode polarity recovery
  via dither + IV estimation (see `PREREGISTRATION.md` §0).
* **Not tested by G1 or G1.1**: H02 (local feedback vs global reward), H03 (error-gated mixing),
  H04 transfer, H05 shadows, H06 incorporation, H07 scaling; learned timescale specialization, W
  plasticity, non-reciprocal exploration, any physical substrate, any energy quantity.
* **Narrowed or supported by G1.1**: anticipation failure localized to cue routing plus online
  readout learning (representation sufficient when routed; A-1, D-1, exploratory); slow-signal
  censorship by predictive residuals confirmed for slow drift, not for a weak transient precursor
  (B-1, B-2); gain-estimation noise is a measurable but secondary cause for RCE (C-1); medium/slow
  regions unused (E-2); adaptive (surprise-gated) bypass preserves open-loop cue information while
  transmitting on 9.5 % of samples (descriptive, A).

## What deserves independent investigation

1. **Readout credit assignment for delayed, sparse events.** The 0.03 → 0.63 gap between online
   and offline readouts of the same states is the largest effect found. Candidate tests: a separate
   cue-feedforward readout trained by recursive least squares on reservoir features; NLMS with
   per-feature normalization; eligibility traces matched to the event delay; ungated learning
   during cue windows. Compare against the adaptive controller under the same budget.
2. **Routing of observations to slow units.** Direct access and surprise-gated bypass both restore
   memory; the gated bypass does it with ~10× fewer transmissions in open loop. Worth a closed-loop
   test with transmission counts, against a conventional event-triggered feature bank.
3. **Residual definitions that do not censor slow structure** — frequency- or timescale-aware
   routing rather than one-step prediction error — tested on slow precursors with weaker SNR.
4. **Noise-robust nonlinear features.** Reservoirs out-predicted linear delay banks at high cue
   noise; before attributing this to reservoir dynamics, compare with conventional nonlinear
   feature banks (e.g. rectified or thresholded delay features).
5. **Gain/polarity identification** as a conventional problem: no policy beat the
   detection-speed / steady-state-noise trade-off; dedicated change detection or better excitation
   is needed by every controller that normalizes by an estimated gain.

Lower priority until the above change: fatigue, the one-step cascade as defined, and recruitment
savings (they cannot be informative while the recruited regions are unused).

## Limitations

Toy first-order plant; one reservoir draw (network 7; G1 showed limited sensitivity to the draw);
G1-tuned parameters reused without re-tuning in C and E; linear probes only (A, B); open-loop
representation tests do not include residual-driven inputs except the deployed condition; the
offline-readout result and the D metric/B signal calibration were decided after initial looks on
non-held-out data (disclosed); 20 seeds per condition (pilot scale); no multiplicity correction;
no energy or physical cost estimated anywhere.
