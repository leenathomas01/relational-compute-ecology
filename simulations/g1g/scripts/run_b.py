"""Experiment B — does incorporation provide independent utility? (one structure type per task)."""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, nproc, write_csv  # noqa: E402
from core import borrow as Bw  # noqa: E402
from core import tasks as Tk  # noqa: E402

SPLIT = dict(tune=1, eval=2, dev=9)
METHODS = ["INT_OPT", "INT_ROM", "INT_ANALOG", "EXT_FIXED", "EXT_CAL", "EXT_SELECT", "OFFLOAD", "OFFLOAD_RELAXED"]
COMPONENTS = dict(DELAY=lambda cfg: cfg["delay"]["D_nom"], FRAC=lambda cfg: 2 * cfg["ladder"]["N"], BAND=lambda cfg: 3)


def rng_for(cfg, *key):
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=tuple(int(k) for k in key)))


def settle(task, S):
    return S.D if task == "DELAY" else S.settle_time()


def shielded(task, S):
    """An internally constructed copy: same physics and tolerances, but no environmental disturbance."""
    if task == "DELAY":
        S.traffic_sd = 0.0
    elif task == "FRAC":
        S.amb_sd = 0.0
    else:
        S.wind_sd = 0.0
    return S


def world(cfg, task, split, idx, exp=2):
    rc = cfg["run"]
    rng = rng_for(cfg, exp, SPLIT[split], ["DELAY", "FRAC", "BAND"].index(task), idx)
    s = Bw.drive_scale(task, cfg)
    S = Bw.make(task, rng, cfg)
    cands = [S] + [Bw.make(task, rng, cfg) for _ in range(2)]
    T = rc["T_warm"] + rc["T_eval"]
    x = Tk.task_input(task, rng_for(cfg, exp, SPLIT[split], 10, idx), T)
    tgt = Tk.target(task, x, cfg)
    ev = slice(rc["T_warm"], None)
    rows = []

    def add(m, yhat, led, **kw):
        rows.append(dict(task=task, world=idx, method=m, nrmse=Bw.nrmse(yhat[ev], tgt[ev]), **led, **kw))
    for m in ("INT_OPT", "INT_ROM"):
        y, led = Tk.internal(task, m, x, cfg)
        add(m, y, led)
    # internally constructed analog-like equivalent (built, shielded, calibrated with the same budget)
    A = shielded(task, Bw.make(task, rng, cfg))
    dec, led_c = Bw.calibrate(task, A, s, cfg, rng_for(cfg, exp, SPLIT[split], 11, idx), rc["N_cal"])
    y, led, _ = Bw.use(task, A, dec, s, x, cfg, rng_for(cfg, exp, SPLIT[split], 12, idx))
    add("INT_ANALOG", y, {**led, **led_c, "impairment": 0.0}, constructed=COMPONENTS[task](cfg), ports=2, settle=settle(task, A), P=dec["P"])
    # fixed use of the external structure with the datasheet (nominal) decoder
    fx = Bw.design_nominal(task, cfg, s)
    y, led, _ = Bw.use(task, S, fx, s, x, cfg, rng_for(cfg, exp, SPLIT[split], 13, idx))
    add("EXT_FIXED", y, led, ports=2, settle=settle(task, S), P=fx["P"])
    # calibrated use of the same structure
    dec, led_c = Bw.calibrate(task, S, s, cfg, rng_for(cfg, exp, SPLIT[split], 14, idx), rc["N_cal"])
    y, led, _ = Bw.use(task, S, dec, s, x, cfg, rng_for(cfg, exp, SPLIT[split], 15, idx))
    add("EXT_CAL", y, {**led, **led_c}, ports=2, settle=settle(task, S), P=dec["P"])
    # adaptive selection among three available structures, same total calibration budget
    best = None
    cal_tot = dict(cal_samples=0, cal_act=0, cal_ops=0)
    for j, C in enumerate(cands):
        d, lc = Bw.calibrate(task, C, s, cfg, rng_for(cfg, exp, SPLIT[split], 16, idx, j), rc["N_cal"] // 3)
        for k in cal_tot:
            cal_tot[k] += lc[k]
        if best is None or d["val_err"] < best[0]["val_err"]:
            best = (d, C)
    y, led, _ = Bw.use(task, best[1], best[0], s, x, cfg, rng_for(cfg, exp, SPLIT[split], 17, idx))
    add("EXT_SELECT", y, {**led, **cal_tot}, ports=6, settle=settle(task, best[1]), P=best[0]["P"], chose_primary=int(best[1] is S))
    for m, rel in (("OFFLOAD", False), ("OFFLOAD_RELAXED", True)):
        y, led = Bw.offload(task, x, cfg, rng_for(cfg, exp, SPLIT[split], 18, idx), relaxed=rel)
        add(m, y, led)
    return rows


def _job(a):
    return world(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1g/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    split, n = ("dev", 4) if a.quick else ("eval", cfg["run"]["eval_worlds"])
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, [(cfg, t, split, i) for t in Tk.TASKS for i in range(n)]) for r in rr]
    write_csv(f"{a.out}/B/eval.csv", rows)
    for t in Tk.TASKS:
        print(t, {m: (round(float(np.median([r["nrmse"] for r in rows if r["task"] == t and r["method"] == m])), 3),
                      float(np.median([r.get("int_ops", 0) or 0 for r in rows if r["task"] == t and r["method"] == m])),
                      float(np.median([r.get("int_storage", 0) or 0 for r in rows if r["task"] == t and r["method"] == m]))) for m in METHODS})


if __name__ == "__main__":
    main()
