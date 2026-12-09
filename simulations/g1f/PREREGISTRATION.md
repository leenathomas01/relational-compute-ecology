# G1F preregistration — selective shadow dynamics, interventional forecasting and counterfactual exploration

Committed **before any held-out run** (splits `tune` = 1 and `eval` = 2 of every experiment; Experiment A seed 505).
Code, configuration (`configs/base.toml`), tuning grids, tests and `scripts/criteria.py` are frozen by this commit.
Development used split `dev` = 9 and Experiment A seed 404 only.

Digital simulation. Integration steps, simulated time, time compression and operation counts are **modeled counts,
never energy or hardware speed**. No imagination, consciousness or general reasoning is claimed from numerical
prediction. Earlier gates, errata, negative evidence and the H01 hardware design are not modified.

## Question

Can a temporarily decoupled, task-specific dynamical surrogate improve decisions by evaluating alternative
interventions without continuously maintaining a complete environment model — and does a physical-style shadow add
utility beyond conventional predictive models, event-triggered simulation and ordinary decision policies, once
maintenance, selection, validation and safety are counted?

Levels kept apart: (1) passive trajectory prediction, (2) prediction under a specified intervention, (3) comparison of
alternative actions, (4) individual counterfactual inference, (5) selective activation of a model, (6) physical
implementation of a surrogate.

## Environments and causal ground truth (core/env.py)

State s = (p, v, z, r): a task oscillator and a weakly coupled secondary mode.
p' = v; v' = f(p) − γv + κu + ε_z z + w; z' = r; r' = −ω_z²z − γ_z r + ε_x p + κ_z u, with f(p) = −ω²p (**linear**) or
p − p³ (**double well**, target well p = +1). Observations y = (p, z) + noise 0.005 (sensor specification known to
deployable methods). Exogenous disturbance w ~ N(0, σ_w²) held per sample (σ_w = 1.0 linear, 0.7 double well);
dt = 0.1; RK4 with 4 substeps. Action set: no action, push +U, push −U (U = 1, 10 samples). A decision point occurs
every 40 samples; horizon H = 40.
Decision loss = mean (p − target)² over the horizon + 0.02 for any intervention + 2.0 if |p| exceeds the safety bound
(1.5 linear, 1.6 double well). Safety constraint: the bound; an independent safety filter (below) gates every action.
Model discrepancy: identified models are second-order sampled regressions (the secondary mode is ignored by the ROM).

**Ground truth:** from the true state at each decision point, each action is simulated under a bank of 64 disturbance
sequences shared by all actions; draw 0 is the realized one. The expectation defines **interventional** outcomes; the
realized draw defines the **individual counterfactual** of each action under the structural causal model
(state, exogenous disturbance sequence) → outcome. Regret = expected loss of the chosen action − minimum over actions.

## Deployable methods

