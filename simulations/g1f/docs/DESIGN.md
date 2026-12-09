# G1F design notes

## Causal ground truth
The environment is a structural causal model: state s_t and the exogenous disturbance sequence w_{t:t+H} determine the
outcome of each permitted action. Ground truth simulates every action from the true state under the same 64 disturbance
sequences (common random numbers), draw 0 being the realized one. Interventional regret uses the expectation; the
realized draw gives individual counterfactuals, which no deployable method can target because future disturbances are
unobservable (A-4). The factual outcome equals the counterfactual of the action actually taken (A-1, tested).

## Identification and its limits
Models regress the second difference of an output on (1, output, backward-difference velocity, [cube], [other output],
u_t, u_{t-1}). The disturbance scale is the long-run residual s.d.: a held disturbance makes the residual MA(1) and
sensor noise adds an MA(2) term whose long-run variance is zero. The input law is identified only when the logged
inputs vary independently of the disturbance: passive data carry no information about it, confounded operating data
bias it, randomized probes identify it (A-2). Two environments with opposite actuation are observationally identical
under passive operation (A-2, E6).

## The shadow
Configured from the ROM, then disconnected (any access to the environment raises). Semi-implicit Euler at the sample
period reproduces the ROM exactly; RK4 continuous evolution of the converted ODE differs by discretization and device
effects. Device time τ = t/α: compressing time is exact when every element scales (no device time constant, disturbance
intensity rescaled); a fixed device lag τ_p acts as τ_p·α in environment time; unscaled noise intensity gives the wrong
dispersion. Proposals pass through an independent bounded safety filter before reaching the environment.

## Activation
Thresholds come from development decision points (deployable). The value-of-computation model regresses the
model-estimated gain over the reactive choice on cheap features; its training (model rollouts on development decisions)
is charged to monitoring, amortized over the deployment.

## Ledger (modeled per decision)
observation 2·Td reads; identification (least-squares operations / 100 decisions); storage (parameters); maintenance
(EKF every sample when synchronized: 4n³ + 10n(n+1) per sample); monitoring (trigger evaluation; RESID one-step
predictions each sample; VOC training amortized); initialization (on-demand EKF); rollout (3 actions × M × H model steps;
shadow: × 4 RK4 stages × substeps — integration steps, not energy); alternatives (3 per activation); decision evaluation
(loss over 3 × M × H); safety (filter check); communication (shadow initialization + returned values);
experiments (probe samples).
