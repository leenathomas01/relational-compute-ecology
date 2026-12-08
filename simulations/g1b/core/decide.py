"""Experiment D: recruitment versus observation, waiting, escalation and abstention.

Each item is a binary decision (H = 1 with probability 0.3) at one node from n = 8 local samples
x = mu * w + noise. Hidden bottleneck classes (never visible to deployable policies):

  T  transformation-limited: signal on a structured template in the node's own library -> more local
     processing (the specialist's matched filters) recovers it; the cheap constant-template detector cannot
  O  observation-limited: weak constant signal locally; a neighbour observes the same H strongly with
     independent noise -> requesting its observation helps, re-processing local data cannot
  W  wait-limited: moderate constant signal that persists; three more windows of local samples help
  E  experience-limited: signal on a template the node has never been trained on; only the central
     processor, whose library was learned from pooled experience, matches it
  N  neither: no signal anywhere; only the prior is informative -> abstaining is best

Templates are rows of an 8 x 8 Hadamard matrix (unit norm): row 0 is constant; rows 1-3 form the local
specialist's library; rows 4-7 are known only to the central processor.

Information sources (all scores are inner products with unit-norm templates; noise SD 1):
  cheap    y_c = <x, w0>                                       (always available)
  recruit  y_s = max_k |<x, w_k>|, k = 1..3                    (local specialist, cost 4)
  request  y_n = <x_nbr, w0>                                   (one neighbour observation, cost 2 + 1 window delay)
  wait     y_w = sum of <x_t, w0> over 3 further windows / sqrt(3)   (cost: 3 windows of delay, acquisition)
  escalate y_e = max_k |<x, w_k>|, k = 1..7                    (central processor, cost 10 + 2 windows delay)
The posterior P(H = 1 | available scores, observable context flags) is a logistic model (scores, squares,
flags, score x flag interactions) fitted on labelled development items of the same stream mix; the final step decides 1, 0 or abstains by minimum expected loss
(miss 10, false alarm 3, abstain 1.5).
"""

from __future__ import annotations

import numpy as np
from scipy.linalg import hadamard

CLASSES = ("T", "O", "W", "E", "N")
ACTIONS = ("none", "wait", "request", "recruit", "escalate")
COST = dict(none=0.0, wait=0.0, request=2.0, recruit=4.0, escalate=10.0)      # resource units (priced by lambda)
DELAY = dict(none=0.0, wait=3.0, request=1.0, recruit=0.0, escalate=2.0)      # windows of delay
LOSS = dict(miss=10.0, fa=3.0, abstain=1.5)
W8 = hadamard(8) / np.sqrt(8)
FEAT = dict(c=0, s=1, n=2, w=3, e=4)


def default_cfg():
    return dict(n_items=4000, p1=0.3, mu=dict(T=2.5, O=0.6, O_nbr=2.5, W=1.2, E=2.5),
                delay_price=0.15, label_delay=20, label_frac=0.5, eps=0.1, noise=1.0)


