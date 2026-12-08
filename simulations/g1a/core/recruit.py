"""Experiment D: recruit additional computation according to utility, not error.

Items arrive one at a time and each needs a binary decision (positive = consequential; a miss costs
10, a false alarm 1). A cheap processor always runs. An expensive specialist (cost 20 units, payload
50 values to ship the item) can be recruited. Whether it helps depends on the item:

  * reducible uncertainty: subtype R items carry an auxiliary observation that resolves the class,
    but only while the auxiliary sensor is available (missing-sensor periods are flagged);
  * irreducible noise: subtype I items carry nothing the specialist can use;
  * the observable item category changes the R fraction (0.8, 0.4, 0.1, 0.0);
  * phases: P_nominal, P_mismatch (the cheap model is wrong for categories 2-3: confident errors),
    P_degraded (the specialist's sensor degrades: only 20 % of R items stay resolvable, and its model
    does not know), P_starved (a hard cap of 5 % specialist calls per 100 items).

Labels (delayed by 20 items, for half the items) are the only feedback; no policy sees counterfactual
outcomes except the labelled ORACLE bound.
"""

from __future__ import annotations

import numpy as np
from scipy.special import expit, logit

C_FN, C_FP = 10.0, 1.0
THETA = C_FP / (C_FN + C_FP)       # Bayes decision threshold on P(positive)
C_SPEC, C_CHEAP, PAYLOAD = 20.0, 1.0, 50
R_FRAC = np.array([0.9, 0.5, 0.1, 0.0])
PRIOR = 0.2
MU_C = (0.0, 1.0)
MU_S, SD_S = (0.0, 3.0), 0.5
N_ITEMS = 6000
PH = dict(nominal=(0, 1500), mismatch=(1500, 3000), degraded=(3000, 4500), starved=(4500, 6000))
DELAY, LABEL_FRAC = 20, 0.5
CAP_WINDOW, CAP_FRAC = 100, 0.05


def generate(seed_seq, n=N_ITEMS):
    r = np.random.default_rng(seed_seq)
    i = np.arange(n)
    y = r.random(n) < PRIOR
    cat = r.integers(0, 4, n)
    R = r.random(n) < R_FRAC[cat]
    aux = np.ones(n, bool)
    k = 0
    while k < n:  # auxiliary sensor outages (missing information)
        k += int(r.exponential(300))
        d = int(r.uniform(30, 120))
        aux[k:k + d] = False
        k += d
    mis = (i >= PH["mismatch"][0]) & (i < PH["mismatch"][1]) & (cat >= 2)
    xc = r.normal(np.where(y, MU_C[1], MU_C[0]) + np.where(mis & ~y, 1.2, 0.0), 1.0)
    deg = (i >= PH["degraded"][0]) & (i < PH["degraded"][1])
    usable = R & aux & ~(deg & (r.random(n) > 0.2))
    xs = np.where(usable, r.normal(np.where(y, MU_S[1], MU_S[0]), SD_S), r.normal(0.0, 1.0, n))
    lab = r.random(n) < LABEL_FRAC
    return dict(y=y, cat=cat, R=R, aux=aux, xc=xc, xs=xs, labelled=lab, usable=usable, mismatch=mis, degraded=deg)


def cheap_posterior(xc):
    """Calibrated for the nominal generative model (fitted analytically = Bayes-optimal at nominal)."""
    l1 = -0.5 * (xc - MU_C[1]) ** 2
    l0 = -0.5 * (xc - MU_C[0]) ** 2
    return expit(logit(PRIOR) + l1 - l0)


def spec_posterior(pc, xs, cat, aux):
    """Specialist: combines the cheap posterior with x_s using its nominal model: x_s is informative
    with probability R_FRAC[cat] when aux is available, otherwise N(0, 1)."""
    from scipy.stats import norm
    pr = np.where(aux, R_FRAC[cat], 0.0)
    l1 = pr * norm.pdf(xs, MU_S[1], SD_S) + (1 - pr) * norm.pdf(xs, 0, 1)
    l0 = pr * norm.pdf(xs, MU_S[0], SD_S) + (1 - pr) * norm.pdf(xs, 0, 1)
    return expit(logit(np.clip(pc, 1e-9, 1 - 1e-9)) + np.log(l1 + 1e-300) - np.log(l0 + 1e-300))


def loss(p, y):
    d = p > THETA
    return np.where(d & ~y, C_FP, 0.0) + np.where(~d & y, C_FN, 0.0)


def expected_loss(p):
    return np.minimum(C_FN * p, C_FP * (1 - p))


