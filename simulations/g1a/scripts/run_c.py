#!/usr/bin/env python3
"""G1A Experiment C — selective memory and changing relevance.

Memory policies with a matched state budget (60 stored values) feed the same online RLS risk model
(persistent learned parameters; delayed labels). A complete-history raw buffer is a labelled
reference outside the budget. Evaluation uses the audit log (ground truth), never the system's
own records.

    python g1a/scripts/run_c.py --out g1a/results/C
    python g1a/scripts/run_c.py --quick --out /tmp/g1a_C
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
from core.memory import (BINS, H, NT, PHASES, SWITCH_MISLEAD, assoc_online, detect, generate, item_features,  # noqa: E402
                         raw_buffer_features, rls_online, store_fifo, store_protected, store_reinforced, store_reservoir, target, traces)
from core.stats import fmt, mean_ci  # noqa: E402

SPLIT = {"dev": 1, "tune": 2, "eval": 3, "test": 9}
BUDGET = 60
NB = len(BINS) - 1
LOCAL = 3000
LEARNER = "assoc"  # count-based association learner (see core.memory.assoc_online); 'rls' kept for comparison  # s, neighbourhood for negatives in the local event AUC
MULTI_TAUS = tuple(np.round(np.logspace(1, np.log10(5000), 10), 1))
GRID = {
    "raw_buffer": [{"th": h} for h in (0.0, 2.0, 3.0)],
    "exp_single": [{"tau": t, "th": h} for t in (30, 100, 300, 1000) for h in (0.0, 2.0, 3.0)],
    "multi_trace": [{"th": h} for h in (0.0, 2.0, 3.0)],
    "event_fifo": [{"th": h} for h in (2.0, 3.0, 3.5)],
    "reinforced": [{"th": h} for h in (2.0, 3.0, 3.5)],
    "protected": [{"th": h} for h in (2.0, 3.0, 3.5)],
    "reservoir_sample": [{"th": h} for h in (2.0, 3.0, 3.5)],
    "raw_full_REF": [{"th": h} for h in (0.0, 2.0, 3.0)],
}
SLOTS = {"event_fifo": BUDGET // 3, "reinforced": BUDGET // 4, "protected": BUDGET // 3, "reservoir_sample": BUDGET // 3}


def seed(bs, split, idx):
    return np.random.SeedSequence(bs, spawn_key=(SPLIT[split], 77, idx))


def policy_features(name, hp, st, idx_seed):
    """Returns features (T, F), stored values (memory state, excluding learned parameters), item info."""
    obs = st["obs"]
    T = len(obs)
    info = {}
    if name == "raw_buffer":
        B = BUDGET // NT
        return raw_buffer_features(obs, B, hp["th"]), B * NT, dict(buffer=B)
    if name == "raw_full_REF":
        B = int(BINS[-1])
        return raw_buffer_features(obs, B, hp["th"]), B * NT, dict(buffer=B)
    if name == "exp_single":
        return traces(obs, (hp["tau"],), hp["th"]), NT, info
    if name == "multi_trace":
        return traces(obs, MULTI_TAUS, hp["th"]), NT * len(MULTI_TAUS), info
    items = detect(obs, hp["th"])
    slots = SLOTS[name]
    if name == "event_fifo":
        iv = store_fifo(items, slots, T)
        stored = slots * 3
    elif name == "reservoir_sample":
        iv = store_reservoir(items, slots, T, np.random.default_rng(idx_seed))
        stored = slots * 3 + 1
    elif name == "reinforced":
        e_times = [ev[0] for ev in st["events"]]
        iv, reinf = store_reinforced(items, slots, T, e_times)
        info["reinforced_frac"] = float(reinf[[s < e for s, e in iv]].mean()) if len(items) else np.nan
        stored = slots * 4
    elif name == "protected":
        iv = store_protected(items, slots, max(slots // 4, 1), T)
        stored = slots * 3 + NT
    info["items"], info["iv"] = items, iv
    return item_features(items, iv, T), stored, info


def evaluate(pred, st, info, name):
    """Event AUCs per cause class and phase window, retention/coverage, unlearning, rare->common."""
    T = len(pred)
    e = st["e"]
    out = {}
    # negatives: blocks of H with no outcome nearby; each positive is compared with negatives within
    # +-LOCAL s (local AUC), so slow drifts of the overall risk level do not masquerade as (non)detection
    busy = np.zeros(T, bool)
    for ev in st["events"]:
        busy[max(ev[0] - H, 0):min(ev[0] + H, T)] = True
    gap = np.zeros(T, bool)
    gap[PHASES["gap"][0]:PHASES["gap"][1]] = True
    nk = np.array([k for k in range(H, T - H, H) if not busy[k:k + H].any() and not gap[k:k + H].any()])
    nv = np.array([pred[k:k + H].max() for k in nk])

    def auc(evs):
        if not evs:
            return np.nan, 0
        vals = []
        for ev in evs:
            p = pred[max(ev[0] - H, 0):ev[0]].max()
            m = np.abs(nk - ev[0]) <= LOCAL
            if m.sum() < 3:
                continue
            vals.append((p > nv[m]).mean() + 0.5 * (p == nv[m]).mean())
        return (float(np.mean(vals)) if vals else np.nan), len(vals)
    classes = {
        "lag30_P1": lambda ev: ev[1] == 0 and ev[0] < PHASES["gap"][0],
        "lag30_P2_after_gap": lambda ev: ev[1] == 0 and PHASES["P2"][0] <= ev[0] < SWITCH_MISLEAD + 30,
        "lag600_P1": lambda ev: ev[1] == 1 and ev[0] < PHASES["gap"][0],
        "lag600_P2": lambda ev: ev[1] == 1 and PHASES["P2"][0] <= ev[0] < PHASES["P3"][0],
        "lag600_P3": lambda ev: ev[1] == 1 and ev[0] >= PHASES["P3"][0],
        "rare_lag300_P1": lambda ev: ev[1] == 3 and ev[0] < PHASES["gap"][0],
        "rare_lag300_P2": lambda ev: ev[1] == 3 and PHASES["P2"][0] <= ev[0] < PHASES["P3"][0] + 300,
        "new_lag100_P2_first": lambda ev: ev[1] == 2 and ev[0] < SWITCH_MISLEAD,
        "new_lag100_P2_second": lambda ev: ev[1] == 2 and SWITCH_MISLEAD <= ev[0] < PHASES["P3"][0] + 100,
    }
    for cls, f in classes.items():
        out[f"auc_{cls}"], out[f"n_{cls}"] = auc([ev for ev in st["events"] if f(ev)])
    out["auc_all"], out["n_all"] = auc([ev for ev in st["events"] if ev[1] >= 0])
    # cue responses (risk rise after a cue at its relevant lag window) for unlearning and rare->common
    def resp(c, lag):
        t = c["t"]
        a, b = t + lag - H, t + lag
        if b >= T or t < 60:
            return np.nan
        return float(pred[a:b].mean() - pred[t - 60:t].mean())
    c0 = [(c["t"], resp(c, 30)) for c in st["cues"] if c["type"] == 0 and c["amp"] > 2.0]
    pre = [r for t, r in c0 if PHASES["P2"][0] <= t < SWITCH_MISLEAD and r == r]
    post = [(t, r) for t, r in c0 if t >= SWITCH_MISLEAD and r == r]
    out["cue0_resp_pre"] = float(np.mean(pre)) if pre else np.nan
    acquired = bool(pre) and out["cue0_resp_pre"] > 0.02 and (out["auc_lag30_P2_after_gap"] or 0) > 0.7
    out["cue0_acquired"] = acquired
    out["unlearn_time"] = np.nan
    out["unlearned"] = np.nan
    if acquired and len(post) >= 5:
        rs = np.array([r for _, r in post])
        roll = np.convolve(rs, np.ones(5) / 5, mode="valid")
        hit = np.flatnonzero(roll < 0.25 * out["cue0_resp_pre"])
        out["unlearned"] = float(len(hit) > 0)
        out["unlearn_time"] = float(post[hit[0] + 4][0] - SWITCH_MISLEAD) if len(hit) else np.nan
    out["cue0_resp_post_last"] = float(np.mean([r for _, r in post[-10:]])) if post else np.nan
    c3 = [resp(c, 300) for c in st["cues"] if c["type"] == 3 and c["t"] >= PHASES["P3"][0] + 600 and c["amp"] > 2.0]
    out["rare_became_common_false_resp"] = float(np.nanmean(c3)) if c3 else np.nan
    # audit: coverage of predictive cues retained until their outcome (item stores and buffers)
    pc = [c for c in st["cues"] if c["predictive"] and c["outcome"] is not None and c["outcome"] < T]
    for lab, sel in (("all", lambda c: True), ("weak", lambda c: c["weak"]), ("rare", lambda c: c["type"] == 3), ("lag600", lambda c: c["lag"] == 600)):
        cs = [c for c in pc if sel(c)]
        if "iv" in info:
            pos = {(it[0], it[1]): k for k, it in enumerate(info["items"])}
            ret = []
            for c in cs:
                k = pos.get((c["t"], c["type"]))
                ret.append(k is not None and info["iv"][k][0] <= c["t"] and info["iv"][k][1] > c["outcome"] - 1)
            out[f"coverage_{lab}"] = float(np.mean(ret)) if ret else np.nan
            if lab == "weak":
                out["missed_weak"] = float(np.mean([pos.get((c["t"], c["type"])) is None for c in cs])) if cs else np.nan
        elif "buffer" in info:
            out[f"coverage_{lab}"] = float(np.mean([c["lag"] < info["buffer"] for c in cs])) if cs else np.nan
        else:
            out[f"coverage_{lab}"] = np.nan
    if "iv" in info:  # self-assessed usefulness: fraction of items it stored that were followed by an outcome within 1000 s
        e_t = np.array([ev[0] for ev in st["events"]])
        stored = [(it, iv) for it, iv in zip(info["items"], info["iv"]) if iv[0] < iv[1]]
        u = [bool(((e_t > it[0]) & (e_t <= it[0] + 1000)).any()) for it, iv in stored]
        out["self_assessed_usefulness"] = float(np.mean(u)) if u else np.nan
        out["items_detected"] = len(info["items"])
    return out


def run_policy(name, hp, st, stats, lam, idx_seed):
    F, stored, info = policy_features(name, hp, st, idx_seed)
    y = target(st["e"]).astype(float)
    if LEARNER == "rls":
        pred, w = rls_online(F, y, lam=lam, stats=stats)
        nf = F.shape[1] + 1
        learned = nf + nf * nf
    else:
        pred, w = assoc_online(F, y, lam=lam, stats=stats)
        learned = 2 * F.shape[1] + 2
    m = evaluate(pred, st, info, name)
    m.update(memory_values=stored, learned_values=learned, n_features=F.shape[1])
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1a/results/C")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    bs = load()["meta"]["base_seed"]
    q = args.quick
    nd, nt, ne = (2, 2, 3) if q else (3, 4, 12)
    sp = ("test", "test", "test") if q else ("dev", "tune", "eval")
    dev = [generate(seed(bs, sp[0], i)) for i in range(nd)]
    tune = [generate(seed(bs, sp[1], 100 + i)) for i in range(nt)]
    evl = [generate(seed(bs, sp[2], 200 + i)) for i in range(ne)]
    lam = 0.9999
    chosen, tune_rows = {}, []
    for name, grid in GRID.items():
        best = None
        for hp in grid:
            Fd = [policy_features(name, hp, s, 1)[0] for s in dev]
            stats = (np.concatenate(Fd).mean(0), np.concatenate(Fd).std(0) + 1e-9)
            sc = np.nanmean([run_policy(name, hp, s, stats, lam, 2)["auc_all"] for s in tune])
            tune_rows.append(dict(policy=name, hp=json.dumps(hp), tune_auc=sc))
            if best is None or sc > best[0]:
                best = (sc, hp, stats)
        chosen[name] = best
        print(f"{name} tuned {best[1]} auc={best[0]:.3f} ({time.time() - t0:.0f}s)", flush=True)
    rows = []
    for name, (sc, hp, stats) in chosen.items():
        for i, s in enumerate(evl):
            m = run_policy(name, hp, s, stats, lam, 1000 + i)
            rows.append(dict(policy=name, stream=i, **m))
        print(f"{name} evaluated ({time.time() - t0:.0f}s)", flush=True)
    # learned-parameter persistence vs forgetting: multi_trace and event_fifo with lam in {0.999, 0.99995}
    for name in ("multi_trace", "event_fifo"):
        sc, hp, stats = chosen[name]
        for lam2 in (0.999, 1.0):
            for i, s in enumerate(evl):
                m = run_policy(name, hp, s, stats, lam2, 1000 + i)
                rows.append(dict(policy=f"{name}|lam{lam2}", stream=i, **m))
    # budget sweep (frontier): raw buffer and event_fifo/protected/multi_trace at other budgets is described by
    # buffer length / slots; here event stores at 15/40/80 slots
    for name in ("event_fifo", "protected", "reinforced"):
        sc, hp, stats = chosen[name]
        for slots in (5, 40, 80):
            old = SLOTS[name]
            SLOTS[name] = slots
            for i, s in enumerate(evl[:6]):
                m = run_policy(name, hp, s, stats, lam, 1000 + i)
                rows.append(dict(policy=f"{name}|slots{slots}", stream=i, **m))
            SLOTS[name] = old
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("policy", "stream"), k))
    with open(out / "streams.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    with open(out / "tuning.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tune_rows[0]))
        w.writeheader()
        w.writerows(tune_rows)
    json.dump(dict(chosen={k: v[1] for k, v in chosen.items()}, budget=BUDGET, slots=SLOTS, lam=lam, H=H, bins=BINS.tolist(),
                   multi_taus=MULTI_TAUS, n_eval=ne, wall_s=round(time.time() - t0, 1)), open(out / "manifest.json", "w"), indent=2)
    summarize(out, rows)
    print(f"done ({time.time() - t0:.0f}s)")


def summarize(out, rows):
    pols = list(dict.fromkeys(r["policy"] for r in rows))
    cols = ["auc_all", "auc_lag30_P1", "auc_lag30_P2_after_gap", "auc_lag600_P1", "auc_lag600_P3", "auc_rare_lag300_P1",
            "auc_new_lag100_P2_first", "auc_new_lag100_P2_second"]
    L = ["# G1A Experiment C — selective memory\n",
         "Event AUC of the online risk model (outcome within 60 s) per cause class; 95 % CIs over streams. Memory budget "
         "60 stored values except `raw_full_REF` (complete 3000 s history). Learned-parameter storage (association learner: 2 values per feature + 2) "
         "reported separately.\n",
         "| policy | " + " | ".join(c.replace("auc_", "") for c in cols) + " |", "| --- |" + " --- |" * len(cols)]
    for p in pols:
        rr = [r for r in rows if r["policy"] == p]
        L.append(f"| {p} | " + " | ".join(fmt(*mean_ci([r[c] for r in rr])) for c in cols) + " |")
    L += ["", "| policy | memory values | learned values | coverage (all) | coverage weak | coverage rare | coverage lag600 | missed weak | "
          "self-assessed usefulness | cue0 acquired | unlearned | unlearn time (s) | rare→common false response |",
          "| --- |" + " --- |" * 12]
    for p in pols:
        rr = [r for r in rows if r["policy"] == p]
        g = lambda k: mean_ci([r.get(k, np.nan) for r in rr])  # noqa: E731
        acq = [r for r in rr if r["cue0_acquired"] in (True, "True", 1.0)]
        unl = [r["unlearned"] for r in acq if r["unlearned"] == r["unlearned"]]
        ut = [r["unlearn_time"] for r in acq if r["unlearn_time"] == r["unlearn_time"]]
        L.append(f"| {p} | {rr[0]['memory_values']} | {rr[0]['learned_values']} | {fmt(*g('coverage_all'))} | {fmt(*g('coverage_weak'))} | "
                 f"{fmt(*g('coverage_rare'))} | {fmt(*g('coverage_lag600'))} | {fmt(*g('missed_weak'))} | {fmt(*g('self_assessed_usefulness'))} | "
                 f"{len(acq)}/{len(rr)} | {f'{np.mean(unl):.2f} ({len(unl)})' if unl else 'n/e'} | {f'{np.median(ut):.0f}' if ut else '–'} | "
                 f"{fmt(*g('rare_became_common_false_resp'), d=3)} |")
    (out / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
