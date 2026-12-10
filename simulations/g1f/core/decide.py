"""Decision pipeline shared by experiments B–E: worlds, deployable decision makers, triggers, ground truth."""
from __future__ import annotations

import numpy as np
from scipy.stats import norm

from .env import ACTIONS, action_seq, draw_env, ground_truth, loss as env_loss, run, simulate
from .models import LagModel, LossSpec, Shadow

SPLIT = dict(tune=1, eval=2, dev=9)
BUDGETS = (0.1, 0.25, 0.5)
POLICIES = ("EVENT", "UNC", "RESID", "VOC")


def rng_for(cfg, *key):
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=tuple(int(k) for k in key)))


def feats(y, t, dt):
    p = y[t, 0]
    v = (y[t, 0] - y[t - 2, 0]) / (2 * dt)
    return np.array([1, p, v, p * p, p * v, v * v, p ** 3, p * p * v])


class React:
    """Reactive policy without rollouts: per-action ridge regression of the logged (observed) loss on current
    observation features, trained on development decisions with randomized actions (bandit feedback)."""

    def __init__(self, lam):
        self.lam = lam

    def fit(self, R, E, LS):
        X, A, Y = [], [], []
        for t, a in zip(R["dec"], R["acts"]):
            if t + E.H >= len(R["y"]):
                continue
            X.append(feats(R["y"], t, E.dt))
            A.append(a)
            Y.append(float(env_loss(LS, R["y"][t: t + E.H + 1, 0][None], a)[0][0]))
        X, A, Y = np.array(X), np.array(A), np.array(Y)
        self.W = []
        for a in ACTIONS:
            Xa, Ya = X[A == a], Y[A == a]
            if len(Ya) < 2:                       # deviation (post-run crash, E4 with 10 development decisions):
                Xa, Ya = X, Y                     # an action never tried falls back to the pooled regression
            d = np.mean(np.diag(Xa.T @ Xa))
            self.W.append(np.linalg.solve(Xa.T @ Xa + self.lam * d * np.eye(X.shape[1]), Xa.T @ Ya))
        self.W = np.array(self.W)
        return self

    def predict(self, y, t, dt):
        return self.W @ feats(y, t, dt)


def analytic_lin(full, x, Pc, LS, E, u_prev):
    """Exact Gaussian moment propagation of the identified linear FULL model (quadratic loss; the violation term uses
    the largest per-step exceedance probability)."""
    out = []
    for a in ACTIONS:
        s = action_seq(E, a)
        m, P = x.copy(), Pc.copy()
        quad, pv = 0.0, 0.0
        for t in range(E.H):
            m, P = _lin_step(full, m, P, s[t], s[t - 1] if t else u_prev)
            quad += m[0] ** 2 + P[0, 0]
            sd = np.sqrt(max(P[0, 0], 1e-12))
            pv = max(pv, norm.sf((LS.xmax - m[0]) / sd) + norm.cdf((-LS.xmax - m[0]) / sd))
        out.append(quad / E.H + LS.c_act * (a != 0) + LS.P_viol * pv)
    return int(np.argmin(out)), np.array(out)


def _lin_step(model, m, P, u, um):
    n = model.n
    fx = model.step(m, np.float64(u), np.float64(um))
    F = np.empty((n, n))
    for k in range(n):
        d = np.zeros(n)
        d[k] = 1e-6
        F[:, k] = (model.step(m + d, np.float64(u), np.float64(um)) - fx) / 1e-6
    Q = np.zeros((n, n))
    Q[0, 0] = (model.dt ** 2 * model.se) ** 2
    if model.full:
        Q[2, 2] = (model.dt ** 2 * model.sq) ** 2
    return fx, F @ P @ F.T + Q


def analytic_nl(y, t, dt, vc):
    p, v = y[t, 0], (y[t, 0] - y[t - 2, 0]) / (2 * dt)
    if p < -0.2 or (p < 0.5 and v < -vc):
        return 1
    if p > 1.2 and v > vc:
        return 2
    return 0


def safety_filter(a, p, v, xmax):
    """Independent bounded safety mechanism (actions are bounded by construction): vetoes a push that accelerates the
    system outward while it is already beyond 60 % of the bound and moving outward. It sees only the current
    observation and a finite-difference velocity, never the shadow or its rollouts."""
    xs = 0.6 * xmax
    if (a == 1 and p > xs and v > 0) or (a == 2 and p < -xs and v < 0):
        return 0
    return a


