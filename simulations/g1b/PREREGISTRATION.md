# G1B preregistration — emergent coordination, information locality and adaptive computational topology

Committed **before any G1B run on held-out (`eval`) seeds**. Code, configuration (`configs/base.toml`) and
tests are frozen by the same commit. During development only the `test` split was used (`--quick`); none of
those numbers is reported. Anything not specified here is exploratory and will be labelled.

Digital simulation only. **No energy, no physical cost, no hardware, data-centre or intelligence claim.**
Transmissions, values, operations and stored values are modeled counts and are never converted to joules.
RCE is treated as substrate-agnostic. G1–G1A code, results, errata and negative evidence are not modified.

## Question and hypothesis under test

Can a network of individually simple nodes discover useful coordination patterns, reduce unnecessary
communication and reorganize after disruption without a costly central coordinator? The hypothesis concerns
the *organization* of computation, not the superiority of any processor: **local adaptive organization
(ADAPT) provides independent utility after information access, communication and coordination costs are
accounted for.** It is falsified for these tasks if fixed local processing or conventional distributed or
centralized schemes match or dominate it at equal or lower cost; in that case the simpler scheme is
recommended.

Four bottlenecks are kept apart: transformation-limited (information present, needs processing),
observation-limited (measurements insufficient), experience-limited (too few examples to learn the needed
structure), coordination-limited (information exists across nodes but is not combined).

## Common rules

* Fresh seeds: `base_seed = 20261212` (G1 …08, G1.1 …09, G1.2 …10, G1A …11). Disjoint `dev`, `tune`,
  `eval`, `test` streams via `SeedSequence(base_seed, spawn_key=(split, N, deployment, episode, component))`.
* A *deployment* = network + hidden structure (long-range partner pairs, context groups). Tuning uses 6
  `tune` deployments; evaluation uses fresh `eval` deployments (12 for A/B, 8 for C/E). Each deployment has
  8 development episodes (unlabelled learning / burn-in, the same data for every architecture) and 2 scored
  episodes of 3000 blocks.
* Equal permissible access: identical node front end (transient stream, threshold exceedances, send-on-delta
  level mean every 10 blocks with δ = 0.2, context state with hysteresis), identical score definitions and
  alarm rule, identical objectives, deadlines and false-alarm target, identical development data, the same
  shortest-path routing layer and per-hop latency. Architectures differ only in where scores are computed
  and which messages reach that decider. Ground truth (event lists, hidden structure) is outside the system
  boundary and used only for scoring and labelled diagnostics; a test checks that no deployable architecture
  reads the hidden structure.
* The operator at the sink scores alarms but performs no coordination. Alarm delivery to the sink is charged
  (hops × values) to every architecture that decides away from the sink.
* Operating point: per architecture and event type, the alarm threshold is the lowest giving ≤ 10 false
  alarms per node per 10⁵ blocks on the tune deployments (tune thresholds; reused unchanged on held-out
  deployments and conditions). Matched-false-alarm recall (thresholds re-calibrated on held-out episodes to
  the same target) is reported alongside and labelled.
* Primary quality: event-level recall of *observed* events (events whose required sensors were not dropped
  out) delivered to the sink by the type's deadline; also locally-detected recall (decision before the
  deadline regardless of delivery), latency (arrival − onset; observation and arrival timestamps are kept
  separately), false alarms per node per 10⁵ blocks. Macro recall = mean over evaluable types (≥ 30 observed
  events in the cell). **Quality floor:** an architecture's result counts as useful only if its macro recall
  ≥ 0.5 and every evaluable type's held-out false-alarm rate ≤ 2 × target; matched poor performance is not
  evidence of usefulness.
* Resource ledger (modeled counts): transmissions by purpose (data / adaptation, survey and planning /
  alarms), receptions, payload values and metadata values (source id, observation timestamp, channel/type id
  per transmission; +2 for floods, +1 for routed unicast; one channel id per value when values are
  concatenated), originated messages, continuously active front-end updates, score evaluations, learning and
  link bookkeeping operations, storage (busiest unit and network total), learned state (counter tables, link
  tables), links formed and dropped, and development-phase (setup) costs separately. Reported per block, per
  node-block, per event and per correctly detected event.
