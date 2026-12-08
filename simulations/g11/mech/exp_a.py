"""Experiment A — representation before control.

Open loop (no plant, no control): do fast/medium/slow reservoir states retain linearly
recoverable information about past cues at lags 10 ms – 2 s? Compared with conventional
causal feature banks of equal size. Also probes the reservoir states of the deployed G1 RCE
controller recorded in closed loop.

Cue sequences come from the G1 ``7_train`` generator (separate channel-1 and channel-2
events), with new G1.1 seeds. Features at sample k use cue samples <= k-1 only.
"""

from __future__ import annotations

import copy

import numpy as np

from .common import (CH_C1, CH_C2, Network, OpenLoopReservoir, Ridge, causal_features, network_variant, r2)
from rce_sim.scenarios import make_episode

RES_CONFIGS = ("fast_only", "direct_all", "fixed_bypass", "adaptive_bypass")
CONV = ("tdl", "rcb", "efb")
TIME_BINS = [(0.0, 0.1), (0.1, 0.3), (0.3, 0.6), (0.6, 1.0), (1.0, 1.5), (1.5, 2.0)]


# ---------------------------------------------------------------- data
def cue_dataset(cfg: dict, split: str, n: int, noise: float = 0.05, amp: float = 1.0) -> dict:
    """Clean cue, noisy input cue, pulse disturbance and event times for n episodes."""
    c0 = copy.deepcopy(cfg)
    c0["events"]["cue_noise_std"] = 0.0
    c1 = copy.deepcopy(cfg)
    c1["events"]["cue_noise_std"] = 1.0
    clean, unit_noise, dpulse, events = [], [], [], []
    for i in range(n):
        e0 = make_episode("7_train", c0, split, i)
        e1 = make_episode("7_train", c1, split, i)
        st = make_episode("1_stationary", c0, split, i)
        clean.append(e0["cue"])
        unit_noise.append(e1["cue"] - e0["cue"])
        dpulse.append(e0["d"] - st["d"])
        events.append(e0["events"])
    clean = np.stack(clean)
    return {"clean": clean, "input": amp * clean + noise * np.stack(unit_noise), "dpulse": np.stack(dpulse),
            "events": events, "t": e0["t"], "Ts": cfg["time"]["Ts"]}


def targets(ds: dict, cfg: dict) -> dict:
    g = cfg["g11"]
    Ts = ds["Ts"]
    clean = ds["clean"]
    B, K, C = clean.shape
    lags = [int(round(l_ / Ts)) for l_ in g["lags_s"]]
    lag_t = np.zeros((B, K, C * len(lags)))
    for j, l_ in enumerate(lags):
        for c in range(C):
            lag_t[:, l_:, c * len(lags) + j] = clean[:, : K - l_, c]
    hs = [int(round(h / Ts)) for h in g["pred_horizons_s"]]
    pred_t = np.zeros((B, K, len(hs)))
    for j, h in enumerate(hs):
        pred_t[:, : K - h, j] = ds["dpulse"][:, h:]
    # elapsed time since the most recent cue onset (any channel) and its identity, using only
    # cue onsets at or before k-1 (the latest information the features can contain)
    elapsed = np.full((B, K), np.inf)
    ident = np.zeros((B, K), dtype=int)
    t = ds["t"]
    for b, ev in enumerate(ds["events"]):
        on = sorted([(tc, 1) for tc in ev["cue1_times"]] + [(tc, 2) for tc in ev["cue2_times"]])
        for tc, ch in on:
            ks = int(np.ceil(tc / Ts - 1e-9)) + 1  # first k whose features contain the onset sample
            elapsed[b, ks:] = t[ks:] - tc
            ident[b, ks:] = ch
    burn = int(round(cfg["time"]["burn_in"] / Ts))
    valid = np.zeros(K, bool)
    valid[max(burn, max(lags)):K - max(hs)] = True
    return {"lag": lag_t, "pred": pred_t, "elapsed": elapsed, "ident": ident, "valid": valid,
            "lag_names": [f"c{c + 1}@{l_}" for c in range(C) for l_ in g["lags_s"]],
            "pred_names": [f"pulse+{h}" for h in g["pred_horizons_s"]]}


