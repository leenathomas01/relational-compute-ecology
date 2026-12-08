# Simulation workbench

No physical performance data or validated simulation is included in this checkpoint. First implement a minimal, deterministic three-timescale dynamical model and test local adaptation, residual routing and mixing against fixed and adaptive controllers. Then add stochastic disturbance, reproducible seeds, parameter sweeps, integration-step convergence and explicit failure reporting. Keep model time and state units explicit. Simulated arithmetic counts, proxy losses and time steps are not measured joules.

Suggested initial modules: plant and disturbance generator; baseline controllers; reservoir dynamics; bounded adaptation and bypass; experiment harness; metrics and tests. Freeze comparator access and tuning budgets before evaluating a held-out challenge. A simple runnable energy-accounting helper may be useful but is not an implementation of RCE.