* Uncertainty: 95 % bootstrap over deployments (clusters; paired where architectures share deployments).
* Analytical bounds, privileged references and deployable results are reported in separate tables.

## Environment (configs/base.toml)

Random geometric graphs (mean degree ≈ 6) with N ∈ {8, 16, 32, 64}; the sink is the node nearest the
centre. Observations are standardized block statistics: AR(1) node noise (ρ 0.2) with a common mode within
four spatial noise regions (variance fraction c = 0.1), single-node nuisances (0.004 per node-block, amplitude
2–3.2), trigger-like decoys (0.0003, 4.6–5.4), sensor dropouts. Six event types:

| type | generation | information locality |
| --- | --- | --- |
| L | one node, two blocks, amplitude 6.2–8 | local |
| CN | centre + two neighbours, same block, 3–3.6 | 1-hop combination |
| CF | hidden partner pair 3–5 hops apart, same block, 3–3.6 | long-range, structure must be learned |
| P | single-node front moving one hop every 2 blocks along a 5-node random path, 2.8–3.4 | 1-hop spatio-temporal sequence |
| W | offset 0.35 for 100 blocks over a 2-hop ball | spatial + temporal integration (weak) |
| X | member trigger (4.6–5.4) is consequential only while its hidden context node is ON (+2 level) | context-dependent, long-range |

Redundant observations (overlapping neighbourhoods, coincident nodes) and complementary ones (partners,
context sources) are both present; decoys make part of X fundamentally ambiguous (precision ceiling reported).

## Architectures (B) — identical access, objectives and limits

| ID | description |
| --- | --- |
| CC | centralized continuous: every node's value every block to the sink (tree collection with concatenation) |
| CET | centralized event-triggered: exceedances (> θ_s), level means (send-on-delta) and context-state changes routed to the sink |
| FLN | fixed local processing: each node decides from its own data + 1-hop broadcasts |
| DMP | conventional message passing: FLN messages flooded with TTL h ∈ {2, 3}; structure learned within h hops |
| HIER | fixed two-level hierarchy: cluster heads decide local types; heads forward isolated exceedances and states to the sink for long-range types |
| CDIR | conventional adaptive routing with a central directory: links learned centrally from reported development data, installed, re-planned every 1000 blocks from a 1-in-5-block survey |
| ADAPT | locally adaptive topology: FLN + ≤ 3 long-range subscriptions and ≤ 1 context subscription per node, discovered by ε-sampled TTL-h beacon floods and trigger queries, promoted on local coincidence lift, dropped on low lift or silence; no global instruction, labels, hidden structure or future information |
| REF_S | *diagnostic, privileged*: full information, zero latency, true hidden structure |
| REF_L | *diagnostic*: full information, zero latency, structure learned centrally from development data |
| LOCAL0 | *diagnostic*: no communication (own data only, context-blind) |