def generate(rng, n, mix, dc, noise=None):
    """mix: dict class -> probability. Returns dict of arrays (scores for every source are precomputed so that
    every policy sees identical randomness; a policy only *uses* the sources it pays for)."""
    noise = dc["noise"] if noise is None else noise
    mu = dc["mu"]
    cls = rng.choice(len(CLASSES), n, p=[mix.get(c, 0.0) for c in CLASSES])
    H = (rng.uniform(size=n) < dc["p1"]).astype(int)
    tmpl = np.zeros(n, int)
    amp = np.zeros(n)
    for k, c in enumerate(CLASSES):
        m = cls == k
        if c == "T":
            tmpl[m] = rng.integers(1, 4, m.sum()); amp[m] = mu["T"]
        elif c == "O":
            amp[m] = mu["O"]
        elif c == "W":
            amp[m] = mu["W"]
        elif c == "E":
            tmpl[m] = rng.integers(4, 8, m.sum()); amp[m] = mu["E"]
    sig = (H * amp)[:, None] * W8[tmpl]
    x = sig + noise * rng.standard_normal((n, 8))
    proj = x @ W8.T                                   # inner products with all 8 templates
    y_c = proj[:, 0]
    y_s = np.abs(proj[:, 1:4]).max(1)
    y_e = np.abs(proj[:, 1:8]).max(1)
    nbr_amp = np.where(cls == CLASSES.index("O"), mu["O_nbr"], 0.0)
    y_n = H * nbr_amp + noise * rng.standard_normal(n)
    w_amp = np.where(cls == CLASSES.index("W"), mu["W"], 0.0)
    y_w = H * w_amp * np.sqrt(3) + noise * rng.standard_normal(n)
    # observable context (partial, noisy): structured-energy flag, neighbour-coverage flag, persistence flag
    resid = (proj[:, 1:] ** 2).sum(1)
    f1 = (resid > 7 + 2.5).astype(int)
    f2 = np.where(cls == CLASSES.index("O"), 1, (rng.uniform(size=n) < 0.5)).astype(int)
    f3 = np.where(cls == CLASSES.index("W"), rng.uniform(size=n) < 0.8, rng.uniform(size=n) < 0.2).astype(int)
    return dict(cls=cls, H=H, Y=np.c_[y_c, y_s, y_n, y_w, y_e], f=np.c_[f1, f2, f3], n=n)


# ---------------------------------------------------------------- posterior models (fitted on labelled dev items)
def _design(Y, cols, F):
    """Scores, their squares, the observable context flags and score x flag interactions."""
    Z = Y[:, cols]
    inter = (Z[:, :, None] * F[:, None, :]).reshape(len(Y), -1)
    return np.c_[np.ones(len(Y)), Z, Z ** 2, F, inter]


def fit_logistic(X, y, l2=1e-3, iters=50):
    w = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (p - y) + l2 * w
        Hs = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(w))
        w -= np.linalg.solve(Hs, g)
    return w


class Posterior:
    SETS = ("c", "cs", "cn", "cw", "ce", "cwn", "cwns", "cwnse")

    def __init__(self, dev):
        self.w = {}
        for s in self.SETS:
            cols = [FEAT[k] for k in s]
            self.w[s] = (cols, fit_logistic(_design(dev["Y"], cols, dev["f"]), dev["H"]))

    def p(self, Y, s, F):
        key = "".join(k for k in "cwnse" if k in s)
        cols, w = self.w[key]
        return 1 / (1 + np.exp(-np.clip(_design(Y, cols, F) @ w, -30, 30)))


def expected_losses(p):
    """(decide 1, decide 0, abstain) expected loss for posterior p."""
    return np.c_[(1 - p) * LOSS["fa"], p * LOSS["miss"], np.full_like(p, LOSS["abstain"])]


def realized(choice, H):
    """choice: 0 -> say 1, 1 -> say 0, 2 -> abstain."""
    return np.where(choice == 2, LOSS["abstain"], np.where(choice == 0, (H == 0) * LOSS["fa"], (H == 1) * LOSS["miss"]))


SRC = dict(wait="w", request="n", recruit="s", escalate="e")


