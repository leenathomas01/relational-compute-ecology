"""Minimal dimensional algebra (exponents over M, L, T, I) used to verify that the nondimensional groups are
dimensionless and that the reference scales carry the right units."""

from __future__ import annotations

import numpy as np

BASE = ("M", "L", "T", "I")


def D(M=0, L=0, T=0, I=0):
    return np.array([M, L, T, I], float)


UNITS = dict(
    kg=D(M=1), m=D(L=1), s=D(T=1), A=D(I=1),
    N=D(M=1, L=1, T=-2), V=D(M=1, L=2, T=-3, I=-1), H=D(M=1, L=2, T=-2, I=-2), F=D(M=-1, L=-2, T=4, I=2),
    ohm=D(M=1, L=2, T=-3, I=-2), C=D(T=1, I=1), N_per_m=D(M=1, T=-2), N_s_per_m=D(M=1, T=-1),
)


def omega0_elec():
    return -0.5 * (UNITS["H"] + UNITS["F"])          # 1 / sqrt(L C)


def zeta_elec():
    return UNITS["ohm"] + 0.5 * (UNITS["F"] - UNITS["H"])   # (R / 2) sqrt(C / L)


def omega0_mech():
    return 0.5 * (UNITS["N_per_m"] - UNITS["kg"])     # sqrt(k / m)


def zeta_mech():
    return UNITS["N_s_per_m"] - 0.5 * (UNITS["kg"] + UNITS["N_per_m"])   # c / (2 sqrt(m k))


def checks():
    inv_s = -UNITS["s"]
    return dict(omega0_elec_is_1_per_s=bool(np.allclose(omega0_elec(), inv_s)),
                omega0_mech_is_1_per_s=bool(np.allclose(omega0_mech(), inv_s)),
                zeta_elec_dimensionless=bool(np.allclose(zeta_elec(), 0)),
                zeta_mech_dimensionless=bool(np.allclose(zeta_mech(), 0)),
                gain_elec_C_per_V=bool(np.allclose(UNITS["F"], UNITS["C"] - UNITS["V"])),
                gain_mech_m_per_N=bool(np.allclose(-UNITS["N_per_m"], UNITS["m"] - UNITS["N"])))
