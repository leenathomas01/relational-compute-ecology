# G1A design notes

## Why a new module

G1–G1.2 asked whether a particular reservoir controller works; G1.2 concluded that conventional feature
banks do better and that fixed gates saturate at high noise. G1A drops the reservoir and asks a
substrate-agnostic question: which computation, storage and communication can be *avoided* without
losing a specified capability, and which savings are illusory (relocated, or bought by desensitizing).

## Cost model and system boundary

```
 sensor front end            | link                  | downstream                     | overhead
 ADC conversions             | messages              | feature updates                | monitoring (baselines,
 comparator evaluations      | values (payload)      | scorer multiply-accumulates    |   noise floors)
 continuous state updates    |                       | active-node samples            | gating, learning,
 pre-trigger buffers         |                       | persistent / temporary storage |   recruitment bookkeeping
```

* A filter that evolves continuously (whether imagined as analog or digital) is charged one state
  update per sample; it is not free because it is "physical".
* Digitally suspended computation is charged only while active, but its wake-up costs (buffer replay,
  burst payload) are charged at every wake.
* Transmitting a pre-trigger window costs its full payload (values), not one message.
* Pre-trigger buffering requires continuous ADC sampling at the front end: event triggering moves
  conversion cost to the sensor; it does not remove it.

## Matched access and selection

All architectures see the same channels and the same observable objective schedule; training labels
come from the same development episodes. Gated architectures must stay within 0.02 tune recall of
their always-on counterpart before cost is considered, so their savings cannot come from
desensitization. Alarm thresholds are fixed on the tune split at 4 false alarms/h and reused under
every held-out condition (deployment shift is part of the test); recall at a held-out matched false
alarm rate is reported alongside.

Decision alarms are upward threshold crossings with a refractory period, so a FROC built from them is
not necessarily monotone in the threshold; recall at a target false-alarm rate is the best recall among
thresholds meeting the target.

## Gate theory (B)

Retriggerable hold of N samples, C independent channels, per-sample crossing probabilities p_c:
P(open) = 1 − ∏(1 − p_c)^N. With AR(1) noise of lag-1 correlation ρ the "below threshold" indicator is
approximated as first-order Markov: P(closed) ≈ [P(b) · P(b | b)^(N−1)]^C with P(b | b) from the
bivariate normal. Heavy tails change p_c; a nonstationary scale gives P(open) = E_σ[1 − q(σ)^N].

## Memory (C)

Three different things are kept apart: fading state (exponential traces: no deletion, everything decays),
explicit memory (buffers and item stores: bounded slots, explicit eviction rules) and persistent learned
parameters (the association learner's counts, with its own forgetting factor). The audit log of every
cue, cause and outcome is outside the system and is the only basis for scoring; the system's own
self-assessment is reported separately to show how rejecting information could flatter it.

## Recruitment (D)

The utility policy estimates, per observable context, the mean improvement in realized loss from
recruiting the specialist, using only labelled items on which it actually recruited it (no
counterfactuals). Unexplored contexts are treated as valuable once; afterwards ε-exploration keeps the
estimates current, and every exploratory call is charged as a call.