def run_policy(policy, items, post, lam, dc, param=None, rng=None, table=None):
    """Returns per-item loss, resource units, delay windows, list of actions taken, overhead ops."""
    n = items["n"]
    Y, H = items["Y"], items["H"]
    F = items["f"]
    p0 = post.p(Y, "c", F)
    EL0 = expected_losses(p0).min(1)
    loss = np.zeros(n); res = np.zeros(n); dly = np.zeros(n); over = np.zeros(n)
    acts = np.zeros((n, len(ACTIONS)), bool)
    avail = [set("c") for _ in range(n)]

    def apply(m, a):
        idx = np.flatnonzero(m)
        res[idx] += COST[a]; dly[idx] += DELAY[a]; acts[idx, ACTIONS.index(a)] = True
        for i in idx:
            avail[i].add(SRC[a])

    if policy == "none":
        pass
    elif policy.startswith("always_"):
        apply(np.ones(n, bool), policy[7:])
    elif policy.startswith("band_"):
        apply(EL0 > param, policy[5:])
    elif policy == "cascade":
        cur = EL0.copy()
        for a in ("wait", "request", "recruit", "escalate"):
            m = cur > param
            if not m.any():
                break
            apply(m, a)
            for i in np.flatnonzero(m):
                cur[i] = expected_losses(post.p(Y[i:i + 1], avail[i], F[i:i + 1]))[0].min()
    elif policy == "learned":
        choose, over_ops = _learned(items, post, lam, dc, rng, param)
        for k, a in enumerate(ACTIONS[1:], 1):
            apply(choose == k, a)
        over += over_ops
    elif policy == "oracle_class":
        best = param  # dict class index -> (action, band)
        for ci in range(len(CLASSES)):
            a, b = best[ci]
            if a != "none":
                apply((items["cls"] == ci) & (EL0 > b), a)
    elif policy == "oracle_cf":
        pass  # handled in counterfactual()
    else:
        raise ValueError(policy)
    # final decision on the available information
    keys = ["".join(sorted(s)) for s in avail]
    pf = np.empty(n)
    for k in set(keys):
        m = np.array([x == k for x in keys])
        pf[m] = post.p(Y[m], set(k), F[m])
    ch = expected_losses(pf).argmin(1)
    loss = realized(ch, H)
    obj = loss + lam * res + dc["delay_price"] * dly
    return dict(loss=loss, res=res, dly=dly, acts=acts, obj=obj + lam * over, over=over, choice=ch)


def counterfactual(items, post, lam, dc):
    """Per item, the best single action (or none) in hindsight: a privileged bound."""
    objs = []
    for a in ACTIONS:
        r = run_policy("always_" + a if a != "none" else "none", items, post, lam, dc)
        objs.append(r["obj"])
    O = np.stack(objs, 1)
    return O.min(1), O.argmin(1)


def _ctx_index(items, post):
    p0 = post.p(items["Y"], "c", items["f"])
    EL = expected_losses(p0).min(1)
    cb = np.digitize(EL, [0.5, 1.2])
    f = items["f"]
    return ((f[:, 0] * 2 + f[:, 1]) * 2 + f[:, 2]) * 3 + cb


def _learned(items, post, lam, dc, rng, eps):
    """Contextual epsilon-greedy over the five actions; per-context running mean objective of each action from
    labelled items only (labels for a random half, delayed by label_delay items). Untried actions are tried once."""
    n = items["n"]
    ctx = _ctx_index(items, post)
    nctx = 24
    S = np.zeros((nctx, len(ACTIONS)))
    C = np.zeros((nctx, len(ACTIONS)))
    choose = np.zeros(n, int)
    over = np.zeros(n)
    # precompute realized objective of each action for each item (revealed only when labelled and chosen)
    R = np.stack([run_policy("always_" + a if a != "none" else "none", items, post, lam, dc)["obj"] for a in ACTIONS], 1)
    labelled = rng.uniform(size=n) < dc["label_frac"]
    d = dc["label_delay"]
    pend = []
    for i in range(n):
        while pend and pend[0][0] <= i:
            _, j, a = pend.pop(0)
            S[ctx[j], a] += R[j, a]
            C[ctx[j], a] += 1
            over[i] += 2
        c = ctx[i]
        untried = np.flatnonzero(C[c] == 0)
        if len(untried):
            a = int(untried[0])
        elif rng.uniform() < eps:
            a = int(rng.integers(len(ACTIONS)))
        else:
            a = int(np.argmin(S[c] / C[c]))
        choose[i] = a
        over[i] += len(ACTIONS)  # table read/compare
        if labelled[i]:
            pend.append((i + d, i, a))
            over[i] += 1  # label message bookkeeping
    return choose, over