# ------------------------------------------------------------ feature makers
def reservoir_states(net: Network, cue_in: np.ndarray, cfg: dict, in_scale, coupling, mode: str, rce_p: dict,
                     theta_b: float = 0.3, hold_s: float = 0.3) -> tuple[np.ndarray, dict]:
    """Open-loop reservoir states z(t_k) (inputs <= k-1). mode in RES_CONFIGS.
    in_scale / coupling may be (B,) arrays. Residual inputs (rho channels) are zero: there is
    no task error in open loop.

    adaptive_bypass: the raw cue reaches the sparse M/S bypass units only while a surprise gate
    is open. Surprise = |c_k - q_k|_1 where q_k = V [z_F(t_k); 1] is the fast reservoir's
    one-step cue predictor (NLMS, rate rce_p['mu']). The gate opens when surprise > theta_b
    and stays open for hold_s after the last supra-threshold sample.
    """
    Ts, m = cfg["time"]["Ts"], int(cfg["time"]["substeps"])
    B, K, _ = cue_in.shape
    if mode == "direct_all":
        net = network_variant(net, "direct_all")
    Bc = net.Bin[:, [CH_C1, CH_C2]].T  # (2, n)
    Bbp = net.Bbp[:, [CH_C1, CH_C2]].T
    in_scale = np.broadcast_to(np.asarray(in_scale, float), (B,))
    res = OpenLoopReservoir(net, B, coupling, rce_p["fat_alpha"], rce_p["fat_theta"], rce_p["fat_max"],
                            rce_p["fat_trec"], rce_p["fatigue_on"])
    F = net.slices[0]
    nF = F.stop - F.start
    V = np.zeros((B, nF + 1, 2))
    hold = np.zeros(B)
    Z = np.zeros((B, K, net.n), np.float32)
    gate_open = np.zeros(B)
    for k in range(K):
        z = res.z()
        Z[:, k] = z
        c = cue_in[:, k]
        bp = np.zeros(B)
        if mode == "fixed_bypass":
            bp[:] = 1.0
        elif mode == "adaptive_bypass":
            h = np.concatenate([z[:, F], np.ones((B, 1))], 1)
            q = np.einsum("bi,bic->bc", h, V)
            err = c - q
            V += (rce_p["mu"] * Ts / (0.1 + (h**2).sum(1)))[:, None, None] * h[:, :, None] * err[:, None, :]
            sur = np.abs(err).sum(1)
            hold = np.where(sur > theta_b, hold_s, np.maximum(hold - Ts, 0.0))
            bp = (hold > 0).astype(float)
            gate_open += bp
        res.drive = in_scale[:, None] * (c @ Bc + bp[:, None] * (c @ Bbp)) + net.bias
        res.advance(Ts, m)
    # NOTE (G1.2 audit, see results/ERRATUM.md): "max_abs_x" is max |x| of the FINAL state only, not the
    # maximum over the trajectory. Kept unchanged so that the committed G1.1 results stay reproducible.
    return Z, {"bypass_open_frac": gate_open / K, "max_abs_x": float(np.abs(res.x).max())}


def conventional_features(cue_in: np.ndarray, kind: str, cfg: dict) -> np.ndarray:
    Ts = cfg["time"]["Ts"]
    if kind == "raw":
        prev = np.concatenate([np.zeros_like(cue_in[:, :1]), cue_in[:, :-1]], axis=1)
        return prev
    return causal_features(cue_in, kind, 30, 2.0, Ts)


# ---------------------------------------------------------------- probing
def _fit_select(Xtr, Ytr, Xva, Yva, alphas):
    """Fit every alpha; pick alpha per output column by validation R^2."""
    models = [Ridge(a).fit(Xtr, Ytr) for a in alphas]
    scores = np.stack([r2(Yva, mdl.predict(Xva)) for mdl in models])  # (A, cols)
    scores = np.where(np.isfinite(scores), scores, -np.inf)
    best = scores.argmax(0)
    return models, best, scores.max(0)


def _predict_sel(models, best, X):
    P = np.stack([mdl.predict(X) for mdl in models])  # (A, N, cols)
    return P[best, :, np.arange(P.shape[2])].T


