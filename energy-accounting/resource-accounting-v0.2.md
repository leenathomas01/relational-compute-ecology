# Resource accounting, v0.2 extension

Added 2026-12-11 for the v0.2.0 checkpoint. This extends, and does not replace, the founding
[complete-cost protocol](README.md) ("Complete cost or it doesn't count"), whose rules on measured energy, boundaries,
Landauer's bound and extrapolation remain in force. It records how the first numerical programme had to account for
costs, and states the accounting that the [v0.2.0 architecture](../architecture/v0.2.0.md) requires.

> **Modeled counts are not measurements.** Every number from the numerical programme — operation counts, stored
> values, messages and transmitted values, coupling interactions, integration steps, calibration samples, impairment
> units and price-space shares — is a count inside a simulation. None is energy, power, time on hardware or money.
> Converting them requires measured costs per unit on a specific implementation, which the project does not have.

## 1. Declare the boundary first

Every comparison states, before results:

* **the system**: what is being designed and compared;
* **the service**: the metric, quality floor, deadline and availability that every compared design must meet;
* **the boundary**: which resources are inside (charged), which are external but affected (charged as burden), and
  which are excluded (named, with the reason);
* **the horizon**: the operating period and number of executions over which one-off costs are amortized;
* **the users**: how many tasks share any infrastructure that is charged.

The answer can depend almost entirely on the boundary. In G1G, borrowing an existing structure was the cheapest
eligible method in about a fifth of sampled price space when the structure was treated as sunk, and in 0–3 % when its
elements were charged.

## 2. Resource categories (non-overlapping)

Each counted event is assigned to exactly one category. Where an event could belong to two, the first matching
category in this list takes it.

| # | Category | Includes | Programme examples |
| --- | --- | --- | --- |
| 1 | **External impairment and release** | Burden imposed on the function of anything outside the system; time and cost to return it to its prior state | Ladder occupant deviation; line traffic power budget; 2486-sample release (G1G) |
| 2 | **Infrastructure and lifecycle** | Elements built or reserved for the task, ports, fabrication, maintenance, replacement, amortized over lifetime and users | 370 and 120 constructed elements for an internal copy of the physics (G1G B-3) |
| 3 | **Calibration and relationship discovery** | Identification, exploration, setup traffic, transfer, recalibration, probing | 34 000 / 39 000 setup transmissions (G1B); 1488 driven calibration samples (G1G); exploration in utility recruitment (G1A D) |
| 4 | **Monitoring and selection** | Triggers, gates, verification, rejection checks, bookkeeping, training of selection rules | Value-of-computation training (G1F F); 17 333 neighbour reads for a local trigger (G1C); verification samples (G1G C-2) |
| 5 | **Redundancy and fallback** | Warm standby buffers, duplicate paths, fallback models kept ready | 400-value warm buffer under intermittent access (G1G C-3) |
| 6 | **Actuation** | Driving the environment or an external structure | One actuated sample per output when borrowing (G1G) |
| 7 | **Observation** | Sensing, sampling, conversion, front-end operations | Comparators, baselines, continuous ADC for pre-trigger buffers (G1A A-1) |
| 8 | **Communication** | Messages and transmitted values including headers, timestamps and identifiers | Metadata 70–83 % of transmitted values (G1B) |
| 9 | **Internal computation and storage** | Operations and held values inside the system boundary | Downstream detector operations (G1A); decoder operations and stored values (G1G) |

Three **perspectives** are reported side by side, never merged:

* **Internal consumption**: category 9 only. Useful for comparing internal designs; misleading alone, because it hides
  relocation.
* **Marginal additional consumption**: the change in categories 1 and 3–9 against a stated baseline, with existing
  infrastructure treated as sunk.
* **Total infrastructure and lifecycle**: all nine categories, with category 2 amortized over a stated lifetime and
  number of users.

## 3. Task-constrained optimization

Let d be a design from the admissible set D, R(d) ∈ ℝⁿ its resource vector over the declared horizon (one entry per
category, or finer), and Q(d), L(d), A(d), I(d) its service quality, latency, availability and external impairment.

```
choose d ∈ D to minimize R(d)            (vector; Pareto sense)
subject to   Q(d) ≥ q*                   (quality floor, measured independently)
             L(d) ≤ L*                   (deadline)
             A(d) ≥ A*                   (availability, including access interruptions)
             I(d) ≤ I*                   (admissible external impairment)
             safety envelope respected   (enforced independently of d)
```

