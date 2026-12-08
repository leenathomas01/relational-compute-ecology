# G1B report — does local adaptive organization earn its place?

2026-12-08. Digital simulation. Every cost is a modeled count of transmissions, values, operations or stored
values; **nothing here is energy**, and nothing here supports a hardware, data-centre or intelligence claim.
The protocol, code, tests and criteria script were committed as `81e35e8` before any held-out run
([`../PREREGISTRATION.md`](../PREREGISTRATION.md)). Mechanical verdicts: [`CRITERIA.md`](CRITERIA.md);
raw per-episode rows: `B/episodes.csv`, `E/episodes.csv`, `C/*.csv`, `D/*.csv`. Fresh seeds (base seed
20261212); 95 % intervals are bootstraps over held-out deployments. Implementation and analysis were
AI-assisted (Claude).

![G1B overview](figures/g1b_overview.png)

## Answer to the central question

**No, not in this setting.** Nodes running the adaptive topology (ADAPT) did discover useful long-range links
on their own, and ADAPT was better than fixed local processing. But it never paid for itself against
conventional alternatives once communication and coordination costs were counted.

* **The best option was a central directory (CDIR).** It learns links once from reported data, installs them,
  and re-plans from a periodic survey. Compared with ADAPT at N = 32 it had:
  * higher macro recall: 0.69 vs 0.63 (Δ −0.06 [−0.07, −0.05] for ADAPT);
  * 0.59× ADAPT's transmissions;
  * about half the transmissions per correct detection: 62 vs 134.
* **Centralized event-triggered processing (CET) also did better than ADAPT.** CET macro recall was 0.71 at 6.0
  transmissions per block. ADAPT had 0.63 at 4.7 (0.78× the transmissions), short of the ≤ 0.7× needed at
  near-equal quality.
* **ADAPT was not more robust in any of the 12 failure conditions** (E-2: 0/12). It also did not reorganize
  better than the directory after nodes were removed (C-4).
* **Verdict.** Following the preregistered rule (B-3), the recommendation for this problem class is **fixed
  local processing plus centrally planned long-range links (CDIR)**. Where one more central hop is acceptable,
  **CET** is the simpler choice and gives slightly better recall. ADAPT is not recommended.

What ADAPT showed is narrower. Local coincidence statistics are enough to find hidden partner and context
relations without labels or global instructions. With more experience (exploratory: 16–32 development episodes
instead of 8), ADAPT's quality approaches the directory's. Its cost does not: it used about 1.8–1.9× CDIR's
operating transmissions and more setup traffic.

## A — what limits each task (bottleneck map, N = 32)

| type | information locality | analytical bound | full info, true structure | full info, learned structure | no communication | best deployable |
| --- | --- | --- | --- | --- | --- | --- |
| L | local | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 (all) |
| CN | 1-hop | 0.92 | 0.62 | 0.62 | 0.00 | 0.62 (CC) |
| CF | hidden pair 3–5 hops | 0.82 | 0.70 | 0.69 | 0.00 | 0.69 (CC, CET) |
| P | 1-hop sequence | 1.00 | 0.65 | 0.65 | 0.00 | 0.65 (most) |
| W | 2-hop, weak, long | 1.00 | 0.84 | 0.84 | 0.46 | 0.88 (HIER) |
| X | remote context | 0.87 | 0.51 | 0.50 | 0.12 | 0.50 (CC, CET) |

* **Observation.** Every type was observable at base (A-1).
  * The slowly varying regional common mode in `common_mode` makes W **observation-limited**. Its bound
    falls from 1.00 to 0.006, and full-information recall falls from 0.87 to 0.24 (E deployments, matched false
    alarms; bounds in `A/bounds_conditions.csv`).
    No coordination scheme can recover it; that is a sensing problem.
  * Faster correlated noise (`noise_corr`, c = 0.4) lowered the bounds only modestly (W 0.95, CN 0.76). It
    doubled the false-alarm rates at fixed thresholds (about 20 per node per 10⁵ blocks against a target
    of 10).
* **Experience.**
  * Experience was not limiting for a central learner. Eight unlabelled development episodes were enough for
    learned structure to match true structure (experience gap ≤ 0.01).
  * It *was* limiting for local discovery. After the same data, ADAPT had found only 60 of 128 true directed
    pair links (74 % of the links it held were true) and context links for 42 of 128 members. The directory
    had found 124/128 and 124/128.
