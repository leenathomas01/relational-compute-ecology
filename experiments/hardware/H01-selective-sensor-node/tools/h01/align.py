"""Timebase alignment.

Three clocks: fixture TIMER1 (µs, HFXO; also the stimulus and receiver clock), the power meter
(s; also records the node's GPIO markers and the fixture's sync pulses on its logic inputs), and
the node RTC1 (32768 Hz ticks, LFXO). Stimulus tick k is commanded at
    t_fixture = start_at_us + 250 µs * k   (+ a constant PWM latency measured in step K1).
Alignment is a least-squares linear fit (offset + rate) between paired timestamps; residuals are
reported and must be below the latency resolution required by the preregistration.
"""
import numpy as np


def rising_edges(t, bits, bit):
    b = (np.asarray(bits).astype(np.int64) >> bit) & 1
    idx = np.flatnonzero((b[1:] == 1) & (b[:-1] == 0)) + 1
    falls = np.flatnonzero((b[1:] == 0) & (b[:-1] == 1)) + 1
    t = np.asarray(t)
    widths = []
    for i in idx:
        f = falls[falls > i]
        widths.append(t[f[0]] - t[i] if len(f) else np.nan)
    return t[idx], np.array(widths)


def decode_sync_indices(widths_s):
    """Absolute pulse index for each meter-observed sync pulse from its width code (fixture
    firmware: every 16th pulse a 30 ms marker, then 15 bits of index/16, 10 ms = 0, 20 ms = 1,
    LSB first). Pulses in incomplete code blocks get -1."""
    w = np.asarray(widths_s, float)
    sym = np.where(w > 0.025, 2, np.where(w > 0.015, 1, 0))
    idx = np.full(len(w), -1, np.int64)
    marks = np.flatnonzero(sym == 2)
    for m in marks:
        bits = sym[m + 1:m + 16]
        if len(bits) < 15 or np.any(bits == 2):
            continue
        block = int(sum(int(b) << k for k, b in enumerate(bits)))
        idx[m:m + 16] = block * 16 + np.arange(16)
    # extend backwards/forwards by counting from decoded pulses (consecutive 1 s spacing)
    known = np.flatnonzero(idx >= 0)
    if len(known):
        k0 = known[0]
        idx[:k0] = idx[k0] - (k0 - np.arange(k0))
        last = known[-1]
        idx[last + 1:] = idx[last] + np.arange(1, len(w) - last)
    return idx


def pair_sync(meter_rise_s, meter_width_s, fixture_sync):
    """Pair meter-observed sync edges with fixture sync frames by decoded absolute index.
    Assumes no meter sync edge is missing between decoded blocks (checked by the 1 s spacing)."""
    gaps = np.diff(np.asarray(meter_rise_s, float))
    if len(gaps) and (np.any(gaps < 0.9) or np.any(gaps > 1.1)):
        raise ValueError("meter sync edges are not at 1 s spacing: missing or spurious edges")
    m_index = decode_sync_indices(meter_width_s)
    if np.all(m_index < 0):
        raise ValueError("no complete 16-pulse sync code block in the meter trace")
    lut = {s["index"]: s["t_rise_us"] for s in fixture_sync}
    pairs = [(m, lut[i]) for m, i in zip(meter_rise_s, m_index) if i in lut]
    p = np.array(pairs, float)
    return p[:, 0], p[:, 1]


def fit_linear(x, y, reject_sigma=5.0):
    """y ≈ a x + b with one round of outlier rejection. Returns (a, b, residual_rms, n_used)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    a, b = np.polyfit(x, y, 1)
    r = y - (a * x + b)
    keep = np.abs(r) < reject_sigma * max(r.std(), 1e-12)
    a, b = np.polyfit(x[keep], y[keep], 1)
    r = y[keep] - (a * x[keep] + b)
    return a, b, float(np.sqrt(np.mean(r ** 2))), int(keep.sum())


def stimulus_tick_to_fixture_us(tick, start_at_us=200_000, pwm_latency_us=0.0):
    return start_at_us + 250.0 * np.asarray(tick) + pwm_latency_us


def stimulus_s_to_fixture_us(t_s, start_at_us=200_000, pwm_latency_us=0.0):
    return start_at_us + 1e6 * np.asarray(t_s) + pwm_latency_us
