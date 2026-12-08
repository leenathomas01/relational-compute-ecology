"""Detection, latency and characterization scoring against independent ground truth.

Ground truth = the commanded schedule (schedule.json / ground_truth_events.csv), validated by the
independent reference photodiode. Detections = DET marker rising edges observed by the power
meter, mapped into stimulus seconds via align.py. Rules (preregistered; see
docs/METRICS_AND_CRITERIA.md):

* A detection inside [onset - EARLY, end + LATE[cls]] of a must-detect event detects it; the
  first such detection gives the latency (detection time - onset). Further detections in the same
  window are duplicates (costed, not false alarms).
* A detection inside [onset - EARLY, end + NUISANCE_LATE] of a nuisance pulse is a nuisance
  acceptance (a failure).
* Any other detection is a false alarm.
* "Timely" = latency <= DEADLINE[cls] (fast classes from onset; slow classes from the moment the
  commanded signal crosses half its amplitude).
"""
import math

import numpy as np

EARLY = 0.050
LATE = dict(strong=1.0, nominal=1.0, weak=1.0, burst_member=0.3, slow=2.0, very_slow=4.0)
NUISANCE_LATE = 0.5
DEADLINE = dict(strong=0.100, nominal=0.100, weak=0.100, burst_member=0.100, slow=1.0, very_slow=1.0)
SLOW = {"slow", "very_slow"}


def wilson(k, n, z=1.96):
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


def score(events, det_times, duration_s):
    """events: list of dicts with cls, onset_s, end_s, rise_s, event_id; det_times: stimulus seconds."""
    det = np.sort(np.asarray(det_times, float))
    used = np.zeros(len(det), bool)
    per_event = []
    for e in events:
        cls = e["cls"]
        if cls == "nuisance":
            lo, hi = e["onset_s"] - EARLY, e["end_s"] + NUISANCE_LATE
        else:
            lo, hi = e["onset_s"] - EARLY, e["end_s"] + LATE[cls]
        idx = np.flatnonzero((det >= lo) & (det <= hi))
        used[idx] = True
        rec = dict(event_id=e["event_id"], cls=cls, n_hits=len(idx))
        if cls != "nuisance":
            if len(idx):
                lat = det[idx[0]] - e["onset_s"]
                ref = e["onset_s"] + (0.5 * e["rise_s"] if cls in SLOW else 0.0)
                rec.update(detected=True, latency_s=lat, timely=(det[idx[0]] - ref) <= DEADLINE[cls])
            else:
                rec.update(detected=False, latency_s=math.nan, timely=False)
        per_event.append(rec)
    hours = duration_s / 3600
    fa = int((~used).sum())
    out = dict(by_class={}, false_alarms=fa, fa_per_h=fa / hours, fa_per_h_ci=poisson_rate_ci(fa, hours),
               duplicates=sum(max(0, r["n_hits"] - 1) for r in per_event if r["cls"] != "nuisance"),
               n_detections=len(det), hours=hours, per_event=per_event)
    for cls in sorted({r["cls"] for r in per_event}):
        rs = [r for r in per_event if r["cls"] == cls]
        n = len(rs)
        if cls == "nuisance":
            k = sum(1 for r in rs if r["n_hits"] > 0)
            out["by_class"][cls] = dict(n=n, acceptance=k / n if n else math.nan, acceptance_ci=wilson(k, n))
            continue
        k = sum(r["detected"] for r in rs)
        kt = sum(r["timely"] for r in rs)
        lats = np.array([r["latency_s"] for r in rs if r["detected"]])
        out["by_class"][cls] = dict(
            n=n, recall=k / n if n else math.nan, recall_ci=wilson(k, n),
            timely_recall=kt / n if n else math.nan, timely_recall_ci=wilson(kt, n),
            latency_median_ms=float(np.median(lats) * 1e3) if len(lats) else math.nan,
            latency_p95_ms=float(np.percentile(lats, 95) * 1e3) if len(lats) else math.nan,
            latency_max_ms=float(lats.max() * 1e3) if len(lats) else math.nan)
    return out


def characterization_errors(events, reports, counts_per_uv):
    """Compare node-reported features (matched by event_id after scoring) with ground truth.
    reports: list of dicts with event_id, amplitude (counts), onset_offset_ms, t_trigger_s,
    precursor (counts), flags. Returns per-report errors (amplitude %, onset ms)."""
    gt = {e["event_id"]: e for e in events}
    out = []
    for r in reports:
        e = gt.get(r["event_id"])
        if e is None:
            continue
        amp_true = e["amp_uv"] * counts_per_uv
        onset_est = r["t_trigger_s"] - r["onset_offset_ms"] / 1e3
        out.append(dict(event_id=r["event_id"], cls=e["cls"],
                        amp_err_pct=100 * (r["amplitude"] - amp_true) / amp_true,
                        onset_err_ms=1e3 * (onset_est - e["onset_s"]),
                        has_precursor=e.get("precursor_uv", e.get("pre_amp_uv", 0)) > 0,
                        precursor_score=r.get("precursor", 0), flags=r.get("flags", 0)))
    return out


def auc(scores, labels):
    """Rank-based AUC (precursor present vs absent)."""
    s = np.asarray(scores, float)
    y = np.asarray(labels, bool)
    if y.all() or (~y).all():
        return math.nan
    order = np.argsort(s)
    ranks = np.empty(len(s))
    ranks[order] = np.arange(1, len(s) + 1)
    # average ties
    for v in np.unique(s):
        m = s == v
        ranks[m] = ranks[m].mean()
    n1 = y.sum()
    n0 = (~y).sum()
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def paired_bootstrap(diffs, n_boot=10_000, seed=0):
    """Percentile CI of the mean of per-schedule paired differences."""
    d = np.asarray(diffs, float)
    rng = np.random.default_rng(seed)
    bs = rng.choice(d, size=(n_boot, len(d)), replace=True).mean(1)
    return float(d.mean()), (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))