* **Transformation.** The simple scores sit 0.30–0.36 below the bound for CN, P and X. Part of that is
  processing that the simple scores leave unused; part is the bound's optimism, since it ignores nuisances,
  decoys and not knowing where or when an event occurs. Decoys that look exactly like X triggers cap X
  precision at 0.95 for any processor.
* **Coordination.** Five of six types need combination (full information beats no communication by 0.38–0.69).
  But no type is coordination-limited under the *best* deployable architecture: CC and CET reach the
  full-information recall for every type (deployable gap ≤ 0.00).
  * Coordination limits appear only for particular schemes: FLN cannot do CF or X at all; DMP and HIER lose
    0.10–0.36 on them; ADAPT loses 0.16 (CF) and 0.27 (X).
* **Access vs processing (A-3).** When ADAPT fails on CF and X, the data never arrived: only 66 % of CF events
  and 37 % of X events were accessible to an ADAPT decider. When the data did arrive, ADAPT detected 79 % (CF)
  and 56 % (X), similar to continuous collection (71 % and 52 %). The deficit is therefore missing links, not missing
  processing.

## B — coordination architectures (N = 32, held-out, tune thresholds)

| arch | macro recall | tx / block | values / block (metadata share) | tx / correct detection | setup tx per deployment |
| --- | --- | --- | --- | --- | --- |
| CC centralized continuous | 0.71 [0.70, 0.73] | 31.0 | 236 (0.70) | 674 | 0 |
| CET centralized event-triggered | 0.71 [0.69, 0.72] | 6.0 | 30 (0.80) | 131 | 0 |
| FLN fixed local | 0.50 [0.48, 0.52] | 2.4 | 10 (0.74) | 120 | 0 |
| DMP flooding, TTL 3 | 0.63 [0.60, 0.65] | 31.0 | 186 (0.83) | 853 | 0 |
| HIER two-level | 0.58 [0.57, 0.59] | 3.7 | 19 (0.79) | 107 | 0 |
| **CDIR central directory** | **0.69 [0.67, 0.71]** | **2.8** | 12 (0.75) | **62** | 34 000 |
| ADAPT local adaptive | 0.63 [0.61, 0.65] | 4.7 | 23 (0.78) | 134 | 39 000 |
| REF_L (diagnostic) | 0.72 [0.70, 0.73] | – | – | – | – |

**Preregistered comparisons for ADAPT**

| ADAPT vs | Δ macro recall | ADAPT/Y transmissions | preregistered verdict |
| --- | --- | --- | --- |
| FLN | +0.13 [0.12, 0.13] | 1.95 | does not beat (needs ≤ 1.2× for a quality win) |
| DMP | +0.00 [−0.02, 0.02] | 0.15 | beats (same recall at 15 % of the traffic) |
| HIER | +0.05 [0.03, 0.07] | 1.27 | does not beat |
| CET | −0.08 [−0.10, −0.07] | 0.78 | does not beat |
| CC | −0.09 [−0.10, −0.08] | 0.15 | does not beat |
| CDIR | −0.06 [−0.07, −0.05] | 1.69 | does not beat |

* **B-1 not met.**
  * ADAPT beat conventional flooding: equal recall at 15 % of the transmissions.
  * It did not clear the bar against FLN or HIER. It buys 0.13 and 0.05 of macro recall with 1.95× and 1.27×
    the traffic.
* **B-2 not met.** ADAPT does not beat central coordination. In particular it does not beat the central
  directory, which is exactly the "costly central coordinator" the hypothesis hoped to avoid.
  * The directory's setup (development reports and link installation) cost about 34 000 transmissions per
    deployment. That is roughly 1.4 per block over the learning phase.
  * ADAPT's own exploration cost more: about 39 000, or 1.6 per block.
* **B-3: recommend CDIR.** CDIR was the cheapest architecture within 0.03 of the best macro recall that also
  met the quality floor; CC and CET are the other candidates.
* **Audit.**
  * Headers, timestamps and channel identifiers were 70–83 % of all transmitted values for every
    architecture. Counting payload alone would understate communication by 3–6×.
  * Delivery to the sink was scored on arrival timestamps, separately from observation timestamps. Latency
    (arrival − onset) was 6–7.6 blocks; decision latency at local deciders was shorter. See E-5.

## C — emergent specialization

