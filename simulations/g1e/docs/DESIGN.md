# G1E design notes

## World
Mode k: s_k(t) = a_k(t) cos(2π f_k t + φ_k), envelope 1 + 0.5·(mean of three slow sinusoids, 0.001–0.006 cycles/sample),
scene amplitude U(0.5, 1.5). Relationship: u_k = h_k * s_k with a 5-tap FIR of unit gain at f_k (a phase/shape map the
recipient must learn from component-alone scenes). Observed x_k = s_k + 0.01 noise on every channel, active or not.
Products u_i u_j = (a_i a_j/2)[cos((ω_i − ω_j)t + Δφ) + cos((ω_i + ω_j)t + Σφ)]: a mutual amplitude modulation with sum
and difference frequencies. Rules: additive; pair with Γ = λ c cᵀ (rank one); triple with μ c_i c_j c_k; and an
unfamiliar degree-3 rule used only as a stress test.

## Identifiability of a rank-one law from a curriculum of pairs
Observed pair coefficients are γ_ij = s v_i v_j on the edges of the training graph. On a connected component with an
odd cycle, v is determined up to a global sign (which cancels), so every pair inside it is identified. A bipartite
component admits v → (α v_A, v_B/α): only cross-side products are identified. Components never seen in a pair, or
pairs spanning two components, are not identified. CMP reports this flag; A-4 checks the Jacobian rank; B3BIP and B3U
are the unidentifiable families and are not scored.

## Methods
ADD, LIN, FNB, POLY, POLYRAW, MNL, CMP, PMIX, SPS as in the preregistration. CMP fits per-pair least-squares
coefficients of the additive residual on û_i û_j, then the rank-one law by alternating least squares (both signs, 8 seeded
restarts). Unseen components take the mean attribute (shared-rule default). Prediction uses
Σ_{i<j} v_i v_j û_i û_j = ((Σ v_i û_i)² − Σ v_i² û_i²)/2 and the elementary symmetric e₃ for triples.
PMIX is a medium: mixer 0 squares the plain superposition Σ û_k (all pair products with equal weight); mixers 1… square
fixed random couplings; per-mode square-law elements let the readout remove self-terms. Its readout is linear; mixers
are recruited while the validation error exceeds a gate (no utility test).

## Validation windows
Every internal validation uses whole held-back scenes (≥ 500 samples); `check_window` raises below 100 samples and
non-finite diagnostics raise (lesson of the G1D REJ erratum).

## Ledgers (modeled)
B/E: parameters, values specifying the interaction law, least-squares/iteration operation estimates. D: candidates
generated / screened / evaluated / stored / discarded, samples routed to mixers (2 per sample per generated product;
K per sample for the global mixer), operations including the filter bank (FFT-based). C: stored values per context.
