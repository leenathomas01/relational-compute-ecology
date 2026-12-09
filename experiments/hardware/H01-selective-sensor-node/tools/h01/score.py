"""Detection, recognition-latency and characterization scoring against independent ground truth.

Ground truth = the commanded schedule (schedule.json / ground_truth_events.csv), validated by the
independent reference photodiode. Detections = DET marker rising edges observed by the power
meter, mapped into stimulus seconds via align.py.

MATCHING POLICY (preregistered primary policy: "optimal"; audit of 2026-12-09)
-------------------------------------------------------------------------------
Ground-truth items are all scheduled events, including nuisance pulses and events whose delivery
check failed. Each item has
  * an eligibility window  [onset - EARLY, end + LATE[cls]]  (nuisance: end + NUISANCE_LATE), and
  * an anchor: the onset for fast classes and nuisance pulses, the moment the commanded signal
    reaches half amplitude (onset + rise/2) for slow classes.
1. One-to-one. Each detection is credited to at most one item and each item receives at most one
   credited detection. No detection can ever count for two events.
2. Primary policy "optimal": among all one-to-one assignments of detections to items whose window
   contains them, choose one with the maximum number of credited pairs, and among those the
   minimum total |detection - anchor|. Solved exactly (Hungarian algorithm) within each connected
   cluster of overlapping windows. Nuisance pulses and must-detect events are treated
   symmetrically: a detection that could belong to either goes to whichever assignment is optimal
   under the same rule, so the policy does not systematically favour the detector.
   Sensitivity policy "causal_greedy": detections in time order; each takes the eligible unmatched
   item with the latest anchor not after the detection (+EARLY), else the nearest eligible
   unmatched item. Reported alongside; never used for gates.
3. Roles. A credited detection is a HIT (must-detect, delivered item), a NUISANCE ACCEPTANCE
   (nuisance item, a failure) or EXCLUDED (item whose delivery check failed: neither hit nor false
   alarm; the item leaves every denominator). An uncredited detection inside the window of an
   item is a DUPLICATE of the eligible item with the nearest anchor (costed and reported, not a
   false alarm; repeated firing on a nuisance pulse is a nuisance duplicate). Every other
   detection is a FALSE ALARM.
4. Deadlines apply only to the credited detection: detected = credited at all; timely = credited
   and (detection - anchor) <= DEADLINE[cls]. A late credited detection is detected but not timely.
5. Ambiguity is reported: the number of detections whose time falls inside more than one item's
   window, and the number of items whose outcome differs between the primary and the sensitivity
   policy.

RECOGNITION LATENCY vs RETROSPECTIVE ONSET ESTIMATION
-----------------------------------------------------
* Recognition latency = credited DET-marker time - commanded onset (and - anchor for the deadline).
  It is when the system makes its decision available, measured independently by the meter.
* Retrospective onset estimation = the node's own estimate of when the event began (trigger time
  minus its reported onset offset, mapped through the node clock map) - commanded onset. It is a
  characterization quantity, scored by `characterization_errors`, and never mixed into latency.
"""
import math

import numpy as np
from scipy.optimize import linear_sum_assignment

EARLY = 0.050
LATE = dict(strong=1.0, nominal=1.0, weak=1.0, burst_member=0.3, slow=2.0, very_slow=4.0)
NUISANCE_LATE = 0.5
DEADLINE = dict(strong=0.100, nominal=0.100, weak=0.100, burst_member=0.100, slow=1.0, very_slow=1.0)
SLOW = {"slow", "very_slow"}
_BIG = 1e6


# ---------------------------------------------------------------- intervals (descriptive)
def wilson(k, n, z=1.96):
    """Wilson interval treating items as independent. With events clustered within schedules this
    is anti-conservative; gates use stats.clustered_proportion instead."""
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def poisson_rate_ci(k, hours, z=1.96):
    if hours <= 0:
        return (math.nan, math.nan)
    lo = 0.0 if k == 0 else (k * (1 - 1 / (9 * k) - z / (3 * math.sqrt(k))) ** 3) / hours
    k1 = k + 1
    hi = (k1 * (1 - 1 / (9 * k1) + z / (3 * math.sqrt(k1))) ** 3) / hours
    return (lo, hi)


# ---------------------------------------------------------------- windows and matching
def _window(e):
    lo = e["onset_s"] - EARLY
    hi = e["end_s"] + (NUISANCE_LATE if e["cls"] == "nuisance" else LATE[e["cls"]])
    return lo, hi


def _anchor(e):
    return e["onset_s"] + (0.5 * e["rise_s"] if e["cls"] in SLOW else 0.0)


def _eligibility(events, det):
    win = np.array([_window(e) for e in events], float).reshape(-1, 2)
    elig = (det[:, None] >= win[None, :, 0]) & (det[:, None] <= win[None, :, 1])
    return elig


def _components(elig):
    """Connected components of the bipartite eligibility graph (detections x items)."""
    nd, ni = elig.shape
    parent = list(range(nd + ni))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for d, i in zip(*np.nonzero(elig)):
        ra, rb = find(d), find(nd + i)
        if ra != rb:
            parent[ra] = rb
    comps = {}
    for d in range(nd):
        if elig[d].any():
            comps.setdefault(find(d), ([], []))[0].append(d)
    for i in range(ni):
        if elig[:, i].any():
            comps.setdefault(find(nd + i), ([], []))[1].append(i)
    return list(comps.values())