* **Roles follow sensor access.**
  * Nodes that ADAPT made into providers (others subscribe to them) were the hidden partners and context
    sources.
  * When the hidden structure was re-drawn on the same network, provider roles moved with it (Spearman ρ
    0.56 for pairs and 0.83 for contexts with the new structure; 0.01 and −0.08 with the old one; C-2 met).
  * Network position explained almost nothing (R² ≤ 0.03).
* **Learned specialization (C-1): not met.**
  * About half of ADAPT's role variance depended on the development history (history share 0.26–0.51), and
    fixed properties explained only about half (R² 0.48–0.51, except context-providing 0.90).
  * That variance is incomplete, random discovery (which of the true links happened to be found), not
    division of labour. The directory, which finds nearly all links, has R² 0.92–0.99 and history share
    ≤ 0.13.
  * ADAPT's most-subscribed providers were not causally dominant once each event's context source was
    counted as one of its sensors (C-3: 3.3 vs median 2.0 detections lost; 2× required).
  * See the deviations: the first, uncorrected analysis had marked C-3 and C-1 as met.
* **Reorganization (C-4): not met.** After removing three nodes at T/3, ADAPT kept 0.81–0.88 of its CF + X
  recall, the directory 0.79–0.89 and CET 0.74–0.83, all with wide intervals.
  * ADAPT formed 2.6–3.6 new links per deployment after the removal.
  * Its recall level stayed far below the directory's throughout: 0.33 before removal vs 0.57.
  * Reorganizing is not an advantage when the starting organization is incomplete.
* **Selectivity (C-5).** No architecture showed a meaningful difference in how specialized individual nodes'
  alarms are (0.50–0.64), and FLN's is highest only because it cannot raise CF or X alarms.

## D — recruitment versus observation

* **The simulator separates the four bottlenecks cleanly (D-1 met, by construction).**
  * Requesting one independent neighbour observation cut observation-limited loss from 1.46 to 0.45, while
    re-processing the same data with the specialist left it at 1.46.
  * The converse holds for transformation-limited items: recruit 0.91, request 1.38.
  * Waiting helped only wait-limited items (1.16 → 0.52); escalation to the pooled-experience processor
    helped experience-limited items most (1.39 → 1.10); nothing helped the unobservable class.
  * Activating more processors is therefore not a universal remedy: recruiting by default was worse than the
    best policy at every price (D-3 met).
* **But a deployable policy could not exploit this when the class was hidden (D-2 not met).**
  * In the mixed stream the best deployable policy at every price was to decide or abstain on cheap evidence
    ("none", objective 1.48). That is only 0.02 better than abstaining on everything (1.50).
  * The learned contextual policy was 12 %, 51 % and 144 % worse than "none" at λ = 0.02, 0.1 and 0.3,
    because exploring five actions in 24 contexts with delayed partial labels costs more than it learns.
  * A privileged oracle that knows the class gains only 7 % at the lowest price.
  * The per-item counterfactual bound (1.04) shows large headroom that the observable context cannot
    identify.
  * In absolute terms the mixed task is close to the abstention floor for every deployable policy.
* **Saturation (D-5): not evaluable as designed.** The tuned confidence bands already acted on 89 % of items at
  base, so a 1.5× rise was impossible. Under the noise shift every band policy was worse than "none".

## E — scaling and failure

* **Scaling (E-1; from B, N = 8 → 64).**
  * Continuous collection costs about one transmission per node-block at every size: 674–737 per correct
    detection.
  * CET's cost per correct detection grew 2.8× (70 → 195) as routes lengthened.
  * The directory's grew least (61 → 74), and was the lowest at every size.
  * ADAPT's grew 1.8× (92 → 165); flooding's grew 2.8× (421 → 1164).
  * No decentralized architecture met the "more efficient at scale" rule. The directory came closest:
    0.38× CET's cost, but 0.034 lower macro recall, just outside the 0.03 margin.
* **Failures (E-2).** No condition favoured ADAPT (0/12). The best conventional scheme (usually CC or CET) led it
  by 0.03–0.13 matched-FA macro recall.
  * Bandwidth (12 values per node per block) broke continuous collection (0.41) because concatenated packets
    near the sink exceed capacity; event-triggered schemes were unaffected.
  * Starvation (2 originated messages per node per 100 blocks) hit centralized schemes hardest (CC 0.12,
    CET 0.18). Schemes that decide locally kept 0.33–0.40, and the directory was best.
  * Latency of 2 blocks per hop cut every delivered recall to 0.38–0.51.
  * Sensor drift and correlated noise doubled false alarms at fixed thresholds for every scheme.
