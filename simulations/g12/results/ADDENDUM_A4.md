# Addendum (2026-12-08, recorded with G1A): stricter reading of G1.2 criterion A-4

This adds a second reading of criterion A-4 next to the one used in [`CRITERIA.md`](CRITERIA.md).
It does **not** change the committed results, the existing verdict or the report text.

**Criterion as preregistered.** For each of rcb, lres and nres, the best validation-selected online
learner reaches pulse error within 20 % of the same representation's S2 (observable) ridge readout
**and** has an anticipation index (AI) ≥ 0.5.

**Existing interpretation, used in `CRITERIA.md` and marked [interp].** A representation meets A-4 if
*any* validation-selected online learner satisfies both conditions. Learners trained on the
privileged S1 target count. Verdict: met for rcb, lres and nres.

**Stricter observable-supervision interpretation, added here.** Only learners trained on observable
signals count (S2 NLMS, S2 RLS, S2 cue-gated NLMS and the three filtered-x S2a learners). The
privileged S1 learners are excluded because they cannot be deployed. The numbers are taken unchanged
from the A-4 table in `CRITERIA.md`:

| representation | best observable learner | pulse error vs S2 ridge | AI | strict verdict |
| --- | --- | --- | --- | --- |
| rcb | S2_rls | +27 % [+24, +31] | 0.83 | **not met** (> 20 %) |
| lres | S2_rls | −16 % [−18, −13] | 0.73 | met |
| nres | S2_rls | −1 % [−4, +3] | 0.66 | met |

Under the stricter reading A-4 is **met for lres and nres and not met for rcb**. The rcb shortfall comes
from validation selection: the noisy S2 validation objective chose RLS λ = 0.9995. In Experiment B,
RLS with λ = 1 on rcb reached S2-ridge level on 240 s streams (pulse error 0.029 vs 0.027). That
condition is outside A-4 and is not used to rescue the criterion. Neither reading changes the G1.2
recommendation.
