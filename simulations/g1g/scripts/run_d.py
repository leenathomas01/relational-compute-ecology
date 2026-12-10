"""Experiment D — resource contention and environmental burden."""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, nproc, write_csv  # noqa: E402
from core import borrow as Bw  # noqa: E402
from core import structures as St  # noqa: E402
from core import tasks as Tk  # noqa: E402
from run_b import SPLIT, rng_for  # noqa: E402

IMPS = (0.1, 0.25, 0.5, 1.0, 2.0, 4.0)


def d1_tradeoff(cfg, task, idx, split):
    """Task error vs impairment of the structure's primary function as the drive grows (calibrated use)."""
    rows = []
    for ti in IMPS:
        s = Bw.drive_scale(task, cfg, ti)
        rng = rng_for(cfg, 4, SPLIT[split], ["DELAY", "FRAC", "BAND"].index(task), idx)
        S = Bw.make(task, rng, cfg)
        T = 4096 + 16384
        x = Tk.task_input(task, rng_for(cfg, 4, SPLIT[split], 9, idx), T)
        tgt = Tk.target(task, x, cfg)
        dec, _ = Bw.calibrate(task, S, s, cfg, rng_for(cfg, 4, SPLIT[split], 10, idx, int(ti * 100)), cfg["run"]["N_cal"])
        y, led, _ = Bw.use(task, S, dec, s, x, cfg, rng_for(cfg, 4, SPLIT[split], 11, idx))
        rows.append(dict(task=task, world=idx, cond="D1_tradeoff", design_imp=ti, nrmse=Bw.nrmse(y[4096:], tgt[4096:]), impairment=led["impairment"],
                         drive_power=led["drive_power"]))
    return rows


def d1_saturation(cfg, idx, split):
    """Actuator saturation on the thermal ladder: the drive is clipped at a fixed heat-flux limit."""
    task = "FRAC"
    rows = []
    for ti in (0.5, 1.0, 2.0, 4.0):
        s = Bw.drive_scale(task, cfg, ti)
        rng = rng_for(cfg, 4, SPLIT[split], 20, idx)
        S = Bw.make(task, rng, cfg)
        T = 4096 + 16384
        x = Tk.task_input(task, rng_for(cfg, 4, SPLIT[split], 21, idx), T)
        tgt = Tk.target(task, x, cfg)
        lim = 3.0 * Bw.drive_scale(task, cfg, 0.5)            # actuator limit: 3 sd of the nominal design drive
        dec, _ = Bw.calibrate(task, S, s, cfg, rng_for(cfg, 4, SPLIT[split], 22, idx), cfg["run"]["N_cal"], clip=lim)
        u = np.clip(s * x, -lim, lim)
        y, imp = Bw.observe(task, S, u, rng_for(cfg, 4, SPLIT[split], 23, idx))
        yh = Bw.decode(y, dec["c"], dec["P"], dec["d"], x, dec["hp"])
        rows.append(dict(task=task, world=idx, cond="D1_saturation", design_imp=ti, nrmse=Bw.nrmse(yh[4096:], tgt[4096:]), impairment=imp,
                         clipped=float(np.mean(np.abs(s * x) > lim))))
    return rows


