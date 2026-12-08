#!/usr/bin/env python3
"""G1B mechanical criterion verdicts and summary tables (rules as preregistered; [interp] marks operational
choices). Reads results/{tune,A,B,C,D,E}; writes results/CRITERIA.md, results/criteria.json and summary.md
files per experiment.

    python g1b/scripts/criteria.py --root g1b/results
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from common import load, load_json, read_csv, save_json

from core.env import TYPES
from core.stats import fmt, mean_ci

DEPLOY = ("CC", "CET", "FLN", "DMP", "HIER", "CDIR", "ADAPT")
REFS = ("REF_S", "REF_L", "LOCAL0")
NB = 2000


# ------------------------------------------------------------------ helpers
def cell(rows, arch, N=None, cond="base", thr="tune"):
    return [r for r in rows if r["arch"] == arch and (N is None or r["N"] == N) and r["cond"] == cond and r["thr"] == thr]


def deps_of(rows):
    return sorted(set(r["dep"] for r in rows))


def agg(rows, keys, deps):
    """dict key -> per-deployment sums (array over deps)."""
    out = {}
    for k in keys:
        out[k] = np.array([sum(r[k] for r in rows if r["dep"] == d) for d in deps], float)
    return out


def evaluable(rows_ref, cfg):
    deps = deps_of(rows_ref)
    a = agg(rows_ref, [f"{t}_n" for t in TYPES], deps)
    return [t for t in TYPES if a[f"{t}_n"].sum() >= cfg["protocol"]["min_events"]]


def recall_arrays(rows, deps, types, field="det"):
    a = agg(rows, [f"{t}_{field}" for t in types] + [f"{t}_n" for t in types], deps)
    return np.stack([a[f"{t}_{field}"] for t in types]), np.stack([a[f"{t}_n"] for t in types])


def macro_of(D, Nn):
    return float(np.mean(D.sum(1) / np.maximum(Nn.sum(1), 1)))


def boot_idx(n, seed=0):
    return np.random.default_rng(seed).integers(0, n, (NB, n))


def macro_ci(rows, deps, types, field="det"):
    if not types or not rows:
        return np.nan, np.nan, np.nan
    D, Nn = recall_arrays(rows, deps, types, field)
    m = macro_of(D, Nn)
    b = [macro_of(D[:, ix], Nn[:, ix]) for ix in boot_idx(len(deps))]
    return m, *np.percentile(b, [2.5, 97.5])


def diff_ci(rows_a, rows_b, deps, types, field="det"):
    Da, Na = recall_arrays(rows_a, deps, types, field)
    Db, Nb = recall_arrays(rows_b, deps, types, field)
    m = macro_of(Da, Na) - macro_of(Db, Nb)
    b = [macro_of(Da[:, ix], Na[:, ix]) - macro_of(Db[:, ix], Nb[:, ix]) for ix in boot_idx(len(deps))]
    return m, *np.percentile(b, [2.5, 97.5])


def type_recall_ci(rows, deps, t, field="det"):
    a = agg(rows, [f"{t}_{field}", f"{t}_n"], deps)
    num, den = a[f"{t}_{field}"], a[f"{t}_n"]
    if den.sum() == 0:
        return np.nan, np.nan, np.nan
    b = [num[ix].sum() / max(den[ix].sum(), 1) for ix in boot_idx(len(deps))]
    return num.sum() / den.sum(), *np.percentile(b, [2.5, 97.5])


def type_diff_ci(ra, rb, deps, t):
    a = agg(ra, [f"{t}_det", f"{t}_n"], deps)
    b_ = agg(rb, [f"{t}_det", f"{t}_n"], deps)
    f = lambda ix: a[f"{t}_det"][ix].sum() / max(a[f"{t}_n"][ix].sum(), 1) - b_[f"{t}_det"][ix].sum() / max(b_[f"{t}_n"][ix].sum(), 1)  # noqa: E731
    m = f(np.arange(len(deps)))
    bs = [f(ix) for ix in boot_idx(len(deps))]
    return m, *np.percentile(bs, [2.5, 97.5])


def tx_pb(rows):
    return sum(r["tx"] for r in rows) / sum(r["T"] for r in rows)


def fa_rate(rows, t):
    return sum(r[f"{t}_fa"] for r in rows) / sum(r["T"] * r["N"] for r in rows) * 1e5


def floor_ok(rows, deps, types, cfg):
    m = macro_ci(rows, deps, types)[0]
    fa_ok = all(fa_rate(rows, t) <= 2 * cfg["protocol"]["fa_target"] for t in types)
    return bool(m >= 0.5 and fa_ok), m


def beats(rx, ry, deps, types, cfg):
    d = diff_ci(rx, ry, deps, types)
    ratio = tx_pb(rx) / max(tx_pb(ry), 1e-9)
    ok_floor = floor_ok(rx, deps, types, cfg)[0]
    b = ok_floor and ((d[0] >= -0.02 and ratio <= 0.7) or (d[0] >= 0.05 and d[1] > 0 and ratio <= 1.2))
    return bool(b), d, ratio


def md_table(head, rows):
    s = "| " + " | ".join(head) + " |\n| " + " | ".join("---" for _ in head) + " |\n"
    for r in rows:
        s += "| " + " | ".join(str(x) for x in r) + " |\n"
    return s


# ------------------------------------------------------------------ A and B
def exp_ab(root, cfg, V, md):
    rows = read_csv(root / "B/episodes.csv")
    bnd = read_csv(root / "A/bounds.csv")
    N0 = cfg["meta"]["base_size"]
    ref = cell(rows, "REF_S", N0)
    deps = deps_of(ref)
    types = evaluable(ref, cfg)
    V["evaluable_types_N32"] = types
    # ---------------- A
    md.append("## Experiment A — information map (N = 32 unless stated)\n")
    trows, A1, A2 = [], {}, {}
    best_dep = {}
    for t in TYPES:
        pb = [r["p_bound"] for r in bnd if r["type"] == t and r["N"] == N0 and r["observed"] == 1]
        pbm = float(np.mean(pb)) if pb else np.nan
        rS = type_recall_ci(cell(rows, "REF_S", N0), deps, t)
        rL = type_recall_ci(cell(rows, "REF_L", N0), deps, t)
        r0 = type_recall_ci(cell(rows, "LOCAL0", N0), deps, t)
        rec = {a: type_recall_ci(cell(rows, a, N0), deps, t) for a in DEPLOY}
        ba = max(DEPLOY, key=lambda a: rec[a][0])
        best_dep[t] = ba
        n = sum(r[f"{t}_n"] for r in ref)
        obs = bool(pbm >= 0.5 and rS[0] >= 0.5)
        A1[t] = dict(bound=pbm, ref_s=rS[0], observable=obs, n=n, evaluable=t in types)
        if t in types and obs:
            eg = type_diff_ci(cell(rows, "REF_S", N0), cell(rows, "REF_L", N0), deps, t)
            cg = type_diff_ci(cell(rows, "REF_L", N0), cell(rows, ba, N0), deps, t)
            A2[t] = dict(processing_gap=pbm - rS[0], transformation_limited=bool(pbm - rS[0] >= 0.2),
                         experience_gap=eg, experience_limited=bool(eg[0] >= 0.1 and eg[1] > 0),
                         coordination_requirement=rL[0] - r0[0], needs_combination=bool(rL[0] - r0[0] >= 0.2),
                         deployable_gap=cg, best_deployable=ba,
                         coordination_limited=bool(cg[0] >= 0.1 and cg[1] > 0))
        trows.append([t, int(n), f"{pbm:.2f}", fmt(*rS), fmt(*rL), fmt(*r0), f"{ba} {fmt(*rec[ba])}",
                      "yes" if obs else "**no**"])
    V["A-1"] = A1
    V["A-2"] = A2
    md.append("**A-1 (observability)** — bound = analytical P_D (optimistic); recall at tune thresholds, observed events.\n")
    md.append(md_table(["type", "events", "bound P_D", "REF_S", "REF_L", "LOCAL0", "best deployable", "observable"], trows))
    md.append(f"\nX precision ceiling from indistinguishable decoys: {read_csv(root / 'A/x_precision_ceiling.csv')[0]['x_precision_ceiling']:.3f}.\n")
    md.append("\n**A-2 (bottleneck map)**\n")
    md.append(md_table(["type", "processing gap (bound − REF_S)", "experience gap (REF_S − REF_L)", "needs combination (REF_L − LOCAL0)",
                        "deployable gap (REF_L − best)", "classification"],
                       [[t, f"{d['processing_gap']:+.2f}", fmt(*d["experience_gap"]), f"{d['coordination_requirement']:+.2f}",
                         f"{fmt(*d['deployable_gap'])} ({d['best_deployable']})",
                         ", ".join(k for k, v in (("transformation-limited", d["transformation_limited"]),
                                                  ("experience-limited", d["experience_limited"]),
                                                  ("needs combination", d["needs_combination"]),
                                                  ("coordination-limited (deployable)", d["coordination_limited"])) if v) or "none"]
                        for t, d in A2.items()]))
    # A-3 accessibility
    arows = []
    for a in DEPLOY:
        rs = cell(rows, a, N0)
        line = [a]
        for t in TYPES:
            n = sum(r[f"{t}_n"] for r in rs)
            acc = sum(r[f"{t}_acc"] for r in rs)
            ad = sum(r[f"{t}_accdet"] for r in rs)
            line.append(f"{acc / max(n, 1):.2f} / {ad / max(acc, 1):.2f}")
        arows.append(line)
    md.append("\n**A-3 (access vs processing)** — accessible fraction / recall given access, per type.\n")
    md.append(md_table(["arch"] + list(TYPES), arows))
    # ---------------- B
    md.append("\n## Experiment B — coordination architectures (N = 32, held-out, tune thresholds)\n")
    md.append(f"Evaluable types: {', '.join(types)}. Macro recall over these; CIs over {len(deps)} deployments.\n\n")
    brows, floor = [], {}
    for a in DEPLOY + REFS:
        rs = cell(rows, a, N0)
        m = macro_ci(rs, deps, types)
        mm = macro_ci(cell(rows, a, N0, thr="matched"), deps, types)
        ok, _ = floor_ok(rs, deps, types, cfg)
        floor[a] = ok
        tx = tx_pb(rs)
        vals = sum(r["payload"] + r["meta"] for r in rs) / sum(r["T"] for r in rs)
        meta = sum(r["meta"] for r in rs) / max(sum(r["payload"] + r["meta"] for r in rs), 1)
        ndet = sum(r[f"{t}_det"] for r in rs for t in types)
        brows.append([a, fmt(*m), fmt(*mm), "yes" if ok else "no", f"{tx:.2f}", f"{vals:.1f}", f"{meta:.2f}",
                      f"{sum(r['tx'] for r in rs) / max(ndet, 1):.0f}",
                      f"{sum(r['setup_tx_data'] + r['setup_tx_adapt'] for r in rs) / max(len(rs), 1):.0f}"])
    md.append(md_table(["arch", "macro recall", "matched-FA macro", "floor", "tx / block", "values / block", "metadata share",
                        "tx / correct detection", "setup tx / deployment-episode"], brows))
    # per-type table
    prow = []
    for a in DEPLOY + REFS:
        rs = cell(rows, a, N0)
        prow.append([a] + [f"{type_recall_ci(rs, deps, t)[0]:.2f} ({fa_rate(rs, t):.0f})" for t in TYPES] +
                    [f"{np.mean([sum(r[f'{t}_latsum'] for r in rs) / max(sum(r[f'{t}_det'] for r in rs), 1) for t in types]):.1f}"])
    md.append("\nPer-type recall (false alarms per node per 10⁵ blocks), and mean latency (arrival − onset, blocks):\n\n")
    md.append(md_table(["arch"] + list(TYPES) + ["latency"], prow))
    R = {a: cell(rows, a, N0) for a in DEPLOY}
    res = {}
    for y in ("FLN", "DMP", "HIER", "CET", "CC", "CDIR"):
        b, d, ratio = beats(R["ADAPT"], R[y], deps, types, cfg)
        res[y] = dict(beats=b, delta=d, tx_ratio=ratio, y_floor=floor[y])
    b1 = res["FLN"]["beats"] and all(res[y]["beats"] for y in ("DMP", "HIER") if floor[y])
    V["B-1"] = dict(met=bool(b1), detail={y: res[y] for y in ("FLN", "DMP", "HIER")})
    V["B-2"] = dict(local_adaptation_needed=bool(res["CDIR"]["beats"]), detail={y: res[y] for y in ("CET", "CC", "CDIR")})
    md.append("\n**B-1 / B-2 (ADAPT vs each alternative)** — 'beats' rule as preregistered.\n\n")
    md.append(md_table(["vs", "Δ macro (ADAPT − Y)", "tx ratio ADAPT/Y", "Y meets floor", "ADAPT beats Y"],
                       [[y, fmt(*res[y]["delta"]), f"{res[y]['tx_ratio']:.2f}", res[y]["y_floor"], res[y]["beats"]] for y in res]))
    md.append(f"\n**B-1: {'met' if b1 else 'not met'}**; **B-2 (local adaptation needed, i.e. ADAPT beats CDIR): "
              f"{'met' if res['CDIR']['beats'] else 'not met'}**\n")
    ok = [a for a in DEPLOY if floor[a]]
    if ok:
        best = max(macro_ci(R[a], deps, types)[0] for a in ok)
        cand = [a for a in ok if macro_ci(R[a], deps, types)[0] >= best - 0.03]
        rec = min(cand, key=lambda a: tx_pb(R[a]))
    else:
        rec, cand = None, []
    V["B-3"] = dict(recommended=rec, candidates=cand, floor=floor)
    md.append(f"\n**B-3 (recommendation): {rec}** (candidates within 0.03 of the best macro recall that meet the floor: {', '.join(cand)})\n")
    b4 = []
    for t in ("CF", "X"):
        for a in DEPLOY:
            d = type_diff_ci(R[a], cell(rows, "REF_L", N0), deps, t)
            b4.append([t, a, fmt(*type_recall_ci(R[a], deps, t)), fmt(*d)])
    md.append("\n**B-4 (coordination-limited types)** — recall and difference to REF_L.\n\n")
    md.append(md_table(["type", "arch", "recall", "Δ vs REF_L"], b4))
    # all sizes
    srows = []
    for N in cfg["meta"]["sizes"]:
        rN = cell(rows, "REF_S", N)
        if not rN:
            continue
        tN = evaluable(rN, cfg)
        dN = deps_of(rN)
        for a in DEPLOY + ("REF_L", "LOCAL0"):
            rs = cell(rows, a, N)
            nd = sum(r[f"{t}_det"] for r in rs for t in tN)
            nev = sum(r[f"{t}_n"] for r in rs for t in tN)
            srows.append([N, a, ",".join(tN), fmt(*macro_ci(rs, dN, tN)), f"{tx_pb(rs):.2f}", f"{tx_pb(rs) / N:.3f}",
                          f"{sum(r['tx'] for r in rs) / max(nev, 1):.1f}", f"{sum(r['tx'] for r in rs) / max(nd, 1):.1f}"])
    md.append("\n**All sizes** (tune thresholds; tx = all transmissions incl. adaptation and alarms).\n\n")
    md.append(md_table(["N", "arch", "evaluable", "macro recall", "tx / block", "tx / node-block", "tx / event", "tx / correct detection"], srows))
    return rows


# ------------------------------------------------------------------ C
def spearman(a, b):
    from scipy.stats import spearmanr
    return float(spearmanr(a, b).correlation)


def exp_c(root, cfg, V, md):
    md.append("\n## Experiment C — specialization, causal contribution, reorganization (N = 32)\n")
    roles = load_json(root / "C/roles.json")
    props = ("partner", "ctx_source", "member", "exc_rate", "degree", "hops_sink", "relay_load")
    pos_props = ("degree", "hops_sink", "relay_load")
    acc_props = ("partner", "ctx_source", "member", "exc_rate")
    from core.adapt import AdaptState  # noqa: F401
    rows_md, C1 = [], {}
    for arch in ("ADAPT", "CDIR"):
        R = np.array([[x["roles"][f"orig|{arch}|{h}"] for h in range(3)] for x in roles])  # dep, h, node, feat
        P = np.array([[x["props"][p] for p in props] for x in roles]).transpose(0, 2, 1)   # dep, node, prop
        C1[arch] = {}
        for f, name in enumerate(("prov_pair", "hold_pair", "prov_ctx", "hold_ctx")):
            y = R[:, :, :, f]
            tot = y.var()
            within = y.var(1).mean()
            share = float(within / tot) if tot > 0 else 0.0
            ym = y.mean(1).reshape(-1)

            def r2(cols):
                X = np.c_[np.ones(len(ym)), P.reshape(-1, len(props))[:, [props.index(c) for c in cols]]]
                beta, *_ = np.linalg.lstsq(X, ym, rcond=None)
                res = ym - X @ beta
                return float(1 - res.var() / ym.var()) if ym.var() > 0 else 1.0
            C1[arch][name] = dict(history_share=share, r2_all=r2(props), r2_access=r2(acc_props), r2_position=r2(pos_props),
                                  mean=float(y.mean()))
            rows_md.append([arch, name, f"{y.mean():.2f}", f"{share:.2f}", f"{r2(props):.2f}", f"{r2(acc_props):.2f}", f"{r2(pos_props):.2f}"])
    md.append("**C-1 roles** — history share = within-node across-history variance / total; R² of node-mean roles on fixed properties.\n\n")
    md.append(md_table(["arch", "role", "mean per node", "history share", "R² all", "R² sensor access", "R² position"], rows_md))
    al = []
    for arch in ("ADAPT", "CDIR"):
        for h in range(3):
            k = f"orig|{arch}|{h}"
            c = sum(x["align"][k]["correct"] for x in roles)
            n = sum(x["align"][k]["links"] for x in roles)
            p = sum(x["align"][k]["possible"] for x in roles)
            cc = sum(x["align"][k]["ctx_correct"] for x in roles)
            cn = sum(x["align"][k]["ctx"] for x in roles)
            cp = sum(x["align"][k]["ctx_possible"] for x in roles)
            al.append([arch, h, f"{c}/{n} correct of {p} true", f"{cc}/{cn} correct of {cp} members"])
    md.append("\nLink alignment with the hidden structure after development (all deployments):\n\n")
    md.append(md_table(["arch", "history", "pair links", "context links"], al))
    # C-2 swap
    sw = {}
    for arch in ("ADAPT", "CDIR"):
        a_sw = np.concatenate([np.array(x["roles"][f"swap|{arch}|0"])[:, 0] for x in roles])
        p_sw = np.concatenate([x["props_swap"]["partner"] for x in roles])
        p_or = np.concatenate([x["props"]["partner"] for x in roles])
        c_sw = np.concatenate([np.array(x["roles"][f"swap|{arch}|0"])[:, 2] for x in roles])
        s_sw = np.concatenate([x["props_swap"]["ctx_source"] for x in roles])
        s_or = np.concatenate([x["props"]["ctx_source"] for x in roles])
        sw[arch] = dict(pair_swapped=spearman(a_sw, p_sw), pair_original=spearman(a_sw, p_or),
                        ctx_swapped=spearman(c_sw, s_sw), ctx_original=spearman(c_sw, s_or))
    follows = bool(sw["ADAPT"]["pair_swapped"] >= 0.5 and sw["ADAPT"]["pair_original"] <= 0.2)
    V["C-2"] = dict(follows_sensor_access=follows, detail=sw)
    md.append("\n**C-2 (structure swap)** — Spearman ρ of provider roles after re-drawing the hidden structure on the same network.\n\n")
    md.append(md_table(["arch", "pairs: ρ swapped", "pairs: ρ original", "context: ρ swapped", "context: ρ original"],
                       [[a, f"{d['pair_swapped']:.2f}", f"{d['pair_original']:.2f}", f"{d['ctx_swapped']:.2f}", f"{d['ctx_original']:.2f}"] for a, d in sw.items()]))
    md.append(f"\n**C-2: roles follow sensor access: {follows}**\n")
    # C-3 ablation
    ab = read_csv(root / "C/ablation.csv")
    c3 = {}
    tab = []
    for arch in ("ADAPT", "CDIR", "CET", "FLN"):
        rs = [r for r in ab if r["arch"] == arch]
        loss = np.array([-r["d_noti"] for r in rs])
        tab.append([arch, f"{np.median(loss):.1f}", f"{np.mean(loss):.2f}", f"{np.max(loss):.0f}",
                    f"{np.mean([-r['d_noti_CF'] - r['d_noti_X'] for r in rs]):.2f}"])
        c3[arch] = dict(median_loss=float(np.median(loss)), mean_loss=float(loss.mean()))
    # top-3 ADAPT providers per ablated deployment
    tops, meds = [], []
    for x in roles:
        d = x["dep"]
        rs = [r for r in ab if r["arch"] == "ADAPT" and r["dep"] == d]
        if not rs:
            continue
        prov = np.array(x["roles"]["orig|ADAPT|0"])
        score = prov[:, 0] + prov[:, 2]
        top = list(np.argsort(-score)[:3])
        tops += [-r["d_noti"] for r in rs if r["node"] in top]
        meds += [-r["d_noti"] for r in rs]
    tm, md_ = float(np.mean(tops)) if tops else np.nan, float(np.median(meds)) if meds else np.nan
    dom = bool((md_ > 0 and tm >= 2 * md_) or (md_ <= 0 and tm >= 1))  # [interp] median 0: dominant if top-3 mean loss >= 1 event
    V["C-3"] = dict(top3_mean_loss=tm, median_loss=md_, dominant=dom, per_arch=c3)
    md.append("\n**C-3 (causal contribution)** — detections lost (events not involving the ablated node as a sensor) per single-node ablation.\n\n")
    md.append(md_table(["arch", "median node", "mean node", "max node", "mean CF + X loss"], tab))
    md.append(f"\nTop-3 ADAPT providers: mean loss {tm:.2f} vs median node {md_:.2f} → dominant: {dom} [interp: with a zero median, dominant if the top-3 mean loss ≥ 1 event]\n")
    # C-4 removal
    rm = read_csv(root / "C/removal.csv")
    c4, tab = {}, []
    for mode in ("providers", "relays", "random"):
        for arch in ("ADAPT", "CDIR", "CET", "FLN"):
            rs = [r for r in rm if r["mode"] == mode and r["arch"] == arch and r["type"] in ("CF", "X")]
            deps = sorted(set(r["dep"] for r in rs))
            pre = np.array([[sum(r[k] for r in rs if r["dep"] == d and r["window"] == 0) for d in deps] for k in ("det", "n")])
            late = np.array([[sum(r[k] for r in rs if r["dep"] == d and r["window"] == 2) for d in deps] for k in ("det", "n")])
            f = lambda ix: (late[0][ix].sum() / max(late[1][ix].sum(), 1)) / max(pre[0][ix].sum() / max(pre[1][ix].sum(), 1), 1e-9)  # noqa: E731
            m = f(np.arange(len(deps)))
            b = np.percentile([f(ix) for ix in boot_idx(len(deps))], [2.5, 97.5])
            ref_ = [r["reformed"] for r in rs if r["window"] == 0 and r["type"] == "CF"]
            c4[f"{mode}|{arch}"] = dict(ratio=(m, *b), pre=pre[0].sum() / max(pre[1].sum(), 1), late=late[0].sum() / max(late[1].sum(), 1))
            tab.append([mode, arch, f"{pre[0].sum() / max(pre[1].sum(), 1):.2f}", f"{late[0].sum() / max(late[1].sum(), 1):.2f}",
                        fmt(m, *b), f"{np.mean([x for x in ref_ if x == x and x is not None]):.1f}" if arch == "ADAPT" and ref_ else ""])
    reorg = all(c4[f"{m}|ADAPT"]["ratio"][0] >= 0.8 and c4[f"{m}|ADAPT"]["ratio"][0] >= c4[f"{m}|CDIR"]["ratio"][0] + 0.05
                for m in ("relays", "random"))
    V["C-4"] = dict(adapt_reorganizes=bool(reorg), detail={k: dict(ratio=v["ratio"], pre=v["pre"], late=v["late"]) for k, v in c4.items()})
    md.append("\n**C-4 (removal of 3 nodes at T/3)** — CF + X recall of observed events before ([0, T/3)) and late after ([2T/3, T)).\n\n")
    md.append(md_table(["removed", "arch", "recall before", "recall late after", "late / before", "ADAPT links formed after removal"], tab))
    md.append(f"\n**C-4: ADAPT reorganizes (ratio ≥ 0.8 and ≥ CDIR + 0.05 for relays and random): {reorg}**\n")
    # C-1 verdict
    learned = any(d["history_share"] >= 0.25 and (1 - d["r2_all"]) >= 0.5 for d in C1["ADAPT"].values()) and dom
    V["C-1"] = dict(learned_specialization=bool(learned), detail=C1)
    md.append(f"\n**C-1: learned specialization: {learned}** (requires history share ≥ 0.25 and 1 − R² ≥ 0.5 for some role, and C-3 dominance)\n")
    # C-5 selectivity
    sel = []
    for arch in ("ADAPT", "CDIR", "CET", "FLN"):
        rs = [r for r in ab if r["arch"] == arch]
        ent = []
        tot = np.zeros(len(TYPES))
        for r in rs:
            v = np.array(json.loads(r["alarm_types"]) if isinstance(r["alarm_types"], str) else r["alarm_types"], float)
            tot += v
            if v.sum() > 0:
                p = v / v.sum()
                ent.append(float(-(p[p > 0] * np.log(p[p > 0])).sum() / np.log(len(TYPES))))
        sel.append([arch, f"{1 - np.mean(ent):.2f}" if ent else "–", " ".join(f"{t}:{x:.0f}" for t, x in zip(TYPES, tot))])
    md.append("\n**C-5 (selectivity)** — 1 − normalized entropy of each node's true-alarm types (mean over nodes), and true alarms by type.\n\n")
    md.append(md_table(["arch", "selectivity", "true alarms by type (ablation base runs)"], sel))


# ------------------------------------------------------------------ D
def exp_d(root, cfg, V, md):
    md.append("\n## Experiment D — recruitment versus observation\n")
    pol = read_csv(root / "D/policies.csv")
    fo = read_csv(root / "D/forced.csv")
    acts = ("none", "wait", "request", "recruit", "escalate")
    L = {}
    tab = []
    for s in ("T", "O", "W", "E", "N"):
        L[s] = {a: sum(r["loss"] for r in fo if r["stream"] == s and r["action"] == a) /
                max(sum(r["n"] for r in fo if r["stream"] == s and r["action"] == a), 1) for a in acts}
        tab.append([s] + [f"{L[s][a]:.2f}" for a in acts])
    chk = dict(O=L["O"]["none"] - L["O"]["request"] >= 0.2 and abs(L["O"]["none"] - L["O"]["recruit"]) <= 0.05,
               T=L["T"]["none"] - L["T"]["recruit"] >= 0.2 and abs(L["T"]["none"] - L["T"]["request"]) <= 0.05,
               W=L["W"]["none"] - L["W"]["wait"] >= 0.2 and abs(L["W"]["none"] - L["W"]["recruit"]) <= 0.05,
               E=L["E"]["none"] - L["E"]["escalate"] >= 0.2 and L["E"]["none"] - L["E"]["escalate"] >= 2 * (L["E"]["none"] - L["E"]["recruit"]),
               N=max(L["N"].values()) - min(L["N"].values()) <= 0.05)
    V["D-1"] = dict(met=all(chk.values()), per_class=chk, losses=L)
    md.append("**D-1 (forced actions, decision loss only, pure-class streams)**\n\n")
    md.append(md_table(["class"] + list(acts), tab))
    md.append(f"\nD-1 checks: {chk} → **{'met' if all(chk.values()) else 'not met'}** (verifies the construction)\n")
    simple = ["none"] + [f"always_{a}" for a in acts[1:]] + [f"band_{a}" for a in acts[1:]]
    d2, tab, d3, d4 = [], [], [], {}
    for lam in (0.02, 0.1, 0.3):
        rs = [r for r in pol if r["stream"] == "mixed" and r["cond"] == "base" and r["lam"] == lam]
        reps = sorted(set(r["rep"] for r in rs))
        O = {p: np.array([next(r["obj"] for r in rs if r["policy"] == p and r["rep"] == k) for k in reps]) for p in set(r["policy"] for r in rs)}
        bs = min(simple, key=lambda p: O[p].mean())
        ba = min(("learned", "cascade"), key=lambda p: O[p].mean())
        rel = lambda ix: (O[bs][ix].mean() - O[ba][ix].mean()) / O[bs][ix].mean()  # noqa: E731
        m = rel(np.arange(len(reps)))
        b = np.percentile([rel(ix) for ix in boot_idx(len(reps))], [2.5, 97.5])
        d2.append(bool(m >= 0.02 and b[0] > 0))
        bestdep = min(simple + ["learned", "cascade"], key=lambda p: O[p].mean())
        dd = O["band_recruit"] - O[bestdep]
        dci = mean_ci(dd)
        d3.append(bool(bestdep != "band_recruit" and dci[1] > 0))
        head = O["none"].mean() - O["oracle_class"].mean()
        d4[lam] = float((O["none"].mean() - O[bestdep].mean()) / head) if head > 0 else np.nan
        for p in sorted(O, key=lambda p: O[p].mean()):
            rr = [r for r in rs if r["policy"] == p]
            tab.append([lam, p, fmt(*mean_ci(O[p]), d=3),
                        f"{np.mean([r.get('res', 0) or 0 for r in rr]):.2f}" if p != "counterfactual" else "",
                        f"{np.mean([r.get('abstain', 0) or 0 for r in rr]):.2f}" if p != "counterfactual" else "",
                        " ".join(f"{a[0]}{np.mean([r.get('act_' + a, 0) or 0 for r in rr]):.2f}" for a in acts[1:]) if p != "counterfactual" else "bound"])
        V.setdefault("D-2-detail", {})[str(lam)] = dict(best_simple=bs, best_adaptive=ba, rel=(m, *b))
    V["D-2"] = dict(met=bool(sum(d2) >= 2), per_price=d2)
    V["D-3"] = dict(met=bool(all(d3)), per_price=d3)
    V["D-4"] = dict(fraction_of_oracle_headroom=d4)
    md.append("\n**Mixed stream (held-out, 16 streams)** — objective = loss + λ·resources + delay price; privileged rows labelled.\n\n")
    md.append(md_table(["λ", "policy", "objective", "resources / item", "abstain rate", "action rates (w r r e)"], tab))
    md.append(f"\n**D-2 (adaptive routing earns its overhead): {'met' if V['D-2']['met'] else 'not met'}** {d2}; "
              f"**D-3 (recruit-by-default is worse than the best policy at every price): {'met' if V['D-3']['met'] else 'not met'}** {d3}; "
              f"D-4 fraction of the class-oracle headroom captured: { {k: round(v, 2) for k, v in d4.items()} }\n")
    # D-5 saturation
    sat = []
    ok = []
    for lam in (0.02, 0.1, 0.3):
        for p in ("band_recruit", "band_request", "band_wait", "cascade"):
            b0 = [r for r in pol if r["stream"] == "mixed" and r["cond"] == "base" and r["lam"] == lam and r["policy"] == p]
            b1 = [r for r in pol if r["stream"] == "mixed" and r["cond"] == "noise_x1.5" and r["lam"] == lam and r["policy"] == p]
            n1 = [r for r in pol if r["stream"] == "mixed" and r["cond"] == "noise_x1.5" and r["lam"] == lam and r["policy"] == "none"]
            a0 = np.mean([1 - r["act_none"] if False else sum(r[f"act_{a}"] for a in acts[1:]) for r in b0])
            a1 = np.mean([sum(r[f"act_{a}"] for a in acts[1:]) for r in b1])
            o1, on = np.mean([r["obj"] for r in b1]), np.mean([r["obj"] for r in n1])
            sat.append([lam, p, f"{a0:.2f}", f"{a1:.2f}", f"{o1:.3f}", f"{on:.3f}"])
            if a0 > 0:
                ok.append(bool(a1 >= 1.5 * a0 and o1 > on))
    V["D-5"] = dict(saturating_cells=int(sum(ok)), cells=len(ok))
    md.append("\n**D-5 (saturation: noise × 1.5 after tuning)**\n\n")
    md.append(md_table(["λ", "policy", "actions / item (base)", "actions / item (shifted)", "objective (shifted)", "none (shifted)"], sat))
    md.append(f"\nSaturating cells (actions ≥ 1.5× and worse than none): {sum(ok)}/{len(ok)}\n")


# ------------------------------------------------------------------ E
def exp_e(root, cfg, V, md, brows):
    md.append("\n## Experiment E — scaling and failure\n")
    # E-1 from B sizes
    tab, e1 = [], {}
    rN = cell(brows, "REF_S", 64)
    tN, dN = evaluable(rN, cfg), deps_of(rN)
    cet = cell(brows, "CET", 64)
    for a in ("FLN", "DMP", "HIER", "CDIR", "ADAPT", "CC"):
        rs = cell(brows, a, 64)
        cpd = lambda R: sum(r["tx"] for r in R) / max(sum(r[f"{t}_det"] for r in R for t in tN), 1)  # noqa: E731
        d = diff_ci(rs, cet, dN, tN)
        eff = bool(cpd(rs) <= 0.8 * cpd(cet) and d[0] >= -0.03)
        e1[a] = dict(tx_per_correct=cpd(rs), cet_tx_per_correct=cpd(cet), delta_macro=d, more_efficient=eff)
        tab.append([a, f"{cpd(rs):.1f}", f"{cpd(cet):.1f}", fmt(*d), eff])
    V["E-1"] = e1
    md.append("**E-1 (N = 64): tx per correct detection vs CET**\n\n")
    md.append(md_table(["arch", "tx / correct", "CET tx / correct", "Δ macro vs CET", "more efficient at scale"], tab))
    rows = read_csv(root / "E/episodes.csv")
    conds = list(dict.fromkeys(r["cond"] for r in rows))
    ref = [r for r in rows if r["arch"] == "REF_S" and r["cond"] == "base" and r["thr"] == "tune"]
    deps = deps_of(ref)
    types = evaluable(ref, cfg)
    archs = ("CC", "CET", "FLN", "DMP", "HIER", "CDIR", "ADAPT", "REF_L", "REF_S")
    fails = ("bandwidth", "starvation", "latency_2", "noise_corr", "common_mode", "node_fail", "link_fail", "drift",
             "partition", "saturation", "structure_change", "rare_events")
    tab, e2 = [], {}
    for c in conds:
        rc = [r for r in rows if r["cond"] == c and r["arch"] == "REF_S" and r["thr"] == "tune"]
        tc = [t for t in evaluable(rc, cfg)]
        line = [c]
        mac = {}
        for a in archs:
            rs = [r for r in rows if r["cond"] == c and r["arch"] == a and r["thr"] == "matched"]
            rt = [r for r in rows if r["cond"] == c and r["arch"] == a and r["thr"] == "tune"]
            mac[a] = macro_ci(rs, deps, tc)[0]
            line.append(f"{mac[a]:.2f} / {macro_ci(rt, deps, tc)[0]:.2f} / {tx_pb(rt):.1f}")
        tab.append(line)
        conv = [a for a in ("CC", "CET", "FLN", "DMP", "HIER", "CDIR")]
        best = max(conv, key=lambda a: mac[a])
        d = diff_ci([r for r in rows if r["cond"] == c and r["arch"] == "ADAPT" and r["thr"] == "matched"],
                    [r for r in rows if r["cond"] == c and r["arch"] == best and r["thr"] == "matched"], deps, tc)
        e2[c] = dict(best_conventional=best, delta=d, adapt_more_robust=bool(d[0] >= 0.05 and d[1] > 0), types=tc)
    md.append("\n**E-2 conditions** — matched-FA macro recall / tune-threshold macro recall / tx per block.\n\n")
    md.append(md_table(["condition"] + list(archs), tab))
    nf = [c for c in fails if c in e2]
    k = sum(e2[c]["adapt_more_robust"] for c in nf)
    V["E-2"] = dict(adapt_more_robust_in=k, of=len(nf), met=bool(k >= len(nf) / 2), detail=e2)
    md.append("\n" + md_table(["condition", "best conventional", "Δ ADAPT − best (matched)", "ADAPT more robust"],
                              [[c, e2[c]["best_conventional"], fmt(*e2[c]["delta"]), e2[c]["adapt_more_robust"]] for c in conds]))
    md.append(f"\n**E-2: ADAPT more robust in {k}/{len(nf)} failure conditions → {'met' if k >= len(nf) / 2 else 'not met'}**\n")
    # E-3 structure change: CF after T/2
    sc = [r for r in rows if r["cond"] == "structure_change" and r["thr"] == "tune"]
    e3, tab = {}, []
    for a in ("ADAPT", "CDIR", "CET", "CC", "REF_L", "REF_S"):
        rs = [r for r in sc if r["arch"] == a]
        n = sum(r["CF_n2"] for r in rs)
        d = sum(r["CF_det2"] for r in rs)
        e3[a] = d / max(n, 1)
        tab.append([a, f"{d}/{n}", f"{d / max(n, 1):.2f}"])
    adv = []
    for y in ("CDIR", "CET", "CC"):
        ra = [r for r in sc if r["arch"] == "ADAPT"]
        rb = [r for r in sc if r["arch"] == y]
        A_ = agg(ra, ["CF_det2", "CF_n2"], deps)
        B_ = agg(rb, ["CF_det2", "CF_n2"], deps)
        f = lambda ix: A_["CF_det2"][ix].sum() / max(A_["CF_n2"][ix].sum(), 1) - B_["CF_det2"][ix].sum() / max(B_["CF_n2"][ix].sum(), 1)  # noqa: E731
        m = f(np.arange(len(deps)))
        b = np.percentile([f(ix) for ix in boot_idx(len(deps))], [2.5, 97.5])
        adv.append(bool(m >= 0.1 and b[0] > 0))
        tab.append([f"Δ ADAPT − {y}", "", fmt(m, *b)])
    V["E-3"] = dict(adapt_advantage=bool(all(adv)), recall_after_change=e3)
    md.append("\n**E-3 (new partner pairs at T/2): CF recall after the change**\n\n")
    md.append(md_table(["arch", "detected / events", "recall"], tab))
    md.append(f"\n**E-3: ADAPT advantage vs CDIR, CET, CC: {all(adv)}**\n")
    # E-4 saturation
    tab, e4 = [], {}
    for a in ("CC", "CET", "FLN", "DMP", "HIER", "CDIR", "ADAPT"):
        rb = [r for r in rows if r["cond"] == "base" and r["arch"] == a and r["thr"] == "tune"]
        rs = [r for r in rows if r["cond"] == "saturation" and r["arch"] == a and r["thr"] == "tune"]
        ratio = tx_pb(rs) / max(tx_pb(rb), 1e-9)
        fa = np.mean([fa_rate(rs, t) for t in types])
        e4[a] = dict(tx_ratio=ratio, fa=fa, saturates=bool(ratio >= 2 or fa >= 5 * cfg["protocol"]["fa_target"]))
        tab.append([a, f"{ratio:.2f}", f"{fa:.0f}", e4[a]["saturates"]])
    V["E-4"] = e4
    md.append("\n**E-4 (saturation: noise × 1.5 after tuning)**\n\n")
    md.append(md_table(["arch", "tx ratio vs base", "mean false alarms / node / 10⁵ blocks", "saturates"], tab))
    # E-5 partition / latency
    tab = []
    for c in ("partition", "latency_2"):
        for a in ("CC", "CET", "FLN", "DMP", "HIER", "CDIR", "ADAPT"):
            rs = [r for r in rows if r["cond"] == c and r["arch"] == a and r["thr"] == "tune"]
            tab.append([c, a, f"{macro_ci(rs, deps, types)[0]:.2f}", f"{macro_ci(rs, deps, types, field='detloc')[0]:.2f}"])
    md.append("\n**E-5 (partition, latency 2 blocks/hop)** — delivered vs locally detected macro recall (tune thresholds).\n\n")
    md.append(md_table(["condition", "arch", "delivered", "locally detected"], tab))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="g1b/results")
    a = ap.parse_args()
    root = Path(a.root)
    cfg = load()
    V, md = {}, ["# G1B criterion verdicts (computed mechanically by `scripts/criteria.py`)\n",
                 "Rules as in `PREREGISTRATION.md`; [interp] marks an operational choice. 95 % bootstrap intervals over "
                 "held-out deployments (paired where architectures share deployments). Modeled counts only — no energy.\n"]
    brows = exp_ab(root, cfg, V, md)
    if (root / "C/roles.json").exists():
        exp_c(root, cfg, V, md)
    if (root / "D/policies.csv").exists():
        exp_d(root, cfg, V, md)
    if (root / "E/episodes.csv").exists():
        exp_e(root, cfg, V, md, brows)
    (root / "CRITERIA.md").write_text("\n".join(md))
    save_json(root / "criteria.json", V)
    print("\n".join(f"{k}: {json.dumps(v, default=str)[:300]}" for k, v in V.items() if not k.endswith("detail")))


if __name__ == "__main__":
    main()
