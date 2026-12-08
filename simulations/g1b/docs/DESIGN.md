# G1B design notes

## Why this module

G1A found that conventional components (coincidence threshold + persistence, send-on-delta, bounded event
stores, confidence-band escalation) do most of the avoiding at a single node, and that gating relocates work and
saturates under noise. G1B moves the question from one node to a network: when useful information is spread over
nodes, which organization of computation combines it at least cost — central, hierarchical, fixed local,
conventional message passing, centrally planned links, or links that nodes discover for themselves?

## What makes a task need coordination

Six event types have different information locality: L is local, CN and P need one-hop combination, W needs
spatial and temporal integration of a weak offset, CF needs two nodes that are 3–5 hops apart and whose relation
is hidden, X needs a remote context state that changes the meaning of a local observation. A full-information
reference with privileged structure (REF_S), one with learned structure (REF_L), a no-communication reference
(LOCAL0) and an analytical bound separate observation, experience, processing and coordination limits.

## System boundary and delivery

```
 node front end (all archs)        | network (shared routing layer)        | deciders                | operator (sink)
 transient, level, context state,  | broadcasts, routed unicast, floods,   | node / head / sink      | receives alarms,
 threshold exceedances, triggers   | latency per hop, loss under bandwidth, | compute the same scores | scores only
 (charged per node-block)          | budgets, failures, partitions         | with what has arrived   |
```

Every architecture's decider sees only what its messages delivered (censored at the send threshold, delayed by
hops, lost when paths are broken or capacity is exceeded). Alarm arrival at the sink is a separate timestamp from
the observation time and from the local decision time.

## Adaptive topology (ADAPT)

Local rules only: sample own exceedances as beacons (probability ε, TTL h), count coincidences with own
exceedances in a bounded table, subscribe when the lift is high, re-check the lift on the full stream, drop weak or
silent links; trigger queries find context sources. The conventional comparator CDIR does the same job with a
central directory (development reports, installation messages, periodic survey and re-planning), so the
comparison isolates *local* adaptation, not the existence of links.

## Experiment D

A separate item-level simulator makes the bottleneck class explicit and known to the scorer but never to the
deployable policies, so that "recruit more processing", "ask another node", "wait", "escalate" and "abstain" can be
compared when each is, by construction, the useful one for some items.