def prep(st):
    pc = cheap_posterior(st["xc"])
    ps = spec_posterior(pc, st["xs"], st["cat"], st["aux"])
    st = dict(st, pc=pc, ps=ps, lc=loss(pc, st["y"]), ls=loss(ps, st["y"]))
    return st


# ------------------------------------------------------------------ policies
def run(st, policy, param, eps=0.05, seed=0, starve=True):
    """Sequential simulation. Returns call mask, decision losses and overhead counters."""
    n = len(st["y"])
    pc, lc, ls = st["pc"], st["lc"], st["ls"]
    calls = np.zeros(n, bool)
    explore = np.zeros(n, bool)
    rng = np.random.default_rng(seed)
    ov = dict(book_ops=0.0, label_msgs=0.0)
    unc = -np.abs(logit(np.clip(pc, 1e-9, 1 - 1e-9)) - logit(THETA))  # higher = more uncertain
    # feedback state
    err_hist = []
    nb = 5
    edges = np.array([0.02, 0.06, 0.15, 0.35])
    cbin = np.digitize(pc, edges)
    ctx = (st["cat"] * nb + cbin) * 2 + st["aux"].astype(int)
    S = np.zeros(4 * nb * 2)   # forgotten sum of (lc - ls) on recruited, labelled items
    N = np.zeros(4 * nb * 2)
    lam_f = 0.995
    tokens = 0.0
    recent = []
    needs_labels = policy in ("error", "utility")
    for i in range(n):
        # feedback arriving now: item i - DELAY
        j = i - DELAY
        if j >= 0 and st["labelled"][j] and needs_labels:
            ov["label_msgs"] += 1
            if policy == "error":
                err_hist.append(lc[j] > 0)
                ov["book_ops"] += 1
            elif policy == "utility" and calls[j]:
                S[ctx[j]] = lam_f * S[ctx[j]] + (lc[j] - ls[j])
                N[ctx[j]] = lam_f * N[ctx[j]] + 1.0
                ov["book_ops"] += 4
        call = False
        if policy == "never":
            call = False
        elif policy == "always":
            call = True
        elif policy == "fixed_hier":
            call = pc[i] > param           # cascade: everything the cheap stage flags as possibly positive
        elif policy == "confidence":
            call = unc[i] > -param          # within `param` logits of the decision boundary
        elif policy == "error":
            w = err_hist[-50:]
            call = len(w) >= 10 and np.mean(w) > param
            ov["book_ops"] += 1
        elif policy == "budgeted":
            tokens = min(tokens + param, 3.0)  # token bucket: `param` calls per item on average
            call = tokens >= 1.0 and unc[i] > -2.0
            if call:
                tokens -= 1.0
            ov["book_ops"] += 2
        elif policy == "utility":
            c = ctx[i]
            est = S[c] / N[c] if N[c] > 0 else np.inf  # unexplored contexts look valuable once
            call = est > param * C_SPEC
            if not call and rng.random() < eps:
                call = True
                explore[i] = True
            ov["book_ops"] += 3
        elif policy == "oracle":
            call = (lc[i] - ls[i]) > param * C_SPEC
        if call and starve and PH["starved"][0] <= i < PH["starved"][1]:
            recent = [k for k in recent if k > i - CAP_WINDOW]
            if len(recent) >= CAP_FRAC * CAP_WINDOW:
                call = False
                explore[i] = False
        if call:
            calls[i] = True
            recent.append(i)
    dl = np.where(calls, ls, lc)
    return calls, dl, explore, ov


def summarize_run(st, calls, dl, explore, ov, sl=slice(None)):
    n = len(st["y"][sl])
    c = calls[sl]
    return dict(loss_per_item=float(dl[sl].mean()), calls_per_item=float(c.mean()), explore_per_item=float(explore[sl].mean()),
                missed=int((~(np.where(calls, st["ps"], st["pc"]) > THETA)[sl] & st["y"][sl]).sum()),
                false_alarms=int(((np.where(calls, st["ps"], st["pc"]) > THETA)[sl] & ~st["y"][sl]).sum()),
                n_pos=int(st["y"][sl].sum()), n=n,
                useful_calls=float((c & (st["lc"][sl] > st["ls"][sl])).sum() / max(c.sum(), 1)),
                harmful_calls=float((c & (st["lc"][sl] < st["ls"][sl])).sum() / max(c.sum(), 1)),
                compute_units=float(C_CHEAP * n + C_SPEC * c.sum()), payload=float(PAYLOAD * c.sum()),
                book_ops=ov["book_ops"], label_msgs=ov["label_msgs"])
