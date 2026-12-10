"""G1F audit (non-finite decision handling, Experiment D): reproduce only the PERIODIC initialization with the original
seeds and settings, now with the preregistered failure handling (raise -> bounded no-action fallback, counted).
The original D results are kept unchanged in results/D/d1.csv."""
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, load_json, nproc, read_csv, save_json, write_csv  # noqa: E402
from run_d import d1_world  # noqa: E402


def _job(a):
    cfg, kind, i, prm = a
    return d1_world(cfg, kind, i, prm, "eval", inits=["PERIODIC"], shadows=False)


def main():
    R = "g1f/results"
    cfg = load()
    sel = load_json(f"{R}/B/selected.json")
    with Pool(nproc()) as p:
        rows = [r for rr in p.map(_job, [(cfg, kind, i, sel[kind]) for kind in ("lin", "nl") for i in range(12)]) for r in rr]
    write_csv(f"{R}/D/d1_periodic_corrected.csv", rows)
    orig = {(r["kind"], int(r["world"]), int(r["k"])): r for r in read_csv(f"{R}/D/d1.csv") if r["init"] == "PERIODIC"}
    out = {}
    for kind in ("lin", "nl"):
        new = [r for r in rows if r["kind"] == kind]
        same = sum(1 for r in new if not r["failure"] and abs(r["regret"] - orig[(kind, int(r["world"]), int(r["k"]))]["regret"]) < 1e-12)
        fin = sum(1 for r in new if not r["failure"])
        o = [orig[(kind, int(r["world"]), int(r["k"]))] for r in new]
        out[kind] = dict(decisions=len(new), failures=int(sum(r["failure"] for r in new)),
                         finite_rows_identical=f"{same}/{fin}",
                         failure_worlds=sorted({int(r["world"]) for r in new if r["failure"]}),
                         regret_original=float(np.mean([r["regret"] for r in o])), regret_corrected=float(np.mean([r["regret"] for r in new])),
                         original_nonfinite_rows=int(sum(1 for r in o if not (r["fe"] == r["fe"]))))
    save_json(f"{R}/audit_periodic.json", out)
    print(out)


if __name__ == "__main__":
    main()
