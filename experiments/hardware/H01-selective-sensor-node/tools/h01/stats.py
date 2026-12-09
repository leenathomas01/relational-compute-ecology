"""Statistics for the H01 preregistration (audit of 2026-12-09).

* energy_verdict: four mutually exclusive, exhaustive verdict categories for the energy ratio
  R = E_C / E_B from its confidence interval, with a log-symmetric practical margin
  (default 20 %: lower boundary 0.80, upper boundary 1/0.80 = 1.25).
* n_for_margin / n_for_equivalence: number of independent schedules needed for the interval to
  clear the PREREGISTERED BOUNDARY (not merely to exclude R = 1) with the stated power, given an
  assumed true ratio and the between-schedule SD of log R from the pilot.
* clustered_proportion / paired_cluster_difference / clustered_rate: uncertainty for quantities
  whose events are clustered within schedules. The independent unit is the schedule (seed);
  events within one schedule share noise realization, drift, bench state and arm configuration.
* log_ratio_ci: t interval of the mean per-schedule log ratio (primary energy analysis).
"""
import math

import numpy as np
from scipy import stats as st

VERDICTS = ("C_practically_lower", "C_practically_higher", "practically_equivalent", "inconclusive")


def margin_bounds(margin=0.20):
    lo = 1.0 - margin
    return lo, 1.0 / lo


def energy_verdict(ci_low, ci_high, margin=0.20):
    """Classify an interval for R = E_C / E_B. Ordered rules; exactly one applies:
    1. C_practically_lower      upper < 1 - margin
    2. C_practically_higher     lower > 1 / (1 - margin)
    3. practically_equivalent   (1 - margin) < lower and upper < 1 / (1 - margin)
    4. inconclusive             everything else (including intervals straddling a boundary)
    Within (3) a direction note is added when the interval excludes 1, but the verdict is the same."""
    b_lo, b_hi = margin_bounds(margin)
    if not (ci_low <= ci_high):
        raise ValueError("interval must satisfy low <= high")
    if ci_high < b_lo:
        return dict(verdict="C_practically_lower", note="")
    if ci_low > b_hi:
        return dict(verdict="C_practically_higher", note="")
    if ci_low > b_lo and ci_high < b_hi:
        note = ("difference excludes 1 but is within the practical margin"
                if (ci_low > 1.0 or ci_high < 1.0) else "")
        return dict(verdict="practically_equivalent", note=note)
    return dict(verdict="inconclusive", note="interval overlaps a practical-margin boundary")


def log_ratio_ci(ratios, alpha=0.05):
    """Mean of per-schedule log ratios with a t interval (G - 1 df); returned on the ratio scale."""
    x = np.log(np.asarray(ratios, float))
    g = len(x)
    if g < 2:
        return math.nan, (math.nan, math.nan), g
    m, s = x.mean(), x.std(ddof=1)
    h = st.t.ppf(1 - alpha / 2, g - 1) * s / math.sqrt(g)
    return math.exp(m), (math.exp(m - h), math.exp(m + h)), g


def n_for_margin(sd_log, r_true, margin=0.20, alpha=0.05, power=0.80, n_max=10_000):
    """Schedules needed so that the two-sided (1 - alpha) t interval of mean log R has its UPPER
    bound below log(1 - margin) with probability `power`, if the true ratio is r_true.
    Returns None if r_true >= 1 - margin (the boundary cannot be cleared on average)."""
    gap = math.log(1 - margin) - math.log(r_true)
    if gap <= 0:
        return None
    for n in range(3, n_max):
        ncp = gap * math.sqrt(n) / sd_log
        crit = st.t.ppf(1 - alpha / 2, n - 1)
        if 1 - st.nct.cdf(crit, n - 1, ncp) >= power:
            return n
    return None


