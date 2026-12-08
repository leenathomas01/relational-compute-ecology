"""H01 stimulus schedules and deterministic synthesis.

Generates seeded schedules for each preregistered condition, writes them as JSON (the ground
truth), as a ground-truth CSV, and as the C header compiled into the fixture firmware. The
waveform the fixture commands is a deterministic function of (schedule, seed): `synthesize`
calls the firmware's own C code via ctypes; `synthesize_py` is an independent pure-Python
implementation of the same integer arithmetic used to cross-check it (tests).

CLI:
  python -m h01.stimulus make --condition base --seed 1001 --out run_dir/
  python -m h01.stimulus header --schedule run_dir/schedule.json [--calibration cal.json] \
         --out ../firmware/fixture/src/schedule_gen.h
"""
import argparse
import ctypes
import json
import math
import zlib
from pathlib import Path

import numpy as np

TICK_HZ = 4000
CLASSES = {"strong": 1, "nominal": 2, "weak": 3, "slow": 4, "very_slow": 5, "nuisance": 6,
           "burst_member": 7}
CLASS_NAMES = {v: k for k, v in CLASSES.items()}

# Event shapes (amplitude in microvolts at S; times in seconds). Design values from
# docs/STIMULUS_AND_GROUND_TRUTH.md; σ_S = 20 mV at base noise.
SHAPES = {
    "strong":    dict(amp=200_000, rise=0.005, hold=(0.10, 0.40), fall=0.005),
    "nominal":   dict(amp=100_000, rise=0.005, hold=(0.10, 0.40), fall=0.005),
    "weak":      dict(amp=50_000,  rise=0.005, hold=(0.10, 0.40), fall=0.005),
    "slow":      dict(amp=100_000, rise=2.0,   hold=(2.0, 2.0),   fall=0.5),
    "very_slow": dict(amp=100_000, rise=10.0,  hold=(4.0, 4.0),   fall=2.0),
    "nuisance":  dict(amp=200_000, rise=0.001, hold=(0.003, 0.003), fall=0.001),
    "burst_member": dict(amp=100_000, rise=0.005, hold=(0.10, 0.20), fall=0.005),
}

# Conditions: per-hour counts by class, bursts per hour (4 members each), noise σ at S (µV),
# noise bursts per hour, baseline drift, duration. Base-noise σ is fixed in µV (G1A: fixed-amplitude
# events, thresholds tuned at base and reused under shift).
CONDITIONS = {
    "base":      dict(rates=dict(strong=10, nominal=15, weak=10, slow=6, very_slow=4, nuisance=15),
                      bursts=2, sigma=20_000, noise_bursts=0, drift=False, hours=1.0),
    "noise_x2":  dict(rates=dict(strong=10, nominal=15, weak=10, slow=6, very_slow=4, nuisance=15),
                      bursts=2, sigma=40_000, noise_bursts=0, drift=False, hours=1.0),
    "noise_bursts": dict(rates=dict(strong=10, nominal=15, weak=10, slow=6, very_slow=4, nuisance=15),
                      bursts=2, sigma=20_000, noise_bursts=20, drift=False, hours=1.0),
    "drift":     dict(rates=dict(strong=10, nominal=15, weak=10, slow=6, very_slow=4, nuisance=15),
                      bursts=2, sigma=20_000, noise_bursts=0, drift=True, hours=1.0),
    "rare":      dict(rates=dict(strong=2, nominal=2, nuisance=4), bursts=0, sigma=20_000,
                      noise_bursts=0, drift=False, hours=4.0),
    "idle":      dict(rates=dict(), bursts=0, sigma=20_000, noise_bursts=0, drift=False, hours=1.0),
}
PRECURSOR_P = 0.5            # fraction of strong/nominal events with a precursor
PRECURSOR_AMP = 20_000       # 1 σ at base noise
PRECURSOR_LEAD = (2.0, 6.0)
GAP_S = 3.0                  # minimum quiet time between events (after end, before next precursor)
BURST_GAP = (0.8, 1.2)
BASELINE_UV = 500_000


def noise_white_gain(f_pole=105.0, fs=TICK_HZ):
    """σ_S / σ_white for white noise per tick through two identical first-order poles.
    ENBW of two cascaded identical poles = (π/4) f_pole. Replaced by the calibrated value."""
    enbw = math.pi / 4 * f_pole
    return math.sqrt(enbw / (fs / 2))


