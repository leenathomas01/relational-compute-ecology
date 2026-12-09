"""Experiment A — mathematical positive and negative controls (exact; no learning).

Mixing products appearing is a positive control of the implementation, not a learned-capability result.
"""
import argparse
import os
import sys

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import save_json, write_csv  # noqa: E402
from core.models import identifiable_pairs, rank1  # noqa: E402
from core.signals import all_pairs, bipartite_graph, tree_plus  # noqa: E402

N = 1024
t = np.arange(N)


def cosb(k, ph=0.0, a=1.0):
    return a * np.cos(2 * np.pi * k * t / N + ph)


def spec(x):
    return np.fft.rfft(x) / N


def jac_rank(fun, p, eps=1e-6, tol=1e-6):
    p = np.asarray(p, float)
    J = np.column_stack([(fun(p + eps * e) - fun(p - eps * e)) / (2 * eps) for e in np.eye(len(p))])
    sv = np.linalg.svd(J, compute_uv=False)
    return int(np.sum(sv > tol * sv[0])), len(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1e/results/A")
    ap.add_argument("--seed", type=int, default=404)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    chk, rows = {}, []

    # A1 superposition through a linear relationship (FIR) — 200 random cases
    e = 0.0
    for _ in range(200):
        h = rng.normal(size=5)
        s1, s2 = rng.normal(size=N), rng.normal(size=N)
        e = max(e, np.max(np.abs(lfilter(h, 1, s1 + s2) - lfilter(h, 1, s1) - lfilter(h, 1, s2))))
    chk["A1_superposition_max_err"] = float(e)

    # A2 bilinear products: sum and difference bins with amplitude a1 a2 / 2 (one-sided: /4 each) and phases φ1 ± φ2
    worst_amp = worst_ph = worst_leak = 0.0
    for _ in range(200):
        k1, k2 = sorted(rng.choice(np.arange(5, 200), 2, replace=False))[::-1]
        a1, a2, p1, p2 = rng.uniform(0.5, 2), rng.uniform(0.5, 2), rng.uniform(-np.pi, np.pi), rng.uniform(-np.pi, np.pi)
        X = spec(cosb(k1, p1, a1) * cosb(k2, p2, a2))
        for kk, ph in ((k1 + k2, p1 + p2), (k1 - k2, p1 - p2)):
            worst_amp = max(worst_amp, abs(abs(X[kk]) - a1 * a2 / 4))
            worst_ph = max(worst_ph, abs(np.angle(X[kk] * np.exp(-1j * ph))))
        mask = np.ones(len(X), bool)
        mask[[k1 + k2, k1 - k2]] = False
        worst_leak = max(worst_leak, np.max(np.abs(X[mask])))
    chk.update(A2_product_amp_err=float(worst_amp), A2_product_phase_err=float(worst_ph), A2_leakage=float(worst_leak))

    # A2b amplitude modulation: (1 + m cos ωm t) cos ωc t -> carrier 1/2 and sidebands m/4 at ωc ± ωm
    m, kc, km = 0.6, 150, 20
    X = spec((1 + m * cosb(km)) * cosb(kc))
    chk["A2_am_err"] = float(max(abs(abs(X[kc]) - 0.5), abs(abs(X[kc + km]) - m / 4), abs(abs(X[kc - km]) - m / 4)))

    # A3 collisions: different input pairs with identical difference products; amplitude split and sign ambiguity
    d1 = cosb(100, 0.3) * cosb(37, 0.1)
    d2 = cosb(90, 0.3) * cosb(27, 0.1)
    X1, X2 = spec(d1), spec(d2)
    chk["A3_diff_collision_err"] = float(abs(X1[63] - X2[63]))          # same difference product
    chk["A3_sum_differs"] = float(abs(X1[137] - X2[117]) + abs(X1[137]))  # sums at different bins
    chk["A3_amp_split_err"] = float(np.max(np.abs(cosb(80, 0, 2) * cosb(30, 0, 1) - cosb(80, 0, 1) * cosb(30, 0, 2))))
    chk["A3_sign_err"] = float(np.max(np.abs((-cosb(80)) * (-cosb(30)) - cosb(80) * cosb(30))))

    # A4 identifiability of (a1, a2, φ1, φ2) from (i) the full product, (ii) the difference band only
    k1, k2 = 120, 45

    def full(p):
        return cosb(k1, p[2], p[0]) * cosb(k2, p[3], p[1])

    def diffband(p):
        X = spec(full(p))
        return np.r_[X[k1 - k2].real, X[k1 - k2].imag]
    chk["A4_rank_full_product"] = jac_rank(full, [1.2, 0.8, 0.4, -0.9])
    chk["A4_rank_difference_band"] = jac_rank(diffband, [1.2, 0.8, 0.4, -0.9])

    # A5 tasks: (a) difference frequency sufficient; (b) insufficient without amplitude/phase; (c) indistinguishable
    # latents; (d) interaction present but irrelevant; (e) useful relation unrecoverable from permitted observations
    errs_a, nr_freq, nr_full, irr = [], [], [], []
    for _ in range(300):
        k1, k2 = sorted(rng.choice(np.arange(10, 250), 2, replace=False))[::-1]
        a1, a2, p1, p2 = rng.uniform(0.5, 2), rng.uniform(0.5, 2), rng.uniform(-np.pi, np.pi), rng.uniform(-np.pi, np.pi)
        prod = cosb(k1, p1, a1) * cosb(k2, p2, a2)
        X = np.abs(spec(prod))
        X[k1 + k2 - 1:] = 0                                    # look at the low (difference) band only
        errs_a.append(abs(int(np.argmax(X)) - (k1 - k2)))
        target = 0.5 * a1 * a2 * cosb(k1 - k2, p1 - p2)        # the difference-frequency interaction waveform
        # frequency-only predictor: knows k1 - k2 but nothing else; the MSE-optimal prediction over uniform phase is 0
        nr_freq.append(np.sqrt(np.mean(target ** 2) / np.var(target)))
        Xs = spec(prod)[k1 - k2]
        recon = 2 * np.abs(Xs) * np.cos(2 * np.pi * (k1 - k2) * t / N + np.angle(Xs))
        nr_full.append(np.sqrt(np.mean((recon - target) ** 2) / np.var(target)))
        # (d) target y = u1 + u2 with noise; adding the product feature does not help on fresh data
        u1, u2 = cosb(k1, p1, a1), cosb(k2, p2, a2)
        y = u1 + u2 + 0.05 * rng.normal(size=N)
        yt = u1 + u2 + 0.05 * rng.normal(size=N)
        for feats, key in (([u1, u2], 0), ([u1, u2, u1 * u2], 1)):
            Xf = np.column_stack(feats)
            w = np.linalg.lstsq(Xf[:256], y[:256], rcond=None)[0]
            irr.append((key, float(np.sqrt(np.mean((Xf @ w - yt) ** 2) / np.var(yt)))))
    chk["A5a_diff_freq_bin_err_max"] = int(max(errs_a))
    chk["A5b_nrmse_frequency_only"] = float(np.median(nr_freq))
    chk["A5b_nrmse_with_amp_phase"] = float(np.max(nr_full))
    chk["A5c_indistinguishable_max_obs_diff"] = chk["A3_amp_split_err"]
    i0 = np.array([v for k, v in irr if k == 0])
    i1 = np.array([v for k, v in irr if k == 1])
    chk["A5d_irrelevant_product_nrmse_without_with"] = [float(np.median(i0)), float(np.median(i1))]
    chk["A5d_frac_worse_with_product"] = float(np.mean(i1 > i0))
    # (e) a phase-blind observation (a square-law power detector on mode 1, low-passed) is identical for every φ1,
    # while the target (the sign of mode 1 at t = 0, i.e. cos φ1) changes: unrecoverable from the permitted observation.
    def power_obs(p1):
        P = spec(cosb(120, p1) ** 2)
        P[200:] = 0
        return np.fft.irfft(P * N, n=N)
    chk["A5e_obs_diff"] = float(np.max(np.abs(power_obs(0.4) - power_obs(0.4 + np.pi))))
    chk["A5e_target_diff"] = float(abs(np.cos(0.4) - np.cos(0.4 + np.pi)))

    # A6 identifiability of a rank-one interaction law from a pair curriculum (graph condition)
    K = 8
    for kind in ("tree_plus", "bipartite", "tree_only"):
        for rep in range(20):
            r = np.random.default_rng(rep)
            if kind == "tree_plus":
                E = tree_plus(r, range(K), 3)
            elif kind == "bipartite":
                E = bipartite_graph(r, [0, 1, 2, 3], [4, 5, 6, 7], 10)
            else:
                perm = r.permutation(K)
                E = sorted(tuple(sorted((int(perm[i]), int(perm[int(r.integers(0, i))])))) for i in range(1, K))
            c = r.choice([-1, 1], K) * r.uniform(0.5, 1.5, K)
            lam = 0.7
            gam = {e: lam * c[e[0]] * c[e[1]] for e in E}
            v, s, _ = rank1(gam, K)
            G = s * np.outer(v, v)
            idf = identifiable_pairs(K, E)
            held = [p for p in all_pairs(K) if p not in E]
            err_id = [abs(G[p] - lam * c[p[0]] * c[p[1]]) for p in held if idf[p]]
            jr = jac_rank(lambda q: np.array([q[i] * q[j] for i, j in E]), c * np.sqrt(lam))
            rows.append(dict(curriculum=kind, rep=rep, edges=len(E), jac_rank=jr[0], params=K,
                             n_identifiable_heldout=int(sum(idf[p] for p in held)), n_heldout=len(held),
                             max_err_identifiable=float(max(err_id)) if err_id else float("nan")))
    for kind in ("tree_plus", "bipartite", "tree_only"):
        rr = [r for r in rows if r["curriculum"] == kind]
        chk[f"A6_{kind}"] = dict(jac_rank=sorted(set(r["jac_rank"] for r in rr)),
                                 identifiable_heldout=float(np.mean([r["n_identifiable_heldout"] / r["n_heldout"] for r in rr])),
                                 max_err_identifiable=float(np.nanmax([r["max_err_identifiable"] for r in rr])) if any(r["n_identifiable_heldout"] for r in rr) else None)
    os.makedirs(a.out, exist_ok=True)
    write_csv(f"{a.out}/A6_identifiability.csv", rows)
    save_json(f"{a.out}/checks.json", chk)
    for k, v in chk.items():
        print(k, v)


if __name__ == "__main__":
    main()
