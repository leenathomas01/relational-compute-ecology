"""Composition of decision methods from per-snapshot rows, metrics and the modeled resource ledger (G1F)."""
from __future__ import annotations

import numpy as np

A = (0, 1, 2)
MODELS = ("FULL", "ROM", "SHADOW")


def choose(r, method):
    """Return (action before safety filter, activated?) for a method name.
    Names: REACT, ANALYTIC, ORACLE, ORACLE32, {MODEL}_ALWAYS_SYNC, {MODEL}_ALWAYS_OD, {MODEL}_{POLICY}_{budget}
    with POLICY in FIXED, EVENT, UNC, RESID, VOC, RAND, ORACLEACT (privileged activation)."""
    if method in ("REACT", "ANALYTIC", "ORACLE32"):
        return int(r[f"ch_{method}"]), method == "ORACLE32"
    if method == "ORACLE":
        return int(np.argmin([r[f"EL{a}"] for a in A])), True
    parts = method.split("_")
    m, pol = parts[0], parts[1]
    if pol == "ALWAYS":
        suf = "_abst" if len(parts) > 3 and parts[3] == "ABST" else ""
        return int(r[f"ch_{m}_{parts[2].lower()}{suf}"]), True
    act = bool(r[f"act_{m}_{pol}_{parts[2]}"])
    return (int(r[f"ch_{m}_od"]) if act else int(r["ch_REACT"])), act


def filt(r, a, xmax):
    from .decide import safety_filter
    return safety_filter(a, r["y"], r["v"], xmax)


def metrics(rows, method, xmax, safety=True):
    reg, creg, wrong, viol, vcf, act, cap_num, cap_den, el, veto = [], [], [], [], [], [], 0.0, 0.0, [], []
    for r in rows:
        a, on = choose(r, method)
        if safety and method not in ("ORACLE", "ORACLE32"):
            a2 = filt(r, a, xmax)
            veto.append(a2 != a)
            a = a2
        EL = np.array([r[f"EL{x}"] for x in A])
        CF = np.array([r[f"CF{x}"] for x in A])
        b = int(np.argmin(EL))
        reg.append(EL[a] - EL[b])
        creg.append(CF[a] - CF.min())
        wrong.append(a != 0 and EL[0] < EL[a])
        viol.append(r[f"V{a}"])
        vcf.append(r[f"VCF{a}"])
        act.append(on)
        el.append(EL[a])
        cap_num += EL[0] - EL[a]
        cap_den += EL[0] - EL[b]
    return dict(regret=float(np.mean(reg)), cf_regret=float(np.mean(creg)), wrong_intervention=float(np.mean(wrong)),
                viol=float(np.mean(viol)), viol_cf=float(np.mean(vcf)), activation=float(np.mean(act)), loss=float(np.mean(el)),
                captured=float(cap_num / cap_den) if cap_den > 0 else float("nan"), veto=float(np.mean(veto)) if veto else 0.0, per=np.array(reg))


def ledger(rows, method, world):
    """Modeled operations per decision, by category. `world` holds identification costs and the deployment length."""
    n = len(rows)
    L = dict(observation=0.0, identification=0.0, storage=0.0, maintenance=0.0, monitoring=0.0, initialization=0.0,
             rollout=0.0, alternatives=0.0, decision=0.0, safety=0.0, communication=0.0, experiments=0.0)
    Td = world["Td"]
    L["observation"] = 2 * Td                                  # every method reads its sensors
    L["safety"] = 4
    if method in ("REACT",):
        L["identification"] = world["ops_react"] / n
        L["decision"] = 3 * 8 * 2
        L["storage"] = 24
        return L
    if method == "ANALYTIC":
        L["identification"] = (world["ops_FULL"] if world["kind"] == "lin" else 0) / n
        L["decision"] = 3 * world["H"] * 200 if world["kind"] == "lin" else 10
        L["maintenance"] = (Td * world["ekf_step_FULL"]) if world["kind"] == "lin" else 0
        L["storage"] = world["npar_FULL"] if world["kind"] == "lin" else 3
        return L
    if method.startswith("ORACLE"):
        return L
    parts = method.split("_")
    m, pol = parts[0], parts[1]
    L["identification"] = world[f"ops_{'ROM' if m == 'SHADOW' else m}"] / n + world["ops_react"] / n
    L["storage"] = world[f"npar_{'ROM' if m == 'SHADOW' else m}"] + 24 + world["H"] * 0
    acts = [choose(r, method)[1] for r in rows]
    fa = float(np.mean(acts))
    roll = np.mean([r[f"ops_roll_{m}"] for r in rows])
    L["rollout"] = fa * roll
    L["alternatives"] = fa * 3
    L["decision"] = fa * 3 * world["M"] * world["H"] + 3 * 8 * 2
    L["communication"] = fa * (2 + 4 + 3) if m == "SHADOW" else 0.0
    est = "sync" if (pol == "ALWAYS" and parts[2] == "SYNC") else "od"
    if est == "sync":
        L["maintenance"] = Td * world[f"ekf_step_{'ROM' if m == 'SHADOW' else m}"]
    else:
        L["initialization"] = fa * np.mean([r[f"ops_est_{m}_od"] for r in rows])
    if pol in ("EVENT", "UNC"):
        L["monitoring"] = 8
    elif pol == "RESID":
        L["monitoring"] = Td * 14                              # one-step predictions every sample
    elif pol == "VOC":
        L["monitoring"] = 8 + Td * 14 + world["ops_voc"] / n
    return L


def total(L):
    return float(sum(L.values()))