def _assign_optimal(det, anchors, elig):
    pairs = []
    for ds, its in _components(elig):
        sub = elig[np.ix_(ds, its)]
        dist = np.abs(det[ds][:, None] - anchors[its][None, :])
        cost = np.where(sub, dist - _BIG, 0.0)
        r, c = linear_sum_assignment(cost)
        for a, b in zip(r, c):
            if sub[a, b]:
                pairs.append((ds[a], its[b]))
    return pairs


def _assign_greedy(det, anchors, elig):
    taken = set()
    pairs = []
    for d in np.argsort(det, kind="stable"):
        cand = [i for i in np.flatnonzero(elig[d]) if i not in taken]
        if not cand:
            continue
        causal = [i for i in cand if anchors[i] <= det[d] + EARLY]
        if causal:
            i = max(causal, key=lambda k: (anchors[k], -k))
        else:
            i = min(cand, key=lambda k: (abs(det[d] - anchors[k]), k))
        taken.add(i)
        pairs.append((d, i))
    return pairs


def match(events, det_times, policy="optimal"):
    """One-to-one matching (see module docstring). Returns a dict with per-detection role and item,
    per-item credited detection, and ambiguity counts. Detection indices refer to the input order."""
    det = np.asarray(det_times, float)
    n_d, n_i = len(det), len(events)
    anchors = np.array([_anchor(e) for e in events], float)
    elig = _eligibility(events, det) if n_i else np.zeros((n_d, 0), bool)
    pairs = (_assign_optimal if policy == "optimal" else _assign_greedy)(det, anchors, elig)
    item_det = np.full(n_i, -1)
    det_item = np.full(n_d, -1)
    role = np.array(["false_alarm"] * n_d, dtype=object)
    for d, i in pairs:
        item_det[i] = d
        det_item[d] = i
        e = events[i]
        if not e.get("delivered", True):
            role[d] = "excluded"
        elif e["cls"] == "nuisance":
            role[d] = "nuisance_acceptance"
        else:
            role[d] = "hit"
    for d in range(n_d):
        if det_item[d] >= 0 or not elig[d].any():
            continue
        cand = np.flatnonzero(elig[d])
        i = int(min(cand, key=lambda k: (abs(det[d] - anchors[k]), k)))
        det_item[d] = i
        e = events[i]
        role[d] = ("excluded" if not e.get("delivered", True)
                   else "nuisance_duplicate" if e["cls"] == "nuisance" else "duplicate")
    return dict(policy=policy, role=role, det_item=det_item, item_det=item_det,
                n_ambiguous=int((elig.sum(1) > 1).sum()), anchors=anchors)


def score(events, det_times, duration_s, policy="optimal", compare_policy="causal_greedy"):
    """events: dicts with event_id, cls, onset_s, end_s, rise_s and optional delivered (bool).
    det_times: DET times in stimulus seconds. Returns per-class and per-item results."""
    det = np.asarray(det_times, float)
    m = match(events, det, policy)
    per_event = []
    for i, e in enumerate(events):
        d = m["item_det"][i]
        cls = e["cls"]
        rec = dict(event_id=e["event_id"], cls=cls, delivered=bool(e.get("delivered", True)),
                   credited_detection=int(d), n_duplicates=int(np.sum(m["det_item"] == i) - (d >= 0)))
        if cls == "nuisance":
            rec["accepted"] = bool(d >= 0)
        else:
            if d >= 0:
                lat = det[d] - e["onset_s"]
                lat_ref = det[d] - m["anchors"][i]
                rec.update(detected=True, recognition_latency_s=float(lat),
                           latency_from_deadline_reference_s=float(lat_ref),
                           timely=bool(lat_ref <= DEADLINE[cls]))
            else:
                rec.update(detected=False, recognition_latency_s=math.nan,
                           latency_from_deadline_reference_s=math.nan, timely=False)
        per_event.append(rec)
    roles = m["role"]
    hours = duration_s / 3600
    fa = int(np.sum(roles == "false_alarm"))
    out = dict(policy=policy, by_class={}, false_alarms=fa, fa_per_h=fa / hours,
               fa_per_h_ci=poisson_rate_ci(fa, hours),
               duplicates=int(np.sum(roles == "duplicate")),
               nuisance_duplicates=int(np.sum(roles == "nuisance_duplicate")),
               excluded_detections=int(np.sum(roles == "excluded")),
               n_detections=len(det), n_ambiguous_detections=m["n_ambiguous"], hours=hours,
               per_event=per_event, detection_roles=list(roles), detection_item=m["det_item"].tolist())
    if compare_policy and compare_policy != policy:
        m2 = match(events, det, compare_policy)
        out["items_outcome_differs_under_" + compare_policy] = int(
            np.sum((m2["item_det"] >= 0) != (m["item_det"] >= 0)))
    for cls in sorted({r["cls"] for r in per_event}):
        rs = [r for r in per_event if r["cls"] == cls and r["delivered"]]
        n = len(rs)
        if cls == "nuisance":
            k = sum(r["accepted"] for r in rs)
            out["by_class"][cls] = dict(n=n, k=k, acceptance=k / n if n else math.nan,
                                        acceptance_ci_independent=wilson(k, n))
            continue
        k = sum(r["detected"] for r in rs)
        kt = sum(r["timely"] for r in rs)
        lats = np.array([r["recognition_latency_s"] for r in rs if r["detected"]])
        out["by_class"][cls] = dict(
            n=n, k=k, k_timely=kt, recall=k / n if n else math.nan,
            recall_ci_independent=wilson(k, n),
            timely_recall=kt / n if n else math.nan,
            recognition_latency_median_ms=float(np.median(lats) * 1e3) if len(lats) else math.nan,
            recognition_latency_p95_ms=float(np.percentile(lats, 95) * 1e3) if len(lats) else math.nan,
            recognition_latency_max_ms=float(lats.max() * 1e3) if len(lats) else math.nan)
    return out