**When prices are unknown** — the normal case before physical measurement — report the **Pareto frontier**: the designs
not dominated on every entry of R at equal service. Report which designs are dominated and by what. A design that lies
on the frontier only because one cost is assumed free must say so.

**When a scalar cost is used**, write it as

```
C(d; p) = Σ_k p_k · R_k(d)  +  Σ_j p_j · R_j^once(d) / N(d)
```

and state, for every term: the unit of R_k (operations, values per sample, messages, joules, …), the unit and source of
the price p_k (measured, datasheet, assumed), the boundary, the amortization count N, and that the categories do not
overlap. A scalar without these is not interpretable.

**When prices are uncertain**, report the share of a stated price distribution Π in which each design is the cheapest
eligible one, P_{p∼Π}[d = argmin C(·; p)], together with Π itself (G1G F used 4000 log-uniform price vectors over
declared ranges). The share describes Π, not the world. The transferable result is the **break-even condition**, written
symbolically.

### Break-even conditions from the programme

* **Founding toy model (unchanged).** E_RCE / E₀ = (1 − f) + f/k + h; break-even h < f(1 − 1/k). Hypothetical numbers.
* **Event-triggered front end (G1A).** Ignoring link and overhead terms, event-triggered detection is cheaper than
  continuous detection only if one front-end operation costs less than about 17× a downstream operation (about 5× for
  the adaptive hierarchy). Only a physical measurement can place a real front end against that ratio; this is HW01's
  question.
* **Borrowed delay line (G1G).** Per output sample, borrowing beats the internal buffer iff

  p_mem · 350 > p_op · 18 + p_act + p_obs + 0.5 · p_imp + [(p_act + p_obs) · 1488 + p_op · 3.8 × 10⁶ + 2 · p_port] / U

  (plus p_mem · 370 / users under the total perspective), plus verification, and, under intermittent access, a warm
  fallback whose 400 values cancel the left-hand side.

## 4. Avoided versus relocated computation

| Term | Definition (at equal service, over the declared boundary) |
| --- | --- |
| **Avoided** | Total resource use falls: no category increases enough, inside or outside the boundary, to offset the reduction |
| **Relocated** | A reduction in one category or location is offset, partly or wholly, by an increase elsewhere: another category, another processor, the front end, or an external resource |
| **Deferred** | The cost is postponed (for example to calibration or release) and appears later in the same horizon |
| **Externalized** | The cost falls on something outside the boundary that the comparison did not charge — not permitted by this protocol |

Examples from the programme:

| Mechanism | Classification | Evidence |
| --- | --- | --- |
| Threshold + persistence instead of learned detector banks | Avoided (modeled downstream operations about 7–24× lower at matched quality) | G1A A-5 |
| Bounded 60-value store instead of a complete history | Avoided | G1A C-1 |
| Reduced-order model instead of the full model | Avoided | G1F B-3 |
| Event-triggered detection, adaptive hierarchy | Largely relocated to the front end (comparators, baselines, continuous ADC, buffers) | G1A A-1 |
| Value-of-computation trigger | Relocated to training and monitoring, which cost more than always-on over the evaluated deployment | G1F F |
| Offloading the delay task | Relocated to a remote processor (400 values held remotely) | G1G B-5 |
| Borrowing a delay line | Relocated to actuation, observation, calibration, verification, impairment and release; storage saving removed by a warm fallback under intermittent access | G1G B, C-3 |
| Oscillator best-so-far quality | Relocated to a global digital evaluation | G1C B-4 |

## 5. Reporting checklist

For any comparison that claims a resource advantage:

- [ ] Boundary, service, horizon and users declared before results.
- [ ] Strongest competent conventional comparator included, with its tuning budget.
- [ ] All nine categories reported (zero where zero), with internal, marginal and total perspectives separate.
- [ ] Avoided, relocated and deferred costs identified.
- [ ] Calibration, discovery, monitoring, selection and fallback charged to the design that needs them.
- [ ] External impairment bounded and charged; release time reported.
- [ ] Pareto frontier shown; any scalar has units, prices with sources, boundary and amortization stated.
- [ ] Modeled counts labelled as modeled; physical quantities only from measurement, with instrument and calibration.
- [ ] Sensitivity of the conclusion to prices, horizon and boundary shown.
