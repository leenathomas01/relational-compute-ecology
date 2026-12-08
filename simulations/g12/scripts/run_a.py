#!/usr/bin/env python3
"""Experiment A — matched representation x supervision x learning comparison.
See PREREGISTRATION.md §A.

    python g12/scripts/run_a.py --out g12/results/A          (from simulations/)
    python g12/scripts/run_a.py --quick --out /tmp/g12a      (debug: split test only, tiny)
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
from m12.common import backbone_pid, cue_gate, episode, g11_d_tuned, load  # noqa: E402
from m12.features import networks, sample_hp  # noqa: E402
from m12.learn import online, r2, ridge  # noqa: E402
from m12.metrics import fmt, hier_boot, hier_diff  # noqa: E402
from m12.platform import RepInstance, eval_ff, feats_for, rows_from_rec, train_fx  # noqa: E402
from m12.common import Standardizer  # noqa: E402

REPS_A1 = ["tdl", "rcb", "efb", "trb", "lres", "nres"]
REPS_A2 = ["rcb", "lres", "nres"]
CONV_A1 = ["tdl", "rcb", "efb", "trb"]
GRID = {"nlms": [0.001, 0.003, 0.01, 0.03, 0.1, 0.3], "rls": [0.99, 0.995, 0.999, 0.9995, 0.9999, 1.0],
        "fx": [0.001, 0.003, 0.01, 0.03, 0.1, 0.3]}
LEARNERS = [  # (name, regime, method, gate)
    ("S1_nlms", "S1", "nlms", "none"), ("S1_rls", "S1", "rls", "none"), ("S1_nlms_cuegate", "S1", "nlms", "cue"),
    ("S2_nlms", "S2", "nlms", "none"), ("S2_rls", "S2", "rls", "none"), ("S2_nlms_cuegate", "S2", "nlms", "cue"),
    ("S2_fx_open", "S2", "fx_open", "none"), ("S2_fx_closed", "S2", "fx_closed", "none"),
    ("S2_fx_closed_cuegate", "S2", "fx_closed", "cue")]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g12/results/A")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load()
    g = cfg["g12"]
    t0 = time.time()
    if args.quick:
        cfg["time"]["duration"] = 10.0
        cfg["events"]["start"] = 1.0
        cfg["disturbance"]["switch_window"] = [0.45, 0.55]
        g.update(network_seeds=g["network_seeds"][:2], n_dev=3, n_val=2, n_eval=2, rep_candidates=2)
        sp = {"dev": ("test", 0), "val": ("test", 100), "eval": ("test", 200)}
        for k in GRID:
            GRID[k] = GRID[k][:2]
    else:
        sp = {"dev": ("dev", 0), "val": ("tune", 0), "eval": ("eval", 0)}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pid = backbone_pid()
    nets = networks(cfg)
    D = int(cfg["plant"]["delay_samples"])
    dev = [episode(cfg, "3_cue", sp["dev"][0], sp["dev"][1] + i) for i in range(g["n_dev"])]
    val = [episode(cfg, "3_cue", sp["val"][0], sp["val"][1] + i) for i in range(g["n_val"])]
    evl = [episode(cfg, st, sp["eval"][0], sp["eval"][1] + i) for st in g["eval_stages"] for i in range(g["n_eval"])]
    for e in evl:  # stage-6 events need t_switch
        e["events"]["t_switch"] = e["events"]["t_switch"]
    sets = {"dev": dev, "val": val, "eval": evl}
    T1 = {k: np.stack([e["t1"] for e in v]) for k, v in sets.items()}
    T2 = {k: np.stack([e["t2"] for e in v]) for k, v in sets.items()}
    V = {k: np.stack([e["label_valid"] for e in v]) for k, v in sets.items()}
    print(f"data ready ({time.time() - t0:.0f}s)")

    # ---------------- representation tuning: equal budget, observable (S2) validation objective
    tuning_rows, hp_sel = [], {}
    for kind in REPS_A1:
        cands = sample_hp(kind, g["rep_candidates"], cfg["meta"]["tuning_seed"] + 1200)
        scores = []
        for ci, hp in enumerate(cands):
            seeds = g["network_seeds"] if kind in ("lres", "nres") else [None]
            sc = []
            for s in seeds:
                net = nets[s] if s is not None else None
                Fd = feats_for(kind, hp, dev, cfg, net)
                Fv = feats_for(kind, hp, val, cfg, net)
                st = Standardizer(Fd)
                Pd, Pv = st(Fd), st(Fv)
                best = max(r2(T2["val"][V["val"]], (Pv @ ridge(Pd, T2["dev"], V["dev"], a))[V["val"]]) for a in g["alphas"])
                sc.append(best)
            scores.append(float(np.mean(sc)))
            tuning_rows.append({"rep": kind, "candidate": ci, **{f"hp_{k}": v for k, v in hp.items()},
                                "val_r2_S2": scores[-1]})
        hp_sel[kind] = cands[int(np.argmax(scores))]
        print(f"  tuned {kind}: {hp_sel[kind]} val R2(S2) {max(scores):.4f} ({time.time() - t0:.0f}s)")
    json.dump(hp_sel, open(out / "rep_hyperparameters.json", "w"), indent=2)
    best_conv = max(CONV_A1, key=lambda k: max(r["val_r2_S2"] for r in tuning_rows if r["rep"] == k))

    # ---------------- representation instances
    inst = {}
    for kind in REPS_A1:
        seeds = g["network_seeds"] if kind in ("lres", "nres") else [None]
        for s in seeds:
            ri = RepInstance(kind, hp_sel[kind], s, nets[s] if s is not None else None, sets, cfg)
            inst[ri.name] = ri
    print(f"features ready ({time.time() - t0:.0f}s)")

    ff_sets, meta = {}, {}
    sel_rows = []

    def add(key, ri, w, regime, learner, hpar):
        ff_sets[key] = (ri.Phi["eval"] @ w).astype(float)
        meta[key] = {"rep": ri.kind, "realization": ri.net_seed, "regime": regime, "learner": learner, **hpar}

    # ---------------- stage A1: offline ridge, both regimes, all representations
    for name, ri in inst.items():
        for regime, T in (("S1", T1), ("S2", T2)):
            a_best = max(g["alphas"], key=lambda a: r2(T["val"][V["val"]],
                                                       (ri.Phi["val"] @ ridge(ri.Phi["dev"], T["dev"], V["dev"], a))[V["val"]]))
            add(f"{name}|{regime}_ridge", ri, ridge(ri.Phi["dev"], T["dev"], V["dev"], a_best), regime, f"{regime}_ridge",
                {"alpha": a_best})
    print(f"A1 trained ({time.time() - t0:.0f}s)")

    # ---------------- stage A2: online learners on REPS_A2
    a2 = [n for n, ri in inst.items() if ri.kind in REPS_A2]
    for lname, regime, method, gate in LEARNERS:
        T = T1 if regime == "S1" else T2
        grid = GRID["fx" if method.startswith("fx") else method]
        configs = [(n, h) for n in a2 for h in grid]
        if method in ("nlms", "rls"):
            Phi_list = [np.stack([inst[n].Phi["dev"][e] for n, _ in configs]) for e in range(len(dev))]
            T_list = [np.repeat(T["dev"][e][None], len(configs), 0) for e in range(len(dev))]
            V_list = [np.repeat(V["dev"][e][None], len(configs), 0) for e in range(len(dev))]
            G_list = None
            if gate == "cue":
                G_list = [np.repeat(cue_gate(dev[e]["cue"][None], cfg), len(configs), 0) for e in range(len(dev))]
            params = {"mu": np.array([h for _, h in configs])} if method == "nlms" else {"lam": np.array([h for _, h in configs])}
            W, _ = online(Phi_list, T_list, V_list, D, method, params, G_list)
            vscore = [r2(T["val"][V["val"]], (inst[n].Phi["val"] @ W[i])[V["val"]]) for i, (n, _) in enumerate(configs)]
        else:
            mode = "open" if method == "fx_open" else "closed"
            W = train_fx(cfg, pid, [inst[n].Phi["dev"] for n, _ in configs], None, dev,
                         [{"mu": h} for _, h in configs], mode, gate)
            # validation: closed-loop RMS on validation episodes with frozen weights (observable)
            ffv = {i: inst[n].Phi["val"] @ W[i] for i, (n, _) in enumerate(configs)}
            vr = eval_ff(cfg, pid, val, ffv)
            vscore = [-np.mean([r["rms"] for r in vr if r["key"] == i]) for i in range(len(configs))]
        # select one hyperparameter per representation kind (realization-averaged validation score)
        for kind in REPS_A2:
            idxs = defaultdict(list)
            for i, (n, h) in enumerate(configs):
                if inst[n].kind == kind:
                    idxs[h].append(vscore[i])
            hbest = max(idxs, key=lambda h: np.mean(idxs[h]))
            sel_rows.append({"learner": lname, "rep": kind, "selected": hbest,
                             **{f"val@{h}": float(np.mean(v)) for h, v in idxs.items()}})
            for i, (n, h) in enumerate(configs):
                if inst[n].kind == kind and h == hbest:
                    add(f"{n}|{lname}", inst[n], W[i], regime, lname, {"hyper": h})
        print(f"  {lname} trained ({time.time() - t0:.0f}s)")
    from m12.common import G12 as _g  # noqa
    import csv as _csv  # noqa

    # ---------------- references and historical arms
    K = evl[0]["d"].shape[0]
    ff_sets["PID|none"] = np.zeros((len(evl), K))
    meta["PID|none"] = {"rep": "none", "realization": None, "regime": "-", "learner": "none"}
    ff_sets["ORACLE|ideal"] = T1["eval"].copy()
    meta["ORACLE|ideal"] = {"rep": "oracle", "realization": None, "regime": "privileged", "learner": "oracle"}
    rows = eval_ff(cfg, pid, evl, ff_sets)
    for r in rows:
        r.update(meta[r["key"]])
    rows += historical(cfg, evl, args.quick)
    print(f"evaluation done ({time.time() - t0:.0f}s)")
    write_rows(out, rows, tuning_rows, sel_rows)
    (out / "summary.md").write_text(report(rows, best_conv, cfg))
    json.dump({"best_conventional_by_validation": best_conv, "splits": sp, "n": {k: len(v) for k, v in sets.items()},
               "network_seeds": g["network_seeds"], "base_seed": cfg["meta"]["base_seed"],
               "wall_s": round(time.time() - t0, 1)}, open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


def historical(cfg, evl, quick):
    """G1.1 arms on the fresh evaluation seeds (historical references, G1.1-tuned, not re-tuned)."""
    from rce_sim.experiment import eval_arm
    from rce_sim.reservoir import Network
    from rce_sim.scenarios import stack
    sim = G12.parent
    sys.path.insert(0, str(sim / "g11"))
    from mech.common import network_variant  # g11
    import importlib.util
    tuned = g11_d_tuned()
    net = Network(cfg)
    nd = network_variant(net, "direct_all")
    stages = cfg["g12"]["eval_stages"]
    ns = cfg["g12"]["n_eval"]
    split = "test" if quick else "eval"
    off = 200 if quick else 0
    eps_idx = sorted({e["idx"] for e in evl})
    out = []
    from m12.platform import _rows
    for name, kind, p, nt in (("G11_ADAPT", "adaptive", tuned["adaptive"], net), ("G11_RCE_DIRECT", "rce", tuned["rce_direct"], nd)):
        from rce_sim.controllers import build_controller
        from rce_sim.experiment import dev_train
        from rce_sim.simulate import simulate
        c = build_controller(kind, 1, cfg, p, nt)
        dev_train(c, cfg)
        bt = stack(evl)
        rec = simulate(c.take(np.zeros(len(evl), dtype=int)), bt, cfg, "eval")
        rs = _rows(cfg, rec, bt, evl, [name])
        for r in rs:
            r.update({"rep": "historical", "realization": 7, "regime": "G1.1", "learner": name})
        out += rs
    # G1.1 exploratory offline feature-feedforward arms, procedure unchanged, refitted on fresh dev/val data
    spec = importlib.util.spec_from_file_location("g11_explore", sim / "g11" / "scripts" / "explore_d_offline_readout.py")
    ex = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ex)
    from mech import exp_d as g11_exp_d
    from mech.common import Ridge, r2 as g11_r2
    pr = tuned["rce_direct"]
    protos = {"G11_RESERVOIR_FF_OFFLINE": g11_exp_d.ReservoirFeatures(nd, cfg, pr["in_scale"], pr["coupling"], pr),
              "G11_RCB_FF_OFFLINE": g11_exp_d.RCBFeatures(cfg["time"]["Ts"])}
    for name, proto in protos.items():
        Xtr, Ytr = ex.collect(proto, cfg, "test" if quick else "dev", 3 if quick else 20)
        Xva, Yva = ex.collect(proto, cfg, "test" if quick else "tune", 2 if quick else 10)
        best = max(cfg["g11"]["probe_alphas"], key=lambda a: g11_r2(Yva, Ridge(a).fit(Xtr, Ytr).predict(Xva))[0])
        m = Ridge(best).fit(Xtr, Ytr)
        ctrl = g11_exp_d.FeatureFFPID(1, cfg, tuned["pid"], (m.W[:, 0], m.mu, m.sd, float(m.ymu[0])), proto)
        bt = stack(evl)
        from rce_sim.simulate import simulate
        rec = simulate(ctrl.take(np.zeros(len(evl), dtype=int)), bt, cfg, "eval")
        rs = _rows(cfg, rec, bt, evl, [name])
        for r in rs:
            r.update({"rep": "historical", "realization": 7, "regime": "G1.1 (ideal target, offline)", "learner": name})
        out += rs
    return out


def write_rows(out, rows, tuning_rows, sel_rows):
    import csv
    for fn, rr in (("episodes.csv", rows), ("rep_tuning.csv", tuning_rows), ("learner_selection.csv", sel_rows)):
        keys = []
        for r in rr:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with open(out / fn, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in rr:
                w.writerow(r)


# ------------------------------------------------------------------------- reporting
def arm_matrix(rows, arm_filter, stage, metric):
    """(R, S) matrix over realizations x seeds for arms matching arm_filter(meta) (one per realization)."""
    sel = [r for r in rows if arm_filter(r) and r["stage"] == stage]
    reals = sorted({str(r["realization"]) for r in sel})
    seeds = sorted({r["seed"] for r in sel})
    M = np.full((len(reals), len(seeds)), np.nan)
    for r in sel:
        M[reals.index(str(r["realization"])), seeds.index(r["seed"])] = r[metric]
    return M


def ai_matrix(rows, arm_filter):
    c = arm_matrix(rows, arm_filter, "3_cue", "pulse_err")
    n = arm_matrix(rows, arm_filter, "3_no_cue", "pulse_err")
    return 1 - c / n


def report(rows, best_conv, cfg):
    arms = {}
    for r in rows:
        arms.setdefault((r["rep"], r["learner"]), r["regime"])
    L = ["# G1.2 Experiment A — matched representation, supervision and learning (results)\n",
         "Common fixed PID backbone (G1.1 benchmark tuning) + interchangeable feedforward branch; features are "
         "causal functions of the cue only; 20 held-out seeds per stage; reservoir arms average 5 network "
         "realizations (hierarchical bootstrap over realizations and seeds). Absolute errors in n.u. "
         f"Best conventional bank selected on validation (S2 objective): **{best_conv}**.\n"]
    hdr = ["representation", "learner", "pulse error (3_cue)", "anticipation index", "pre-event error", "false-cue (shuffled)",
           "false-cue (stage 6 post)", "RMS (3_cue)", "RMS (stationary)", "effort (3_cue)"]
    body = []
    for (rep, ln), reg in arms.items():
        f = (lambda r, rep=rep, ln=ln: r["rep"] == rep and r["learner"] == ln)
        cells = [hier_boot(arm_matrix(rows, f, "3_cue", "pulse_err"), seed=1),
                 hier_boot(ai_matrix(rows, f), seed=2),
                 hier_boot(arm_matrix(rows, f, "3_cue", "pre_event_err"), seed=3),
                 hier_boot(arm_matrix(rows, f, "3_cue_shuffled", "false_cue"), seed=4),
                 hier_boot(arm_matrix(rows, f, "6_misleading_cue", "false_cue"), seed=5),
                 hier_boot(arm_matrix(rows, f, "3_cue", "rms"), seed=6),
                 hier_boot(arm_matrix(rows, f, "1_stationary", "rms"), seed=7),
                 hier_boot(arm_matrix(rows, f, "3_cue", "effort"), seed=8)]
        body.append([rep, ln] + [fmt(*c) for c in cells])
    from m12.metrics import fmt as _f  # noqa
    L.append(_table(hdr, body) + "\n")
    # A-1 / A-2 paired comparisons on pulse error
    L.append("## Paired comparisons of 3_cue pulse error (relative difference, hierarchical bootstrap)\n")
    body = []
    for regime in ("S1_ridge", "S2_ridge"):
        def F(rep, ln=regime):
            return lambda r: r["rep"] == rep and r["learner"] == ln
        for a, b in (("nres", best_conv), ("lres", best_conv), ("nres", "lres"), ("trb", "rcb")):
            for metric, stage in (("pulse_err", "3_cue"), ("rms", "1_stationary"), ("false_cue", "3_cue_shuffled")):
                d = hier_diff(arm_matrix(rows, F(a), stage, metric), arm_matrix(rows, F(b), stage, metric), seed=11,
                              relative=True)
                body.append([regime, f"{a} vs {b}", f"{metric} ({stage})", fmt(*d, pct=True)])
    L.append(_table(["learner", "comparison", "metric", "relative difference"], body) + "\n")
    return "\n".join(L)


def _table(h, b):
    lines = ["| " + " | ".join(h) + " |", "| " + " | ".join("---" for _ in h) + " |"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in b]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
