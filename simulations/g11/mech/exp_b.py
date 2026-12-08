"""Experiment B — residual semantics.

Open-loop three-stage cascade (G1 network and G1-tuned reservoir parameters) driven by an
observation s(t) that contains a fast nuisance, a slowly accumulating drift, weak precursors
and the events they announce. Five definitions of what the fast stage passes to the medium
stage (rho1) and the medium stage passes to the slow stage (rho2) are compared. All are
causal: every quantity at sample k uses s, o up to k only, and every learned readout is
updated only from data available at k.

Notation: h_X(t_k) = [z_X(t_k); 1] (state of stage X before sample k enters), NLMS rate
mu*Ts, normalizer 0.1 + |h|^2, H = correction horizon in samples.

predictive      rho1_k = s_k - v_F.h_F(t_k);             rho2_k = rho1_k - v_M.h_M(t_k)
                (one-step prediction residual, as in G1; v trained to minimize the residual)
correction      rho1_k = o_k - a_F.h_F(t_{k-H});         rho2_k = rho1_k - a_M.h_M(t_{k-H})
                (unresolved *task* error: o is the independently measured outcome; a_F is trained
                to predict o H samples ahead, a_M to predict the remaining error; the error of
                a prediction is only used once the outcome it predicted has been measured)
representation  rho1_k = s_{k-1} - r_F.h_F(t_k);         rho2_k = rho1_{k-1} - r_M.h_M(t_k)
                (what the upstream state failed to preserve about the input it has just integrated)
parallel        rho1_k = rho2_k = s_k                     (no cascade: parallel observation access)
frequency       rho1 = LP_0.1(s) - LP_1.0(s),  rho2 = LP_1.0(s)   (fixed first-order filters, tau in s)
"""

from __future__ import annotations

import numpy as np

from .common import OpenLoopReservoir
from rce_sim.reservoir import CH_RHO0, CH_RHO1, CH_RHO2
from rce_sim.seeds import SPLIT_IDS
from rce_sim.scenarios import raised_cosine

DEFINITIONS = ("predictive", "correction", "representation", "parallel", "frequency")
# Calibrated on the `test` split before preregistration (see PREREGISTRATION.md §B): with
# prec_amp 0.15, width 0.3 s, fast_std 0.3, drift_std 0.3 no representation could detect the
# precursor (held-out R^2 <= 0.03), which would have made the comparison uninformative.
SIGNAL = dict(fast_tau=0.02, fast_std=0.1, drift_tau=5.0, drift_std=0.15, prec_amp=-0.25, prec_width=0.5,
              event_amp=0.6, event_width=0.2, prec_to_event=0.8, min_gap=2.5, rate=0.3, white=0.05,
              outcome_noise=0.02, s_scale=0.3, T1_horizon=0.3, T3_window=1.0)


def _rng(cfg, split, idx, comp):
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"],
                                                        spawn_key=(SPLIT_IDS[split], int(idx), 50 + comp)))


def _ou(rng, K, Ts, tau, std):
    a = np.exp(-Ts / tau)
    q = std * np.sqrt(1 - a * a)
    xi = rng.standard_normal(K)
    out = np.empty(K)
    out[0] = std * xi[0]
    for k in range(1, K):
        out[k] = a * out[k - 1] + q * xi[k]
    return out


def b_episode(cfg, split, idx, duration=40.0, sig=SIGNAL):
    Ts = cfg["time"]["Ts"]
    K = int(round(duration / Ts))
    t = np.arange(K) * Ts
    nf = _ou(_rng(cfg, split, idx, 0), K, Ts, sig["fast_tau"], sig["fast_std"])
    w = _ou(_rng(cfg, split, idx, 1), K, Ts, sig["drift_tau"], sig["drift_std"])
    re = _rng(cfg, split, idx, 2)
    prec_on, p, e = [], np.zeros(K), np.zeros(K)
    tp = 1.0
    while True:
        tp += sig["min_gap"] + re.exponential(1 / sig["rate"])
        if tp + sig["prec_to_event"] + sig["event_width"] > duration - 0.5:
            break
        prec_on.append(tp)
        p += sig["prec_amp"] * raised_cosine(t, tp, sig["prec_width"])
        e += sig["event_amp"] * raised_cosine(t, tp + sig["prec_to_event"], sig["event_width"])
    white = sig["white"] * _rng(cfg, split, idx, 3).standard_normal(K)
    onoise = sig["outcome_noise"] * _rng(cfg, split, idx, 4).standard_normal(K)
    s = nf + w + p + e + white
    o = e + w + onoise
    H1 = int(round(sig["T1_horizon"] / Ts))
    T1 = np.zeros(K)
    T1[: K - H1] = e[H1:]
    T3 = np.zeros(K)
    for tp in prec_on:
        k0 = int(np.ceil(tp / Ts - 1e-9)) + 1  # onset sample visible to features from here
        k1 = k0 + int(round(sig["T3_window"] / Ts))
        T3[k0:k1] = 1.0
    return {"t": t, "s": s, "o": o, "T": np.stack([T1, w, T3], 1), "prec_on": prec_on,
            "components": {"fast": nf, "drift": w, "prec": p, "event": e}}


