# G1.2 design notes

## Isolating the G1.1 confound

G1.1's online RCE (AI ≈ 0.03) and its offline feature feedforward (AI ≈ 0.63) differ in three
ways. G1.2 holds two fixed while varying the third:

| factor | held fixed | varied |
| --- | --- | --- |
| structure | fixed PID backbone + additive feedforward for every G1.2 arm | only in the historical G1.1 references |
| representation | 60 standardized features, causal in the cue only, equal tuning budget | tdl, rcb, efb, trb, lres, nres (A); 12 kinds (C) |
| target | S1 privileged vs S2 observable vs S2a closed-loop error | — |
| algorithm | same development samples, same delayed-label timing | ridge, NLMS, RLS, filtered-x (open/closed), cue-gated |

Because features depend only on the cue, information access is matched by construction, and a
frozen feedforward is an exogenous sequence, so all frozen arms are evaluated in one batched
closed-loop simulation with the same seeds.

## Supervision signals

* `dhat_i = d_i + (n_{i+1} − a n_i)/(1 − a)`, `a = exp(−Ts/τ_p)`: the nominal disturbance observer
  `(y_obs[i+1] − a y_obs[i])/(1 − a) − g u_a[i]` evaluated in closed form (equality is a test).
  It is observable one sample after `i`, so the S2 label for features at `j` (`t2_j = −dhat_{j+D}/g`)
  is available at `j + D + 1`. S1 labels are given the same timing for online learners.
* Filtered-x with `closed` eligibility propagates each feature through a copy of the nominal
  PID+plant loop (the sensitivity of the closed-loop output to the feedforward), which is what
  the tracking error actually responds to; `open` uses the plant model alone (G1-style).

## Representations

Conventional banks are computed by causal filters on the cue (tdl/rcb via the G1.1 code; trb = rcb
on relu(c − θ); efb/refb log-spaced exponential filters; sefb = tanh(gain · efb)). Reservoir-type
representations share one instrumented leaky network: `τ ẋ = −x + f(κ W z + s B_c c + b)` with
`f` linear or tanh, `W` on or off (recurrence), one τ or the G1 multi-timescale τ, and optional G1
fatigue. The network tracks the running `max |x|` over every sample — the quantity G1.1's
`max_abs_x` was meant to report.

## Streams (B)

A stream concatenates the events of a long `3_cue` episode with a stationary twin that shares the
non-event disturbance and noise. Per-event edits implement dropout, a misleading switch (pulses
removed after `switch_t`, cues kept), quiet gaps (cues and pulses removed) and weak cues (cue
scaled by U(lo, hi)). Learning is online in closed loop: the feedforward applied at each sample is
the learner's current prediction.

## Coupling accounting (D)

Messages are counted where they cross the modeled coupling: a communication event is a sample in
which anything is sent; channel messages count values sent (2 per event). Gate-open fraction is
reported separately (SoD has no gate). Detector cost is an analytic operation count per sample.
These are model quantities for comparing policies, not energy or hardware cost.