def d2_sharing(cfg, idx, split):
    """M users of one delay line. SIMULTANEOUS: each drives at the full per-user design power (total impairment ×M);
    SPLIT_POWER: total held at the design impairment, each user at 1/M of the power; SCHEDULED: round-robin 2048-sample
    slots, internal fallback outside one's slots (cold, or warm with a maintained buffer); ALLOCATED: one user borrows,
    the others compute internally."""
    task = "DELAY"
    rows = []
    Dt = cfg["delay"]["D_task"]
    for M in (1, 2, 4):
        rng = rng_for(cfg, 4, SPLIT[split], 30, idx)
        L = Bw.make(task, rng, cfg)
        T = 4096 + 32768
        xs = [Tk.task_input(task, rng_for(cfg, 4, SPLIT[split], 31, idx, m), T) for m in range(M)]
        tg = [Tk.target(task, x, cfg) for x in xs]
        ev = slice(4096, None)
        for mode in ("SIMULTANEOUS", "SPLIT_POWER"):
            ti = 0.5 if mode == "SIMULTANEOUS" else 0.5 / M
            s = Bw.drive_scale(task, cfg, ti)
            # calibration of each user's decoder is done alone (other users silent)
            decs = [Bw.calibrate(task, L, s, cfg, rng_for(cfg, 4, SPLIT[split], 32, idx, M, m), cfg["run"]["N_cal"])[0] for m in range(M)]
            u = sum(s * x for x in xs)
            y = L.run(u, rng)["y"]
            errs = [Bw.nrmse(Bw.decode(y, d["c"], d["P"], d["d"], x)[ev], t[ev]) for d, x, t in zip(decs, xs, tg)]
            rows.append(dict(task=task, world=idx, cond="D2_sharing", M=M, method=mode, nrmse_mean=float(np.mean(errs)), nrmse_max=float(max(errs)),
                             impairment=L.impairment(u), users_meeting=int(sum(e <= cfg["run"]["floor"] for e in errs)),
                             int_storage_total=float(sum(d["d"] + d["P"] for d in decs))))
        s = Bw.drive_scale(task, cfg, 0.5)
        decs = [Bw.calibrate(task, L, s, cfg, rng_for(cfg, 4, SPLIT[split], 33, idx, M, m), cfg["run"]["N_cal"])[0] for m in range(M)]
        slot = 2048
        owner = (np.arange(T) // slot) % M
        u = np.zeros(T)
        for m in range(M):
            u[owner == m] = s * xs[m][owner == m]
        y = L.run(u, rng)["y"]
        for fb in ("COLD", "WARM"):
            errs = []
            for m in range(M):
                e = Bw.decode(y, decs[m]["c"], decs[m]["P"], decs[m]["d"], xs[m])
                # output valid only where the user's own drive filled the line for its delay; elsewhere fallback
                own = owner == m
                valid = np.zeros(T, bool)
                valid[L.D + decs[m]["P"]:] = own[: T - L.D - decs[m]["P"]] & own[L.D + decs[m]["P"]:]
                yh = e.copy()
                if fb == "WARM":
                    yh[~valid] = tg[m][~valid]
                else:
                    yh[~valid] = 0.0               # a cold internal buffer started at slot change cannot fill in 2048 < D? (D=400)
                    for t0 in range(0, T, slot):
                        seg = np.arange(t0 + Dt, min(T, t0 + slot))
                        seg = seg[~valid[seg]]
                        yh[seg] = tg[m][seg]
                errs.append(Bw.nrmse(yh[ev], tg[m][ev]))
            rows.append(dict(task=task, world=idx, cond="D2_sharing", M=M, method=f"SCHEDULED_{fb}", nrmse_mean=float(np.mean(errs)), nrmse_max=float(max(errs)),
                             impairment=L.impairment(u), users_meeting=int(sum(e <= cfg["run"]["floor"] for e in errs)),
                             int_storage_total=float(sum(d["d"] + d["P"] for d in decs)) + (M * Dt if fb == "WARM" else M * Dt)))
        # allocation: user 0 borrows, others internal
        e0 = Bw.nrmse(Bw.decode(L.run(s * xs[0], rng)["y"], decs[0]["c"], decs[0]["P"], decs[0]["d"], xs[0])[ev], tg[0][ev])
        rows.append(dict(task=task, world=idx, cond="D2_sharing", M=M, method="ALLOCATED", nrmse_mean=float((e0 + 0 * (M - 1)) / M), nrmse_max=e0,
                         impairment=L.impairment(s * xs[0]), users_meeting=int(e0 <= cfg["run"]["floor"]) + M - 1,
                         int_storage_total=float(decs[0]["d"] + decs[0]["P"] + (M - 1) * Dt)))
        rows.append(dict(task=task, world=idx, cond="D2_sharing", M=M, method="INTERNAL", nrmse_mean=0.0, nrmse_max=0.0, impairment=0.0,
                         users_meeting=M, int_storage_total=float(M * Dt)))
    return rows


def d3_access_windows(cfg, idx, split):
    """Access restricted to a fraction φ of the time (the structure's owner reserves the rest); outside the windows the
    task runs internally — with a cold buffer at each window change, or a warm buffer kept all the time."""
    task = "DELAY"
    rows = []
    Dt = cfg["delay"]["D_task"]
    for phi in (1.0, 0.5, 0.25):
        rng = rng_for(cfg, 4, SPLIT[split], 40, idx)
        L = Bw.make(task, rng, cfg)
        T = 4096 + 32768
        x = Tk.task_input(task, rng_for(cfg, 4, SPLIT[split], 41, idx), T)
        tg = Tk.target(task, x, cfg)
        s = Bw.drive_scale(task, cfg)
        dec, _ = Bw.calibrate(task, L, s, cfg, rng_for(cfg, 4, SPLIT[split], 42, idx), cfg["run"]["N_cal"])
        win = 4096
        on = ((np.arange(T) // win) % int(round(1 / phi))) == 0 if phi < 1 else np.ones(T, bool)
        y = L.run(np.where(on, s * x, 0.0), rng)["y"]
        e = Bw.decode(y, dec["c"], dec["P"], dec["d"], x)
        valid = np.zeros(T, bool)
        k = L.D + dec["P"]
        valid[k:] = on[: T - k] & on[k:]
        for fb in ("COLD", "WARM"):
            yh = e.copy()
            if fb == "WARM":
                yh[~valid] = tg[~valid]
            else:
                yh[~valid] = 0.0
                for t0 in range(0, T, win):
                    seg = np.arange(t0 + Dt, min(T, t0 + win))
                    seg = seg[~valid[seg]]
                    yh[seg] = tg[seg]
            rows.append(dict(task=task, world=idx, cond="D3_access", phi=phi, method=fb, nrmse=Bw.nrmse(yh[4096:], tg[4096:]),
                             borrowed_frac=float(valid[4096:].mean()), int_storage=Dt + dec["d"] + dec["P"] if (fb == "WARM" or phi < 1) else dec["d"] + dec["P"]))
    return rows


def _job(a):
    return dict(t=d1_tradeoff, s=d1_saturation, sh=d2_sharing, w=d3_access_windows)[a[0]](*a[1:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1g/results")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    cfg = load()
    split, n = ("dev", 2) if a.quick else ("eval", 20)
    jobs = [("t", cfg, t, i, split) for t in Tk.TASKS for i in range(n)] + [("s", cfg, i, split) for i in range(n)]
    jobs += [("sh", cfg, i, split) for i in range(n)] + [("w", cfg, i, split) for i in range(n)]
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, jobs) for r in rr]
    write_csv(f"{a.out}/D/eval.csv", rows)
    for cond in dict.fromkeys(r["cond"] for r in rows):
        rr = [r for r in rows if r["cond"] == cond]
        print(cond, len(rr))


if __name__ == "__main__":
    main()
