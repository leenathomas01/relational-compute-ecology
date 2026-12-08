"""Three heterogeneous leaky-tanh reservoirs (fast, medium, slow).

Unit dynamics (i over all units, inputs held over a sample interval):

    tau_i dx_i/dt = -x_i + tanh( kappa * sum_j W_ij z_j + in_scale * (B s)_i + beta_i )
    z_j = (1 - phi_j) x_j          (fatigue-depressed output)

``W`` is block-diagonal (no direct coupling between reservoirs; reservoirs are
coupled only through residual propagation and the optional bypass). Each block
is sparse random, normalized to unit spectral radius and then row-rescaled so
that sum_j |W_ij| <= row_budget (the per-node coupling budget). Because
|tanh| < 1 and the right-hand side is a convex relaxation toward a value in
(-1, 1), the exact flow keeps |x_i| < 1 if it starts there.

Input channels s = [rho0, c1, c2, rho1, rho2]:
  fast   <- rho0 (boundary residual), c1, c2 (cues)
  medium <- rho1 (fast-stage uncancelled residual)
  slow   <- rho2 (medium-stage uncancelled residual)
  bypass (optional): rho0, c1, c2 -> a sparse random subset of medium and slow units
"""

from __future__ import annotations

import numpy as np

N_CHANNELS = 5
CH_RHO0, CH_C1, CH_C2, CH_RHO1, CH_RHO2 = range(5)


class Network:
    def __init__(self, cfg: dict, seed: int | None = None):
        rc = cfg["reservoir"]
        seed = cfg["meta"]["network_seed"] if seed is None else seed
        rng = np.random.default_rng(np.random.SeedSequence(seed))
        self.sizes = [int(s) for s in rc["n_units"]]
        self.n = int(sum(self.sizes))
        bounds = np.cumsum([0] + self.sizes)
        self.slices = [slice(int(bounds[i]), int(bounds[i + 1])) for i in range(3)]
        self.names = ["F", "M", "S"]

        taus = []
        for (lo, hi), N in zip(rc["tau_ranges"], self.sizes):
            taus.append(np.exp(rng.uniform(np.log(lo), np.log(hi), size=N)))
        self.tau = np.concatenate(taus)

        W = np.zeros((self.n, self.n))
        self.block_spectral_radius = []
        for sl, N in zip(self.slices, self.sizes):
            mask = rng.random((N, N)) < rc["density"]
            blk = rng.standard_normal((N, N)) * mask
            sr = np.max(np.abs(np.linalg.eigvals(blk)))
            if sr > 0:
                blk = blk / sr
            rows = np.abs(blk).sum(axis=1)
            scale = np.minimum(1.0, rc["row_budget"] / np.maximum(rows, 1e-12))
            blk = blk * scale[:, None]
            W[sl, sl] = blk
            self.block_spectral_radius.append(float(np.max(np.abs(np.linalg.eigvals(blk)))))
        self.W = W
        self.row_l1_max = float(np.abs(W).sum(axis=1).max())

        Bin = np.zeros((self.n, N_CHANNELS))
        F, M, S = self.slices
        Bin[F, CH_RHO0] = rng.uniform(-1, 1, self.sizes[0])
        Bin[F, CH_C1] = rng.uniform(-1, 1, self.sizes[0])
        Bin[F, CH_C2] = rng.uniform(-1, 1, self.sizes[0])
        Bin[M, CH_RHO1] = rng.uniform(-1, 1, self.sizes[1])
        Bin[S, CH_RHO2] = rng.uniform(-1, 1, self.sizes[2])
        self.Bin = Bin

        Bbp = np.zeros((self.n, N_CHANNELS))
        for sl, N in ((M, self.sizes[1]), (S, self.sizes[2])):
            k = max(1, int(round(rc["bypass_fraction"] * N)))
            chosen = rng.choice(np.arange(sl.start, sl.stop), size=k, replace=False)
            for ch in (CH_RHO0, CH_C1, CH_C2):
                Bbp[chosen, ch] = rng.uniform(-1, 1, k)
        self.Bbp = Bbp
        self.bias = rc["bias_std"] * rng.standard_normal(self.n)

    def describe(self) -> dict:
        return {
            "sizes": self.sizes,
            "tau_min_max_per_reservoir": [
                [float(self.tau[sl].min()), float(self.tau[sl].max())] for sl in self.slices
            ],
            "block_spectral_radius": self.block_spectral_radius,
            "row_l1_max": self.row_l1_max,
            "nnz_W": int(np.count_nonzero(self.W)),
            "bypass_units": int(np.count_nonzero(np.abs(self.Bbp).sum(axis=1))),
        }
