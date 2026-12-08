#!/usr/bin/env python3
"""Experiment B — residual semantics. See PREREGISTRATION.md §B.

    python g11/scripts/run_b.py --out g11/results/B         (from simulations/)
    python g11/scripts/run_b.py --quick --out /tmp/b_quick
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mech.common import Network, Ridge, causal_features, fmt_ci, g1_tuned, load, md_table, r2, write_csv  # noqa: E402
from mech import exp_b  # noqa: E402

TARGETS = ["T1_event_in_0.3s", "T2_slow_drift", "T3_precursor_within_1s"]
BURN_S = 10.0


def fit_eval(Xtr, Ytr, Xva, Yva, Xte, Yte_eps, alphas):
    """Per-target alpha by validation R^2; returns per-episode sufficient stats on test."""
    models = [Ridge(a).fit(Xtr, Ytr) for a in alphas]
    sc = np.stack([r2(Yva, mdl.predict(Xva)) for mdl in models])
    best = np.nan_to_num(sc, nan=-np.inf).argmax(0)
    B, n, F = Xte.shape
    P = np.stack([mdl.predict(Xte.reshape(-1, F)) for mdl in models])
    Ph = P[best, :, np.arange(P.shape[2])].T.reshape(B, n, -1)
    return {"sse": ((Yte_eps - Ph) ** 2).sum(1), "sy": Yte_eps.sum(1), "syy": (Yte_eps**2).sum(1), "n": n}


def pooled(st, idx):
    N = st["n"] * len(idx)
    sst = st["syy"][idx].sum(0) - st["sy"][idx].sum(0) ** 2 / N
    return 1 - st["sse"][idx].sum(0) / sst


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g11/results/B")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load()
    g = cfg["g11"]
    dur = 40.0
    if args.quick:
        dur, splits, nb = 15.0, {"tr": ("test", range(0, 4)), "va": ("test", range(100, 103)),
                                 "te": ("test", range(200, 204))}, 50
    else:
        splits = {"tr": ("dev", range(g["n_train"])), "va": ("tune", range(g["n_val"])),
                  "te": ("eval", range(g["n_test"]))}
        nb = int(g["n_boot"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    net = Network(cfg)
    p = g1_tuned()["rce"]
    sc = exp_b.SIGNAL["s_scale"]
    data = {}
    for key, (split, idxs) in splits.items():
        eps = [exp_b.b_episode(cfg, split, i, dur) for i in idxs]
        data[key] = {"s": np.stack([e["s"] for e in eps]) / sc, "o": np.stack([e["o"] for e in eps]) / sc,
                     "T": np.stack([e["T"] for e in eps])}
    Ts = cfg["time"]["Ts"]
    K = data["tr"]["s"].shape[1]
    v = np.zeros(K, bool)
    v[int(BURN_S / Ts) if not args.quick else 300:K - 40] = True
    F, M, S = net.slices
    alphas = g["probe_alphas"]
    conditions = [(d, 1.0) for d in exp_b.DEFINITIONS] + [("predictive", 0.1), ("predictive", 10.0),
                                                          ("correction", 0.1), ("correction", 10.0)]
    stats, rows, energy_rows = {}, [], []

    def tgt(key):
        return data[key]["T"][:, v]

    # reference: linear history of the observation itself (raised-cosine bank, 2 s)
    ref_feats = {k: causal_features(data[k]["s"][..., None], "rcb", 30, 2.0, Ts)[:, v] for k in splits}
    stats[("s_history", "rcb(s)")] = fit_eval(ref_feats["tr"].reshape(-1, 30), tgt("tr").reshape(-1, 3),
                                              ref_feats["va"].reshape(-1, 30), tgt("va").reshape(-1, 3),
                                              ref_feats["te"], tgt("te"), alphas)
    for defn, mus in conditions:
        Zs, R1s = {}, {}
        for key in splits:
            Z, R1, R2, mx = exp_b.run_cascade(net, data[key]["s"], data[key]["o"], cfg, defn, p, mu_scale=mus)
            Zs[key], R1s[key] = Z[:, v], R1
            if key == "te":
                energy_rows.append({"definition": defn, "mu_scale": mus,
                                    "rho1_var_over_s_var": float(R1[:, v].var() / data[key]["s"][:, v].var()),
                                    "rho2_var_over_s_var": float(R2[:, v].var() / data[key]["s"][:, v].var()),
                                    "max_abs_x": mx})
        name = f"{defn}" + ("" if mus == 1.0 else f"_mu{mus:g}")
        for view, cols in (("M+S", np.r_[M, S]), ("all", np.r_[F, M, S]), ("F", np.r_[F])):
            X = {k: Zs[k][..., cols] for k in splits}
            stats[(name, view)] = fit_eval(X["tr"].reshape(-1, len(cols)), tgt("tr").reshape(-1, 3),
                                           X["va"].reshape(-1, len(cols)), tgt("va").reshape(-1, 3),
                                           X["te"], tgt("te"), alphas)
        rf = {k: causal_features(R1s[k][..., None], "rcb", 30, 2.0, Ts)[:, v] for k in splits}
        stats[(name, "rcb(rho1)")] = fit_eval(rf["tr"].reshape(-1, 30), tgt("tr").reshape(-1, 3),
                                              rf["va"].reshape(-1, 30), tgt("va").reshape(-1, 3), rf["te"],
                                              tgt("te"), alphas)
        print(f"  {name} done ({time.time() - t0:.0f}s)")
    Bte = data["te"]["s"].shape[0]
    rng = np.random.default_rng(5)
    boots = [rng.integers(0, Bte, Bte) for _ in range(nb)]
    allidx = np.arange(Bte)
    for (name, view), st in stats.items():
        est = pooled(st, allidx)
        bs = np.stack([pooled(st, i) for i in boots])
        r = {"condition": name, "view": view}
        for j, tn in enumerate(TARGETS):
            r[tn] = float(est[j])
            r[tn + "_lo"], r[tn + "_hi"] = float(np.quantile(bs[:, j], 0.025)), float(np.quantile(bs[:, j], 0.975))
        rows.append(r)
    # paired differences vs parallel access (downstream M+S view and transmitted signal)
    diffs = []
    for name in sorted({k[0] for k in stats if k[0] != "s_history"}):
        for view in ("M+S", "rcb(rho1)"):
            if name == "parallel" or (name, view) not in stats or ("parallel", view) not in stats:
                continue
            a, b = stats[(name, view)], stats[("parallel", view)]
            est = pooled(a, allidx) - pooled(b, allidx)
            bs = np.stack([pooled(a, i) - pooled(b, i) for i in boots])
            r = {"condition": name, "view": view, "vs": "parallel"}
            for j, tn in enumerate(TARGETS):
                r[tn] = float(est[j])
                r[tn + "_lo"], r[tn + "_hi"] = float(np.quantile(bs[:, j], 0.025)), float(np.quantile(bs[:, j], 0.975))
            diffs.append(r)
    # B-2: paired differences vs the predictive definition (downstream M+S view)
    diffs_pred = []
    for name in ("correction", "representation", "parallel", "frequency"):
        a, b = stats[(name, "M+S")], stats[("predictive", "M+S")]
        est = pooled(a, allidx) - pooled(b, allidx)
        bs = np.stack([pooled(a, i) - pooled(b, i) for i in boots])
        r = {"condition": name, "view": "M+S", "vs": "predictive"}
        for j, tn in enumerate(TARGETS):
            r[tn] = float(est[j])
            r[tn + "_lo"], r[tn + "_hi"] = float(np.quantile(bs[:, j], 0.025)), float(np.quantile(bs[:, j], 0.975))
        diffs_pred.append(r)
    write_csv(out / "paired_vs_predictive.csv", diffs_pred)
    write_csv(out / "probes.csv", rows)
    write_csv(out / "paired_vs_parallel.csv", diffs)
    write_csv(out / "residual_variance.csv", energy_rows)
    L = ["# Experiment B — residual semantics (results)\n",
         f"Held-out test episodes (split `eval`), {dur:.0f} s each, first {BURN_S:.0f} s discarded (online readout "
         "warm-up). Pooled test R² with episode-bootstrap 95% CI. Targets: T1 = event amplitude 0.3 s ahead "
         "(requires remembering a weak precursor 0.5–0.8 s back), T2 = slow drift hidden under a fast nuisance, "
         "T3 = indicator that a weak precursor started within the last 1 s. `M+S` = probe on medium+slow states "
         "only (what downstream stages received); `rcb(rho1)` = probe on a 2 s raised-cosine history of the "
         "signal the fast stage transmits.\n"]
    hdr = ["condition", "view"] + TARGETS
    body = [[r["condition"], r["view"]] + [fmt_ci(r[t], r[t + "_lo"], r[t + "_hi"], 2) for t in TARGETS] for r in rows]
    L.append(md_table(hdr, body) + "\n")
    L.append("## Paired difference vs parallel access (negative = information lost relative to parallel)\n")
    body = [[r["condition"], r["view"]] + [fmt_ci(r[t], r[t + "_lo"], r[t + "_hi"], 2) for t in TARGETS] for r in diffs]
    L.append(md_table(hdr, body) + "\n")
    L.append("## Paired difference vs the predictive definition, M+S view (criterion B-2; positive = preserves more)\n")
    body = [[r["condition"], r["view"]] + [fmt_ci(r[t], r[t + "_lo"], r[t + "_hi"], 2) for t in TARGETS] for r in diffs_pred]
    L.append(md_table(hdr, body) + "\n")
    L.append("## Transmitted residual variance relative to the observation\n")
    L.append(md_table(["condition", "mu scale", "var(rho1)/var(s)", "var(rho2)/var(s)", "max |x|"],
                      [[r["definition"], r["mu_scale"], f"{r['rho1_var_over_s_var']:.3f}", f"{r['rho2_var_over_s_var']:.3f}",
                        f"{r['max_abs_x']:.3f}"] for r in energy_rows]) + "\n")
    (out / "summary.md").write_text("\n".join(L))
    json.dump({"duration": dur, "burn_s": BURN_S, "signal": exp_b.SIGNAL, "conditions": conditions,
               "wall_s": round(time.time() - t0, 1)}, open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
