"""Families, development curricula and held-out combinations (shared by experiments B, C and E)."""
from __future__ import annotations

import numpy as np

from .signals import all_pairs, bipartite_graph, make_world, scene, tree_plus

SPLIT = dict(tune=1, eval=2, dev=9)
FAMILIES = {
    # name: (rule, component attribute mode, training graph)
    "B1": ("add", "random", "tree"),        # additive composition
    "B2": ("pair", "ones", "K4"),           # interactive, one shared rule, rule examples on other components
    "B3": ("pair", "random", "tree"),       # structural: attribute-dependent rule, unfamiliar combinations
    "B3BIP": ("pair", "random", "bip"),     # bipartite curriculum: within-side scale unidentifiable
    "B3U": ("pair", "random", "none"),      # singles only: interaction law unidentifiable
}
FAM_ID = {k: i for i, k in enumerate(FAMILIES)}


def public(sc, keep_active=True):
    """What a deployable method may see: inputs, target, and (development only) which components are active."""
    d = dict(x=sc["x"], y=sc["y"], L=sc["L"], val=sc.get("val", False))
    if keep_active:
        d["active"] = sc["active"]
    return d


def rng_for(cfg, *key):
    return np.random.default_rng(np.random.SeedSequence(cfg["meta"]["base_seed"], spawn_key=tuple(int(k) for k in key)))


def train_graph(rng, K, kind):
    half = list(range(K // 2)), list(range(K // 2, K))
    if kind == "tree":
        return tree_plus(rng, range(K), 3)
    if kind == "K4":
        return [(i, j) for i, j in all_pairs(K) if j < K // 2]
    if kind == "bip":
        return bipartite_graph(rng, half[0], half[1], K + 2)
    return []


def build(cfg, fam, split, idx, K=None, exp=0):
    K = K or cfg["B"]["K"]
    rule, cmode, gk = FAMILIES[fam]
    rng = rng_for(cfg, exp, SPLIT[split], FAM_ID[fam], idx)
    w = make_world(rng, cfg, K, rule=rule, cmode=cmode)
    edges = train_graph(rng, K, gk)
    dv = cfg["dev"]
    dev = []
    for k in range(K):
        for r in range(dv["n_single"]):
            s = scene(w, (k,), rng)
            s["val"] = r == dv["n_single"] - 1
            dev.append(s)
    for e in edges:
        for r in range(dv["n_pair"]):
            s = scene(w, e, rng)
            s["val"] = r == dv["n_pair"] - 1
            dev.append(s)
    held = [p for p in all_pairs(K) if p not in edges]
    groups = {"heldout": held, "familiar": list(edges), "single": [(k,) for k in range(K)]}
    if gk == "K4":
        groups["disjoint"] = [p for p in held if p[0] >= K // 2]
        groups["cross"] = [p for p in held if p[0] < K // 2 <= p[1]]
    if gk == "bip":
        groups["within"] = [p for p in held if (p[0] < K // 2) == (p[1] < K // 2)]
        groups["cross"] = [p for p in held if (p[0] < K // 2) != (p[1] < K // 2)]
    trng = rng_for(cfg, exp, SPLIT[split], FAM_ID[fam], idx, 7)
    test = {g: [scene(w, p, trng) for p in ps for _ in range(dv["n_test"])] for g, ps in groups.items() if ps}
    return w, edges, dev, test, groups
