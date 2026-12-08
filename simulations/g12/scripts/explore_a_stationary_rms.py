#!/usr/bin/env python3
"""EXPLORATORY (not preregistered; written after seeing Experiment A results).

Why do reservoir feedforward branches raise whole-episode RMS on stationary episodes (no events)?
Candidate explanations: (1) start-up transient of slow units after the episode reset (features
before burn-in are outside the readout's training distribution, since labels are only used after
burn-in), (2) slow feature wander driven by cue noise, amplified by large readout weights. This
script refits the S1/S2 ridge readouts exactly as Experiment A does (same splits, hyperparameters,
alpha grid) for nres, lres and trb, reports the feedforward's RMS on held-out stationary episodes
by time window (including the 0-2 s burn-in), its spectral share below 1 Hz, the actuator
saturation fraction, and the closed-loop RMS (scored window t >= 2 s as in A) with the feedforward
as fitted and with the feedforward muted during the 2 s burn-in.

    python g12/scripts/explore_a_stationary_rms.py --a g12/results/A
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

G12 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G12))
from m12.common import Standardizer, backbone_pid, episode, load  # noqa: E402
from m12.control import PIDFF  # noqa: E402
from rce_sim.scenarios import stack  # noqa: E402
from rce_sim.simulate import simulate  # noqa: E402
from m12.features import networks  # noqa: E402
from m12.learn import r2, ridge  # noqa: E402
from m12.platform import feats_for  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="g12/results/A")
    args = ap.parse_args()
    cfg = load()
    g = cfg["g12"]
    hp = json.load(open(Path(args.a) / "rep_hyperparameters.json"))
    nets = networks(cfg)
    dev = [episode(cfg, "3_cue", "dev", i) for i in range(g["n_dev"])]
    val = [episode(cfg, "3_cue", "tune", i) for i in range(g["n_val"])]
    sta = [episode(cfg, "1_stationary", "eval", i) for i in range(g["n_eval"])]
    Ts = cfg["time"]["Ts"]
    t = sta[0]["t"]
    wins = [(0.0, 2.0), (2.0, 5.0), (5.0, 10.0), (10.0, 20.0), (20.0, 30.0)]
    L = ["# EXPLORATORY — feedforward output on held-out stationary episodes (Experiment A readouts refitted)\n",
         "RMS of the feedforward command ff (n.u.) by time window; `<1 Hz share` = fraction of ff power below 1 Hz "
         "(after burn-in). Stationary episodes contain no pulses, so any ff here is unwanted.\n",
         "| rep | realization | regime | " + " | ".join(f"ff RMS {a:g}–{b:g} s" for a, b in wins) + " | <1 Hz share | max weight | sat. fraction | closed-loop RMS | RMS, ff muted in burn-in |",
         "| --- | --- | --- | " + " | ".join("---" for _ in wins) + " | --- | --- | --- | --- | --- |"]
    pid = backbone_pid()
    bt = stack(sta)

    def closed(ff):
        rec = simulate(PIDFF(len(ff), cfg, pid, ff), bt, cfg, "eval")
        e = rec["ref"] - rec["y"]
        return float(np.sqrt(np.mean(e[:, t >= cfg["time"]["burn_in"]] ** 2))), float(np.mean(np.abs(rec["u_a"]) >= 0.999))
    r0, _ = closed(np.zeros((len(sta), len(t))))
    L.append(f"| PID only | – | – | " + " | ".join("0" for _ in wins) + f" | – | – | 0 | {r0:.4f} | {r0:.4f} |")
    for kind, seeds in (("trb", [None]), ("lres", [7, 101, 202]), ("nres", [7, 101, 202])):
        for s in seeds:
            net = nets.get(s) if s is not None else None
            Fd, Fv, Fs = (feats_for(kind, hp[kind], e, cfg, net) for e in (dev, val, sta))
            st = Standardizer(Fd)
            Pd, Pv, Ps = st(Fd), st(Fv), st(Fs)
            for reg, key in (("S1", "t1"), ("S2", "t2")):
                Td = np.stack([e[key] for e in dev])
                Tv = np.stack([e[key] for e in val])
                Vd = np.stack([e["label_valid"] for e in dev])
                Vv = np.stack([e["label_valid"] for e in val])
                a = max(g["alphas"], key=lambda a: r2(Tv[Vv], (Pv @ ridge(Pd, Td, Vd, a))[Vv]))
                w = ridge(Pd, Td, Vd, a)
                ff = Ps @ w
                cells = [f"{np.sqrt(np.mean(ff[:, (t >= a0) & (t < b0)] ** 2)):.4f}" for a0, b0 in wins]
                x = ff[:, t >= 2.0] - ff[:, t >= 2.0].mean(1, keepdims=True)
                P = np.abs(np.fft.rfft(x, axis=1)) ** 2
                f = np.fft.rfftfreq(x.shape[1], Ts)
                share = P[:, (f > 0) & (f < 1.0)].sum() / P[:, f > 0].sum()
                rms, sat = closed(ff)
                ffm = ff.copy()
                ffm[:, t < cfg["time"]["burn_in"]] = 0.0
                rms_m, _ = closed(ffm)
                L.append(f"| {kind} | {s} | {reg} | " + " | ".join(cells) +
                         f" | {share:.2f} | {np.abs(w[:-1]).max():.3f} | {sat:.3f} | {rms:.4f} | {rms_m:.4f} |")
    out = G12 / "results" / "exploratory"
    out.mkdir(parents=True, exist_ok=True)
    (out / "A_stationary_ff.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
