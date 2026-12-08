#!/usr/bin/env python3
"""H01 complete-node average-current ESTIMATE from datasheet values and stated assumptions.

THIS IS NOT A MEASUREMENT AND NOT A RESULT. It exists to (1) make the expected magnitudes and
their dependence on unknown parameters explicit before any hardware is built, (2) identify which
characterization measurements matter most, and (3) give the preregistration a stated prior.

Inputs: parameters.toml (datasheet values with provenance + assumptions) and the behavioral
simulation outputs in ../simulation/results/behavioral_compare_delta3sigma.json (noise-driven
threshold crossings, persistence wakes, comparator-1 duty). Output: ESTIMATES.md.

Model: average current = static terms + sum over activities (rate x charge per activity).
Charges for CPU work = I_cpu x time. Shared terms (photodiode, op amp, MCU idle) are identical in
every arm. Development-kit board overhead is NOT included (unknown until measured, step K0).
"""
import json
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = tomllib.loads((HERE / "parameters.toml").read_text())
SIM = json.loads((HERE.parent / "simulation" / "results" /
                  "behavioral_compare_delta3sigma.json").read_text())
LEVELS = {"low": 0, "nominal": 1, "high": 2}


def g(section, key, lvl):
    return P[section][key]["v"][LEVELS[lvl]]


def sim_cond(sigma_mV):
    for c in SIM["conditions"]:
        if abs(c["sigma_mV"] - sigma_mV) < 1e-6:
            return c
    raise KeyError(sigma_mV)


def shared(l):
    return (g("shared", "photocurrent_uA", l) + g("shared", "opamp_LPV811_uA", l)
            + g("shared", "mcu_idle_rtc_uA", l))


def q_wake_uC(l):
    return g("cpu", "cpu_active_mA", l) * g("cpu", "wake_overhead_us", l) * 1e-3


def q_proc_uC(l, n):
    return g("cpu", "cpu_active_mA", l) * g("cpu", "per_sample_proc_us", l) * 1e-3 * n


def q_features_uC(l):
    return g("cpu", "cpu_active_mA", l) * g("cpu", "features_ms", l)


def q_sample_uC(l):
    return g("saadc", "q_per_sample_nC", l) * 1e-3


def q_capture_uC(l):
    n = P["design"]["capture_samples"]
    t_cap = n / 1024.0
    return n * q_sample_uC(l) + g("saadc", "dma_idle_uA", l) * t_cap + q_proc_uC(l, n)


def q_packet_uC(l):
    tx = g("radio", "tx_0dBm_mA", l) * g("radio", "tx_on_us", l) * 1e-3
    rx = g("radio", "rx_mA", l) * g("radio", "rx_on_us", l) * 1e-3
    return (1 + g("radio", "retries_mean", l)) * (tx + rx) + g("radio", "hfxo_start_uC", l)


def detections_per_s(rate_h, cond):
    a = cond["analog"]
    n_ev = cond["n_events"]
    dup_ratio = a["duplicates_per_h"] / n_ev           # repeat firings per event (sim, 92 ev/h)
    return (rate_h * (1 + dup_ratio) + a["fa_per_h"]) / 3600.0


