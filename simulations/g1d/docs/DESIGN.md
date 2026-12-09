# G1D design notes

## Substrates and normalization
Series RLC: L q'' + R q' + q/C = V, ω₀ = 1/√(LC), ζ = (R/2)√(C/L), static gain g = C (coulomb per volt).
Mass-spring-damper: m x'' + c x' + k x = F, ω₀ = √(k/m), ζ = c/(2√(mk)), g = 1/k (metre per newton).
With x_ref = g u_ref, ξ = x/x_ref, τ = ω₀t and w = u/u_ref both become ξ'' + 2ζξ' + ξ = w(τ).
Correspondence: T∘Φ_A(t) = Φ_B(αt)∘T with α = ω₀ᴬ/ω₀ᴮ, T = diag(x_ref,B/x_ref,A, x_ref,B ω₀ᴮ/(x_ref,A ω₀ᴬ)) on (position,
velocity), and the input map u_B = (u_ref,B/u_ref,A) u_A. `core/dims.py` checks the exponents of ω₀, ζ and g in M, L, T, I.
Outputs are measured in one coordinate (charge, current or capacitor voltage; position, velocity or spring force), so a
waveform carries coordinate-specific phase and gain.

Discretization: zero-order hold via the matrix exponential; the sampled system is exactly ARX(2,2) in the output, so a
correct-order recipient model is never misspecified for linear substrates. Nonlinear and higher-order variants (pendulum,
Duffing, van der Pol, first-order RC, a hidden fourth-order mode) use RK4 with substeps.

## Task and scoring
10-step-ahead prediction with known inputs; the recipient's clean output history initializes each window, so the score
measures dynamics, not state estimation (a noisy history let a low-pass ARX(4,4) beat the true model in development).
NRMSE = RMS error / output SD on 3000 held-out samples; quality floor NRMSE ≤ 0.3 in ≥ 75 % of pairs.

## Methods and what each transmits
| method | transmitted | recipient fits |
|---|---|---|
| NT4 | nothing | ARX(4,4), ridge |
| SYSID | nothing | output-error grid over (ω₀Δt, ζ) + numerator |
| RAW / NORM | source input/output record (raw / amplitude-normalized) | pooled ARX with weight w |
| PHASE | 3 phase lags at frequency ratios 0.5, 1, 2 | (ω₀Δt, ζ) with phase penalty + numerator |
| LDO | ζ (one dimensionless value) | ω₀Δt and numerator |
| LRM | source replay while connected (time ratio + 3-parameter output map learned) | numerator after the map |
| CPT | 4 standardized ARX coefficients | ridge toward them |
| TOT | 64-sample normalized impulse template | time scale and gain |
| FULLFT | dimensional (ω₀, ζ, gain, coordinate) | prior on log ω₀ and ζ |
| ORACLE | privileged true parameters | nothing (upper bound) |

The source never sees the recipient. The recipient never reads true parameters (`rec_true` is guarded in tests).
After disconnection the source representation is replaced by an object that raises on any access.

## Ledger (per transfer, modeled counts)
transmitted values and bits, metadata, map parameters, calibration observations, source samples and operations,
recipient operations, learning updates, persistent values, reinitialization, decoding operations, whether the source
must stay connected. Operation counts are rough multiply-accumulate estimates; they are not hardware costs.

## Detection
REJ: 75/25 split of the calibration data; the transferred model is kept only if its validation residual ≤ κ × that of
a no-transfer SYSID fit on the same 75 %; otherwise SYSID is used. κ ∈ {1, 1.5, 2} is tuned on tune pairs.
Online monitor: alarm when the RMS one-step residual over any non-overlapping 100-sample window of noisy test data
exceeds 3 × the calibration residual.
Both overheads (operations, held-back samples) are counted.
