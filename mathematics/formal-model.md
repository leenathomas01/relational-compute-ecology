# Formal sketch: constrained adaptive dynamics

This is a family of candidate models, not a derived universal theory. Choose dimensions and constitutive laws for each implementation.

## State and task

Let $z$ be environmental state, $x_i$ local physical state, $w_{ij}$ adaptive coupling and $u$ an admissible action. A generic open system is

$$
\dot z=G(z,u,d),\qquad
\tau_i\dot x_i=f_i(x_i,s_i(z),\sum_j w_{ij}h_j(x_j))+\xi_i.
$$

Here $d$ denotes disturbances; $\xi_i$ is a modeled fluctuation with specified statistics and units; the sum is schematic and requires a physical normalization. Time constants and the units of $f_i$ must match the state. Define measured output $y=H(z)$, target $y^\star$, and signed residual $r=y^\star-y$. A task loss can be $L=\int_0^T r^\top Q r\,dt$ with declared weighting, separate peak-error and safety bounds. Residual energy is not generally identical to this loss.

For stochastic estimates report the distribution of outcomes, not only the best realization. A calibrated confidence variable is distinct from residual magnitude.

## Adaptation and boundedness

A candidate normalized eligibility trace is

$$
\dot e_{ij}=-e_{ij}/\tau_e+a_{ij}(t),\qquad
\dot w_{ij}=\eta m_i(t)e_{ij}-\lambda w_{ij}.
$$

Activity $a$ has units of trace per time; $m$ is a signed local or broadcast feedback signal. Choose $\eta$ with compatible units. Project onto a feasible set (for example bounded signed couplings and $\sum_j |w_{ij}|\le C_i$). Normalization itself has a cost and must be physically implemented or explicitly identified as digital assistance.

Fatigue or deliberate perturbation supplies opportunities for causal tests, not proof of causality: compare matched trials, control common causes and account for compensation.

For exploration one can decompose $W=S+A$ with $S=S^\top$ and $A=-A^\top$. A locally gated multiplier on $A$ is a candidate non-reciprocal regime, not a stability proof. Use hysteresis with distinct thresholds and a minimum dwell time; analyze the closed-loop Jacobian or Lyapunov/storage function where available. For active systems verify input/output power, saturation and dissipative bounds. Non-reciprocity can sustain bad cycles as easily as useful ones.

## Representation and transfer

A task-dependent observable $I:X\to Y$ induces $x\sim x'$ iff $I(x)=I(x')$. Robustness requires finite tolerance, a noise model and a decoder; a quotient useful for one task may destroy information required for another. For flow $\Phi_t$, the Koopman operator acts on observables as $K_t g=g\circ\Phi_t$. Finite-dimensional invariant subspaces are special, not guaranteed.

For source and recipient flows test approximate semiconjugacy over a declared domain and horizon:

$$
\epsilon_T=\sup_{x\in D,\,0\le t\le H} d_B(T\Phi_t^A(x),\Phi_{\alpha t}^B(Tx)).
$$

The time-scale factor $\alpha>0$, distance $d_B$, map $T$ and domain must be specified. A small discrepancy on training trajectories is insufficient. Test task performance after disconnection and under new inputs. A dynamical map is not automatically a categorical functor unless objects, morphisms, identity and composition are defined.

Relative phases and frequency ratios are dimensionless; the fractional rate $\dot r/r$ has units of inverse time. A regularized dimensionless example is $\tau\dot r/\sqrt{r^2+r_0^2}$ for scalar residual and positive reference $r_0$. Preserve absolute timing, amplitudes and safety limits where the task requires them.

## Frustration and compositional modes

For three oscillators with positive equal antiferromagnetic coupling scale $J$, a symmetric configuration $(0,\theta,-\theta)$ has energy $J(2\cos\theta+\cos 2\theta)$. At $\theta=120^\circ$ the energy is $-3J/2$: a compromise, not complete constraint satisfaction. Low energy is not proof of logical validity; metastable states and model embedding errors remain.

A bounded nonlinear mixer may produce sum and difference modes through $\sin a\sin b=[\cos(a-b)-\cos(a+b)]/2$. Gate the mixer on persistent task residual and validate usefulness against controls with the mixer disabled. Intermodulation is a candidate representation, not semantic concept formation. Guard against mode collisions and combinatorial proliferation.

## Selective counterfactuals

A shadow flow $\dot{\hat z}=\hat G(\hat z,\hat u,\hat d)$ initialized from partial observations must evaluate at least two distinct permitted interventions to support a counterfactual comparison. Faster intrinsic dynamics only help if the time scaling preserves task behavior. Compare predicted outcomes against independently measured or simulated ground truth and abstain outside the validity region.

No equations here assert an energy advantage. Use the separate accounting protocol and report model assumptions, calibration and numerical error.
