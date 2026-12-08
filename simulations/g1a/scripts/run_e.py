#!/usr/bin/env python3
"""G1A Experiment E — performance-resource frontiers (no single efficiency score).

Reads the outputs of A-D and writes:
  * nondominated sets over (quality, resource) pairs and over the full resource vector,
  * frontier tables for the gated detectors (A sweep), gate policies (B sweeps), memory budgets (C)
    and recruitment policies (D sweep),
  * symbolic break-even conditions between architectures: sum_k c_k (n_k^X - n_k^Y) < 0, with the
    measured count differences n_k per resource class and hypothetical unit prices c_k left symbolic.
No count is converted to energy.

    python g1a/scripts/run_e.py --root g1a/results
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

G1A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G1A))

CLASSES = {  # resource classes for break-even expressions (system boundary: sensor front end | link | downstream)
    "c_adc": ["fe_adc"],
    "c_fe": ["fe_compare", "fe_state"],
    "c_msg": ["comm_events"],
    "c_val": ["payload"],
    "c_ds": ["ds_feature_updates", "ds_macs"],
    "c_ov": ["ov_monitor", "ov_gate", "ov_learn", "ov_recruit"],
}


def load(p):
    rows = list(csv.DictReader(open(p)))
    for r in rows:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
    return rows


def nondominated(points, maximize, minimize):
    """points: list of dicts; returns names not dominated (>= on all maximize, <= on all minimize, strict somewhere)."""
    keep = []
    for p in points:
        dom = False
        for q in points:
            if q is p:
                continue
            ge = all(q[m] >= p[m] for m in maximize) and all(q[m] <= p[m] for m in minimize)
            gt = any(q[m] > p[m] for m in maximize) or any(q[m] < p[m] for m in minimize)
            if ge and gt:
                dom = True
                break
        if not dom:
            keep.append(p)
    return keep


def tab(h, rows):
    return "\n".join(["| " + " | ".join(h) + " |", "| " + " | ".join("---" for _ in h) + " |"] +
                     ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def g(x, d=3):
    return f"{x:.{d}g}" if isinstance(x, float) else str(x)


def section_a(root, L, J):
    res = load(root / "A" / "resources.csv")
    auc = load(root / "A" / "auc.csv")
    archs = list(dict.fromkeys(r["arch"] for r in res))
    conds = list(dict.fromkeys(r["cond"] for r in res))
    L.append("## A — detection architectures: quality vs resources (per hour)\n")
    L.append("Quality: recall at the held-out 4 FA/h operating point (FROC) for A-type events and for S (slow) events. "
             "Resources per hour. Downstream ops = feature updates + scorer MACs. Front-end ops = ADC + comparator + state updates.\n")
    J["A"] = {}
    for c in conds:
        pts = []
        for a in archs:
            rr = [r for r in res if r["arch"] == a and r["cond"] == c]
            H = sum(r["hours"] for r in rr)
            tot = {k: sum(r[k] for r in rr) / H for k in rr[0] if k not in ("arch", "cond", "ep", "hours")}
            qa = [x for x in auc if x["arch"] == a and x["cond"] == c and x["type"] == "A"][0]["recall_at_matched_fa"]
            qs = [x for x in auc if x["arch"] == a and x["cond"] == c and x["type"] == "S"]
            qs = qs[0]["recall_at_matched_fa"] if qs else np.nan
            p = dict(name=a, rA=qa, rS=qs, ds_ops=tot["ds_feature_updates"] + tot["ds_macs"], fe_ops=tot["fe_adc"] + tot["fe_compare"] + tot["fe_state"],
                     payload=tot["payload"], msgs=tot["comm_events"], adc=tot["fe_adc"], ov=tot["ov_monitor"] + tot["ov_gate"] + tot["ov_learn"] + tot["ov_recruit"],
                     active=tot["ds_active_samples"] / 36000.0, counts=tot)
            pts.append(p)
        nd_ds = {p["name"] for p in nondominated(pts, ["rA"], ["ds_ops"])}
        nd_all = {p["name"] for p in nondominated(pts, ["rA", "rS"], ["ds_ops", "fe_ops", "payload", "msgs", "ov"])}
        nd_tot = {p["name"] for p in nondominated([dict(p, tot=p["ds_ops"] + p["fe_ops"] + p["ov"]) for p in pts], ["rA"], ["tot"])}
        L.append(f"### {c}\n")
        L.append(tab(["arch", "recall A", "recall S", "downstream ops/h", "front-end ops/h", "messages/h", "payload/h", "overhead ops/h",
                      "active fraction", "frontier: A vs downstream", "frontier: A vs (downstream+front-end+overhead)", "frontier: all axes"],
                     [[p["name"], f"{p['rA']:.2f}", f"{p['rS']:.2f}", g(p["ds_ops"]), g(p["fe_ops"]), g(p["msgs"]), g(p["payload"]), g(p["ov"]),
                       f"{p['active']:.3f}", "●" if p["name"] in nd_ds else "", "●" if p["name"] in nd_tot else "",
                       "●" if p["name"] in nd_all else ""] for p in pts]) + "\n")
        J["A"][c] = {p["name"]: {k: v for k, v in p.items() if k not in ("name", "counts")} for p in pts}
        J["A"][c]["_frontier_A_vs_downstream"] = sorted(nd_ds)
        J["A"][c]["_frontier_A_vs_total"] = sorted(nd_tot)
        if c == "base":
            L.append("**Break-even conditions (base condition).** X is cheaper than Y for unit prices c_k iff Σ_k c_k·Δn_k < 0, "
                     "Δn_k = n_k(X) − n_k(Y) per hour. Prices are hypothetical and left symbolic; recall difference shown alongside.\n")
            P = {p["name"]: p for p in pts}
            rows = []
            for X, Y in (("ETD", "CSD"), ("AHR", "SRB"), ("TPD", "CSD"), ("SRB", "TMB"), ("TMB", "MLB"), ("ETD", "TPD"), ("AHR", "TPD")):
                if X not in P or Y not in P:
                    continue
                d = {k: sum(P[X]["counts"][f] - P[Y]["counts"][f] for f in fs) for k, fs in CLASSES.items()}
                expr = " ".join(f"{'+' if v >= 0 else '−'} {abs(v):.3g}·{k}" for k, v in d.items() if abs(v) > 0)
                rows.append([f"{X} vs {Y}", f"{P[X]['rA'] - P[Y]['rA']:+.2f}", f"{expr} < 0"])
                J.setdefault("breakeven", {})[f"{X}-{Y}"] = d
            L.append(tab(["pair", "Δ recall A", "X cheaper iff"], rows) + "\n")
    sw = root / "A" / "sweep.csv"
    if sw.exists():
        rows = load(sw)
        L.append("### Gated detectors, every setting (held-out)\n")
        L.append(tab(["arch", "setting", "cond", "recall A", "recall S", "downstream active fraction", "messages/h", "payload/h", "front-end ops/h"],
                     [[r["arch"], r["hp"], r["cond"], f"{r['recall_matched_A']:.2f}", f"{r['recall_matched_S']:.2f}",
                       f"{r['ds_active_samples'] / 36000:.3f}", g(r["comm_events"]), g(r["payload"]),
                       g(r["fe_adc"] + r["fe_compare"] + r["fe_state"])] for r in rows]) + "\n")


def section_b(root, L, J):
    sw = load(root / "B" / "sweeps.csv")
    L.append("## B — gates: detection vs transmitted fraction (held-out sweep, nondominated settings)\n")
    J["B"] = {}
    out = []
    for var in ("base", "noise_x2", "corr10", "C8", "snr2", "nonstat"):
        for pol in dict.fromkeys(r["policy"] for r in sw):
            rr = [r for r in sw if r["variation"] == var and r["policy"] == pol]
            pts = {}
            for r in rr:
                pts.setdefault(r["param"], []).append(r)
            P = [dict(name=k, p_det=np.mean([x["p_det"] for x in v]), tx=np.mean([x["open_frac"] for x in v]),
                      payload=np.mean([x["payload_per_sample"] for x in v])) for k, v in pts.items()]
            nd = nondominated(P, ["p_det"], ["payload"])
            best90 = [p for p in P if p["p_det"] >= 0.9]
            b = min(best90, key=lambda p: p["payload"]) if best90 else None
            out.append([var, pol, len(nd), f"{b['payload']:.3f} (param {b['name']:g})" if b else "none reaches 0.9",
                        f"{max(p['p_det'] for p in P):.2f}"])
            J["B"][f"{var}|{pol}"] = dict(min_payload_at_p90=b["payload"] if b else None)
    L.append(tab(["variation", "policy", "nondominated settings", "min payload/sample with P(det) ≥ 0.9", "max P(det)"], out) + "\n")


def section_c(root, L, J):
    rows = load(root / "C" / "streams.csv")
    L.append("## C — memory: retained usefulness vs storage\n")
    pols = list(dict.fromkeys(r["policy"] for r in rows))
    P = []
    for p in pols:
        rr = [r for r in rows if r["policy"] == p]
        P.append(dict(name=p, auc=float(np.nanmean([r["auc_all"] for r in rr])), mem=rr[0]["memory_values"], learned=rr[0]["learned_values"],
                      cov=float(np.nanmean([r.get("coverage_all", np.nan) if r.get("coverage_all", "") != "" else np.nan for r in rr]))))
    nd = {p["name"] for p in nondominated(P, ["auc"], ["mem"])}
    L.append(tab(["policy", "event AUC (all)", "memory values", "learned values", "audited coverage", "frontier: AUC vs memory"],
                 [[p["name"], f"{p['auc']:.3f}", int(p["mem"]), int(p["learned"]), f"{p['cov']:.2f}", "●" if p["name"] in nd else ""] for p in P]) + "\n")
    J["C"] = {p["name"]: p for p in P}


def section_d(root, L, J):
    sw = load(root / "D" / "sweep.csv")
    L.append("## D — recruitment: decision loss vs specialist calls (held-out sweep)\n")
    pts = {}
    for r in sw:
        pts.setdefault((r["policy"], r["param"]), []).append(r)
    P = [dict(name=f"{k[0]}|{k[1]:g}", pol=k[0], loss=np.mean([x["loss_per_item"] for x in v]), calls=np.mean([x["calls_per_item"] for x in v]),
              book=np.mean([x["book_ops"] / x["n"] for x in v]), labels=np.mean([x["label_msgs"] / x["n"] for x in v])) for k, v in pts.items()]
    dep = [p for p in P if p["pol"] != "oracle"]
    nd = {p["name"] for p in nondominated(dep, [], ["loss", "calls"])}
    L.append(tab(["policy|param", "loss/item", "calls/item", "bookkeeping ops/item", "label messages/item", "deployable frontier"],
                 [[p["name"], f"{p['loss']:.3f}", f"{p['calls']:.3f}", f"{p['book']:.2f}", f"{p['labels']:.2f}",
                   "●" if p["name"] in nd else ("(oracle)" if p["pol"] == "oracle" else "")] for p in P]) + "\n")
    # dominance of each utility point by simpler fixed policies (confidence, budgeted, fixed_hier)
    simple = [p for p in P if p["pol"] in ("confidence", "budgeted", "fixed_hier", "never", "always")]
    rows = []
    for u in [p for p in P if p["pol"] == "utility"]:
        dom = [s["name"] for s in simple if s["loss"] <= u["loss"] and s["calls"] <= u["calls"]]
        rows.append([u["name"], f"{u['loss']:.3f}", f"{u['calls']:.3f}", ", ".join(dom) if dom else "not dominated"])
    L.append("**Is the utility estimator dominated by a simpler fixed policy (≤ loss and ≤ calls, point estimates)?**\n")
    L.append(tab(["utility setting", "loss/item", "calls/item", "dominated by"], rows) + "\n")
    J["D"] = {p["name"]: p for p in P}
    J["D_utility_dominance"] = {r[0]: r[3] for r in rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="g1a/results")
    args = ap.parse_args()
    root = Path(args.root)
    L = ["# G1A Experiment E — performance-resource frontiers\n",
         "**System boundary.** Sensor front end (analog sensing, ADC, comparators, continuously evolving filter/baseline state, "
         "pre-trigger buffers) | link (messages and values transmitted) | downstream processing (feature updates, scorer "
         "multiply-accumulates, active-node time, storage) | overhead (monitoring, gating, learning, recruitment bookkeeping). "
         "A continuously evolving state is counted per update whether it is imagined as analog or digital: nothing is free. "
         "All quantities are modeled counts; none is energy. No single efficiency score is formed.\n"]
    J = {}
    for f in (section_a, section_b, section_c, section_d):
        try:
            f(root, L, J)
        except FileNotFoundError as e:
            L.append(f"(missing input: {e.filename})\n")
    out = root / "E"
    out.mkdir(parents=True, exist_ok=True)
    (out / "frontiers.md").write_text("\n".join(L) + "\n")
    json.dump(J, open(out / "frontiers.json", "w"), indent=1, default=float)
    print("written", out / "frontiers.md")


if __name__ == "__main__":
    main()