def make_schedule(condition, seed, noise_gain=None):
    c = CONDITIONS[condition]
    rng = np.random.default_rng(seed)
    dur = c["hours"] * 3600
    gain = noise_gain if noise_gain else noise_white_gain()
    kinds = []
    for k, r in c["rates"].items():
        kinds += [k] * int(round(r * c["hours"]))
    kinds += ["burst"] * int(round(c["bursts"] * c["hours"]))
    rng.shuffle(kinds)
    events = []
    t = 20.0
    n_slots = max(1, len(kinds))
    mean_gap = max(GAP_S, (dur - 60.0) / n_slots - 3.0)
    eid = 0
    burst_id = 0
    for k in kinds:
        lead = 0.0
        pre = 0
        if k in ("strong", "nominal") and rng.random() < PRECURSOR_P:
            lead = rng.uniform(*PRECURSOR_LEAD)
            pre = PRECURSOR_AMP
        t += GAP_S + lead + rng.exponential(max(0.1, mean_gap - GAP_S))
        members = [k] if k != "burst" else ["burst_member"] * 4
        if k == "burst":
            burst_id += 1
        for j, m in enumerate(members):
            sh = SHAPES[m]
            hold = rng.uniform(*sh["hold"])
            eid += 1
            ev = dict(event_id=eid, cls=m, onset_s=round(t, 6), amp_uv=sh["amp"],
                      rise_s=sh["rise"], hold_s=round(hold, 6), fall_s=sh["fall"],
                      pre_amp_uv=pre if j == 0 else 0, pre_s=round(lead, 6) if j == 0 else 0.0,
                      burst_id=burst_id if k == "burst" else 0)
            events.append(ev)
            t += sh["rise"] + hold + sh["fall"]
            if k == "burst" and j < 3:
                t += rng.uniform(*BURST_GAP)
        if t > dur - 30:
            break
    events = [e for e in events if e["onset_s"] + e["rise_s"] + e["hold_s"] + e["fall_s"] < dur - 10]
    # noise segments
    noise = [dict(start_s=0.0, sigma_uv=c["sigma"])]
    if c["noise_bursts"]:
        tt = 30.0
        segs = []
        while True:
            tt += rng.exponential(3600 / c["noise_bursts"])
            if tt > dur - 30:
                break
            L = rng.uniform(2, 10)
            segs += [dict(start_s=round(tt, 4), sigma_uv=3 * c["sigma"]),
                     dict(start_s=round(tt + L, 4), sigma_uv=c["sigma"])]
            tt += L
        noise += segs
    # baseline breakpoints
    base = [dict(t_s=0.0, uv=BASELINE_UV)]
    if c["drift"]:
        tt, v = 0.0, BASELINE_UV
        while tt < dur - 60:
            tt += rng.uniform(300, 1200)
            v = int(np.clip(v + rng.choice([-1, 1]) * rng.uniform(20_000, 100_000), 400_000, 650_000))
            base.append(dict(t_s=round(min(tt, dur), 3), uv=v))
    sched = dict(format="h01-schedule-1", condition=condition, seed=int(seed), tick_hz=TICK_HZ,
                 duration_s=dur, sigma_S_uv=c["sigma"], noise_white_gain=gain,
                 events=events, noise=noise, base=base, deaf=[])
    sched["schedule_id"] = f"{condition}-{seed}-{schedule_crc(sched):08x}"
    return sched


def schedule_crc(s):
    core = {k: s[k] for k in ("condition", "seed", "tick_hz", "duration_s", "sigma_S_uv",
                              "events", "noise", "base", "deaf")}
    return zlib.crc32(json.dumps(core, sort_keys=True).encode()) & 0xFFFFFFFF


def add_deaf_windows(sched, per_hour, seed, length_s=(0.5, 5.0)):
    """Receiver loss injection: scheduled windows (fixture µs) during which packets are dropped."""
    rng = np.random.default_rng(seed + 7_000_000)
    t, out = 30.0, []
    while True:
        t += rng.exponential(3600 / per_hour)
        if t > sched["duration_s"] - 10:
            break
        L = rng.uniform(*length_s)
        out.append([round(t, 4), round(t + L, 4)])
        t += L
    sched["deaf"] = out
    sched["schedule_id"] = f"{sched['condition']}-{sched['seed']}-{schedule_crc(sched):08x}"
    return sched


