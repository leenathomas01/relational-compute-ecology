#!/usr/bin/env python3
"""Experiment D — selective coupling of the cue into slower representation units.
See PREREGISTRATION.md §D.

The fast region always receives the cue (boundary-facing). What differs is how the cue reaches the
medium/slow units (reservoir) or how a conventional bank is fed:
  none                  no coupling (G1 fast-only access)
  continuous_direct     raw cue to every medium/slow unit, every sample
  continuous_sparse     raw cue to the G1 sparse bypass units (25 % of M/S), every sample
  threshold_sparse      sparse bypass carries c_k while a simple detector is open: max|c_k| > theta, hold 0.3 s
  sod_sparse            send-on-delta: transmit c_k when max|c_k - c_last| > delta or a heartbeat of 0.5 s
                        elapsed; receiver holds the last received value
  surprise_sparse       sparse bypass open while a learned one-step cue predictor on fast states is surprised
                        (G1.1 adaptive bypass: |c - q|_1 > 0.3, hold 0.3 s)
  rcb_continuous / rcb_threshold / rcb_sod   conventional raised-cosine bank fed by the raw / gated / SoD stream
Communication is counted as modeled messages: a 'communication event' is a sample in which anything is
sent across the coupling; 'channel messages' counts channel values sent. Detector work is an analytic
operation count. None of these is energy.

    python g12/scripts/run_d.py --a g12/results/A --out g12/results/D
    python g12/scripts/run_d.py --quick --a /tmp/g12a --out /tmp/g12d
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
from m12.common import Standardizer, backbone_pid, load  # noqa: E402
from m12.control import PIDFF  # noqa: E402
from m12.features import LeakyNet, conventional, networks  # noqa: E402
from m12.learn import r2, ridge  # noqa: E402
from m12.metrics import episode_metrics, fmt, hier_boot, hier_diff  # noqa: E402
from m12.streams import add_targets, make_stream  # noqa: E402
from rce_sim.reservoir import CH_C1, CH_C2  # noqa: E402
from rce_sim.scenarios import stack  # noqa: E402
from rce_sim.simulate import simulate  # noqa: E402

RES_POL = ["none", "continuous_direct", "continuous_sparse", "threshold_sparse", "sod_sparse", "surprise_sparse"]
CONV_POL = ["rcb_continuous", "rcb_threshold", "rcb_sod"]
CONST = dict(theta=0.3, hold=0.3, delta=0.3, heartbeat=0.5, surprise=0.3)
DETECTOR_OPS = {"threshold": 4, "sod": 7}  # per sample; surprise computed from the predictor size


def transmit(cue, policy, Ts, z_fast_fn=None):
    """Sender-side stream logic for gate/SoD policies on a cue array (B,K,2).
    Returns transmitted stream (B,K,2) as seen by the receiver, comm (B,K) bool, channel msgs (B,K)."""
    B, K, _ = cue.shape
    tx = np.zeros_like(cue)
    comm = np.zeros((B, K), bool)
    if policy.startswith("continuous") or policy == "rcb_continuous":
        return cue.copy(), np.ones((B, K), bool), np.full((B, K), 2)
    if policy in ("threshold_sparse", "rcb_threshold"):
        nh = int(round(CONST["hold"] / Ts))  # integer sample count: open for nh samples from the last detection
        hold = np.zeros(B, int)
        for k in range(K):
            det = np.abs(cue[:, k]).max(1) > CONST["theta"]
            hold = np.where(det, nh, np.maximum(hold - 1, 0))
            o = hold > 0
            tx[o, k] = cue[o, k]
            comm[:, k] = o
        return tx, comm, comm * 2
    if policy in ("sod_sparse", "rcb_sod"):
        last = np.zeros((B, 2))
        tl = np.full(B, -1e9)
        for k in range(K):
            send = (np.abs(cue[:, k] - last).max(1) > CONST["delta"]) | (k * Ts - tl >= CONST["heartbeat"] - 1e-12)
            last = np.where(send[:, None], cue[:, k], last)
            tl = np.where(send, k * Ts, tl)
            tx[:, k] = last
            comm[:, k] = send
        return tx, comm, comm * 2
    raise ValueError(policy)


def reservoir_coupled(net, cue, hp, policy, cfg):
    """Nonlinear reservoir (G1 equations without fatigue) with fast-only base access plus a coupling policy."""
    Ts, m = cfg["time"]["Ts"], int(cfg["time"]["substeps"])
    B, K, _ = cue.shape
    ln = LeakyNet(net, B, hp["in_scale"], hp["coupling"], True, True, False, access="fast_only")
    F = net.slices[0]
    BcF = np.zeros((2, net.n))
    BcF[:, F] = net.Bin[F][:, [CH_C1, CH_C2]].T
    if policy == "continuous_direct":
        from mech.common import network_variant  # g11
        nd = network_variant(net, "direct_all")
        Bcp = nd.Bin[:, [CH_C1, CH_C2]].T.copy()
        Bcp[:, F] = 0.0
    else:
        Bcp = net.Bbp[:, [CH_C1, CH_C2]].T.copy()
    Z = np.zeros((B, K, net.n), np.float32)
    comm = np.zeros((B, K), bool)
    if policy in ("threshold_sparse", "sod_sparse"):
        tx, comm, _ = transmit(cue, policy, Ts)
    nF = F.stop - F.start
    V = np.zeros((B, nF + 1, 2))
    hold = np.zeros(B)
    for k in range(K):
        z = ln.z()
        Z[:, k] = z
        c = cue[:, k]
        if policy == "none":
            ct = np.zeros_like(c)
        elif policy in ("continuous_direct", "continuous_sparse"):
            ct = c
            comm[:, k] = True
        elif policy in ("threshold_sparse", "sod_sparse"):
            ct = tx[:, k]
        else:  # surprise
            h = np.concatenate([z[:, F], np.ones((B, 1))], 1)
            err = c - np.einsum("bi,bic->bc", h, V)
            V += (1.08 * Ts / (0.1 + (h**2).sum(1)))[:, None, None] * h[:, :, None] * err[:, None, :]
            hold = np.where(np.abs(err).sum(1) > CONST["surprise"], CONST["hold"], np.maximum(hold - Ts, 0.0))
            o = hold > 0
            ct = c * o[:, None]
            comm[:, k] = o
        ln.inp = ln.s[:, None] * (c @ BcF + ct @ Bcp) + ln.bias
        ln.advance(Ts, m)
    chan = comm * 2
    if policy == "none":
        chan = np.zeros((B, K))
    det_ops = {"surprise_sparse": 2 * (nF + 1) * 3 + 6, "threshold_sparse": DETECTOR_OPS["threshold"],
               "sod_sparse": DETECTOR_OPS["sod"]}.get(policy, 0)
    return Z, comm, chan, det_ops


def build(policy, cue, hp_res, hp_rcb, net, cfg):
    Ts = cfg["time"]["Ts"]
    if policy in RES_POL:
        return reservoir_coupled(net, cue, hp_res, policy, cfg)
    tx, comm, chan = transmit(cue, policy, Ts)
    det = {"rcb_threshold": DETECTOR_OPS["threshold"], "rcb_sod": DETECTOR_OPS["sod"]}.get(policy, 0)
    return conventional("rcb", tx, hp_rcb, Ts), comm, chan, det


def missed_cues(comm, eps, cfg):
    """Fraction of cue events whose pulse samples were never carried by a message."""
    Ts, wc = cfg["time"]["Ts"], cfg["events"]["cue_width"]
    miss, tot, weak_miss, weak_tot = 0, 0, 0, 0
    for b, ep in enumerate(eps):
        t = ep["t"]
        for c, a in zip(ep["events"]["cue1_times"], ep["events"].get("cue_scale", [1.0] * 99)):
            w = (t >= c) & (t < c + wc + Ts)
            hit = comm[b, w].any()
            tot += 1
            miss += not hit
            if a < 0.5:
                weak_tot += 1
                weak_miss += not hit
    return miss / max(tot, 1), (weak_miss / weak_tot if weak_tot else np.nan)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="g12/results/A")
    ap.add_argument("--out", default="g12/results/D")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    cfg = load()
    g = cfg["g12"]
    t0 = time.time()
    hp = json.load(open(Path(args.a) / "rep_hyperparameters.json"))
    nets = networks(cfg)
    seeds = g["network_seeds"]
    n = {"dev": 20, "val": 10, "eval": 20}
    sp = {"dev": ("dev", 3000), "val": ("tune", 3000), "eval": ("eval", 3000)}
    conds = {"unit_cue_s0.05": {"cue_noise_std": 0.05}, "weak_cue_s0.05": {"cue_noise_std": 0.05, "weak": (0.15, 1.0)},
             "unit_cue_s0.2": {"cue_noise_std": 0.2}, "weak_cue_s0.2": {"cue_noise_std": 0.2, "weak": (0.15, 1.0)}}
    if args.quick:
        cfg["time"]["duration"] = 10.0
        seeds = seeds[:2]
        n = {"dev": 3, "val": 2, "eval": 2}
        sp = {k: ("test", 300 + 100 * i) for i, k in enumerate(sp)}
        conds = {k: conds[k] for k in ("weak_cue_s0.05",)}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pid = backbone_pid()
    rows, comm_rows = [], []
    for cname, cond in conds.items():
        sets = {}
        for key, (split, off) in sp.items():
            trip = [make_stream(cfg, cond, split, off + i) for i in range(n[key])]
            eps = [add_targets(e, s, cfg) for e, s in trip]
            if key == "eval":
                nocue = [add_targets(*make_stream(cfg, {**cond, "dropout": 1.0}, split, off + i), cfg) for i in range(n[key])]
                stat = [s for _, s in trip]
                for s in stat:
                    add_targets(s, s, cfg)
                sets["eval_all"] = eps + nocue + stat
            sets[key] = eps
        ccfg = sets["dev"][0]["cfg"]
        E = n["eval"]
        for policy in RES_POL + CONV_POL:
            for s in (seeds if policy in RES_POL else [None]):
                net = nets[s] if s is not None else nets[seeds[0]]
                Fd = {}
                cm = {}
                for key in ("dev", "val", "eval_all"):
                    cue = np.stack([e["cue"] for e in sets[key]])
                    Fd[key], cm[key], ch, det = build(policy, cue, hp["nres"], hp["rcb"], net, ccfg)
                    if key == "eval_all":
                        ce = cm[key][:E]
                        mc, mw = missed_cues(ce, sets["eval"], ccfg)
                        comm_rows.append({"condition": cname, "policy": policy, "realization": s,
                                          "comm_event_frac": float(ce.mean()), "channel_msgs_per_s": float(ch[:E].mean() / ccfg["time"]["Ts"]),
                                          "gate_open_frac": float(ce.mean()) if "sod" not in policy else np.nan,
                                          "detector_ops_per_sample": det, "missed_cue_frac": mc, "missed_weak_cue_frac": mw})
                st = Standardizer(Fd["dev"])
                P = {k: st(v) for k, v in Fd.items()}
                T1 = {k: np.stack([e["t1"] for e in sets[k]]) for k in ("dev", "val", "eval_all")}
                T2 = {k: np.stack([e["t2"] for e in sets[k]]) for k in ("dev", "val", "eval_all")}
                V = {k: np.stack([e["label_valid"] for e in sets[k]]) for k in ("dev", "val", "eval_all")}
                res = {}
                for reg, T in (("S1", T1), ("S2", T2)):
                    a = max(g["alphas"], key=lambda a: r2(T["val"][V["val"]], (P["val"] @ ridge(P["dev"], T["dev"], V["dev"], a))[V["val"]]))
                    w = ridge(P["dev"], T["dev"], V["dev"], a)
                    pe = P["eval_all"][:E] @ w
                    res[reg] = (w, float(r2(T1["eval_all"][:E][V["eval_all"][:E]], pe[V["eval_all"][:E]])))
                # closed loop with the realistic (S2) readout
                ff = P["eval_all"] @ res["S2"][0]
                rec = simulate(PIDFF(len(ff), ccfg, pid, ff), stack(sets["eval_all"]), ccfg, "eval")
                e = rec["ref"] - rec["y"]
                for i in range(E):
                    ep = sets["eval"][i]
                    mc = episode_metrics(ep["t"], e[i], e[2 * E + i], rec["u_a"][i], ep["events"], ccfg, "3_cue")
                    mn = episode_metrics(ep["t"], e[E + i], e[2 * E + i], rec["u_a"][E + i],
                                         {**ep["events"], "cue1_times": []}, ccfg, "3_no_cue")
                    rows.append({"condition": cname, "policy": policy, "realization": s, "seed": i,
                                 "probe_r2_ideal_S1": res["S1"][1], "probe_r2_ideal_from_S2_readout": res["S2"][1],
                                 "pulse_err": mc["pulse_err"], "pulse_err_nocue": mn["pulse_err"],
                                 "AI": 1 - mc["pulse_err"] / mn["pulse_err"], "pre_event_err": mc["pre_event_err"],
                                 "rms": mc["rms"], "effort": mc["effort"]})
            print(f"  {cname} {policy} ({time.time() - t0:.0f}s)")
    write(out / "episodes.csv", rows)
    write(out / "communication.csv", comm_rows)
    (out / "summary.md").write_text(report(rows, comm_rows))
    json.dump({"conditions": {k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()} for k, v in conds.items()},
               "constants": CONST, "n": n, "splits": sp, "network_seeds": seeds, "wall_s": round(time.time() - t0, 1)},
              open(out / "manifest.json", "w"), indent=2)
    print(f"done ({time.time() - t0:.0f}s)")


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


def mat(rows, cond, pol, key):
    sel = [r for r in rows if r["condition"] == cond and r["policy"] == pol]
    reals = sorted({str(r["realization"]) for r in sel})
    seeds = sorted({r["seed"] for r in sel})
    M = np.full((len(reals), len(seeds)), np.nan)
    for r in sel:
        M[reals.index(str(r["realization"])), seeds.index(r["seed"])] = r[key]
    return M


def report(rows, comm_rows):
    def tab(h, b):
        return "\n".join(["| " + " | ".join(h) + " |", "| " + " | ".join("---" for _ in h) + " |"] +
                         ["| " + " | ".join(str(x) for x in r) + " |" for r in b])
    L = ["# G1.2 Experiment D — selective coupling (results)\n",
         "Closed loop: fixed PID + feedforward ridge readout trained on the observable (S2) target; open-loop "
         "probe: held-out R² of the ideal corrective command. Reservoir policies average 5 realizations. "
         "Communication = modeled messages across the coupling (not energy).\n"]
    conds = sorted({r["condition"] for r in rows})
    pols = list(dict.fromkeys(r["policy"] for r in rows))
    for cond in conds:
        body = []
        for p in pols:
            cr = [c for c in comm_rows if c["condition"] == cond and c["policy"] == p]
            pr = [r for r in rows if r["condition"] == cond and r["policy"] == p]
            body.append([p, f"{np.mean([r['probe_r2_ideal_S1'] for r in pr]):.3f}",
                         fmt(*hier_boot(mat(rows, cond, p, "pulse_err"), seed=1)),
                         fmt(*hier_boot(mat(rows, cond, p, "AI"), seed=2), d=2),
                         fmt(*hier_boot(mat(rows, cond, p, "pre_event_err"), seed=3)),
                         fmt(*hier_boot(mat(rows, cond, p, "rms"), seed=4)),
                         f"{np.mean([c['comm_event_frac'] for c in cr]):.3f}",
                         f"{np.mean([c['channel_msgs_per_s'] for c in cr]):.1f}",
                         f"{np.nanmean([c['missed_cue_frac'] for c in cr]):.3f}",
                         f"{np.nanmean([c['missed_weak_cue_frac'] for c in cr]):.3f}",
                         f"{cr[0]['detector_ops_per_sample'] if cr else 0}"])
        L.append(f"## {cond}\n")
        L.append(tab(["policy", "probe R² (ideal)", "pulse error", "AI", "pre-event error", "RMS",
                      "comm-event fraction", "channel msgs/s", "missed cues", "missed weak cues", "detector ops/sample"], body) + "\n")
        body = []
        for a, b in (("surprise_sparse", "threshold_sparse"), ("threshold_sparse", "continuous_sparse"),
                     ("sod_sparse", "continuous_sparse"), ("continuous_sparse", "none"), ("continuous_direct", "continuous_sparse"),
                     ("rcb_threshold", "threshold_sparse"), ("rcb_sod", "sod_sparse"), ("rcb_continuous", "continuous_direct")):
            if a in pols and b in pols:
                d = hier_diff(mat(rows, cond, a, "pulse_err"), mat(rows, cond, b, "pulse_err"), seed=7, relative=True)
                body.append([f"{a} vs {b}", fmt(*d, pct=True)])
        L.append(tab(["comparison", "relative pulse-error difference"], body) + "\n")
    return "\n".join(L)


if __name__ == "__main__":
    main()