def resid_score(rom, y, u, t, n=10):
    r = []
    for k in range(t - n, t):
        x = np.array([y[k, 0], y[k - 1, 0]])
        pn = rom.step(x, np.float64(u[k]), np.float64(u[k - 1]))[0]
        r.append((y[k + 1, 0] - pn) / (rom.dt ** 2 * rom.se))
    return float(np.sqrt(np.mean(np.square(r))))


def make_world(cfg, kind, split, idx, exp=2, overrides=None):
    ov = overrides or {}
    rng = rng_for(cfg, exp, SPLIT[split], {"lin": 0, "nl": 1}[kind], idx)
    E = draw_env(rng, cfg, kind)
    for k, v in ov.get("env", {}).items():
        setattr(E, k, v)
    Td, warm = cfg["env"]["Td"], cfg["dev"]["warm"]
    Rdev = run(E, warm + cfg["dev"]["n_dec"] * Td, rng_for(cfg, exp, SPLIT[split], 7, idx), Td=Td, warm=warm)
    Edep = E
    if "deploy_env" in ov:
        from dataclasses import replace
        Edep = replace(E, **ov["deploy_env"])
    Rev = run(Edep, warm + cfg["eval"]["n_dec"] * Td + E.H, rng_for(cfg, exp, SPLIT[split], 8, idx), Td=Td, warm=warm)
    Rev["dec"] = Rev["dec"][: cfg["eval"]["n_dec"]]
    return E, Edep, Rdev, Rev


def train(cfg, E, Rdev, prm):
    LS = LossSpec(E)
    nl = E.kind == "nl"
    full = LagModel(E.dt, nl, True, E.sv).fit(Rdev["y"], Rdev["logged_u"])
    rom = LagModel(E.dt, nl, False, E.sv).fit(Rdev["y"], Rdev["logged_u"])
    shadow = Shadow(rom, "converted", "rk4", n_s=4, tol=0.01, alpha=100.0, seed=7)
    react = React(prm["react_lam"]).fit(Rdev, E, LS)
    return dict(LS=LS, full=full, rom=rom, shadow=shadow, react=react)


def model_decide(m, est_model, y, u, t, W, LS, E, M, rng, x0=None, P0=None):
    x, Pc, ops_e = est_model.ekf(y, u, t, W, x0, P0)
    seqs = [action_seq(E, a) for a in ACTIONS]
    r, ops_r = m.rollout(x, Pc, seqs, u[t - 1], M, E.H, rng, LS)
    return int(np.argmin(r["EL"])), r, ops_e, ops_r, x, Pc