def to_ticks(s):
    """Integer tick representation used by both C and Python synthesis."""
    T = s["tick_hz"]
    gain = s["noise_white_gain"]
    ev = []
    for e in s["events"]:
        ev.append(dict(onset=int(round(e["onset_s"] * T)), amp_uv=int(e["amp_uv"]),
                       rise=max(1, int(round(e["rise_s"] * T))), hold=int(round(e["hold_s"] * T)),
                       fall=max(1, int(round(e["fall_s"] * T))), pre_amp_uv=int(e["pre_amp_uv"]),
                       pre_ticks=int(round(e["pre_s"] * T)), event_id=int(e["event_id"]) & 0xFFFF,
                       cls=CLASSES[e["cls"]], burst_id=int(e["burst_id"]) & 0xFF))
    ns = [dict(start=int(round(n["start_s"] * T)), sigma_uv=int(round(n["sigma_uv"] / gain)))
          for n in s["noise"]]
    bp = [dict(t=int(round(b["t_s"] * T)), uv=int(b["uv"])) for b in s["base"]]
    return ev, ns, bp


# ---------------- pure-Python mirror of stim_synth.c ----------------
def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def _xorshift(x):
    x ^= (x << 13) & 0xFFFFFFFF
    x ^= x >> 17
    x ^= (x << 5) & 0xFFFFFFFF
    return x & 0xFFFFFFFF


def synthesize_py(s, n_ticks):
    ev, ns, bp = to_ticks(s)
    rng = s["seed"] & 0xFFFFFFFF or 0x9E3779B9
    out = np.empty(n_ticks, dtype=np.int64)
    i_ev = i_ns = i_bp = 0

    def lerp(a, b, num, den):
        return a + _tdiv((b - a) * num, den)

    for t in range(n_ticks):
        base = 0
        if bp:
            while i_bp + 1 < len(bp) and bp[i_bp + 1]["t"] <= t:
                i_bp += 1
            p = bp[i_bp]
            if t < p["t"] or i_bp + 1 >= len(bp):
                base = p["uv"]
            else:
                q = bp[i_bp + 1]
                base = lerp(p["uv"], q["uv"], t - p["t"], q["t"] - p["t"])
        while i_ev < len(ev):
            e = ev[i_ev]
            if t >= e["onset"] + e["rise"] + e["hold"] + e["fall"]:
                i_ev += 1
            else:
                break
        val = 0
        if i_ev < len(ev):
            e = ev[i_ev]
            if e["pre_amp_uv"] and t + e["pre_ticks"] >= e["onset"] and t < e["onset"]:
                val = e["pre_amp_uv"]
            elif t >= e["onset"]:
                k = t - e["onset"]
                if k < e["rise"]:
                    val = lerp(0, e["amp_uv"], k, e["rise"])
                else:
                    k -= e["rise"]
                    if k < e["hold"]:
                        val = e["amp_uv"]
                    else:
                        k -= e["hold"]
                        if k < e["fall"]:
                            val = lerp(e["amp_uv"], 0, k, e["fall"])
        while i_ns + 1 < len(ns) and ns[i_ns + 1]["start"] <= t:
            i_ns += 1
        sigma = ns[i_ns]["sigma_uv"] if ns and t >= ns[i_ns]["start"] else 0
        a = rng = _xorshift(rng)
        b = rng = _xorshift(rng)
        sm = (a & 0xFFFF) + (a >> 16) + (b & 0xFFFF) + (b >> 16) - 131070
        g = _tdiv(sm * 65536, 37837)
        out[t] = base + val + _tdiv(g * sigma, 65536)
    return out


# ---------------- C synthesis via the firmware's own code ----------------
def synthesize(s, n_ticks=None):
    from . import cbuild
    lib = cbuild.build()
    ev, ns, bp = to_ticks(s)
    EvA = cbuild.StimEvent * max(1, len(ev))
    NsA = cbuild.StimNoise * max(1, len(ns))
    BpA = cbuild.StimBase * max(1, len(bp))
    eva = EvA(*[cbuild.StimEvent(**e) for e in ev])
    nsa = NsA(*[cbuild.StimNoise(**n) for n in ns])
    bpa = BpA(*[cbuild.StimBase(**b) for b in bp])
    st = cbuild.Stim(ev=eva, n_ev=len(ev), ns=nsa, n_ns=len(ns), bp=bpa, n_bp=len(bp),
                     seed=s["seed"] & 0xFFFFFFFF)
    lib.stim_init(ctypes.byref(st))
    lib.stim_next.restype = ctypes.c_int32
    n = n_ticks if n_ticks is not None else int(s["duration_s"] * s["tick_hz"])
    out = np.empty(n, dtype=np.int32)
    nxt = lib.stim_next
    ref = ctypes.byref(st)
    for i in range(n):
        out[i] = nxt(ref)
    return out


