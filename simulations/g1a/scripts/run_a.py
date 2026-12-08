#!/usr/bin/env python3
"""G1A Experiment A — information that earns its existence.

Seven detection architectures with identical sensor access, objectives, deadlines and development
data. Hyperparameters on the tune split (equal-size grids <= 12), alarm thresholds on the tune split
at the target false-alarm rate, held-out evaluation on 7 conditions.

    python g1a/scripts/run_a.py --out g1a/results/A            # held-out (eval split)
    python g1a/scripts/run_a.py --quick --out /tmp/g1a_A       # debug (test split only)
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
from core.arch_a import ARCHS, AHR, CSD, ETD, SRB, TPD  # noqa: E402
from core.env import TYPES, batch, load  # noqa: E402
from core.events import episode_eval, event_auc, froc, recall_at_fa, theta_for_fa, thresholds_from  # noqa: E402
from core.ledger import FIELDS  # noqa: E402
from core.stats import fmt, paired_diff, pooled_ci  # noqa: E402

ORDER = ["CSD", "ETD", "TPD", "MLB", "TMB", "SRB", "AHR"]
QUALITY_SLACK = 0.02  # gated architectures: cheapest setting within 0.02 tune recall of their reference


def persist(s, m):
    """Decision-stage persistence: minimum of the score over the last m samples (causal)."""
    if m <= 1:
        return s
    pad = np.concatenate([np.full(m - 1, -np.inf), s])
    return np.lib.stride_tricks.sliding_window_view(pad, m).min(1)


def decide(S, pers):
    return np.stack([persist(S[:, t], pers.get(t, 1)) for t in range(S.shape[1])], 1)


def tune_objective(arch, eps, sc, fa):
    """Per type: persistence m and threshold chosen on the tune split; objective = mean recall at FA target."""
    out = [arch.run(e) for e in eps]
    S = [o[0] for o in out]
    rec, ths, pers = [], {}, {}
    for typ in (0, 1, 2):
        best = None
        for m in sc["persistence"]:
            sc_t = [persist(s[:, typ], m) for s in S]
            curve = froc(sc_t, eps, typ, sc, thresholds_from(sc_t, 40))
            if curve[:, 3].max() == 0:
                break
            r = recall_at_fa(curve, fa)
            if best is None or r > best[0]:
                best = (r, theta_for_fa(curve, fa), m)
        if best is None:
            continue
        rec.append(best[0])
        ths[typ], pers[typ] = best[1], best[2]
    act = np.mean([o[1]["ds_active_samples"] / len(e["t"]) for o, e in zip(out, eps)])
    return float(np.mean(rec)), (ths, pers), act


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1a/results/A")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--archs", default=",".join(ORDER))
    ap.add_argument("--qn", default="3,2,3", help="quick-mode sizes dev,tune,eval (test split)")
    args = ap.parse_args()
    t0 = time.time()
    cfg = load()
    a = cfg["a"]
    sc = cfg["scoring"]
    fa = sc["fa_target_per_h"]
    q = args.quick
    sp_dev, sp_tune, sp_eval = ("test", "test", "test") if q else ("dev", "tune", "eval")
    off = (0, 100, 200) if q else (0, 0, 0)
    nd, nt, ne = tuple(int(v) for v in args.qn.split(",")) if q else (a["n_dev"], a["n_tune"], a["n_eval"])
    dev = [e for c in a["train_conditions"] for e in batch(cfg, c, sp_dev, range(off[0], off[0] + nd))]
    tune = [e for c in a["train_conditions"] for e in batch(cfg, c, sp_tune, range(off[1], off[1] + nt))]
    conds = list(cfg["conditions"])
    evl = {c: batch(cfg, c, sp_eval, range(off[2], off[2] + ne)) for c in conds}
    print(f"data {time.time() - t0:.0f}s", flush=True)

    chosen, models, tune_rows = {}, {}, []
    for name in [n for n in ORDER if n in args.archs.split(",")]:
        best = None
        for hp in ARCHS[name].grid:
            if name == "ETD":
                arch = ETD(ref=models["CSD"], **hp).fit(dev)
            elif name == "AHR":
                arch = AHR(ref=models["SRB"], **hp).fit(dev)
            else:
                arch = ARCHS[name](**hp).fit(dev)
            if name == "TPD":
                for ts in (10.0, 30.0):
                    arch.hp["tau_s"] = ts
                    obj, ths, act = tune_objective(arch, tune, sc, fa)
                    tune_rows.append(dict(arch=name, hp=json.dumps(dict(arch.hp)), objective=obj, active=act))
                    if best is None or obj > best[0]:
                        best = (obj, dict(arch.hp), ths, act)
                continue
            obj, ths, act = tune_objective(arch, tune, sc, fa)
            tune_rows.append(dict(arch=name, hp=json.dumps(hp), objective=obj, active=act))
            if name in ("ETD", "AHR"):
                ref = chosen["CSD" if name == "ETD" else "SRB"]["objective"]
                ok = obj >= ref - QUALITY_SLACK
                key = (not ok, act if ok else -obj)  # cheapest admissible; else the best quality
                if best is None or key < best[-1]:
                    best = (obj, hp, ths, act, key)
            elif best is None or obj > best[0]:
                best = (obj, hp, ths, act)
        obj, hp, ths, act = best[:4]
        if name == "ETD":
            arch = ETD(ref=models["CSD"], **hp).fit(dev)
        elif name == "AHR":
            arch = AHR(ref=models["SRB"], **hp).fit(dev)
        else:
            arch = ARCHS[name](**hp).fit(dev)
        models[name] = arch
        ths, pers = ths
        chosen[name] = dict(hp=hp, objective=obj, thresholds={TYPES[k]: v for k, v in ths.items()},
                            persistence={TYPES[k]: v for k, v in pers.items()}, tune_active=act)
        print(f"{name} tuned obj={obj:.3f} act={act:.3f} hp={hp} ({time.time() - t0:.0f}s)", flush=True)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ep_rows, res_rows, froc_rows, auc_rows = [], [], [], []
    for name, arch in models.items():
        ths = {k: chosen[name]["thresholds"].get(TYPES[k], np.inf) for k in (0, 1, 2)}
        pers = {k: chosen[name]["persistence"].get(TYPES[k], 1) for k in (0, 1, 2)}
        for c in conds:
            res = [arch.run(e) for e in evl[c]]
            res = [(decide(S, pers), L.add("ov_gate", sum(pers.values()) * len(S))) for S, L in res]
            for i, (e, (S, L)) in enumerate(zip(evl[c], res)):
                hours = len(e["t"]) * e["cfg"]["time"]["Ts"] / 3600
                res_rows.append(dict(arch=name, cond=c, ep=i, hours=hours, **{k: L[k] for k in FIELDS}))
                for typ in (0, 1, 2):
                    m = episode_eval(S[:, typ], e, typ, ths[typ], sc)
                    ep_rows.append(dict(arch=name, cond=c, ep=i, type=TYPES[typ], n_events=m["n_events"], tp=m["tp"], fa=m["fa"],
                                        n_alarms=m["n_alarms"], hours_rel=m["hours"], weak_n=m["weak_n"], weak_tp=m["weak_tp"],
                                        lat_sum=float(np.sum(m["latency"])), lat_n=len(m["latency"]),
                                        lat_med=float(np.median(m["latency"])) if m["latency"] else np.nan))
            for typ in (0, 1, 2):
                st = [S[:, typ] for S, _ in res]
                curve = froc(st, evl[c], typ, sc, thresholds_from(st, 40))
                n = int(curve[:, 3].max()) if len(curve) else 0
                for th, r, f, nn in curve:
                    froc_rows.append(dict(arch=name, cond=c, type=TYPES[typ], theta=th, recall=r, fa_per_h=f, n_events=nn))
                auc, npos = event_auc(st, evl[c], typ, sc)
                auc_rows.append(dict(arch=name, cond=c, type=TYPES[typ], event_auc=auc, n_events=npos,
                                     recall_at_matched_fa=recall_at_fa(curve, fa) if n else np.nan))
        print(f"{name} evaluated ({time.time() - t0:.0f}s)", flush=True)

    # frontier sweep (descriptive): every grid point of the gated architectures on held-out base / hi_noise / late_S
    sweep_rows = []
    for name in ("ETD", "AHR"):
        if name not in models:
            continue
        for hp in ARCHS[name].grid:
            arch = (ETD(ref=models["CSD"], **hp) if name == "ETD" else AHR(ref=models["SRB"], **hp)).fit(dev)
            pers = {k: chosen[name]["persistence"].get(TYPES[k], 1) for k in (0, 1, 2)}
            for c in ("base", "hi_noise", "late_S"):
                res = [arch.run(e) for e in evl[c]]
                S = [decide(x[0], pers) for x in res]
                H = sum(len(e["t"]) for e in evl[c]) * 0.1 / 3600
                row = dict(arch=name, hp=json.dumps(hp), cond=c, hours=H,
                           **{k: sum(x[1][k] for x in res) / H for k in FIELDS if k not in ("fe_buffer_peak", "ds_storage_persistent", "ds_storage_temp_peak")})
                for typ in (0, 1, 2):
                    st = [x[:, typ] for x in S]
                    curve = froc(st, evl[c], typ, sc, thresholds_from(st, 40))
                    row[f"recall_matched_{TYPES[typ]}"] = recall_at_fa(curve, fa) if curve[:, 3].max() else np.nan
                sweep_rows.append(row)
    print(f"sweep done ({time.time() - t0:.0f}s)", flush=True)
    for fn, rows in (("episodes.csv", ep_rows), ("resources.csv", res_rows), ("froc.csv", froc_rows), ("auc.csv", auc_rows),
                     ("tuning.csv", tune_rows), ("sweep.csv", sweep_rows)):
        with open(out / fn, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    json.dump(dict(chosen=chosen, split=sp_eval, n_eval=ne, conditions=conds, fa_target=fa, base_seed=cfg["meta"]["base_seed"],
                   wall_s=round(time.time() - t0, 1)), open(out / "manifest.json", "w"), indent=2, default=float)
    summarize(out, ep_rows, res_rows, auc_rows, conds, list(models))
    print(f"done ({time.time() - t0:.0f}s)")


def summarize(out, ep_rows, res_rows, auc_rows, conds, archs):
    def per_ep(arch, cond, typ, key):
        r = sorted([x for x in ep_rows if x["arch"] == arch and x["cond"] == cond and x["type"] == typ], key=lambda x: x["ep"])
        return np.array([x[key] for x in r], float)
    L = ["# G1A Experiment A — summary\n",
         "Recall and false alarms at thresholds fixed on the tune split (target 4 FA/h per type); "
         "matched-FA recall and event AUC from held-out FROC curves (threshold-free). 95 % episode-bootstrap CIs. "
         "Resources per hour of episode time (modeled counts, not energy).\n"]
    for c in conds:
        L.append(f"## {c}\n")
        L.append("| arch | type | events | recall | FA/h | weak recall | median latency (s) | recall @ held-out 4 FA/h | event AUC |")
        L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for typ in TYPES:
            for a in archs:
                n = per_ep(a, c, typ, "n_events")
                if n.sum() == 0:
                    continue
                tp, fa_, h = per_ep(a, c, typ, "tp"), per_ep(a, c, typ, "fa"), per_ep(a, c, typ, "hours_rel")
                wn, wt = per_ep(a, c, typ, "weak_n"), per_ep(a, c, typ, "weak_tp")
                lat = [x["lat_med"] for x in ep_rows if x["arch"] == a and x["cond"] == c and x["type"] == typ and x["lat_n"]]
                au = [x for x in auc_rows if x["arch"] == a and x["cond"] == c and x["type"] == typ][0]
                L.append(f"| {a} | {typ} | {int(n.sum())} | {fmt(*pooled_ci(tp, n))} | {fmt(*pooled_ci(fa_, h), d=1)} | "
                         f"{fmt(*pooled_ci(wt, wn)) if wn.sum() else '–'} | {np.nanmedian(lat) if lat else float('nan'):.2f} | "
                         f"{au['recall_at_matched_fa']:.2f} | {au['event_auc']:.3f} |")
        L.append("")
        L.append("| arch | ADC/h | comm events/h | payload/h | downstream active fraction | feature updates/h | scorer MACs/h | "
                 "front-end ops/h | persistent storage | temp storage peak |")
        L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for a in archs:
            r = [x for x in res_rows if x["arch"] == a and x["cond"] == c]
            H = sum(x["hours"] for x in r)
            K = H * 3600 / 0.1
            s = lambda k: sum(x[k] for x in r) / H  # noqa: E731
            L.append(f"| {a} | {s('fe_adc'):.3g} | {s('comm_events'):.3g} | {s('payload'):.3g} | {s('ds_active_samples') * H / K:.3f} | "
                     f"{s('ds_feature_updates'):.3g} | {s('ds_macs'):.3g} | {s('fe_adc') + s('fe_compare') + s('fe_state'):.3g} | "
                     f"{max(x['ds_storage_persistent'] for x in r):.0f} | {max(x['ds_storage_temp_peak'] + x['fe_buffer_peak'] for x in r):.0f} |")
        L.append("")
    (out / "summary.md").write_text("\n".join(L))


if __name__ == "__main__":
    main()