Structure learning (all architectures, unlabelled, within each decider's view): long-range pairs = nodes ≥ 3
hops apart with ≥ 6 co-exceedances (> 2.5) and lift ≥ 4; context source = node with ON fraction ≥ 0.1 whose
state is most elevated at the node's own triggers (lift ≥ 1.5, ≥ 8 triggers).

**Tuning budget** (tune deployments, N = 32, ≤ 12 settings each): θ_s ∈ {1.8, 2.1, 2.4} for every event-
triggered architecture; DMP × h ∈ {2, 3}; HIER × clusters per node ∈ {0.125, 0.25}; ADAPT × ε ∈ {0.1, 0.3} ×
TTL ∈ {3, 5} (12 settings — the largest budget, in ADAPT's favour). CC has no setting. Selection: highest tune
macro recall, then the cheapest setting (transmissions per block) within 0.02 of it. Thresholds are then
re-tuned per size on tune deployments.

## Experiment A — information map

Per type and size: analytical bound P_D (known affected node-blocks, true covariance, matched per-test
false-alarm rate; optimistic), REF_S, REF_L, LOCAL0, CC recall; information accessibility (did the required
data reach a decider) for each architecture.

* **A-1 (observability).** A type is *observable* at N = 32 if mean bound P_D ≥ 0.5 and REF_S recall ≥ 0.5;
  otherwise *observation-limited*. Repeated under `noise_corr` and `common_mode` (E).
* **A-2 (bottleneck map, mechanical).** For each observable type at N = 32: *processing gap* = bound − REF_S
  (≥ 0.2 → transformation-limited at the score level); *experience gap* = REF_S − REF_L (≥ 0.1 with CI
  excluding 0 → experience-limited); *coordination requirement* = REF_L − LOCAL0 (≥ 0.2 → needs combination);
  *deployable coordination gap* = REF_L − best deployable recall (≥ 0.1 with CI lower bound > 0 →
  coordination-limited under every deployable architecture).
* **A-3 (access vs processing).** Accessible fraction and recall given access per architecture and type
  (descriptive; separates "data never arrived" from "arrived but not detected").

## Experiment B — coordination architectures (N = 32 primary; all sizes reported)

"X beats Y": (Δ macro recall ≥ −0.02 and tx/block ratio X/Y ≤ 0.7) **or** (Δ macro ≥ +0.05 with paired CI
lower bound > 0 and tx ratio ≤ 1.2); X must meet the quality floor.

* **B-1 (beyond established distributed algorithms).** Met if ADAPT beats FLN, and beats DMP and HIER (each
  that meets the floor).
* **B-2 (without a costly central coordinator).** ADAPT vs CET, CC and CDIR with the same rule; "local
  adaptation needed" is claimed only if ADAPT beats CDIR.
* **B-3 (recommendation).** Among deployable architectures meeting the floor, the cheapest (tx/block) whose
  macro recall ≥ best − 0.03 is recommended. If it is not ADAPT, that architecture is recommended instead.
* **B-4 (coordination-limited types).** CF and X recall of every architecture vs REF_L (paired CIs).
* **B-5 (audit).** Accessible fraction, detected-given-accessible, latency (arrival − onset), metadata share
  of values, setup costs.

## Experiment C — emergent specialization (N = 32, 8 eval deployments)

Roles: links provided / held, context links provided / held. Fixed properties: sensor access (true partner,
context source, member, exceedance rate) and position (degree, hops to sink, relay load).

* **C-1 (learned specialization).** Train ADAPT and CDIR on three independent development histories per
  deployment. For each role feature: history share = mean within-node across-history variance / total
  variance; R² of node-mean roles on fixed properties (OLS, pooled). *Learned specialization* is claimed only if
  some role feature has history share ≥ 0.25 **and** 1 − R² ≥ 0.5 **and** C-3 shows causal relevance;
  otherwise roles are reported as explained by sensor access/position (R² ≥ 0.5) or as unstable.
* **C-2 (structure swap).** Re-draw the hidden structure on the same network: Spearman ρ between ADAPT
  provider role and the swapped vs original sensor-access indicator. "Roles follow sensor access" if
  ρ(swapped) ≥ 0.5 and ρ(original) ≤ 0.2.
* **C-3 (causal contribution).** Single-node ablations (4 deployments; ADAPT, CDIR, CET, FLN): change in
  detections of events not involving the ablated node as a sensor. *Dominant* if the top-3 ADAPT providers'
  mean loss is ≥ 2× the median node's.
* **C-4 (reorganization).** Remove 3 nodes at T/3 (top ADAPT providers / top relays / random). Recovery ratio
  = recall of observed CF + X events in [2T/3, T) ÷ recall in [0, T/3). ADAPT "reorganizes" if its ratio ≥ 0.8
  and ≥ CDIR's + 0.05 in the relay and random modes. Losses of removed sensors are excluded (unobservable) and
  reported separately from coordination losses.
* **C-5** Response selectivity (alarm-type distribution per node), diversity and redundancy: descriptive,
  against FLN/CET (fixed roles) and CDIR (conventional adaptive routing).

## Experiment D — recruitment versus observation

Item-level decisions with hidden bottleneck class T (transformation), O (observation), W (wait), E
(experience), N (neither); actions recruit / request / wait / escalate / abstain, costs 4 / 2 / 0 (+3 windows
delay) / 10 (+2 windows) resource units, delay price 0.15 per window, losses miss 10, false alarm 3, abstain
1.5; prices λ ∈ {0.02, 0.1, 0.3}. Pure-class streams and a mixed stream; 2 dev streams (posterior fit), 4 tune
streams (parameters), 16 held-out streams. Policies: none, always_X, band_X, cascade, learned (contextual
ε-greedy, exploration and bookkeeping charged), oracle_class (privileged), counterfactual (privileged bound).

* **D-1 (new observation vs reprocessing).** Pure O stream: forced request lowers loss by ≥ 0.2 while forced
  recruit changes it by ≤ 0.05; analogous checks for T (recruit ≥ 0.2, request ≤ 0.05), W (wait ≥ 0.2,
  recruit ≤ 0.05), E (escalate ≥ 0.2 and at least twice the recruit improvement — the observable
  structured-energy flag summarizes residual energy, so local reprocessing is not exactly uninformative for E)
  and N (every action within 0.05). This verifies the simulator's construction, not a discovery.
* **D-2 (deployable routing earns its overhead).** Mixed stream: at ≥ 2 of 3 prices the best of {learned,
  cascade} beats the best single-action policy ({none, always_X, band_X}) by ≥ 2 % objective with paired CI
  excluding 0.
* **D-3 (recruitment by default).** band_recruit worse than the best deployable policy at every price (CI
  excluding 0) → "activating more processors" is not a universal remedy here.
* **D-4 (oracle headroom).** Fraction of the (none → oracle_class) improvement captured by the best deployable
  policy; counterfactual reported as a bound.
* **D-5 (saturation).** Mixed stream with noise × 1.5 after tuning: band policies' action rates rise ≥ 1.5×
  and their objective is worse than none → statistical recruitment saturation.

## Experiment E — scaling and failure

Sizes from B. Conditions at N = 32 (one factor at a time): grid and small-world topology, latency 1 and 2
blocks/hop, bandwidth 12 values/node/block, starvation (2 originated messages/node/100 blocks), noise
correlation c = 0.4, slow common mode + regional offset steps, event rarity × 0.25, 10 % node failures at T/3,
20 % link failures, drift on 10 % of nodes, a partition for the middle third, saturation (noise × 1.5 after
tuning), structure change (new partner pairs at T/2).

* **E-1 (communication scaling).** tx per block, per node-block, per event and per correctly detected event vs
  N. A decentralized architecture is "more efficient at scale" only if at N = 64 its tx per correct detection
  ≤ 0.8 × CET's with macro recall ≥ CET's − 0.03.
* **E-2 (robustness).** Matched-FA macro recall per condition. ADAPT "more robust" in a condition if it exceeds
  the best conventional deployable architecture (CC, CET, FLN, DMP, HIER, CDIR) by ≥ 0.05 with CI lower bound
  > 0; claimed overall only if this holds in ≥ half of the failure conditions.
* **E-3 (previously irrelevant observations).** Structure change: CF recall after T/2 for ADAPT vs CDIR and the
  static learners (CET, CC); ADAPT advantage if Δ ≥ 0.1 with CI lower bound > 0 against each.
* **E-4 (saturation).** Tune-threshold false-alarm rate and tx ratio vs base; an architecture saturates if
  tx ratio ≥ 2 or false-alarm rate ≥ 5 × target.
* **E-5 (partition / latency).** Delivered vs locally-detected recall: what local decision-making retains when
  the sink is unreachable or slow.

## Reporting

`scripts/criteria.py` is committed with this preregistration and implements these rules; operational choices are
marked [interp]; any change made after held-out runs is listed in the report as a deviation. The report answers which bottleneck limits each task, whether
adaptive topology adds utility beyond fixed local processing, conventional distributed algorithms and central
coordination after full accounting, whether specialization is learned or inherited from access/position, how
recruitment compares with observation, and what scales or fails — and recommends the simplest adequate
architecture if ADAPT does not earn its place.
