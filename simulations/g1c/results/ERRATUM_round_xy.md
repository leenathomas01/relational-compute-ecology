# G1C erratum — rotation-aware rounding (`round_xy`)

Found and corrected 2026-12-09 (during G1D setup; narrowly scoped audit, the G1C benchmark is not reopened).

**Defect.** For s_i(α) = sign(cos(θ_i − α)) the sign changes at α = θ_i + π/2 (mod π). The original code tried α = 0 and α = θ_i (mod π) + 10⁻⁹, i.e. points a quarter period away from the boundaries, so when phases cluster several arcs between consecutive boundaries received no candidate and their partitions were never evaluated (e.g. phases 1.0–1.3: 1 of 5 partitions tested). It could never return a state *below* the optimum, only miss better partitions. **Fix.** One candidate at the midpoint of every arc between consecutive distinct boundaries (including wrap-around); tested against an independent full-circle interval enumeration on adversarial and random phase sets. The old function is kept as `round_xy_superseded`.

**Affected.** Only Experiment A-6 columns that use rounding: "rounding never below E*" (cannot change direction) and "p(rounded XY optimal)", and the report sentence quoting 84–100 %. **Unaffected.** Everything else in G1C: A-1…A-5, A-7, the SHIL-decoded columns of A-6, and all of B–E (no method uses `round_xy`; decoding there is sign(cos θ)).

Reproduction check: re-running A-6 with the superseded function reproduced the stored `A/relaxation.csv` with 0 mismatching values.

| family | n | p(rounded XY optimal) superseded | corrected | rounding never below E* (corrected) |
| --- | --- | --- | --- | --- |
| sk | 12 | 1.00 | 1.00 | True |
| sk | 16 | 0.84 | 0.91 | True |
| sk | 20 | 0.93 | 0.93 | True |
| reg3 | 12 | 0.95 | 0.95 | True |
| reg3 | 16 | 0.88 | 0.88 | True |
| reg3 | 20 | 0.88 | 0.88 | True |
| torus | 12 | 0.99 | 0.99 | True |
| torus | 16 | 0.93 | 0.93 | True |
| torus | 20 | 0.94 | 0.94 | True |

Pooled: superseded 0.927, corrected 0.936. Range over cells: corrected 0.88–1.00.
