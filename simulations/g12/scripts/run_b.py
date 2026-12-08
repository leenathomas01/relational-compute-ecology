#!/usr/bin/env python3
"""Experiment B — credit assignment across rare events. See PREREGISTRATION.md §B.

Learning from scratch on 240 s streams (fixed PID backbone + online feedforward), one factor
changed at a time from a base condition. Requires Experiment A outputs (selected representation
and learner hyperparameters).

    python g12/scripts/run_b.py --a g12/results/A --out g12/results/B
    python g12/scripts/run_b.py --quick --a /tmp/g12a --out /tmp/g12b
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
from m12.common import Standardizer, backbone_pid, cue_gate, episode, load  # noqa: E402
from m12.control import PIDFF, PIDFX  # noqa: E402
from m12.features import features, networks  # noqa: E402
from m12.learn import online  # noqa: E402
from m12.metrics import episode_metrics, fmt, hier_boot  # noqa: E402
from m12.platform import feats_for  # noqa: E402
from m12.streams import add_targets, make_stream, stream_metrics  # noqa: E402
from rce_sim.scenarios import stack  # noqa: E402
from rce_sim.simulate import simulate  # noqa: E402

CONDITIONS = {
    "base": {}, "delay_0.25": {"cue_lead": 0.25}, "delay_0.8": {"cue_lead": 0.8}, "delay_1.5": {"cue_lead": 1.5},
    "sparse_6s": {"min_gap": 6.0, "rate": 0.2}, "sparse_15s": {"min_gap": 15.0, "rate": 0.1},
    "amp_variable": {"amp": (0.1, 0.9)}, "noisy_cue": {"cue_noise_std": 0.2}, "incomplete_cue": {"dropout": 0.3},
    "misleading": {"switch_t": 160.0}, "quiet_gap": {"quiet": (100.0, 180.0)}}


def variants(sel):
    """(variant name, learner kind, params) per representation kind; hyperparameters from A."""
    out = {}
    for rep, s in sel.items():
        v = [("S2_nlms", "nlms", {"mu": s["S2_nlms"]}), ("S2_rls", "rls", {"lam": s["S2_rls"]}),
             ("S2_fx_closed", "fx", {"mu": s["S2_fx_closed"], "mode": "closed"})]
        out[rep] = v
    return out


def extra_variants(sel, rep, cond):
    s = sel[rep]
    v = []
    if cond in ("base", "misleading"):
        v += [(f"S2_rls_lam{l_}", "rls", {"lam": l_}) for l_ in (1.0, 0.999, 0.99) if l_ != s["S2_rls"]]
        v += [(f"S2_nlms_mu_x{f}", "nlms", {"mu": s["S2_nlms"] * f}) for f in (0.3, 3.0)]
    if cond == "base":
        mu = s["S2_fx_closed"]
        v += [("S2_fx_closed_tau_x0.25", "fx", {"mu": mu, "mode": "closed", "tau_e": 0.025}),
              ("S2_fx_closed_tau_x4", "fx", {"mu": mu, "mode": "closed", "tau_e": 0.4}),
              ("S2_fx_closed_D-5", "fx", {"mu": mu, "mode": "closed", "D_e": 10}),
              ("S2_fx_closed_D+5", "fx", {"mu": mu, "mode": "closed", "D_e": 20}),
              ("S2_fx_closed_relevance_gate", "fx", {"mu": mu, "mode": "closed", "gate": "relevance"}),
              ("S2_fx_closed_relevance_gate_strong", "fx", {"mu": mu, "mode": "closed", "gate": "relevance",
                                                            "th_on": 0.1, "th_off": 0.06}),
              ("S2_fx_closed_cue_gate", "fx", {"mu": mu, "mode": "closed", "gate": "cue"})]
    return v


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="g12/results/A")
    ap.add_argument("--out", default="g12/results/B")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load()
    g = cfg["g12"]
    t0 = time.time()
    A = Path(args.a)
    hp = json.load(open(A / "rep_hyperparameters.json"))
    sel = defaultdict(dict)
    for r in csv.DictReader(open(A / "learner_selection.csv")):
        sel[r["rep"]][r["learner"]] = float(r["selected"])
    nets = networks(cfg)
    reps = [("rcb", None)] + [("nres", s) for s in g["network_seeds"][:3]]
    T, n_streams, n_gen, split, off = 240.0, 8, 5, "eval", 1000
    conds = CONDITIONS
    if args.quick:
        T, n_streams, n_gen, split, off = 40.0, 2, 2, "test", 500
        reps = reps[:2]
        conds = {k: CONDITIONS[k] for k in ("base", "misleading")}
        conds = {"base": {}, "misleading": {"switch_t": 25.0}}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pid = backbone_pid()
    D = int(cfg["plant"]["delay_samples"])
    dev_split = "test" if args.quick else "dev"
    dev = [episode(cfg, "3_cue", dev_split, i) for i in range(3 if args.quick else g["n_dev"])]
    stds = {}
    for kind, s in reps:
        stds[(kind, s)] = Standardizer(feats_for(kind, hp[kind], dev, cfg, nets.get(s)))
    rows, gen_rows = [], []
    for cname, cond in conds.items():
        cond = {**cond, "duration": T}
        streams = [make_stream(cfg, cond, split, off + i) for i in range(n_streams)]
        for ep, st in streams:
            add_targets(ep, st, cfg)
            ep["events"]["quiet"] = cond.get("quiet")
        ccfg = streams[0][0]["cfg"]
        # references: PID on the stream and on the stationary twin
        ref = simulate(PIDFF(2 * n_streams, ccfg, pid, np.zeros((2 * n_streams, int(T / 0.01)))),
                       stack([e for e, _ in streams] + [s for _, s in streams]), ccfg, "eval")
        e_pid = ref["ref"][:n_streams] - ref["y"][:n_streams]
        e_base = ref["ref"][n_streams:] - ref["y"][n_streams:]
        tsw = cond.get("switch_t")
        k_snap = int(round(tsw / 0.01)) if tsw else None
        gen_eps = gen_set(cfg, cond, split, off + 5000, n_gen)
        for kind, s in reps:
            Phi = np.stack([stds[(kind, s)](features(kind, e["cue"][None], hp[kind], ccfg, nets.get(s))[0][0])
                            for e, _ in streams])
            vs = variants(sel)[kind] + extra_variants(sel, kind, cname)
            for vname, lk, lp in vs:
                if lk in ("nlms", "rls"):
                    params = {"mu": lp["mu"]} if lk == "nlms" else {"lam": lp["lam"]}
                    Tg = np.stack([e["t2"] for e, _ in streams])
                    Vv = np.stack([e["label_valid"] for e, _ in streams])
                    w, preds, snap = online([Phi], [Tg], [Vv], D, lk, params, record_pred=True, snapshot_k=k_snap if k_snap is not None else -1)
                    ff = preds[0]
                    rec = simulate(PIDFF(n_streams, ccfg, pid, ff), stack([e for e, _ in streams]), ccfg, "eval")
                    w_gen = snap if tsw else w
                else:
                    gate = np.stack([cue_gate(e["cue"][None], ccfg)[0] for e, _ in streams]) if lp.get("gate") == "cue" else None
                    ctrl = PIDFX(n_streams, ccfg, pid, Phi, mode=lp["mode"], gate=gate,
                                 lp={**lp, "gate": lp.get("gate", "none"), "snapshot_k": k_snap})
                    rec = simulate(ctrl, stack([e for e, _ in streams]), ccfg, "eval")
                    w_gen = ctrl.w_snapshot if tsw else ctrl.w
                e_arm = rec["ref"] - rec["y"]
                for i, (e, _) in enumerate(streams):
                    m = stream_metrics(e["t"], e_arm[i], e_pid[i], e_base[i], e["events"], ccfg)
                    m.update(rms=float(np.sqrt(np.mean(e_arm[i][200:] ** 2))),
                             effort=float(np.mean(np.abs(rec["u_a"][i][200:]))))
                    rows.append({"condition": cname, "variant": vname, "rep": kind, "realization": s, "stream": i, **m})
                gen_rows += generalize(cfg, cond, gen_eps, kind, s, hp, nets, stds, w_gen, pid, cname, vname)
            print(f"  {cname} {kind}@{s} ({time.time() - t0:.0f}s)")
    write(out / "streams.csv", rows)
    write(out / "generalization.csv", gen_rows)
    (out / "summary.md").write_text(report(rows, gen_rows))
    json.dump({"duration": T, "n_streams": n_streams, "n_generalization": n_gen, "split": split, "offset": off,
               "conditions": {k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()} for k, v in conds.items()},
               "reps": reps, "wall_s": round(time.time() - t0, 1)}, open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


def gen_set(cfg, cond, split, off, n):
    """Held-out 30 s episodes of the same condition (no switch, no quiet gap): cued, all-cues-removed
    (no-cue control) and stationary twin."""
    c = {k: v for k, v in cond.items() if k not in ("switch_t", "quiet")}
    c["duration"] = 30.0
    out = []
    for i in range(n):
        ep, st = make_stream(cfg, c, split, off + i)
        nc, _ = make_stream(cfg, {**c, "dropout": 1.0}, split, off + i)
        out.append((ep, nc, st))
    return out


def generalize(cfg, cond, gen_eps, kind, s, hp, nets, stds, w, pid, cname, vname):
    rows = []
    ccfg = gen_eps[0][0]["cfg"]
    eps = [x for trip in gen_eps for x in trip]
    Phi = np.stack([stds[(kind, s)](features(kind, e["cue"][None], hp[kind], ccfg, nets.get(s))[0][0]) for e in eps])
    S = w.shape[0]
    ff = np.einsum("bkf,sf->sbk", Phi, w).reshape(S * len(eps), -1)  # every stream's weights, batched
    rec = simulate(PIDFF(S * len(eps), ccfg, pid, ff), stack(eps * S), ccfg, "eval")
    e_all = rec["ref"] - rec["y"]
    for si in range(S):
        e = e_all[si * len(eps):(si + 1) * len(eps)]
        u = rec["u_a"][si * len(eps):(si + 1) * len(eps)]
        pe = []
        for j in range(len(gen_eps)):
            ec, en, es = e[3 * j], e[3 * j + 1], e[3 * j + 2]
            ev = gen_eps[j][0]["events"]
            mc = episode_metrics(gen_eps[j][0]["t"], ec, es, u[3 * j], ev, ccfg, "3_cue")
            mn = episode_metrics(gen_eps[j][0]["t"], en, es, u[3 * j + 1], {**ev, "cue1_times": []}, ccfg, "3_no_cue")
            pe.append((mc["pulse_err"], mn["pulse_err"]))
        pe = np.array(pe)
        rows.append({"condition": cname, "variant": vname, "rep": kind, "realization": s, "stream": si,
                     "gen_pulse_err": float(pe[:, 0].mean()), "gen_AI": float(np.mean(1 - pe[:, 0] / pe[:, 1]))})
    return rows


def write(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _m(rows, f, key):
    """(R, S) matrix over realizations x streams."""
    sel = [r for r in rows if f(r)]
    reals = sorted({str(r["realization"]) for r in sel})
    ss = sorted({r["stream"] for r in sel})
    M = np.full((max(len(reals), 1), max(len(ss), 1)), np.nan)
    for r in sel:
        M[reals.index(str(r["realization"])), ss.index(r["stream"])] = r.get(key, np.nan)
    return M


def report(rows, gen_rows):
    L = ["# G1.2 Experiment B — credit assignment across rare events (results)\n",
         "Learning from zero weights on 240 s streams; event-level relative error r = pulse error / PID-only pulse "
         "error for the same event (1 = no anticipation). Acquisition = events until the 5-event mean of r ≤ 0.75. "
         "Retained = mean r over the last 10 events before the switch (or end). Unlearning is reported only for "
         "streams that first learned (retained r ≤ 0.75) and then produced false anticipatory action. "
         "Mean [bootstrap 95% CI over streams × realizations].\n"]
    keys = sorted({(r["condition"], r["variant"], r["rep"]) for r in rows}, key=lambda x: (x[0], x[2], x[1]))
    gidx = defaultdict(list)
    for r in gen_rows:
        gidx[(r["condition"], r["variant"], r["rep"])].append(r)
    hdr = ["condition", "rep", "learner", "acquired (streams)", "events to acquire", "retained r", "learned",
           "false resp. (post-switch, final)", "unlearned / eligible", "held-out pulse err", "held-out AI", "RMS"]
    body = []
    for c, v, rep in keys:
        f = (lambda r, c=c, v=v, rep=rep: r["condition"] == c and r["variant"] == v and r["rep"] == rep)
        rs = [r for r in rows if f(r)]
        acq = [r["acq_events"] for r in rs]
        n_acq = sum(np.isfinite(acq))
        elig = [r for r in rs if np.isfinite(r.get("unlearned", np.nan))]
        unl = f"{int(sum(r['unlearned'] for r in elig))}/{len(elig)}" if c == "misleading" else "–"
        gr = gidx[(c, v, rep)]
        gm = boot(np.array([x["gen_pulse_err"] for x in gr]))
        ga = boot(np.array([x["gen_AI"] for x in gr]))
        body.append([c, rep, v, f"{n_acq}/{len(rs)}", fmt(*boot(np.array(acq)), d=1),
                     fmt(*boot(np.array([r["retained_r"] for r in rs])), d=2),
                     f"{int(sum(r['learned'] for r in rs))}/{len(rs)}",
                     fmt(*boot(np.array([r.get("false_final", np.nan) for r in rs]))) if c == "misleading" else "–",
                     unl, fmt(*gm), fmt(*ga, d=2), fmt(*boot(np.array([r["rms"] for r in rs])))])
    L.append("| " + " | ".join(hdr) + " |\n| " + " | ".join("---" for _ in hdr) + " |")
    L += ["| " + " | ".join(str(x) for x in b) + " |" for b in body]
    q = [r for r in rows if r["condition"] == "quiet_gap"]
    if q:
        L.append("\n## Retention across a quiet gap (no events for 80 s)\n")
        L.append("| rep | learner | r before gap | r after gap |\n| --- | --- | --- | --- |")
        for (v, rep) in sorted({(r["variant"], r["rep"]) for r in q}):
            rs = [r for r in q if r["variant"] == v and r["rep"] == rep]
            L.append(f"| {rep} | {v} | {fmt(*boot(np.array([r['quiet_r_before'] for r in rs])), d=2)} | "
                     f"{fmt(*boot(np.array([r['quiet_r_after'] for r in rs])), d=2)} |")
    return "\n".join(L) + "\n"


def boot(x, n=2000, seed=0):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return float(x.mean()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


if __name__ == "__main__":
    main()
