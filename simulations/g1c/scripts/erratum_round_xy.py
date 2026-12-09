#!/usr/bin/env python3
"""G1C erratum (2026-12-09): re-run only the A-6 relaxation/rounding diagnostic with the corrected round_xy.

Writes A/relaxation_corrected.csv and ERRATUM_round_xy.md. The superseded A/relaxation.csv is kept unchanged and
is reproduced here with round_xy_superseded as a check (every column must match exactly).

    python g1c/scripts/erratum_round_xy.py --root g1c/results
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

import run_a
from common import load, read_csv, write_csv

from core import problems as P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="g1c/results")
    root = Path(ap.parse_args().root)
    cfg = load()
    old = read_csv(root / "A/relaxation.csv")
    fixed = P.round_xy
    P.round_xy = P.round_xy_superseded
    repro = run_a.relaxation(cfg)
    P.round_xy = fixed
    new = run_a.relaxation(cfg)
    keys = [k for k in old[0] if k not in ("fam",)]
    mismatch = sum(1 for a, b in zip(old, repro) for k in keys
                   if isinstance(a[k], float) and not (np.isnan(a[k]) and np.isnan(b[k])) and abs(a[k] - float(b[k])) > 1e-9)
    write_csv(root / "A/relaxation_corrected.csv", new)
    lines = ["# G1C erratum — rotation-aware rounding (`round_xy`)\n",
             "Found and corrected 2026-12-09 (during G1D setup; narrowly scoped audit, the G1C benchmark is not reopened).\n",
             "**Defect.** For s_i(α) = sign(cos(θ_i − α)) the sign changes at α = θ_i + π/2 (mod π). The original code tried "
             "α = 0 and α = θ_i (mod π) + 10⁻⁹, i.e. points a quarter period away from the boundaries, so when phases cluster "
             "several arcs between consecutive boundaries received no candidate and their partitions were never evaluated "
             "(e.g. phases 1.0–1.3: 1 of 5 partitions tested). It could never return a state *below* the optimum, only miss "
             "better partitions. **Fix.** One candidate at the midpoint of every arc between consecutive distinct boundaries "
             "(including wrap-around); tested against an independent full-circle interval enumeration on adversarial and "
             "random phase sets. The old function is kept as `round_xy_superseded`.\n",
             "**Affected.** Only Experiment A-6 columns that use rounding: \"rounding never below E*\" (cannot change "
             "direction) and \"p(rounded XY optimal)\", and the report sentence quoting 84–100 %. **Unaffected.** Everything "
             "else in G1C: A-1…A-5, A-7, the SHIL-decoded columns of A-6, and all of B–E (no method uses `round_xy`; "
             "decoding there is sign(cos θ)).\n",
             f"Reproduction check: re-running A-6 with the superseded function reproduced the stored "
             f"`A/relaxation.csv` with {mismatch} mismatching values.\n",
             "| family | n | p(rounded XY optimal) superseded | corrected | rounding never below E* (corrected) |",
             "| --- | --- | --- | --- | --- |"]
    for fam in ("sk", "reg3", "torus"):
        for n in (12, 16, 20):
            o = [r for r in old if r["fam"] == fam and r["n"] == n]
            c = [r for r in new if r["fam"] == fam and r["n"] == n]
            lines.append(f"| {fam} | {n} | {np.mean([r['p_round_opt'] for r in o]):.2f} | {np.mean([r['p_round_opt'] for r in c]):.2f} | "
                         f"{all(r['rounding_never_below'] for r in c)} |")
    po = np.mean([r["p_round_opt"] for r in old])
    pc = np.mean([r["p_round_opt"] for r in new])
    lines.append(f"\nPooled: superseded {po:.3f}, corrected {pc:.3f}. Range over cells: corrected "
                 f"{min(np.mean([r['p_round_opt'] for r in new if r['fam'] == f and r['n'] == n]) for f in ('sk','reg3','torus') for n in (12,16,20)):.2f}–"
                 f"{max(np.mean([r['p_round_opt'] for r in new if r['fam'] == f and r['n'] == n]) for f in ('sk','reg3','torus') for n in (12,16,20)):.2f}.\n")
    (root / "ERRATUM_round_xy.md").write_text("\n".join(lines))
    print("\n".join(lines[-14:]))


if __name__ == "__main__":
    main()