* **Previously irrelevant observations (E-3).** When new partner pairs appeared at T/2, every scheme detected
  4–8 % of the new CF events in the remaining 1500 blocks. ADAPT (5 %) was not faster than the directory's
  re-planning (8 %). Neither discovers new structure within an episode at these rates.
* **Statistical saturation (E-4).** Noise × 1.5 after tuning pushed every architecture to 100–194 false alarms
  per node per 10⁵ blocks.
  * Event-triggered traffic rose 2.2–2.6×; ADAPT's rose 4.2×, because its exploration beacons scale with
    exceedances.
  * Continuous collection does not saturate in traffic, but does in false alarms.
* **What local decision-making retains (E-5).** During a partition, or with slow links, decisions made at the
  nodes still happen in time.
  * During a partition the directory and ADAPT detected 0.63 and 0.56 locally, but delivered only 0.54 and
    0.47 to the sink.
  * Centralized schemes have no local fallback.
  * This is the one place where local processing has a structural advantage, and it belongs to fixed local
    processing with planned links, not to local adaptation.

## Which conventional mechanisms carry forward

* Fixed 1-hop processing with send-on-threshold and send-on-delta exchanges, for local, 1-hop and weak-diffuse
  tasks.
* Long-range links for hidden relations, **planned centrally from unlabelled co-activation statistics** and
  re-planned from a sparse survey.
* Central event-triggered processing where an extra round trip is acceptable.
* Alarm decisions at the node when the sink may be unreachable.
* Confidence-based decisions with an explicit abstain option, rather than recruiting more processing by
  default.
* Not supported here: local adaptive topology, conventional flooding (dominated), and the fixed two-level
  hierarchy (cluster boundaries cut 1-hop coincidences: CN 0.35).

## Deviations, limitations, disclosures

* **Post-run correction that changed a verdict (C-3 / C-1).**
  * The first held-out run of `run_c.py` counted an X event as "not involving" an ablated node even when that
    node was the event's context source. A context source is one of the event's sensors under the
    preregistered definition. With the bug, C-3 (dominance) and therefore C-1 (learned specialization) were
    mechanically *met*.
  * After the fix (one line in `run_c.py`, then C was re-run), both are *not met*. Nothing else changed:
    C-1/C-2/C-4 numbers are identical.
  * The superseded output is kept as `C/ablation_run1_superseded.csv`.
  * C-1's preregistered rule cannot tell functional specialization from random incomplete discovery. The
    interpretation above is ours, not part of the rule.
* **Added after the runs.**
  * `scripts/bounds_conditions.py`: the preregistration asked to repeat A-1 under `noise_corr` and
    `common_mode`, but `run_ab.py` computed bounds for the base noise model only.
  * `scripts/plot_g1b.py`.
  * `scripts/explore_adapt_burnin.py`, which is **exploratory**. It ran on 6 eval deployments. Scored episodes
    differ between development lengths, so compare ADAPT with CDIR within a row, not across rows. Macro recall:
    ADAPT 0.62 / 0.70 / 0.69 and CDIR 0.68 / 0.71 / 0.70 with 8 / 16 / 32 development episodes. X recall:
    ADAPT 0.22 / 0.48 / 0.52. Transmissions per block: ADAPT 4.7–5.3, CDIR 2.7–2.8.
* **D-5** could not test saturation as designed (see D).
* **Tuning budget.**
  * ADAPT had the largest grid (12 settings), CC none, and CET, FLN and CDIR 3 each. The asymmetry favours
    ADAPT.
  * The send-on-delta level parameters (δ = 0.2, every 10 blocks) were fixed in development, not tuned.
* **Approximations.**
  * Bandwidth loss uses per-node average load (Poisson) and ignores ADAPT/CDIR link and adaptation traffic
    in the load, which is in their favour.
  * Correlated losses across destinations share one random draw per source message.
  * Route repair takes a fixed 20 blocks.
  * The analytical bound is optimistic and its W formula is approximate under the slow common mode.
  * The operator's alarm deduplication for false-alarm counting is free.
* **REF_S in `structure_change`** knows only the original structure, so it is not a bound there.
* **Single synthetic choices.** Graph model, event rates, amplitudes, false-alarm target, costs and loss weights
  are single settings. ADAPT's rules (beacon floods, lift thresholds, link caps) are one design; a better local
  discovery rule (for example gossip-based sampling with shared statistics) could change B and C. CDIR's survey
  rate and re-planning period were not tuned either.
* **No energy, anywhere.**