def ground_truth_rows(s):
    rows = []
    for e in s["events"]:
        end = e["onset_s"] + e["rise_s"] + e["hold_s"] + e["fall_s"]
        rows.append(dict(event_id=e["event_id"], cls=e["cls"], must_detect=e["cls"] != "nuisance",
                         onset_s=e["onset_s"], end_s=round(end, 6), amp_uv=e["amp_uv"],
                         rise_s=e["rise_s"], hold_s=e["hold_s"], precursor_uv=e["pre_amp_uv"],
                         precursor_lead_s=e["pre_s"], burst_id=e["burst_id"]))
    return rows


def write_header(s, path, calibration=None):
    ev, ns, bp = to_ticks(s)
    cal = calibration or dict(uv=[0, 1_500_000], cmp=[0, 1000])
    L = ["/* GENERATED by tools/h01/stimulus.py — do not edit. */",
         f"/* schedule_id {s['schedule_id']} condition {s['condition']} seed {s['seed']} */",
         "#ifndef H01_SCHEDULE_GEN_H", "#define H01_SCHEDULE_GEN_H", '#include "stim_synth.h"',
         f"#define STIM_SEED {s['seed'] & 0xFFFFFFFF}u",
         f"#define SCHEDULE_CRC32 0x{schedule_crc(s):08x}u",
         f"#define STIM_N_EV {len(ev)}u",
         f"static const stim_event_t stim_events[{max(1, len(ev))}] = {{"]
    for e in ev or [dict(onset=0xFFFFFFF0, amp_uv=0, rise=1, hold=0, fall=1, pre_amp_uv=0,
                         pre_ticks=0, event_id=0, cls=0, burst_id=0)]:
        L.append(f"    {{ {e['onset']}u, {e['amp_uv']}, {e['rise']}u, {e['hold']}u, {e['fall']}u, "
                 f"{e['pre_amp_uv']}, {e['pre_ticks']}u, {e['event_id']}u, {e['cls']}u, {e['burst_id']}u }},")
    L += ["};", f"#define STIM_N_NS {len(ns)}u",
          f"static const stim_noise_seg_t stim_noise[{len(ns)}] = {{"]
    L += [f"    {{ {n['start']}u, {n['sigma_uv']} }}," for n in ns]
    L += ["};", f"#define STIM_N_BP {len(bp)}u", f"static const stim_base_pt_t stim_base[{len(bp)}] = {{"]
    L += [f"    {{ {b['t']}u, {b['uv']} }}," for b in bp]
    deaf = s.get("deaf", [])
    # deaf windows in fixture TIMER1 µs: stimulus tick 0 starts at START_AT_US (200 ms)
    L += ["};", f"#define N_DEAF {len(deaf)}u",
          f"static const uint32_t deaf_windows[{max(1, len(deaf))}][2] = {{"]
    L += [f"    {{ {int(200_000 + a * 1e6)}u, {int(200_000 + b * 1e6)}u }}," for a, b in deaf] or ["    { 0u, 0u },"]
    L += ["};", f"#define CAL_N {len(cal['uv'])}u",
          f"static const int32_t cal_uv[CAL_N] = {{ {', '.join(str(int(v)) for v in cal['uv'])} }};",
          f"static const uint16_t cal_cmp[CAL_N] = {{ {', '.join(str(int(v)) + 'u' for v in cal['cmp'])} }};",
          "#endif", ""]
    Path(path).write_text("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--condition", required=True, choices=sorted(CONDITIONS))
    m.add_argument("--seed", type=int, required=True)
    m.add_argument("--noise-gain", type=float, default=None, help="calibrated σ_S/σ_white")
    m.add_argument("--deaf-per-hour", type=float, default=0.0)
    m.add_argument("--out", required=True)
    h = sub.add_parser("header")
    h.add_argument("--schedule", required=True)
    h.add_argument("--calibration", default=None, help="JSON {uv: [...], cmp: [...]} from LED calibration")
    h.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "make":
        s = make_schedule(a.condition, a.seed, a.noise_gain)
        if a.deaf_per_hour:
            add_deaf_windows(s, a.deaf_per_hour, a.seed)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "schedule.json").write_text(json.dumps(s, indent=1))
        import csv
        rows = ground_truth_rows(s)
        with open(out / "ground_truth_events.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["event_id"])
            w.writeheader()
            w.writerows(rows)
        print(f"{s['schedule_id']}: {len(s['events'])} events, {s['duration_s'] / 3600:g} h")
    else:
        s = json.loads(Path(a.schedule).read_text())
        cal = json.loads(Path(a.calibration).read_text()) if a.calibration else None
        write_header(s, a.out, cal)
        print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