def snapshot(cfg, E, Edep, R, k, T, prm, rng_gt, rng_m, models_od=("FULL", "ROM", "SHADOW"), sync=True):
    """Everything about one decision point: ground truth for each action, every deployable decision, trigger scores."""
    ev = cfg["eval"]
    t = int(R["dec"][k])
    y, u = R["y"], R["logged_u"]
    LS = T["LS"]
    g = ground_truth(Edep, R["S"][t], R["w"][t:], rng_gt, cfg["env"]["M_gt"])
    row = dict(k=k, t=t, y=float(y[t, 0]), v=float((y[t, 0] - y[t - 2, 0]) / (2 * E.dt)), **{f"EL{a}": g["EL"][a] for a in ACTIONS}, **{f"CF{a}": g["CF"][a] for a in ACTIONS},
               **{f"V{a}": g["Vexp"][a] for a in ACTIONS}, **{f"VCF{a}": g["Vcf"][a] for a in ACTIONS})
    rp = T["react"].predict(y, t, E.dt)
    srt = np.sort(rp)
    row.update(ch_REACT=int(np.argmin(rp)), react_margin=float(srt[1] - srt[0]))
    if E.kind == "lin":
        xf, Pf, _ = T["full"].ekf(y, u, t, ev["W_sync"])
        row["ch_ANALYTIC"] = analytic_lin(T["full"], xf, Pf, LS, E, u[t - 1])[0]
    else:
        row["ch_ANALYTIC"] = analytic_nl(y, t, E.dt, prm["vc"])
    # privileged planner with finite samples (true model and state, fresh disturbances)
    St = simulate(Edep, np.tile(R["S"][t], (3 * ev["M"], 1)), np.repeat([action_seq(E, a) for a in ACTIONS], ev["M"], 0),
                  np.tile(rng_m.normal(0, Edep.sw, (ev["M"], E.H)), (3, 1)))
    Lo, _ = env_loss(Edep, St[:, :, 0], np.repeat(ACTIONS, ev["M"]))
    row["ch_ORACLE32"] = int(np.argmin(Lo.reshape(3, -1).mean(1)))
    mods = dict(FULL=(T["full"], T["full"]), ROM=(T["rom"], T["rom"]), SHADOW=(T["shadow"], T["rom"]))
    for name in models_od:
        m, est = mods[name]
        for mode, W in (("sync", ev["W_sync"]), ("od", ev["W_od"])):
            if mode == "sync" and not sync:
                continue
            ch, r, oe, orr, x, Pc = model_decide(m, est, y, u, t, W, LS, E, ev["M"], np.random.default_rng(rng_m.integers(2**31)))
            row[f"ch_{name}_{mode}"] = ch
            row[f"ch_{name}_{mode}_abst"] = ch if (ch == 0 or r["EL"][0] - r["EL"][ch] >= 2 * r["se"][0]) else 0
            row[f"ops_est_{name}_{mode}"] = oe
            row[f"ops_roll_{name}"] = orr
            for a in ACTIONS:
                row[f"hat_{name}_{mode}_{a}"] = float(r["EL"][a])
            if mode == "sync":
                row[f"fe_{name}"] = float(np.sum((r["mean_passive"] - g["P0"]) ** 2))
    row["fe_var"] = float(np.var(g["P0"]) * len(g["P0"]))
    row["s_EVENT"] = float(abs(y[t, 0] - E.target()))
    row["s_UNC"] = -row["react_margin"]
    row["s_RESID"] = resid_score(T["rom"], y, u, t)
    return row


def dev_scores(cfg, E, R, T, rng):
    """Trigger scores and the model-estimated value of computation on development decision points (no ground truth):
    VOC target = estimated loss of the reactive choice minus the model's best, both by the model itself."""
    ev = cfg["eval"]
    y, u = R["y"], R["logged_u"]
    out = []
    for t in R["dec"]:
        t = int(t)
        if t < 50 or t + E.H >= len(y):
            continue
        rp = T["react"].predict(y, t, E.dt)
        srt = np.sort(rp)
        rc = int(np.argmin(rp))
        d = dict(s_EVENT=float(abs(y[t, 0] - E.target())), s_UNC=-float(srt[1] - srt[0]), s_RESID=resid_score(T["rom"], y, u, t), react_margin=float(srt[1] - srt[0]))
        for name, (m, est) in dict(FULL=(T["full"], T["full"]), ROM=(T["rom"], T["rom"]), SHADOW=(T["shadow"], T["rom"])).items():
            ch, r, *_ = model_decide(m, est, y, u, t, ev["W_od"], T["LS"], E, ev["M"], np.random.default_rng(rng.integers(2**31)))
            d[f"voc_{name}"] = float(r["EL"][rc] - r["EL"].min())
        out.append(d)
    return out


def voc_fit(dev):
    X = np.array([[1, d["react_margin"], d["s_EVENT"], d["s_RESID"]] for d in dev])
    W = {}
    for name in ("FULL", "ROM", "SHADOW"):
        yv = np.array([d[f"voc_{name}"] for d in dev])
        W[name] = np.linalg.lstsq(X, yv, rcond=None)[0]
    return W


def voc_score(Wv, name, row):
    return float(np.array([1, row["react_margin"], row["s_EVENT"], row["s_RESID"]]) @ Wv[name])


def thresholds(dev, Wv):
    th = {}
    for b in BUDGETS:
        for p in ("EVENT", "UNC", "RESID"):
            th[(p, b, None)] = float(np.quantile([d[f"s_{p}"] for d in dev], 1 - b))
        for name in ("FULL", "ROM", "SHADOW"):
            th[("VOC", b, name)] = float(np.quantile([voc_score(Wv, name, d) for d in dev], 1 - b))
    return th


def guarded(fn, *a, **k):
    """Preregistered failure handling (G1F audit): a non-finite state estimate, propagation or rollout is an explicit
    failure; the decision falls back to the bounded no-action choice and the failure is counted."""
    try:
        return fn(*a, **k), False
    except (ValueError, np.linalg.LinAlgError, FloatingPointError):
        return None, True