def arm_currents(l, rate_h, sigma_mV, fs_B=256):
    """Return dict arm -> (total_uA, breakdown dict) for level l."""
    c = sim_cond(sigma_mV)
    det = detections_per_s(rate_h, c)
    fs_key = str(fs_B)
    cross = c["digital"][fs_key]["raw_threshold_crossings_per_h"] / 3600.0
    cross_A = c["digital"]["1024"]["raw_threshold_crossings_per_h"] / 3600.0
    S = shared(l)
    out = {}
    # ---- A: 1024 Hz, every sample processed by the CPU in blocks of 32 ----
    fsA = P["design"]["fs_A_Hz"]
    bA = P["design"]["block_A"]
    out["A (1024 Hz, CPU per block)"] = {
        "shared": S,
        "sampling": fsA * q_sample_uC(l),
        "dma_idle": g("saadc", "dma_idle_uA", l),
        "cpu_blocks": (fsA / bA) * (q_wake_uC(l) + q_proc_uC(l, bA)),
        "detections": det * q_features_uC(l),
    }
    # ---- B-adc-lp: per-sample START/SAMPLE/STOP, buffer 1, LIMIT event wakes ----
    cand_n = P["design"]["candidate_ms"] * 1e-3 * fs_B
    out[f"B-adc-lp ({fs_B} Hz, no history)"] = {
        "shared": S,
        "sampling": fs_B * q_sample_uC(l),
        "baseline_wakes": P["design"]["baseline_update_Hz"] * q_wake_uC(l),
        "limit_wakes": cross * cand_n * (q_wake_uC(l) + q_proc_uC(l, 1)),
        "detections": det * (q_capture_uC(l) + q_features_uC(l)),
    }
    # ---- B-adc-ring: DMA ring (pre-trigger history), CPU per 256-sample block ----
    bR = P["design"]["block_ring"]
    out[f"B-adc-ring ({fs_B} Hz, digital history)"] = {
        "shared": S,
        "sampling": fs_B * q_sample_uC(l),
        "dma_idle": g("saadc", "dma_idle_uA", l),
        "cpu_blocks": (fs_B / bR) * (q_wake_uC(l) + q_proc_uC(l, bR)),
        "limit_wakes": cross * q_wake_uC(l),
        "detections": det * q_features_uC(l),
    }
    # ---- C: comparator + persistence front end ----
    a = c["analog"]
    vdd = P["vdd_V"]
    c_static = (2 * g("arm_c", "comparator_TLV3691_nA", l) + g("arm_c", "ladder_nA", l)
                + g("arm_c", "hbias_nA", l)) * 1e-3
    persist = a["comparator1_duty"] * vdd / g("arm_c", "persistence_R_Mohm", l)
    base_C = {"shared": S, "front_end_static": c_static, "persistence_charging": persist,
              "gpiote_port": g("shared", "gpiote_port_adder_uA", l)}
    out["C-none (no history)"] = dict(base_C, detections=det * (q_wake_uC(l) + q_capture_uC(l)
                                                                  + q_features_uC(l)))
    out["C-trace (analog trace)"] = dict(base_C, detections=det * (q_wake_uC(l) + q_capture_uC(l)
                                                                     + 2 * q_sample_uC(l) + q_features_uC(l)))
    out[f"C-ring ({fs_B} Hz digital history)"] = dict(
        base_C, sampling=fs_B * q_sample_uC(l), dma_idle=g("saadc", "dma_idle_uA", l),
        cpu_blocks=(fs_B / bR) * (q_wake_uC(l) + q_proc_uC(l, bR)),
        detections=det * (q_wake_uC(l) + q_features_uC(l)))
    return {k: (sum(v.values()), v) for k, v in out.items()}, det


def fmt(x):
    return f"{x:.2f}" if x < 100 else f"{x:.0f}"