def run_cascade(net, s_n, o_n, cfg, defn, rce_p, mu_scale=1.0, H=30, record=True):
    """s_n, o_n: (B, K) normalized observation and outcome. Returns states (B,K,n) float32 and the
    transmitted residuals rho1, rho2 (B,K)."""
    if defn not in DEFINITIONS:
        raise ValueError(defn)
    Ts, m = cfg["time"]["Ts"], int(cfg["time"]["substeps"])
    B, K = s_n.shape
    res = OpenLoopReservoir(net, B, rce_p["coupling"], rce_p["fat_alpha"], rce_p["fat_theta"], rce_p["fat_max"],
                            rce_p["fat_trec"], rce_p["fatigue_on"])
    F, M, S = net.slices
    nF, nM = F.stop - F.start, M.stop - M.start
    vF, vM = np.zeros((B, nF + 1)), np.zeros((B, nM + 1))
    mu = rce_p["mu"] * mu_scale * Ts
    hF_ring = np.zeros((H + 1, B, nF + 1))
    hM_ring = np.zeros((H + 1, B, nM + 1))
    lp1, lp2 = np.zeros(B), np.zeros(B)
    a1, a2 = 1 - np.exp(-Ts / 0.1), 1 - np.exp(-Ts / 1.0)
    s_prev, r1_prev = np.zeros(B), np.zeros(B)
    Z = np.zeros((B, K, net.n), np.float32) if record else None
    R1, R2 = np.zeros((B, K)), np.zeros((B, K))
    ones = np.ones((B, 1))
    bF, bM, bS = net.Bin[:, CH_RHO0], net.Bin[:, CH_RHO1], net.Bin[:, CH_RHO2]

    def nlms(v, h, err):
        return v + (mu * err / (0.1 + (h**2).sum(1)))[:, None] * h

    for k in range(K):
        z = res.z()
        if record:
            Z[:, k] = z
        hF = np.concatenate([z[:, F], ones], 1)
        hM = np.concatenate([z[:, M], ones], 1)
        sk, ok = s_n[:, k], o_n[:, k]
        if defn == "predictive":
            r1 = sk - (vF * hF).sum(1)
            vF = nlms(vF, hF, r1)
            r2 = r1 - (vM * hM).sum(1)
            vM = nlms(vM, hM, r2)
        elif defn == "correction":
            hF_ring[k % (H + 1)] = hF
            hM_ring[k % (H + 1)] = hM
            if k >= H:
                hF_old, hM_old = hF_ring[(k - H) % (H + 1)], hM_ring[(k - H) % (H + 1)]
                r1 = ok - (vF * hF_old).sum(1)
                vF = nlms(vF, hF_old, r1)
                r2 = r1 - (vM * hM_old).sum(1)
                vM = nlms(vM, hM_old, r2)
            else:
                r1, r2 = ok.copy(), ok.copy()
        elif defn == "representation":
            r1 = s_prev - (vF * hF).sum(1)
            vF = nlms(vF, hF, r1)
            r2 = r1_prev - (vM * hM).sum(1)
            vM = nlms(vM, hM, r2)
            r1_prev = r1
        elif defn == "parallel":
            r1, r2 = sk.copy(), sk.copy()
        else:  # frequency
            lp1 = lp1 + a1 * (sk - lp1)
            lp2 = lp2 + a2 * (sk - lp2)
            r1, r2 = lp1 - lp2, lp2.copy()
        s_prev = sk
        R1[:, k], R2[:, k] = r1, r2
        res.drive = rce_p["in_scale"] * (sk[:, None] * bF + r1[:, None] * bM + r2[:, None] * bS) + net.bias
        res.advance(Ts, m)
    # NOTE (G1.2 audit, see results/ERRATUM.md): final-state max |x|, not the trajectory maximum.
    return Z, R1, R2, float(np.abs(res.x).max())