# ---------------------------------------------------------------- characterization
CHAR_TOLERANCE = dict(baseline_mV=10.0, amplitude_pct=10.0, onset_ms=20.0)


def characterization_errors(events, scored, reports, counts_per_mV, baseline_mV_of=None):
    """Per credited hit, errors of the node's own characterization report.

    reports[k] is the node report for detection k (same order as the det_times given to score();
    the node emits exactly one DET marker and one log record per detection). Each report needs
    t_trigger_s (node trigger time mapped to stimulus seconds through the node clock map, NOT
    through radio arrivals), baseline, amplitude, onset_offset_ms (counts / ms), slow, precursor,
    flags. baseline_mV_of(event) gives the commanded baseline at the event (default 500 mV).
    Only hits are characterized; information retained is scored separately from detection."""
    base_of = baseline_mV_of or (lambda e: 500.0)
    roles = scored["detection_roles"]
    items = scored["detection_item"]
    out = []
    for k, r in enumerate(reports):
        if k >= len(roles) or roles[k] != "hit":
            continue
        e = events[items[k]]
        flags = int(r.get("flags", 0))
        base_unknown = bool(flags & 0x10)
        onset_est = r["t_trigger_s"] - r["onset_offset_ms"] / 1e3
        amp_true_mV = e["amp_uv"] / 1e3
        out.append(dict(
            event_id=e["event_id"], cls=e["cls"],
            baseline_err_mV=(math.nan if base_unknown else r["baseline"] / counts_per_mV - base_of(e)),
            amplitude_err_pct=100 * (r["amplitude"] / counts_per_mV - amp_true_mV) / amp_true_mV,
            onset_estimation_err_ms=1e3 * (onset_est - e["onset_s"]),
            slow_true=e["cls"] in SLOW, slow_reported=bool(r.get("slow", 0)),
            has_precursor=(e.get("precursor_uv", e.get("pre_amp_uv", 0)) or 0) > 0,
            precursor_score=r.get("precursor", 0), baseline_unknown=base_unknown, flags=flags))
    return out


def characterization_summary(errors, tol=CHAR_TOLERANCE):
    """Information-retention metrics (separate from detection quality)."""
    def frac_within(vals, t):
        v = np.asarray([x for x in vals if not math.isnan(x)], float)
        return (float(np.mean(np.abs(v) <= t)) if len(v) else math.nan), len(v)
    fast = [e for e in errors if e["cls"] in ("strong", "nominal", "burst_member")]
    b, nb = frac_within([e["baseline_err_mV"] for e in errors], tol["baseline_mV"])
    a, na = frac_within([e["amplitude_err_pct"] for e in fast], tol["amplitude_pct"])
    o, no = frac_within([e["onset_estimation_err_ms"] for e in fast], tol["onset_ms"])
    slow_acc = (float(np.mean([e["slow_true"] == e["slow_reported"] for e in errors]))
                if errors else math.nan)
    pre = [e for e in errors if e["cls"] in ("strong", "nominal")]
    return dict(n=len(errors),
                baseline_within_tol=b, baseline_n=nb,
                baseline_unknown_fraction=(float(np.mean([e["baseline_unknown"] for e in errors]))
                                           if errors else math.nan),
                amplitude_within_tol=a, amplitude_n=na,
                onset_within_tol=o, onset_n=no,
                slow_classification_accuracy=slow_acc,
                precursor_auc=auc([e["precursor_score"] for e in pre], [e["has_precursor"] for e in pre]),
                tolerances=dict(tol))


def auc(scores, labels):
    """Rank-based AUC (precursor present vs absent); NaN if one class is missing."""
    s = np.asarray(scores, float)
    y = np.asarray(labels, bool)
    if len(s) == 0 or y.all() or (~y).all():
        return math.nan
    order = np.argsort(s)
    ranks = np.empty(len(s))
    ranks[order] = np.arange(1, len(s) + 1)
    for v in np.unique(s):
        mm = s == v
        ranks[mm] = ranks[mm].mean()
    n1 = y.sum()
    n0 = (~y).sum()
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