def main():
    L = ["# H01 energy-budget ESTIMATE — datasheet values and assumptions, NOT measurements", "",
         "Generated by `energy_budget.py` from `parameters.toml` and the behavioral simulation",
         "(`../simulation/results/behavioral_compare_delta3sigma.json`). Average current at 3.00 V,",
         "complete node excluding development-kit board overhead (unknown until step K0) and",
         "excluding any radio unless stated. 'low/nominal/high' evaluate every parameter at its",
         "low, nominal or high value; they are not confidence intervals. Several parameters are",
         "pure assumptions (status column in `parameters.toml`); the most influential is the charge",
         "per isolated SAADC conversion, which no datasheet gives.", ""]
    for sigma in (20.0, 40.0):
        L += [f"## Noise σ = {sigma:.0f} mV at S, threshold Δ = 60 mV (fixed at base-noise tuning)", ""]
        for rate in (4, 60, 600):
            L += [f"### {rate} events/h", "",
                  "| arm | low (µA) | nominal (µA) | high (µA) | nominal: shared floor (µA) | nominal: largest non-shared term |",
                  "| --- | --- | --- | --- | --- | --- |"]
            res = {lv: arm_currents(lv, rate, sigma)[0] for lv in LEVELS}
            for arm in res["nominal"]:
                tot = {lv: res[lv][arm][0] for lv in LEVELS}
                br = res["nominal"][arm][1]
                big = max(((k, v) for k, v in br.items() if k != "shared"), key=lambda kv: kv[1])
                L.append(f"| {arm} | {fmt(tot['low'])} | {fmt(tot['nominal'])} | {fmt(tot['high'])} | "
                         f"{fmt(br['shared'])} | {big[0]} = {fmt(big[1])} |")
            L.append("")
    # B sample-rate sensitivity and break-even on q_per_sample (nominal elsewhere)
    L += ["## Sensitivity: where arm C stops being cheaper than the best digital arm", "",
          "Nominal parameters except the charge per SAADC conversion, 60 events/h, base noise.",
          "Positive margin = C-trace draws less than the cheaper of B-adc-lp and B-adc-ring.", "",
          "| q per SAADC conversion (nC) | B f_s (Hz) | B-adc-lp (µA) | B-adc-ring (µA) | C-trace (µA) | margin (µA) | margin as % of best B |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    orig = P["saadc"]["q_per_sample_nC"]["v"][:]
    for q in (1.0, 2.0, 5.0, 15.0, 40.0, 77.5):
        for fsB in (128, 256, 1024):
            P["saadc"]["q_per_sample_nC"]["v"] = [q, q, q]
            r, _ = arm_currents("nominal", 60, 20.0, fs_B=fsB)
            blp = r[f"B-adc-lp ({fsB} Hz, no history)"][0]
            brg = r[f"B-adc-ring ({fsB} Hz, digital history)"][0]
            ct = r["C-trace (analog trace)"][0]
            best = min(blp, brg)
            L.append(f"| {q:g} | {fsB} | {fmt(blp)} | {fmt(brg)} | {fmt(ct)} | {best - ct:+.2f} | "
                     f"{100 * (best - ct) / best:+.0f} % |")
    P["saadc"]["q_per_sample_nC"]["v"] = orig
    L += ["",
          "## How to read this", "",
          "* The shared floor (photodiode current, sensor buffer, MCU idle with RTC) is roughly 2.8 µA",
          "  nominal and is paid by every arm; any saving is bounded by what is left above it.",
          "* At nominal values arm C's front end (two comparators, two dividers, persistence charging,",
          "  ≈ 0.4 µA) is predicted to be cheaper than continuous SAADC sampling at ≥ 128 Hz. The",
          "  prediction reverses if an isolated SAADC conversion costs only a few nC and the digital arm",
          "  can run at 128 Hz without failing the quality gate (the behavioral simulation suggests it",
          "  cannot under doubled noise).",
          "* If EasyDMA keeps drawing current between samples when the buffer holds more than one sample",
          "  (`dma_idle_uA`, high scenario 400 µA), every arm that keeps a digital pre-trigger history",
          "  (A, B-adc-ring, C-ring) is dominated by that term. This is why a continuously maintained",
          "  digital buffer is a separately measured option, not a free default.",
          "* Under doubled noise the limit-event digital arm (B-adc-lp) is woken by tens of thousands of",
          "  raw threshold crossings per hour; its cost then depends on the per-wake overhead, another",
          "  assumption. Arm C's persistence stage absorbs those crossings at the cost of comparator-1",
          "  duty × VDD / R_P (≈ 0.08 µA at 5 % duty).",
          "* Radio is excluded above. One acknowledged event report is estimated at "
          f"{q_packet_uC('low'):.1f}–{q_packet_uC('high'):.1f} µC ({q_packet_uC('nominal'):.1f} nominal);"
          f" at 60 reports/h that is {60 * q_packet_uC('nominal') / 3600:.3f} µA nominal.",
          "* None of these numbers may be quoted as a property of the hardware. They are the prior the",
          "  preregistration states and the characterization steps K0–K6 replace with measurements.", ""]
    (HERE / "ESTIMATES.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