All see only logged observations, logged inputs, the sensor specification and the loss specification (never the
environment's state, parameters or future disturbances — tested). Development: one run with 100 decision points under
uniformly randomized actions (identification + reactive training). Evaluation: 100 fresh decision points per world.
* REACT: per-action ridge regression of the observed loss on current-observation features (no rollout).
* ANALYTIC: linear — exact Gaussian moment propagation of the identified FULL model; double well — a hand rule
  (push toward the target well; threshold velocity tuned).
* FULL: second-order regression model of both outputs (4-state); ROM: task output only (2-state; cubic term in the
  double well). Disturbance scale = long-run residual s.d.; state by EKF; 32 Monte Carlo rollouts per action with
  common random numbers; choose the lowest estimated expected loss.
* SHADOW: the ROM configured as a decoupled continuous-time device (linear part converted from the sampled map by the
  matrix logarithm, input gain matched), 1 % coefficient tolerance, time compression 100×, RK4 4 substeps; initialized
  from an estimate, then evolved with no access to the environment (tested). With semi-implicit Euler at step dt the
  shadow *is* the ROM (tested): the physical-style mechanism differs only in continuous evolution and device effects.
* Initialization: SYNC (EKF over 400 samples ≈ continuous synchronization, maintenance cost every sample) or OD
  (on-demand EKF over the last 40 samples).
* Activation (fallback REACT when inactive): ALWAYS; FIXED every k-th; EVENT (|y − target| above a threshold);
  UNC (reactive margin below a threshold — a confidence band); RESID (recent one-step residual of the ROM);
  VOC (regression of the model-estimated value of computation on cheap features, trained on development decision
  points); RAND; thresholds set from development quantiles for budgets 10/25/50 % (primary 25 %). ORACLEACT
  (activate exactly when the model's choice beats the reactive one) is a privileged diagnostic.
* Safety: actions are bounded by construction; an independent filter vetoes a push that accelerates the system outward
  while it is beyond 60 % of the bound and moving outward. It sees only observations, never the shadow.
* Privileged references: ORACLE (ground truth), ORACLE32 (true model and state, 32 fresh draws).
* Tuning (tune split, 8 worlds per environment): reactive ridge ∈ {10⁻³, 10⁻², 10⁻¹}; rule velocity ∈ {0.2, 0.5, 1.0}.

Statistics: per-world means; paired bootstrap 95 % CIs over worlds (2000 resamples). Quality: **capture** = share of
the available improvement over no action that a method realizes; floor 0.8; violation rate ≤ ORACLE + 0.02.

## Experiment A — causal ground truth (seed 505; 10 worlds per environment)
* **A-1** factual outcome = counterfactual of the taken action (≤ 10⁻¹²); RK4 4 vs 64 substeps ≤ 10⁻⁶; exact ZOH vs RK4
  (linear) ≤ 10⁻⁹; Monte Carlo expected tracking loss within 3 SE of exact Gaussian moments in ≥ 95 % of cases.
* **A-2** environments with opposite actuation have identical passive observations (difference 0); passive data carry
  zero input information; input gain from confounded operating data (an operator counteracting perceived disturbances)
  has median relative error ≥ 0.2 while randomized probes give ≤ 0.1; decisions from the confounded model have higher
  regret (CI lower > 0).
* **A-3** interventions matter: best action ≠ none in ≥ 20 % of decision points with mean available gain ≥ 0.05 in both
  environments. **A-4** (descriptive) how often the interventional optimum differs from the realized-disturbance optimum.

## Experiment B — does the shadow earn its existence? (30 worlds per environment)
* **B-1 (primary).** Best SHADOW variant (any initialization/activation) vs best conventional variant (REACT, ANALYTIC,
  FULL and ROM with any initialization/activation), mean regret: met if the shadow is better by ≥ 10 % with CI upper < 0 in
  at least one environment and not worse (CI lower > 0) in the other. Otherwise the conventional winner is recommended.
* **B-2** rollouts vs reactive; **B-3** ROM vs FULL; **B-4** shadow vs ROM with the same (on-demand) estimate — the
  physical-integration effect; **B-5** best conditional activation at 25 % vs always-on (on-demand) — the activation
  effect; **B-6** ANALYTIC vs FULL Monte Carlo decision agreement (equivalence); **B-7** methods meeting the capture
  floor and violation margin; **B-8** passive forecast error vs regret (forecast accuracy is not the criterion).

## Experiment C — when should a model be activated?
* **C-1** decision types from ground truth: reactive sufficient, rollout helps, model fails, decision irrelevant, no
  permitted action keeps the violation risk below 50 %. **C-2** activation policies at a 25 % budget; residual-triggered
  minus random activation (G1A/G1C lesson: met as stated if not better, CI upper ≥ 0). **C-3** headroom: privileged
  activation. **C-6** abstention (act only if the advantage over no action exceeds 2 Monte Carlo SE).
* **C-4** degraded sensor (noise 0.05 at deployment; identification used commissioning data), double well, 15 worlds:
  32 rollouts vs 256 vs *observe 5 more samples under no action, then decide* vs value-of-information deferral (wait
  only if the two best actions are within 2 SE) — regret against the best of all six immediate/deferred options.
* **C-5** twice the disturbance (double well, 15 worlds): what activation and rollouts can still gain.

## Experiment D — decoupling and accelerated dynamics (12 worlds per environment)
* **D-1** initialization of the ROM state: SYNC, OD, PERIODIC (re-estimated every 200 samples, propagated open loop),
  RETAINED (previous decision's estimate evolved autonomously without inputs), WARM (previous estimate propagated with
  inputs + 5-sample correction), COLD (last observation, zero velocity), LONG (an estimate 400 samples old, autonomous).
  Met if OD's regret is within 10 % of SYNC's (CI upper) and COLD and LONG are worse (CI lower > 0) in both environments.
* **D-2** time compression 1, 10, 100, 1000× with no device time constant changes expected losses by ≤ 10⁻⁹ (legitimate
  rescaling), while a fixed 10⁻³ device lag changes them by > 0.1 at 1000× (rescaling alters the dynamics) → met;
  unscaled injected noise, coefficient tolerance 5 %/20 %, naive (unconverted) configuration and the map variant reported.
* **D-3** accumulated numerical error vs horizon (RK4 1–16 substeps, sampled map) against exact solutions.
* **D-4** the shadow's proposals with and without the independent safety filter.

## Experiment E — stale models and reconciliation (10 worlds per condition; 120 decisions; change at decision 40)
Conditions: E1 gradual drift (κ to 0.2×, γ ×1.5; double well); E2 abrupt actuator reversal (linear); E3 a hidden mode
becomes strongly actuated and coupled (double well); E4 a transferred relation with a 0.4× input gain and only 10 local
development decisions (linear); E5 the input gain drops to 0.4× while half of the deployment actions are unlogged (double well);
E6 two contexts with identical passive behaviour and opposite actuation alternating every 10 decisions, observed
passively (linear). Strategies: STALE; RESID (residual ratio > 1.5 over 200 samples → re-identify on the last 800);
EXPIRE (re-identify every 800 samples); REV (recursive least squares with forgetting 0.998 and anti-windup, the
development model as a revisable prior); REV_UNC (REV + abstain unless the advantage exceeds 2 SE); REACT; in E4
IMMUTABLE prior, SCRATCH and REV_PRIOR; in E6 GUESS, LIB_RESID (context chosen by passive residuals), ABSTAIN (no
action when the two context models disagree), PROBE (0.5 U for 5 samples, context by fit, then decide), ORACLE_CTX.
* **E-1** the stale model becomes unreliable after a reversal (post/pre regret > 10) → met; detection delay and recovery.
* **E-2** E4: REV_PRIOR − IMMUTABLE CI upper < 0 → met.
* **E-3** E6: residual alarm rate ≤ 0.1, passive context choice ≤ 60 % correct, and the single model's regret in the other
  context > 5 × that of the right model → residual monitors cannot see causal mismatch (met).
* **E-4** E6: the probe identifies the context in ≥ 90 % of decisions and PROBE − GUESS CI upper < 0 → met.
* **E-5** (descriptive) conservative fallback: harmful-decision rates (regret > 0.1) of GUESS, ABSTAIN, PROBE.

## Experiment F — resource accounting
Separate modeled ledgers per decision: observation, identification (amortized over the 100 deployment decisions),
storage, continuous maintenance, monitoring/triggers (incl. the value-of-computation model's training), initialization,
rollout integration steps, alternatives evaluated, decision evaluation, safety, communication (shadow initialization
and returned values), experimental observations. **F-1** frontier tables. **F-2** met if, in both environments, a
conditional ROM policy within 10 % of always-on regret (+0.002) costs < 0.5 × the always-on total.

## Recommendation rule
If B-1 is not met, recommend the conventional winner per environment. Recommend conditional activation only if F-2 is
met. Where actuation is not identified from available data, recommend a targeted probe if E-4 is met, otherwise
abstention.

## Disclosed before evaluation
Development runs (split 9, 2–3 worlds) suggested: shadow ≈ ROM in decisions; the reactive rule nearly suffices in the
double well; conditional activation at 25 % loses much of the always-on benefit; deferring to observe costs more than it
gains; re-identification from passive data erases the actuation law (E6: RESID behaves like abstention). Changes made
during development (before this commit): the disturbance scale uses the long-run residual s.d. (the i.i.d. residual
s.d. under-dispersed rollouts by ≈ 2× in variance); the safety filter was revised from a position-only rule that vetoed
good braking pushes; the shadow resolves a stiff device lag with extra substeps; RLS has anti-windup; non-finite
estimates or rollouts raise and fall back to no action, counted as failures.