def n_for_equivalence(sd_log, r_true=1.0, margin=0.20, alpha=0.05, power=0.80, n_max=10_000):
    """Schedules needed so that the (1 - alpha) interval lies inside (1 - margin, 1/(1 - margin)),
    i.e. both one-sided tests at alpha/2 reject, with probability `power` at true ratio r_true.
    Power computed by the two non-central t tails (TOST approximation)."""
    b_lo, b_hi = margin_bounds(margin)
    mu = math.log(r_true)
    d_lo, d_hi = mu - math.log(b_lo), math.log(b_hi) - mu
    if min(d_lo, d_hi) <= 0:
        return None
    for n in range(3, n_max):
        se = sd_log / math.sqrt(n)
        crit = st.t.ppf(1 - alpha / 2, n - 1)
        p_fail_lo = st.nct.cdf(crit, n - 1, d_lo / se)
        p_fail_hi = st.nct.cdf(crit, n - 1, d_hi / se)
        if 1 - p_fail_lo - p_fail_hi >= power:
            return n
    return None


def _wilson(k, n, z):
    if n <= 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(max(p * (1 - p), 0.0) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def clustered_proportion(k_by_cluster, n_by_cluster, alpha=0.05):
    """Pooled proportion over schedules with a design-effect-adjusted Wilson interval.
    DEFF = (cluster-robust ratio-estimator variance) / (binomial variance), floored at 1;
    n_eff = N / DEFF. With zero between-schedule variation the interval reduces to Wilson."""
    k = np.asarray(k_by_cluster, float)
    n = np.asarray(n_by_cluster, float)
    keep = n > 0
    k, n = k[keep], n[keep]
    G, N = len(n), n.sum()
    if G == 0:
        return dict(p=math.nan, ci=(math.nan, math.nan), deff=math.nan, n_eff=0, clusters=0)
    p = k.sum() / N
    pt = (k.sum() + 2) / (N + 4)                     # stabilized for p in {0, 1}
    var_srs = pt * (1 - pt) / N
    var_cl = (G / (G - 1)) * np.sum((k - pt * n) ** 2) / N ** 2 if G > 1 else math.inf
    deff = max(1.0, var_cl / var_srs) if G > 1 else float(N)
    n_eff = N / deff
    z = st.norm.ppf(1 - alpha / 2)
    return dict(p=float(p), ci=_wilson(p * n_eff, n_eff, z), deff=float(deff), n_eff=float(n_eff),
                clusters=G)


def paired_cluster_difference(k_a, k_b, n, alpha=0.05):
    """Difference of pooled proportions between two arms scored on the SAME schedules
    (k_a[g], k_b[g] successes out of n[g] items in schedule g). Cluster-robust ratio-estimator
    SE with a t(G - 1) interval."""
    ka, kb, nn = (np.asarray(v, float) for v in (k_a, k_b, n))
    G, N = len(nn), nn.sum()
    d = (ka.sum() - kb.sum()) / N
    if G < 2:
        return dict(diff=float(d), ci=(math.nan, math.nan), clusters=G)
    resid = (ka - kb) - d * nn
    se = math.sqrt(G / (G - 1) * np.sum(resid ** 2)) / N
    h = st.t.ppf(1 - alpha / 2, G - 1) * se
    return dict(diff=float(d), ci=(float(d - h), float(d + h)), se=float(se), clusters=G)


def clustered_rate(counts, hours, alpha=0.05):
    """Events per hour pooled over schedules. Interval = the wider of the exact Poisson interval
    on the total and the cluster-robust t interval (over-dispersion between schedules)."""
    c = np.asarray(counts, float)
    h = np.asarray(hours, float)
    G, C, H = len(c), c.sum(), h.sum()
    rate = C / H
    lo_p = st.chi2.ppf(alpha / 2, 2 * C) / 2 / H if C > 0 else 0.0
    hi_p = st.chi2.ppf(1 - alpha / 2, 2 * C + 2) / 2 / H
    if G >= 2:
        se = math.sqrt(G / (G - 1) * np.sum((c - rate * h) ** 2)) / H
        tq = st.t.ppf(1 - alpha / 2, G - 1)
        lo_c, hi_c = max(0.0, rate - tq * se), rate + tq * se
    else:
        lo_c, hi_c = lo_p, hi_p
    return dict(rate=float(rate), ci=(float(min(lo_p, lo_c)), float(max(hi_p, hi_c))), clusters=G)


def paired_bootstrap(diffs, n_boot=10_000, seed=0):
    """Percentile CI of the mean of per-schedule paired differences (sensitivity analysis only)."""
    d = np.asarray(diffs, float)
    rng = np.random.default_rng(seed)
    bs = rng.choice(d, size=(n_boot, len(d)), replace=True).mean(1)
    return float(d.mean()), (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))
