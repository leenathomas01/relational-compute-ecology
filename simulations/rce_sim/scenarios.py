"""Exogenous signal generation: disturbance, cues, actuator schedules, noise.

All signals are generated on the control sample grid t_k = k*Ts and are held
constant over [t_k, t_{k+1}) (zero-order hold). The integration step therefore
never changes the exogenous inputs, which is what makes the integration-step
convergence check meaningful.
"""

from __future__ import annotations

import numpy as np

from .seeds import component_rng

STAGES = [
    "1_stationary",
    "2_shift",
    "3_cue",
    "3_cue_shuffled",
    "3_no_cue",
    "4_polarity",
    "4_gain_up",
    "4_gain_down",
    "4_delay",
    "5_disconnect",
    "6_misleading_cue",
    "7_train",
    "7a_additive",
    "7b_interaction",
]

SWITCH_STAGES = {"2_shift", "4_polarity", "4_gain_up", "4_gain_down", "4_delay", "5_disconnect", "6_misleading_cue"}
CUE1_STAGES = {"3_cue", "3_cue_shuffled", "3_no_cue", "5_disconnect", "6_misleading_cue"}
STAGE7 = {"7_train", "7a_additive", "7b_interaction"}


def raised_cosine(t: np.ndarray, onset: float, width: float) -> np.ndarray:
    """Unit-amplitude raised-cosine pulse on [onset, onset + width)."""
    s = (t - onset) / width
    out = 0.5 * (1.0 - np.cos(2.0 * np.pi * s))
    out[(s < 0) | (s >= 1)] = 0.0
    return out


def _event_times(rng: np.random.Generator, ev: dict, T: float) -> np.ndarray:
    last_ok = T - ev["end_margin"] - max(ev["cue2_lead"] + ev["cue2_width"], ev["cue_lead"] + ev["spike_width"])
    times = []
    t = ev["start"]
    while True:
        t += ev["min_gap"] + rng.exponential(1.0 / ev["rate"])
        if t > last_ok:
            break
        times.append(t)
    return np.array(times)


