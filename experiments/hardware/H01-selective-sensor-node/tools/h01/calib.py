"""Power-meter calibration from known loads (docs/POWER_MEASUREMENT.md, procedure M1-M3).

Static: precision resistors R_k (0.1 %) across the meter output at V_set; reference current
I_ref = V_terminal / R_k with V_terminal measured by a calibrated DMM at the load (Kelvin), or the
DMM in series as an ammeter. Each point is the meter's mean over >= 60 s. A gain/offset line is
fitted per meter range and globally; residuals and the fit uncertainty are reported.

Dynamic: a MOSFET switches a known resistor with a known on-time from a function generator; the
expected charge per pulse is V/R * t_on; the meter's integrated charge per pulse is compared.

CLI: python -m h01.calib static points.csv --out calib.json
     points.csv columns: range_label, i_ref_A, i_meter_A, u_ref_A
"""
import argparse
import csv
import json

import numpy as np


def fit(i_ref, i_meter, u_ref=None):
    """Least squares i_ref = g * i_meter + o. Returns dict with g, o and standard uncertainties."""
    x = np.asarray(i_meter, float)
    y = np.asarray(i_ref, float)
    w = None if u_ref is None else 1.0 / np.maximum(np.asarray(u_ref, float), 1e-15) ** 2
    A = np.vstack([x, np.ones_like(x)]).T
    if w is None:
        coef, res, *_ = np.linalg.lstsq(A, y, rcond=None)
        r = y - A @ coef
        dof = max(1, len(x) - 2)
        s2 = float(r @ r) / dof
        cov = s2 * np.linalg.inv(A.T @ A)
    else:
        W = np.diag(w)
        cov = np.linalg.inv(A.T @ W @ A)
        coef = cov @ A.T @ W @ y
        r = y - A @ coef
    g, o = coef
    return dict(gain=float(g), offset_A=float(o), u_gain=float(np.sqrt(cov[0, 0]) / abs(g)),
                u_offset_A=float(np.sqrt(cov[1, 1])),
                max_rel_residual=float(np.max(np.abs(r) / np.maximum(np.abs(y), 1e-15))),
                n=len(x))


def pulse_check(expected_C, measured_C):
    e = np.asarray(expected_C, float)
    m = np.asarray(measured_C, float)
    rel = (m - e) / e
    return dict(mean_rel_err=float(rel.mean()), max_abs_rel_err=float(np.abs(rel).max()), n=len(e))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("static")
    s.add_argument("points")
    s.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.points)))
    by = {}
    for r in rows:
        by.setdefault(r["range_label"], []).append(r)
    out = dict(global_fit=fit([float(r["i_ref_A"]) for r in rows], [float(r["i_meter_A"]) for r in rows],
                              [float(r["u_ref_A"]) for r in rows]), ranges=[])
    for lab, rs in by.items():
        if len(rs) >= 3:
            f = fit([float(r["i_ref_A"]) for r in rs], [float(r["i_meter_A"]) for r in rs],
                    [float(r["u_ref_A"]) for r in rs])
            im = [float(r["i_meter_A"]) for r in rs]
            out["ranges"].append(dict(label=lab, lo=min(im) * 0.5, hi=max(im) * 1.5, **f))
    out.update(gain=out["global_fit"]["gain"], offset_A=out["global_fit"]["offset_A"],
               u_gain=out["global_fit"]["u_gain"], u_offset_A=out["global_fit"]["u_offset_A"])
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out["global_fit"], indent=1))


if __name__ == "__main__":
    main()
