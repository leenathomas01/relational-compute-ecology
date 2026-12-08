#!/usr/bin/env python3
"""EXPLORATORY (post hoc, not preregistered) diagnostic for Experiment D: can the direct-access
reservoir anticipate in closed loop when its readout is fitted offline instead of learned online?

PID (D-tuned) + feedforward from causal cue features; readout = ridge fit on development episodes
(split dev, 20 x 3_cue) to the ideal command -dpulse[k+D0]/g_nom, alpha chosen on split tune.
Evaluated on the same held-out D stages and seeds as run_d.py.

    python g11/scripts/explore_d_offline_readout.py --out g11/results/D
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mech.common import Network, Ridge, boot_mean_ci, fmt_ci, g1_tuned, load, md_table, network_variant, r2, write_csv  # noqa
from mech import exp_d  # noqa
from rce_sim.metrics import episode_metrics  # noqa
from rce_sim.scenarios import make_episode, stack  # noqa
from rce_sim.simulate import simulate  # noqa


def collect(fs_proto, cfg, split, n):
    D = int(cfg["plant"]["delay_samples"])
    X, Y = [], []
    for i in range(n):
        ep = make_episode("3_cue", cfg, split, i)
        dp = exp_d.pulse_component(cfg, "3_cue", split, i)
        fs = fs_proto.clone(1)
        K = len(dp)
        F = []
        for k in range(K):
            F.append(fs.features()[0].copy())
            fs.push(ep["cue"][k][None])
            fs.advance(cfg["time"]["Ts"], int(cfg["time"]["substeps"]))
        F = np.array(F)
        tgt = np.zeros(K)
        tgt[: K - D] = -dp[D:] / cfg["plant"]["g_nominal"]
        b = int(cfg["time"]["burn_in"] / cfg["time"]["Ts"])
        X.append(F[b:K - D])
        Y.append(tgt[b:K - D])
    return np.concatenate(X), np.concatenate(Y)[:, None]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g11/results/D")
    args = ap.parse_args()
    out = Path(args.out)
    cfg = load("d_benchmark.toml")
    tuned = json.load(open(out / "tuned_params.json"))
    net = Network(cfg)
    nd = network_variant(net, "direct_all")
    pr = tuned["rce_direct"]
    protos = {"RESERVOIR_FF_OFFLINE": exp_d.ReservoirFeatures(nd, cfg, pr["in_scale"], pr["coupling"], pr),
              "RCB_FF_OFFLINE": exp_d.RCBFeatures(cfg["time"]["Ts"])}
    stages = cfg["splits"]["eval_stages"]
    ns = int(cfg["splits"]["eval_seeds_per_stage"])
    rows, fitinfo = [], []
    for name, proto in protos.items():
        Xtr, Ytr = collect(proto, cfg, "dev", 20)
        Xva, Yva = collect(proto, cfg, "tune", 10)
        best = max(cfg["g11"]["probe_alphas"], key=lambda a: r2(Yva, Ridge(a).fit(Xtr, Ytr).predict(Xva))[0])
        m = Ridge(best).fit(Xtr, Ytr)
        fitinfo.append({"arm": name, "alpha": best, "val_r2_ideal_command": float(r2(Yva, m.predict(Xva))[0])})
        ctrl = exp_d.FeatureFFPID(1, cfg, tuned["pid"], (m.W[:, 0], m.mu, m.sd, float(m.ymu[0])), proto)
        r, (rec, batch, _) = __import__("rce_sim.experiment", fromlist=["eval_arm"]).eval_arm(
            cfg, name, "featff", None, None, stages, ns, keep_rec=True, trained=ctrl)
        rows += exp_d.pulse_excess((r, rec, batch), cfg)
        print(name, fitinfo[-1])
    write_csv(out / "exploratory_offline_readout.csv", rows)

    def v(a, st, mtr):
        rs = sorted([x for x in rows if x["arm"] == a and x["stage"] == st], key=lambda x: x["seed_idx"])
        return np.array([x[mtr] for x in rs], float)
    body = []
    for a in protos:
        c, n_, s = (v(a, st, "pulse_excess") for st in ("3_cue", "3_no_cue", "3_cue_shuffled"))
        body.append([a, fmt_ci(*boot_mean_ci(c, seed=1), 3), fmt_ci(*boot_mean_ci(1 - c / n_, seed=4), 3),
                     fmt_ci(*boot_mean_ci(1 - s / n_, seed=5), 3), fmt_ci(*boot_mean_ci(v(a, "3_cue", "rms"), seed=2), 3),
                     fmt_ci(*boot_mean_ci(v(a, "6_misleading_cue", "cue_locked_err_post"), seed=3), 3)])
    L = ["# Experiment D — exploratory diagnostic: offline-fitted readouts (post hoc, not preregistered)\n",
         "PID (D-tuned) + linear feedforward from causal cue features, readout fitted offline by ridge on 20 "
         "development episodes to the ideal command −pulse(k+D)/g (alpha by validation). Same held-out stages and "
         "seeds as the preregistered arms. Fixed readout: it cannot unlearn a misleading cue.\n",
         md_table(["arm", "alpha", "validation R² of ideal command"],
                  [[f["arm"], f["alpha"], f"{f['val_r2_ideal_command']:.3f}"] for f in fitinfo]) + "\n",
         md_table(["arm", "pulse-attributable peak (3_cue)", "anticipation index", "shuffle effect", "RMS (3_cue)",
                   "cue-locked error after misleading switch"], body) + "\n"]
    (out / "exploratory_offline_readout.md").write_text("\n".join(L))


if __name__ == "__main__":
    main()
