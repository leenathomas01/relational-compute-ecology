#!/usr/bin/env python3
"""G1A Experiment B — statistical recruitment saturation of activation gates.

B1  analytic P(open) = 1 - q^N vs simulation under its assumptions (iid Gaussian, independent channels)
B2  departures: correlated (AR(1)), heavy-tailed (t3) and nonstationary noise
B3  the G1.2 operating point (2 channels, sigma 0.2, theta 0.3, hold 30)
B4  policies with rare events: open fraction vs detection at matched detection probability,
    one factor at a time (channels, noise level, SNR, threshold via sweeps, hold, correlation,
    rarity, bandwidth, tails, nonstationarity); operating points chosen on tune streams

    python g1a/scripts/run_b.py --out g1a/results/B
    python g1a/scripts/run_b.py --quick --out /tmp/g1a_B
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

G1A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1A))
from core.env import load  # noqa: E402
from core.gates import (ar1_noise, event_window_tx, gate_fixed, gate_hysteresis, gate_normalized, gate_persistence,  # noqa: E402
                        gate_refractory, p_open_iid, p_open_markov, score_gate, send_on_delta, stream)
from core.stats import mean_ci  # noqa: E402

SPLIT = {"tune": 2, "eval": 3, "test": 9}
BASE = dict(C=2, sigma=1.0, tau=0.0, tail="gauss", snr=4.0, rate=0.002, width=5, bandwidth=1, N=30, nonstat=None, sigma_eval=None)
VARIATIONS = {
    "base": {},
    "C1": {"C": 1}, "C4": {"C": 4}, "C8": {"C": 8},
    "snr2": {"snr": 2.0}, "snr3": {"snr": 3.0}, "snr6": {"snr": 6.0},
    "hold10": {"N": 10}, "hold100": {"N": 100},
    "corr3": {"tau": 3.0}, "corr10": {"tau": 10.0},
    "rare": {"rate": 0.0002}, "frequent": {"rate": 0.01},
    "bw3": {"bandwidth": 3}, "bw8": {"bandwidth": 8},
    "t3": {"tail": "t3"},
    "nonstat": {"nonstat": (3000, (0.5, 1.0, 2.0))},
    "noise_x2": {"sigma_eval": 2.0},       # tuned at sigma 1, evaluated at sigma 2
}
GRID_ABS = np.round(np.arange(1.0, 7.01, 0.25), 2)   # absolute thresholds (sigma = 1 units at tuning)
GRID_K = np.round(np.arange(1.0, 7.01, 0.25), 2)     # multiples of the estimated noise floor
GRID_D = np.round(np.arange(0.5, 8.01, 0.5), 2)      # send-on-delta thresholds
TARGET = 0.9


def rng(base_seed, split, part, var, idx):
    vid = sum((i + 1) * ord(c) for i, c in enumerate(var)) % 100003
    return np.random.default_rng(np.random.SeedSequence(base_seed, spawn_key=(SPLIT[split], part, vid, idx)))


def batch_means_se(x, nb=20):
    b = np.array_split(x, nb)
    m = np.array([v.mean() for v in b])
    return m.std(ddof=1) / np.sqrt(nb)


# ------------------------------------------------------------------ B1-B3
def b1(base_seed, K):
    rows = []
    r = np.random.default_rng(np.random.SeedSequence(base_seed, spawn_key=(SPLIT["eval"], 101)))
    for C in (1, 2, 4, 8):
        x = ar1_noise(r, K, C, 0.0)
        for ratio in (5.0, 3.0, 2.0, 1.5, 1.0):  # theta / sigma
            for N in (1, 5, 30, 100):
                o, _ = gate_fixed(x, ratio, N)
                an = p_open_iid(ratio, [1.0] * C, N)
                rows.append(dict(part="B1_iid", C=C, theta_over_sigma=ratio, N=N, tau=0, tail="gauss", sim=o.mean(),
                                 se=batch_means_se(o.astype(float)), analytic_iid=an, approx=np.nan))
    return rows


def b2(base_seed, K):
    rows = []
    r = np.random.default_rng(np.random.SeedSequence(base_seed, spawn_key=(SPLIT["eval"], 102)))
    C = 2
    for tau in (1.0, 3.0, 10.0, 30.0):
        x = ar1_noise(r, K, C, tau)
        rho = np.exp(-1.0 / tau)
        for ratio in (1.5, 2.5, 3.5):
            for N in (10, 30, 100):
                o, _ = gate_fixed(x, ratio, N)
                rows.append(dict(part="B2_corr", C=C, theta_over_sigma=ratio, N=N, tau=tau, tail="gauss", sim=o.mean(),
                                 se=batch_means_se(o.astype(float)), analytic_iid=p_open_iid(ratio, [1.0] * C, N),
                                 approx=p_open_markov(ratio, 1.0, C, N, rho)))
    x = ar1_noise(r, K, C, 0.0, "t3")
    for ratio in (1.5, 2.5, 3.5, 5.0):
        for N in (10, 30, 100):
            o, _ = gate_fixed(x, ratio, N)
            rows.append(dict(part="B2_t3", C=C, theta_over_sigma=ratio, N=N, tau=0, tail="t3", sim=o.mean(),
                             se=batch_means_se(o.astype(float)), analytic_iid=p_open_iid(ratio, [1.0] * C, N),
                             approx=p_open_iid(ratio, [1.0] * C, N, tail="t3")))
    scales = (0.5, 1.0, 2.0)
    x = ar1_noise(r, K, C, 0.0)
    sc = np.ones(K)
    k = 0
    while k < K:
        d = int(r.exponential(3000)) + 1
        sc[k:k + d] = r.choice(scales)
        k += d
    x = x * sc[:, None]
    srms = float(np.sqrt((sc ** 2).mean()))
    for ratio in (1.5, 2.5, 3.5):
        for N in (10, 30, 100):
            o, _ = gate_fixed(x, ratio, N)
            mix = float(np.mean([p_open_iid(ratio, [s] * C, N) for s in sc[::50]]))
            rows.append(dict(part="B2_nonstat", C=C, theta_over_sigma=ratio, N=N, tau=0, tail="gauss", sim=o.mean(),
                             se=batch_means_se(o.astype(float)), analytic_iid=p_open_iid(ratio, [srms] * C, N), approx=mix))
    return rows


def b3(base_seed, K):
    r = np.random.default_rng(np.random.SeedSequence(base_seed, spawn_key=(SPLIT["eval"], 103)))
    rows = []
    for sigma in (0.05, 0.1, 0.2):
        x = sigma * ar1_noise(r, K, 2, 0.0)
        o, _ = gate_fixed(x, 0.3, 30)
        rows.append(dict(part="B3_G1.2", C=2, theta_over_sigma=0.3 / sigma, N=30, tau=0, tail="gauss", sim=o.mean(),
                         se=batch_means_se(o.astype(float)), analytic_iid=p_open_iid(0.3, [sigma, sigma], 30), approx=np.nan))
    return rows


# ------------------------------------------------------------------ B4 policies
def policies(P):
    N = P["N"]
    return {
        "fixed": [(t, lambda x, t=t: gate_fixed(x, t, N)[0]) for t in GRID_ABS],
        "normalized": [(k, lambda x, k=k: gate_normalized(x, k, N, mode="ema2")[0]) for k in GRID_K],
        "normalized_frozen": [(k, lambda x, k=k: gate_normalized(x, k, N, mode="frozen")[0]) for k in GRID_K[::2]],
        "hysteresis": [(t, lambda x, t=t: gate_hysteresis(x, t, 0.6 * t, N)[0]) for t in GRID_ABS[::2]],
        "persistence2": [(t, lambda x, t=t: gate_persistence(x, t, N, 2)[0]) for t in GRID_ABS],
        "refractory": [(t, lambda x, t=t: gate_refractory(x, t, N, N)[0]) for t in GRID_ABS[::2]],
        "send_on_delta": [(d, lambda x, d=d: send_on_delta(x, d, heartbeat=None)) for d in GRID_D],
        "event_window": [(t, lambda x, t=t: event_window_tx(gate_fixed(x, t, 1)[1], N)) for t in GRID_ABS],
    }


COST = {  # per-sample modeled operations per channel (C) or per sample, and stored values
    "fixed": dict(cmp=1, mon=0, extra=0), "normalized": dict(cmp=1, mon=3, extra=0),
    "normalized_frozen": dict(cmp=1, mon=3, extra=0), "hysteresis": dict(cmp=2, mon=0, extra=1),
    "persistence2": dict(cmp=1, mon=0, extra=2), "refractory": dict(cmp=1, mon=0, extra=1),
    "send_on_delta": dict(cmp=2, mon=0, extra=0), "event_window": dict(cmp=1, mon=0, extra=1),
}


def evaluate(pol, fn, P, x, ons, K):
    out = fn(x)
    C = x.shape[1]
    if pol == "send_on_delta":
        any_sent, sent = out
        m = score_gate(any_sent, ons, P["width"], K)
        m["payload_per_sample"] = float(sent.sum() / K)
        m["comm_per_sample"] = float(any_sent.mean())
    elif pol == "event_window":
        tx, n = out
        m = score_gate(tx, ons, P["width"], K)
        m["payload_per_sample"] = float(tx.sum() * C / K)
        m["comm_per_sample"] = n / K
    else:
        m = score_gate(out, ons, P["width"], K)
        m["payload_per_sample"] = float(out.sum() * C / K)
        runs = int(np.sum(np.diff(np.concatenate([[0], out.astype(int)])) == 1))
        m["comm_per_sample"] = float(out.mean())
        m["openings"] = runs
    c = COST[pol]
    m["frontend_ops_per_sample"] = (c["cmp"] + c["mon"]) * C + c["extra"]
    m["monitor_ops_per_sample"] = c["mon"] * C
    return m


def b4(base_seed, n_tune, n_eval, K, quick):
    rows, picks = [], []
    for var, ov in VARIATIONS.items():
        P = {**BASE, **ov}
        mk = lambda split, i, sig: stream(rng(base_seed, split, 4, var, i), K, P["C"], sig, P["tau"], P["tail"], P["snr"] * P["sigma"] / sig,  # noqa: E731
                                          P["rate"], P["width"], P["bandwidth"], P["nonstat"])
        tune = [mk("test" if quick else "tune", i, P["sigma"]) for i in range(n_tune)]
        sig_e = P["sigma_eval"] or P["sigma"]
        evl = [mk("test" if quick else "eval", 1000 + i, sig_e) for i in range(n_eval)]
        # pulses keep the tuning amplitude (snr * sigma_tune) when the noise level changes
        for pol, cands in policies(P).items():
            tune_res = []
            for par, fn in cands:
                ms = [evaluate(pol, fn, P, x, ons, K) for x, ons, _ in tune]
                tune_res.append((par, np.mean([m["p_det"] for m in ms]), np.mean([m["open_frac"] for m in ms])))
            ok = [t for t in tune_res if t[1] >= TARGET]
            par = max(ok, key=lambda t: t[0])[0] if ok else min(tune_res, key=lambda t: t[0])[0]  # least sensitive admissible
            fn = dict(cands)[par]
            for i, (x, ons, _) in enumerate(evl):
                m = evaluate(pol, fn, P, x, ons, K)
                rows.append(dict(variation=var, policy=pol, param=par, admissible=bool(ok), stream=i, **m))
            # full sweep on the first two eval streams for frontier plots (descriptive)
            for p2, f2 in cands:
                for i, (x, ons, _) in enumerate(evl[:2]):
                    m = evaluate(pol, f2, P, x, ons, K)
                    picks.append(dict(variation=var, policy=pol, param=p2, stream=i, **m))
        print(var, flush=True)
    return rows, picks


def contamination(base_seed, K):
    """Noise-floor estimate during dense real events: sigma_hat bias and missed events (ema2 vs frozen)."""
    out = []
    for rate in (0.0002, 0.002, 0.01, 0.03):
        r = rng(base_seed, "eval", 5, f"cont{rate}", 0)
        x, ons, _ = stream(r, K, 2, 1.0, snr=4.0, rate=rate)
        for mode in ("ema2", "frozen"):
            o, trig, sh = gate_normalized(x, 3.0, 30, mode=mode)
            m = score_gate(o, ons, 5, K)
            out.append(dict(rate=rate, mode=mode, sigma_hat_mean=float(sh[200:].mean()), p_det=m["p_det"], open_frac=m["open_frac"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1a/results/B")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    cfg = load()
    bs = cfg["meta"]["base_seed"]
    q = args.quick
    Ka, K4, nt, ne = (40000, 20000, 2, 2) if q else (KA, 60000, 4, 8)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ana = b1(bs, Ka) + b2(bs, Ka) + b3(bs, Ka)
    print(f"analytic parts done ({time.time() - t0:.0f}s)", flush=True)
    rows, sweep = b4(bs, nt, ne, K4, q)
    cont = contamination(bs, K4 * 2)
    for fn, rr in (("analytic.csv", ana), ("policies.csv", rows), ("sweeps.csv", sweep), ("contamination.csv", cont)):
        with open(out / fn, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rr[0]))
            w.writeheader()
            w.writerows(rr)
    json.dump(dict(base=BASE, variations={k: str(v) for k, v in VARIATIONS.items()}, target_p_det=TARGET, K_analytic=Ka, K_stream=K4,
                   n_tune=nt, n_eval=ne, Ts_for_rates=0.01, wall_s=round(time.time() - t0, 1)), open(out / "manifest.json", "w"), indent=2)
    summarize(out, ana, rows, cont)
    print(f"done ({time.time() - t0:.0f}s)")


KA = 400000


def summarize(out, ana, rows, cont):
    L = ["# G1A Experiment B — gate saturation\n", "## B1–B3 analytic vs simulated open fraction\n",
         "`analytic_iid` = 1 − q^N; `approx` = Markov approximation (B2_corr), t3-marginal formula (B2_t3) or scale-mixture "
         "formula (B2_nonstat). `se` = batch-means standard error of the simulation.\n",
         "| part | C | θ/σ | N | τ | sim | se | 1 − q^N | approx |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in ana:
        L.append(f"| {r['part']} | {r['C']} | {r['theta_over_sigma']:.2f} | {r['N']} | {r['tau']:g} | {r['sim']:.4f} | {r['se']:.4f} | "
                 f"{r['analytic_iid']:.4f} | {r['approx']:.4f} |")
    iid = [r for r in ana if r["part"] == "B1_iid"]
    z = max(abs(r["sim"] - r["analytic_iid"]) / max(r["se"], np.sqrt(r["analytic_iid"] * (1 - r["analytic_iid"]) / KA), 1e-4)
            for r in iid)
    L.append(f"\nB1 maximum |sim − analytic| / se over {len(iid)} cells: {z:.2f}; maximum absolute error "
             f"{max(abs(r['sim'] - r['analytic_iid']) for r in iid):.4f}.\n")
    L.append("## B4 policies at matched detection (least sensitive setting with tune P(det) ≥ 0.9)\n")
    L.append("Transmitted fraction = fraction of samples passed downstream (gate open, value sent, or inside a sent window). "
             "Messages/sample: gates stream one message per open sample; send-on-delta one per send; event windows one per window. "
             "Payload = values per sample. False activations: opening runs (or sends) overlapping no pulse.\n")
    L.append("| variation | policy | param | P(det) | transmitted fraction | messages/sample | payload/sample | false activations/h | latency (samples) | front-end ops/sample |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for var in dict.fromkeys(r["variation"] for r in rows):
        for pol in dict.fromkeys(r["policy"] for r in rows):
            rr = [r for r in rows if r["variation"] == var and r["policy"] == pol]
            if not rr:
                continue
            f = lambda k: mean_ci([r[k] for r in rr])  # noqa: E731
            pd, of, cm, pl, fa, la = f("p_det"), f("open_frac"), f("comm_per_sample"), f("payload_per_sample"), f("false_per_h"), f("latency")
            adm = "" if rr[0]["admissible"] else " (not admissible)"
            L.append(f"| {var} | {pol} | {rr[0]['param']}{adm} | {pd[0]:.3f} | {of[0]:.4f} | {cm[0]:.4f} | {pl[0]:.3f} | {fa[0]:.0f} | {la[0]:.1f} | "
                     f"{rr[0]['frontend_ops_per_sample']} |")
    L.append("\n## Noise-floor contamination by real events (normalized gate, k = 3)\n")
    L.append("| event rate / sample | estimator | mean σ̂ (true 1) | P(det) | open fraction |")
    L.append("| --- | --- | --- | --- | --- |")
    for r in cont:
        L.append(f"| {r['rate']} | {r['mode']} | {r['sigma_hat_mean']:.3f} | {r['p_det']:.3f} | {r['open_frac']:.4f} |")
    (out / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