def probe(feats: dict, tg: dict, cfg: dict, n_boot: int = 2000, seed: int = 0) -> dict:
    """feats/tg: dicts with keys 'tr','va','te' -> feature arrays (B,K,F) / target dicts."""
    alphas = cfg["g11"]["probe_alphas"]
    out = {}
    v = tg["tr"]["valid"]

    def stack(split, key):
        return feats[split][:, v].reshape(-1, feats[split].shape[2]), tg[split][key][:, v].reshape(
            -1, tg[split][key].shape[2])

    Xtr, Ytr = stack("tr", "lag")
    Xva, Yva = stack("va", "lag")
    _, Ptr = stack("tr", "pred")
    _, Pva = stack("va", "pred")
    Ytr2 = np.concatenate([Ytr, Ptr], 1)
    Yva2 = np.concatenate([Yva, Pva], 1)
    models, best, val_scores = _fit_select(Xtr, Ytr2, Xva, Yva2, alphas)
    out["val_lag_r2_mean"] = float(np.mean(val_scores[: Ytr.shape[1]]))
    out["val_pred_r2_mean"] = float(np.mean(val_scores[Ytr.shape[1]:]))
    # test, per-episode sufficient statistics for pooled R^2 with episode bootstrap
    Fte = feats["te"]
    Bte = Fte.shape[0]
    Yte = np.concatenate([tg["te"]["lag"], tg["te"]["pred"]], 2)[:, v]
    Phat = _predict_sel(models, best, Fte[:, v].reshape(-1, Fte.shape[2])).reshape(Yte.shape)
    sse = ((Yte - Phat) ** 2).sum(1)
    sy = Yte.sum(1)
    syy = (Yte**2).sum(1)
    n = Yte.shape[1]

    def pooled(idx):
        S, Y1, Y2 = sse[idx].sum(0), sy[idx].sum(0), syy[idx].sum(0)
        N = n * len(idx)
        sst = Y2 - Y1**2 / N
        return 1 - S / np.where(sst > 0, sst, np.nan)

    r2_te = pooled(np.arange(Bte))
    rng = np.random.default_rng(seed)
    boots = np.stack([pooled(rng.integers(0, Bte, Bte)) for _ in range(n_boot)])
    out["r2"] = r2_te
    out["r2_lo"] = np.nanquantile(boots, 0.025, 0)
    out["r2_hi"] = np.nanquantile(boots, 0.975, 0)
    nl = Ytr.shape[1]
    mc_b = np.nanmean(np.clip(boots[:, :nl], 0, None), 1)
    out["memory_capacity"] = float(np.nanmean(np.clip(r2_te[:nl], 0, None)))
    out["memory_capacity_ci"] = (float(np.quantile(mc_b, 0.025)), float(np.quantile(mc_b, 0.975)))
    # identity and timing (samples with an onset within the last 2 s)
    def id_stack(split):
        el = tg[split]["elapsed"][:, v]
        idn = tg[split]["ident"][:, v]
        X = feats[split][:, v]
        msk = el <= 2.0
        Y = np.stack([(idn == 1) & msk, (idn == 2) & msk], -1).astype(float)
        return X, Y, el, idn, msk

    Xa, Ya, ela, _, ma = id_stack("tr")
    Xb, Yb, elb, _, mb = id_stack("va")
    Fdim = Xa.shape[2]
    mid, bid, _ = _fit_select(Xa.reshape(-1, Fdim), Ya.reshape(-1, 2), Xb.reshape(-1, Fdim), Yb.reshape(-1, 2), alphas)
    Xc, _, elc, idc, mc_ = id_stack("te")
    sc = _predict_sel(mid, bid, Xc.reshape(-1, Fdim)).reshape(Xc.shape[0], Xc.shape[1], 2)
    pred_id = np.where(sc[..., 0] >= sc[..., 1], 1, 2)
    correct = (pred_id == idc) & mc_
    acc = {}
    for lo, hi in TIME_BINS:
        sel = mc_ & (elc >= lo) & (elc < hi)
        per_ep_c, per_ep_n = (correct & sel).sum(1), sel.sum(1)
        a = per_ep_c.sum() / max(per_ep_n.sum(), 1)
        bs = []
        for _ in range(max(n_boot // 4, 2)):
            idx = rng.integers(0, Bte, Bte)
            bs.append(per_ep_c[idx].sum() / max(per_ep_n[idx].sum(), 1))
        acc[f"{lo}-{hi}"] = (float(a), float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975)))
    out["identity_acc"] = acc
    # timing: regress elapsed time on samples with elapsed <= 2 s
    Xt, yt = Xa[ma], ela[ma][:, None]
    Xv, yv = Xb[mb], elb[mb][:, None]
    mt, bt, _ = _fit_select(Xt, yt, Xv, yv, alphas)
    yhat = _predict_sel(mt, bt, Xc[mc_])[:, 0]
    ytrue = elc[mc_]
    out["timing_rmse_s"] = float(np.sqrt(np.mean((yhat - ytrue) ** 2)))
    out["timing_rmse_chance_s"] = float(np.std(ytrue))
    ep_of = np.repeat(np.arange(Bte), mc_.sum(1))
    se = (yhat - ytrue) ** 2
    bs = []
    for _ in range(max(n_boot // 4, 2)):
        idx = rng.integers(0, Bte, Bte)
        sel = np.concatenate([np.nonzero(ep_of == i)[0] for i in idx])
        bs.append(np.sqrt(se[sel].mean()))
    out["timing_rmse_ci"] = (float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975)))
    return out