def make_episode(stage: str, cfg: dict, split: str, idx: int) -> dict:
    if stage not in STAGES:
        raise ValueError(f"unknown stage {stage}")
    Ts = cfg["time"]["Ts"]
    T = cfg["time"]["duration"]
    K = int(round(T / Ts))
    t = np.arange(K) * Ts
    bs = cfg["meta"]["base_seed"]
    dist = cfg["disturbance"]
    ev = cfg["events"]
    pl = cfg["plant"]
    sw = cfg["actuator_switch"]

    # ---- base disturbance (identical across stages for a given split/idx)
    rb = component_rng(bs, split, idx, "base")
    offset = rb.uniform(-dist["offset_max"], dist["offset_max"])
    n = int(dist["n_sines"])
    freqs = rb.uniform(*dist["sine_freq"], size=n)
    amps = rb.uniform(*dist["sine_amp"], size=n)
    phases = rb.uniform(0, 2 * np.pi, size=n)
    xi = rb.standard_normal(K)
    rho = np.exp(-Ts / dist["ou_tau"])
    ou = np.empty(K)
    ou[0] = dist["ou_std"] * xi[0]
    q = dist["ou_std"] * np.sqrt(1 - rho**2)
    for k in range(1, K):  # exact OU discretization
        ou[k] = rho * ou[k - 1] + q * xi[k]

    rs = component_rng(bs, split, idx, "switch")
    t_sw = rs.uniform(*dist["switch_window"]) * T
    f_fac = rs.uniform(*dist["shift_freq_factor"])
    a_fac = rs.uniform(*dist["shift_amp_factor"])
    after = t >= t_sw
    f_t = np.repeat(freqs[None, :], K, axis=0)
    a_t = np.repeat(amps[None, :], K, axis=0)
    if stage == "2_shift":
        f_t[after] *= f_fac
        a_t[after] *= a_fac
    # phase continuity: phi_k = phi_0 + 2*pi*sum_{j<k} f_j*Ts
    ph = phases[None, :] + 2 * np.pi * np.vstack([np.zeros((1, n)), np.cumsum(f_t * Ts, axis=0)[:-1]])
    d = offset + np.sum(a_t * np.sin(ph), axis=1) + ou

    # ---- cued events
    re = component_rng(bs, split, idx, "events")
    tc = _event_times(re, ev, T)
    A1 = re.uniform(*ev["spike_amp"], size=len(tc))
    A2 = re.uniform(*ev["cue2_amp"], size=len(tc))
    rt = component_rng(bs, split, idx, "event_types")
    U = rt.uniform(size=len(tc))
    cue = np.zeros((K, 2))
    pulses1, pulses2, cue1_times, cue2_times, types = [], [], [], [], []

    def add_cue(ch: int, t0: float) -> None:
        cue[(t >= t0) & (t < t0 + ev["cue_width"]), ch] += 1.0

    if stage in CUE1_STAGES:
        for i, t0 in enumerate(tc):
            onset = t0 + ev["cue_lead"]
            pulse_on = not (stage == "6_misleading_cue" and onset >= t_sw)
            if pulse_on:
                d += A1[i] * raised_cosine(t, onset, ev["spike_width"])
                pulses1.append(onset)
            if stage != "3_no_cue" and stage != "3_cue_shuffled":
                add_cue(0, t0)
                cue1_times.append(t0)
            types.append("1")
        if stage == "3_cue_shuffled":
            rsh = component_rng(bs, split, idx, "shuffle")
            for t0 in np.sort(rsh.uniform(ev["start"], T - ev["end_margin"], size=len(tc))):
                add_cue(0, t0)
                cue1_times.append(t0)
    elif stage in STAGE7:
        for i, t0 in enumerate(tc):
            if stage == "7_train":
                typ = "1" if U[i] < 0.5 else "2"
            else:
                jf = ev["joint_fraction_eval"]
                typ = "joint" if U[i] < jf else ("1" if U[i] < jf + (1 - jf) / 2 else "2")
            types.append(typ)
            s1 = raised_cosine(t, t0 + ev["cue_lead"], ev["spike_width"])
            s2 = raised_cosine(t, t0 + ev["cue2_lead"], ev["cue2_width"])
            if typ in ("1", "joint"):
                d += A1[i] * s1
                add_cue(0, t0)
                cue1_times.append(t0)
                pulses1.append(t0 + ev["cue_lead"])
            if typ in ("2", "joint"):
                d -= A2[i] * s2
                add_cue(1, t0)
                cue2_times.append(t0)
                pulses2.append(t0 + ev["cue2_lead"])
            if typ == "joint" and stage == "7b_interaction":
                # joint term proportional to the product of the two normalized pulses;
                # it exists only when both cue-triggered pulses overlap.
                d += ev["joint_amp"] * s1 * s2

    rcn = component_rng(bs, split, idx, "cue_noise")
    cue = cue + ev["cue_noise_std"] * rcn.standard_normal((K, 2))

    # ---- actuator schedule
    g = np.full(K, float(pl["g_nominal"]))
    D = np.full(K, int(pl["delay_samples"]), dtype=int)
    if stage == "4_polarity":
        g[after] *= sw["polarity_gain"]
    elif stage == "4_gain_up":
        g[after] *= sw["gain_up"]
    elif stage == "4_gain_down":
        g[after] *= sw["gain_down"]
    elif stage == "4_delay":
        D[after] += int(sw["delay_extra_samples"])
    disconnect = np.zeros(K, dtype=bool)
    if stage == "5_disconnect":
        disconnect[after] = True

    obs_noise = pl["obs_noise_std"] * component_rng(bs, split, idx, "obs_noise").standard_normal(K)
    prbs = component_rng(bs, split, idx, "dither").choice([-1.0, 1.0], size=K)

    return {
        "stage": stage,
        "split": split,
        "idx": int(idx),
        "t": t,
        "d": d,
        "cue": cue,
        "g": g,
        "D": D,
        "ref": np.full(K, float(pl["reference"])),
        "obs_noise": obs_noise,
        "prbs": prbs,
        "disconnect": disconnect,
        "events": {
            "t_switch": float(t_sw) if stage in SWITCH_STAGES else None,
            "pulses1": pulses1,
            "pulses2": pulses2,
            "cue1_times": cue1_times,
            "cue2_times": cue2_times,
            "types": types,
            "expected_pulse_after_cue": [c + ev["cue_lead"] for c in cue1_times],
        },
    }


ARRAY_KEYS = ("d", "cue", "g", "D", "ref", "obs_noise", "prbs", "disconnect")


def stack(episodes: list[dict]) -> dict:
    """Stack episodes into batch arrays with leading dimension B."""
    out = {k: np.stack([e[k] for e in episodes]) for k in ARRAY_KEYS}
    out["t"] = episodes[0]["t"]
    out["meta"] = [{k: e[k] for k in ("stage", "split", "idx", "events")} for e in episodes]
    return out
