#!/usr/bin/env python3
"""Behavioral comparison of the analog (arm C) and digital (arms A/B) detector rules.

SIMULATION ONLY — idealized discrete-time models, synthetic Gaussian noise, no hardware.

Purpose (design check, not evidence about energy):
 1. Is the analog front end (AC-coupled comparator with hysteresis -> RC persistence ->
    persistence comparator) the same decision rule as the digital detector specified for
    arms A and B (EWMA baseline, threshold with hysteresis, first-order persistence filter of
    the above-threshold indicator, fire at 0.632)? Measured as per-event agreement and latency.
 2. How often would an event-driven digital arm that wakes the CPU on every raw threshold
    crossing (B-adc-lp) be woken by noise, compared with the analog front end that wakes only
    on persistence? This crossing rate is an input to the energy estimate.

Usage: python3 behavioral_compare.py [--minutes 20] [--seed 7]
Writes results/behavioral_compare.md and results/behavioral_compare.json.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.signal import lfilter, bilinear

try:
    from numba import njit
except ImportError:  # pure-Python fallback (slow but identical)
    def njit(*a, **k):
        def deco(f):
            return f
        return deco if not (a and callable(a[0])) else a[0]

HERE = Path(__file__).resolve().parent
FA = 4096.0          # analog simulation rate (Hz)
F_POLE = 105.0       # each of the two sensor-chain poles (Hz) -> ~67 Hz -3 dB (ngspice)
TAU_B = 10.0         # baseline / AC-coupling time constant (s)
TAU_P = 0.020        # persistence time constant (s)
HYST = 0.017         # comparator hysteresis half-width (V)
VDD = 3.0
P_TRIP = 0.632       # persistence trip as fraction of VDD
P_HYST = HYST / VDD  # comparator-2 hysteresis as fraction of VDD
REFRACT = 0.300      # refractory after a detection (s)
LSB = 1.2 / 4096     # SAADC gain 1/2, internal 0.6 V ref, 12 bit -> 0.29 mV

EVENT_TYPES = {
    # name: (amplitude V, rise s, hold s, fall s, rate per hour)
    "strong":   (0.200, 0.005, 0.20, 0.005, 20),
    "nominal":  (0.100, 0.005, 0.20, 0.005, 20),
    "weak":     (0.050, 0.005, 0.20, 0.005, 20),
    "slow":     (0.100, 2.000, 2.00, 0.500, 6),
    "nuisance": (0.200, 0.001, 0.005, 0.001, 30),
}


def two_pole_lowpass(x, fs, f0):
    b, a = bilinear([1.0], [1.0 / (2 * np.pi * f0), 1.0], fs)
    return lfilter(b, a, lfilter(b, a, x))


def make_signal(minutes, sigma, seed):
    rng = np.random.default_rng(seed)
    n = int(minutes * 60 * FA)
    t = np.arange(n) / FA
    noise = two_pole_lowpass(rng.standard_normal(n), FA, F_POLE)
    noise *= sigma / noise[int(FA):].std()
    clean = np.zeros(n)
    events = []
    t_next = 5.0
    names = list(EVENT_TYPES)
    rates = np.array([EVENT_TYPES[k][4] for k in names], float)
    while True:
        t_next += rng.exponential(3600.0 / rates.sum()) + 1.5
        if t_next > t[-1] - 10:
            break
        k = names[rng.choice(len(names), p=rates / rates.sum())]
        amp, rise, hold, fall, _ = EVENT_TYPES[k]
        i0 = int(t_next * FA)
        shape = np.concatenate([np.linspace(0, 1, max(1, int(rise * FA))),
                                np.ones(int(hold * FA)),
                                np.linspace(1, 0, max(1, int(fall * FA)))])
        i1 = min(n, i0 + len(shape))
        clean[i0:i1] += amp * shape[: i1 - i0]
        events.append((k, t_next, t_next + rise + hold + fall))
        t_next += rise + hold + fall
    s_clean = two_pole_lowpass(clean, FA, F_POLE)
    return t, 0.5 + s_clean + noise, events


@njit(cache=True)
def analog_detector(s, fa, tau_b, delta, hyst, tau_p, p_trip, p_hyst, refract):
    n = s.shape[0]
    dt = 1.0 / fa
    a_hp = np.exp(-dt / tau_b)
    a_p = np.exp(-dt / tau_p)
    h = 0.0          # high-passed signal (H - VMID)
    prev = s[0]
    c1 = 0           # comparator-1 state
    p = 0.0          # persistence node, fraction of VDD
    c2 = 0
    last_fire = -1e9
    fires = []
    c1_rises = 0
    c1_high = 0
    for i in range(1, n):
        h = a_hp * (h + s[i] - prev)
        prev = s[i]
        if c1 == 0 and h > delta + hyst:
            c1 = 1
            c1_rises += 1
        elif c1 == 1 and h < delta - hyst:
            c1 = 0
        c1_high += c1
        p = c1 + (p - c1) * a_p
        if c2 == 0 and p > p_trip + p_hyst:
            c2 = 1
            t = i * dt
            if t - last_fire >= refract:
                fires.append(t)
                last_fire = t
        elif c2 == 1 and p < p_trip - p_hyst:
            c2 = 0
    return np.array(fires), c1_rises, c1_high / n


@njit(cache=True)
def digital_detector(x, fs, tau_b, delta, hyst, tau_p, p_trip, p_hyst, refract):
    """Same rule on samples: EWMA baseline (equivalent first-order high-pass), threshold with
    hysteresis, persistence EWMA of the indicator, fire at p_trip. Returns fire times and the
    number of raw threshold crossings (the wakes a limit-event design would take)."""
    n = x.shape[0]
    a_b = np.exp(-1.0 / (fs * tau_b))
    a_p = np.exp(-1.0 / (fs * tau_p))
    base = x[0]
    c1 = 0
    p = 0.0
    c2 = 0
    last_fire = -1e9
    fires = []
    crossings = 0
    for i in range(1, n):
        base = a_b * base + (1.0 - a_b) * x[i - 1]
        d = x[i] - base
        if c1 == 0 and d > delta + hyst:
            c1 = 1
            crossings += 1
        elif c1 == 1 and d < delta - hyst:
            c1 = 0
        p = c1 + (p - c1) * a_p
        if c2 == 0 and p > p_trip + p_hyst:
            c2 = 1
            t = i / fs
            if t - last_fire >= refract:
                fires.append(t)
                last_fire = t
        elif c2 == 1 and p < p_trip - p_hyst:
            c2 = 0
    return np.array(fires), crossings


def match(events, fires, minutes, early=0.0, window=1.0):
    """Event detected if a fire falls in [onset - early, end + window]. Further fires inside the
    same window are duplicates (reported, not false alarms). Fires outside every event window
    are false alarms."""
    in_any = np.zeros(len(fires), bool)
    out = []
    dup = 0
    for k, t0, t1 in events:
        idx = np.flatnonzero((fires >= t0 - early) & (fires <= t1 + window))
        in_any[idx] = True
        if len(idx):
            out.append((k, True, fires[idx[0]] - t0))
            dup += len(idx) - 1
        else:
            out.append((k, False, np.nan))
    fa_h = (~in_any).sum() / (minutes / 60)
    return out, fa_h, dup / (minutes / 60)


def summarize(res, events):
    by = {}
    for k in EVENT_TYPES:
        r = [x for x in res if x[0] == k]
        if not r:
            continue
        det = np.array([x[1] for x in r])
        lat = np.array([x[2] for x in r if x[1]])
        by[k] = dict(n=len(r), recall=float(det.mean()),
                     median_latency_ms=float(np.median(lat) * 1e3) if len(lat) else None)
    return by


def run(minutes, seed, delta_sigma=3.0):
    out = {"note": "SIMULATION ONLY: idealized discrete-time behavioral models; synthetic noise",
           "minutes": minutes, "seed": seed, "delta_sigma": delta_sigma, "conditions": []}
    for sigma in (0.020, 0.040):
        t, s, events = make_signal(minutes, sigma, seed)
        delta = delta_sigma * 0.020   # fixed in volts at the base-noise setting, as in G1A
        fa_fires, c1_rises, c1_duty = analog_detector(s, FA, TAU_B, delta, HYST, TAU_P, P_TRIP, P_HYST, REFRACT)
        a_res, a_fa, a_dup = match(events, fa_fires, minutes)
        cond = {"sigma_mV": sigma * 1e3, "delta_mV": delta * 1e3, "n_events": len(events),
                "analog": {"by_class": summarize(a_res, events), "fa_per_h": a_fa, "duplicates_per_h": a_dup,
                           "wakes_per_h": len(fa_fires) / (minutes / 60),
                           "raw_comparator1_rises_per_h": c1_rises / (minutes / 60),
                           "comparator1_duty": float(c1_duty)},
                "digital": {}}
        for fs in (1024, 512, 256, 128):
            step = int(round(FA / fs))
            x = np.round(s[::step] / LSB) * LSB
            d_fires, crossings = digital_detector(x, FA / step, TAU_B, delta, HYST, TAU_P,
                                                  P_TRIP, P_HYST, REFRACT)
            d_res, d_fa, d_dup = match(events, d_fires, minutes)
            agree = np.mean([a[1] == d[1] for a, d in zip(a_res, d_res)])
            dl = [d[2] - a[2] for a, d in zip(a_res, d_res) if a[1] and d[1]]
            cond["digital"][str(fs)] = {
                "by_class": summarize(d_res, events), "fa_per_h": d_fa, "duplicates_per_h": d_dup,
                "event_decision_agreement_with_analog": float(agree),
                "median_latency_minus_analog_ms": float(np.median(dl) * 1e3) if dl else None,
                "raw_threshold_crossings_per_h": crossings / (minutes / 60)}
        out["conditions"].append(cond)
    return out


def write_md(out, path):
    L = ["# Analog vs digital detector rule — behavioral SIMULATION ONLY", "",
         "Generated by `behavioral_compare.py`. Idealized discrete-time models of the arm-C front end",
         "(analog, simulated at 4096 Hz) and of the digital rule specified for arms A/B (sampled at",
         "f_s with 12-bit quantization over a 1.2 V range). Synthetic Gaussian noise shaped by the",
         "two-pole sensor filter; events per `EVENT_TYPES`. No comparator offset, no component",
         "tolerance (see `tolerance.md`), no hardware. This checks that the rules are matched and",
         "estimates noise-driven wake rates; it is not evidence about energy or hardware.",
         f"Duration {out['minutes']} min per condition, seed {out['seed']}.", ""]
    for c in out["conditions"]:
        L += [f"## σ = {c['sigma_mV']:.0f} mV, threshold Δ = {c['delta_mV']:.0f} mV "
              f"({c['n_events']} events)", "",
              "| detector | strong | nominal | weak | slow | nuisance (lower is better) | FA/h | duplicate fires/h | wakes or raw crossings /h | agreement with analog | Δ median latency (ms) |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        def row(name, d, wakes, agree="—", dl="—"):
            bc = d["by_class"]
            g = lambda k: f"{bc[k]['recall']:.2f}" if k in bc else "—"
            return (f"| {name} | {g('strong')} | {g('nominal')} | {g('weak')} | {g('slow')} | "
                    f"{g('nuisance')} | {d['fa_per_h']:.1f} | {d['duplicates_per_h']:.1f} | {wakes:.0f} | {agree} | {dl} |")
        a = c["analog"]
        L.append(row("analog (C): persistence wakes", a, a["wakes_per_h"]))
        L.append(row("analog (C): comparator-1 rises (not wakes)", a, a["raw_comparator1_rises_per_h"]))
        for fs, d in c["digital"].items():
            dl = d["median_latency_minus_analog_ms"]
            L.append(row(f"digital f_s = {fs} Hz (raw crossings)", d, d["raw_threshold_crossings_per_h"],
                         f"{d['event_decision_agreement_with_analog']:.3f}",
                         "—" if dl is None else f"{dl:+.1f}"))
        L.append("")
    L += ["Reading guide: 'raw crossings' is the number of times the un-persisted threshold is",
          "crossed upward; a digital design that wakes its CPU on every SAADC limit event (B-adc-lp)",
          "would wake about this often, whereas the analog front end wakes the MCU only when the",
          "persistence comparator fires. Recall of the 'nuisance' class is a failure (it should be",
          "rejected). Thresholds are fixed in volts at the base-noise tuning, so the σ = 40 mV block",
          "shows the deployment-shift behaviour G1A reported (gates opening under noise).", ""]
    path.write_text("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=20)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--delta-sigma", type=float, nargs="+", default=[3.0, 4.0, 5.0],
                    help="thresholds in units of the base-noise sigma (20 mV)")
    args = ap.parse_args()
    (HERE / "results").mkdir(exist_ok=True)
    for ds in args.delta_sigma:
        out = run(args.minutes, args.seed, ds)
        tag = f"delta{ds:g}sigma"
        (HERE / "results" / f"behavioral_compare_{tag}.json").write_text(json.dumps(out, indent=1))
        write_md(out, HERE / "results" / f"behavioral_compare_{tag}.md")
        print((HERE / "results" / f"behavioral_compare_{tag}.md").read_text())
