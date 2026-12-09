"""Complete-system energy from a power-meter trace.

E = sum over samples of V(t) * I(t) * dt over the preregistered observation window (start and end
aligned to the stimulus via sync pulses), after applying the meter calibration. Supply voltage is
the measured node-terminal voltage when the meter records it; otherwise the source set-point
corrected by the separately measured lead drop (docs/POWER_MEASUREMENT.md).

Allocation (secondary, never a substitute for the total): energy while each GPIO marker is high
(WAKE, RADIO, ADC), event-aligned average current profiles around DET edges, and the remainder.
Markers overlap, so allocations are reported as 'energy while marker X high', not as a partition.

CLI: python -m h01.energy trace.csv --t0 <s> --t1 <s> [--calib calib.json] [--v 3.0]
Trace CSV columns: t_s, current_A, optional voltage_V, optional bits (int, D0..D7).
"""
import argparse
import json

import numpy as np

MARKERS = dict(DET=0, WAKE=1, RADIO=2, ADC=3, CLOCK=4, SYNC=7)


def load_trace(path):
    d = np.genfromtxt(path, delimiter=",", names=True)
    t = d["t_s"]
    i = d["current_A"]
    v = d["voltage_V"] if "voltage_V" in d.dtype.names else None
    bits = d["bits"].astype(np.int64) if "bits" in d.dtype.names else None
    return t, i, v, bits


def load_ppk2_csv(path):
    """nRF Connect Power Profiler export: 'Timestamp(ms),Current(uA),D0-D7' (verify the header of
    your app version; adapt here if it differs)."""
    import csv
    t, i, bits = [], [], []
    with open(path) as f:
        r = csv.reader(f)
        head = next(r)
        has_d = len(head) > 2
        for row in r:
            t.append(float(row[0]) * 1e-3)
            i.append(float(row[1]) * 1e-6)
            if has_d:
                bits.append(int(row[2][::-1], 2) if set(row[2]) <= {"0", "1"} else int(row[2]))
    return np.array(t), np.array(i), None, (np.array(bits) if bits else None)


def apply_calibration(i, calib):
    """calib: {"gain": g, "offset_A": o, "ranges": optional [{lo, hi, gain, offset_A}]}"""
    if not calib:
        return i
    if calib.get("ranges"):
        out = i.copy()
        for r in calib["ranges"]:
            m = (i >= r["lo"]) & (i < r["hi"])
            out[m] = r["gain"] * i[m] + r["offset_A"]
        return out
    return calib.get("gain", 1.0) * i + calib.get("offset_A", 0.0)


def integrate(t, i, v, t0, t1):
    m = (t >= t0) & (t <= t1)
    tt, ii = t[m], i[m]
    vv = v[m] if v is not None else None
    p = ii * (vv if vv is not None else 1.0)
    e = float(np.trapezoid(p, tt))
    q = float(np.trapezoid(ii, tt))
    return e, q, float(tt[-1] - tt[0]) if len(tt) > 1 else 0.0


def summarize(t, i, v_meas, v_set, t0, t1, bits=None, calib=None, u_gain=0.0, u_offset_A=0.0):
    ic = apply_calibration(i, calib)
    v = v_meas if v_meas is not None else None
    e_v, q, T = integrate(t, ic, v, t0, t1)
    E = e_v if v is not None else q * v_set
    I_avg = q / T if T else float("nan")
    # calibration uncertainty (gain relative, offset absolute) propagated to energy
    vv = float(np.mean(v)) if v is not None else v_set
    u_E = float(np.hypot(u_gain * E, u_offset_A * T * vv))
    out = dict(window_s=T, charge_C=q, energy_J=E, mean_current_A=I_avg, mean_power_W=E / T if T else float("nan"),
               u_energy_J_calibration=u_E, supply_V=vv)
    if bits is not None:
        m = (t >= t0) & (t <= t1)
        tt, ii, bb = t[m], ic[m], bits[m]
        dt = np.gradient(tt)
        for name, b in MARKERS.items():
            hi = ((bb >> b) & 1).astype(bool)
            out[f"energy_while_{name}_high_J"] = float(np.sum(ii[hi] * dt[hi]) * vv)
            out[f"time_{name}_high_s"] = float(np.sum(dt[hi]))
        lo = ~(((bb >> MARKERS["WAKE"]) & 1).astype(bool) | ((bb >> MARKERS["RADIO"]) & 1).astype(bool)
               | ((bb >> MARKERS["ADC"]) & 1).astype(bool))
        out["energy_all_markers_low_J"] = float(np.sum(ii[lo] * dt[lo]) * vv)
        out["mean_current_all_markers_low_A"] = float(np.sum(ii[lo] * dt[lo]) / max(np.sum(dt[lo]), 1e-12))
    return out


def event_aligned_profile(t, i, edge_times, before_s=0.002, after_s=0.020, fs=None):
    """Average current around marker edges (e.g. DET or each ADC-sample wake) on a common grid."""
    fs = fs or 1.0 / np.median(np.diff(t))
    grid = np.arange(-before_s, after_s, 1.0 / fs)
    rows = [np.interp(e + grid, t, i) for e in edge_times if e - before_s >= t[0] and e + after_s <= t[-1]]
    if not rows:
        return grid, None, 0
    return grid, np.mean(rows, axis=0), len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--format", choices=["generic", "ppk2"], default="generic")
    ap.add_argument("--t0", type=float, required=True)
    ap.add_argument("--t1", type=float, required=True)
    ap.add_argument("--v", type=float, default=3.0, help="supply set-point if voltage not recorded")
    ap.add_argument("--calib", default=None)
    a = ap.parse_args(argv)
    t, i, v, bits = (load_ppk2_csv if a.format == "ppk2" else load_trace)(a.trace)
    cal = json.load(open(a.calib)) if a.calib else None
    s = summarize(t, i, v, a.v, a.t0, a.t1, bits, cal,
                  u_gain=(cal or {}).get("u_gain", 0.0), u_offset_A=(cal or {}).get("u_offset_A", 0.0))
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
