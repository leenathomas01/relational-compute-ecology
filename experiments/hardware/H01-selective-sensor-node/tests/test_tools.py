"""Tests for the H01 tools and the portable firmware modules.

ALL DATA HERE IS SYNTHETIC, generated inside the tests to check code paths. None of it is a
measurement, and none of these numbers may be reported as H01 results.
"""
import ctypes
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "simulation"))

from h01 import align, calib, cbuild, energy, fixture_log, readout, score, sod, stimulus  # noqa: E402


@pytest.fixture(scope="module")
def lib():
    return cbuild.build()


# ---------------- stimulus ----------------
def test_schedule_is_deterministic_and_non_overlapping():
    a = stimulus.make_schedule("base", 42)
    b = stimulus.make_schedule("base", 42)
    assert a == b
    ev = a["events"]
    for e1, e2 in zip(ev, ev[1:]):
        end1 = e1["onset_s"] + e1["rise_s"] + e1["hold_s"] + e1["fall_s"]
        assert e2["onset_s"] - e2["pre_s"] > end1, "events/precursors must not overlap"
    assert {e["cls"] for e in ev} >= {"strong", "nominal", "weak", "slow", "very_slow", "nuisance"}


def test_c_and_python_synthesis_bit_exact():
    s = stimulus.make_schedule("drift", 7)
    s["events"] = s["events"][:3]
    n = int((s["events"][2]["onset_s"] + 1.0) * stimulus.TICK_HZ)
    n = min(n, 400_000)
    assert np.array_equal(stimulus.synthesize(s, n), stimulus.synthesize_py(s, n))


def test_noise_sigma_scaling():
    s = stimulus.make_schedule("idle", 3)
    x = stimulus.synthesize(s, 200_000).astype(float)
    white = s["sigma_S_uv"] / s["noise_white_gain"]
    assert abs(x.std() / white - 1) < 0.02
    assert abs(x.mean() - stimulus.BASELINE_UV) < 3 * white / math.sqrt(len(x)) + 1


def test_header_written(tmp_path):
    s = stimulus.make_schedule("base", 5)
    stimulus.add_deaf_windows(s, 6, 5)
    p = tmp_path / "schedule_gen.h"
    stimulus.write_header(s, p)
    txt = p.read_text()
    assert f"#define STIM_N_EV {len(s['events'])}u" in txt
    assert "deaf_windows" in txt and "cal_cmp" in txt


# ---------------- detector (C) vs simulation rule ----------------
def _c_detector(lib, x, fs, delta, hyst):
    cfg, st = cbuild.DetCfg(), cbuild.DetState()
    lib.det_config.argtypes = [ctypes.POINTER(cbuild.DetCfg), ctypes.c_float, ctypes.c_float,
                               ctypes.c_float, ctypes.c_int32, ctypes.c_int32, ctypes.c_float,
                               ctypes.c_float, ctypes.c_float, ctypes.c_int]
    lib.det_config(ctypes.byref(cfg), fs, 10.0, 0.020, delta, hyst, 0.632, 0.00567, 0.3, 0)
    lib.det_reset(ctypes.byref(st), int(x[0]))
    lib.det_step.restype = ctypes.c_int
    fires = [i for i in range(len(x)) if lib.det_step(ctypes.byref(cfg), ctypes.byref(st), int(x[i]))]
    return np.array(fires) / fs


def test_detector_matches_behavioral_rule(lib):
    import behavioral_compare as bc
    fs = 1024.0
    minutes = 10
    t, s, events = bc.make_signal(minutes, 0.020, 11)
    step = int(round(bc.FA / fs))
    lsb = bc.LSB
    xq = np.round(s[::step] / lsb).astype(np.int64)
    f_c = _c_detector(lib, xq, fs, int(round(0.060 / lsb)), int(round(0.017 / lsb)))
    f_py, _ = bc.digital_detector(xq * lsb, fs, bc.TAU_B, 0.060, bc.HYST, bc.TAU_P, bc.P_TRIP,
                                  bc.P_HYST, bc.REFRACT)
    assert len(f_c) > 5
    # every fire in one implementation has a partner within 2 samples in the other
    near = sum(np.min(np.abs(f_py - x)) <= 2 / fs for x in f_c)
    assert near >= 0.97 * max(len(f_c), len(f_py))


# ---------------- event features (C) ----------------
def _feat(lib, hist, pre, post, fs_pre=1024.0, trace=(0, 0), state_b=0):
    pre = np.asarray(pre, np.int16)
    post = np.asarray(post, np.int16)
    fi = cbuild.FeatIn(hist=hist, pre=pre.ctypes.data_as(ctypes.POINTER(ctypes.c_int16)), n_pre=len(pre),
                       fs_pre=fs_pre, post=post.ctypes.data_as(ctypes.POINTER(ctypes.c_int16)),
                       n_post=len(post), fs_post=1024.0, trace_fast=trace[0], trace_slow=trace[1],
                       state_baseline=state_b, noise_sigma=68)
    fo = cbuild.FeatOut()
    lib.feat_compute(ctypes.byref(fi), ctypes.byref(fo))
    return fo


def _step_event(base=1700, amp=340, onset_before_trigger=0.03, n_pre=7168, n_post=512, fs=1024.0):
    t_pre = (np.arange(n_pre) - n_pre) / fs
    t_post = np.arange(n_post) / fs
    f = lambda t: base + amp * np.clip((t + onset_before_trigger) / 0.005, 0, 1) * (t + onset_before_trigger >= 0)
    return f(t_pre), f(t_post)


def test_features_with_ring_history(lib):
    pre, post = _step_event()
    fo = _feat(lib, 3, pre, post)
    assert abs(fo.baseline - 1700) <= 2
    assert abs(fo.amplitude - 340) <= 4
    assert abs(fo.onset_offset_ms - 30) <= 3
    assert fo.flags & 0x01 and fo.flags & 0x20


def test_features_without_history_flags_loss(lib):
    pre, post = _step_event()
    fo = _feat(lib, 0, [], post)
    assert fo.flags & 0x10, "baseline must be flagged unknown when there is no history and no tail"
    fo_t = _feat(lib, 2, [], post, trace=(1702, 1699))
    assert fo_t.flags & 0x02 and abs(fo_t.amplitude - 341) <= 4


# ---------------- scoring ----------------
def test_score_rules():
    ev = [dict(event_id=1, cls="strong", onset_s=10.0, end_s=10.2, rise_s=0.005),
          dict(event_id=2, cls="slow", onset_s=20.0, end_s=24.5, rise_s=2.0),
          dict(event_id=3, cls="nuisance", onset_s=30.0, end_s=30.005, rise_s=0.001),
          dict(event_id=4, cls="weak", onset_s=40.0, end_s=40.2, rise_s=0.005)]
    det = [10.03, 10.5, 21.9, 30.02, 50.0]
    r = score.score(ev, det, 3600)
    assert r["by_class"]["strong"]["recall"] == 1 and r["duplicates"] == 1
    assert r["by_class"]["slow"]["timely_recall"] == 1     # 21.9 - (20 + 0.5*2.0) = 0.9 s <= 1.0
    assert r["by_class"]["nuisance"]["acceptance"] == 1
    assert r["by_class"]["weak"]["recall"] == 0
    assert r["false_alarms"] == 1


def test_wilson_and_auc():
    lo, hi = score.wilson(9, 10)
    assert 0.55 < lo < 0.6 and hi > 0.98
    assert score.auc([0.1, 0.2, 0.8, 0.9], [0, 0, 1, 1]) == 1.0


# ---------------- energy ----------------
def test_energy_integration_known_trace():
    fs = 100_000
    t = np.arange(0, 10, 1 / fs)
    i = np.full_like(t, 3e-6)
    bits = np.zeros(len(t), np.int64)
    for k in range(10):                    # ten 1 ms, 5 mA pulses with WAKE marker high
        m = (t >= k + 0.5) & (t < k + 0.501)
        i[m] = 5e-3
        bits[m] |= 1 << energy.MARKERS["WAKE"]
    s = energy.summarize(t, i, None, 3.0, 0.0, t[-1], bits)
    expect_q = 3e-6 * t[-1] + 10 * (5e-3 - 3e-6) * 1e-3
    assert abs(s["charge_C"] - expect_q) / expect_q < 2e-3
    assert abs(s["energy_while_WAKE_high_J"] - 3.0 * 10 * 5e-3 * 1e-3) / (1.5e-4) < 0.02


def test_calibration_fit_and_apply():
    ir = np.array([3e-6, 30e-6, 300e-6, 3e-3])
    im = (ir - 0.1e-6) / 1.05
    f = calib.fit(ir, im, np.full(4, 1e-9))
    assert abs(f["gain"] - 1.05) < 1e-3 and abs(f["offset_A"] - 0.1e-6) < 5e-9
    assert np.allclose(energy.apply_calibration(im, f), ir, rtol=1e-3)


# ---------------- alignment ----------------
def _fixture_sync(n):
    def width(k):
        pos = k % 16
        if pos == 0:
            return 30_000
        return 20_000 if ((k // 16) >> (pos - 1)) & 1 else 10_000
    return [dict(index=k, t_rise_us=200_000 + 1_000_000 * (k + 1), width_us=width(k)) for k in range(n)]


def test_alignment_recovers_offset_and_drift_from_any_start():
    fx = _fixture_sync(2000)
    rate, off = 1 + 25e-6, 12.345
    for first in (0, 5, 37, 1503):          # meter recording may start late
        sub = fx[first:first + 120]
        m_rise = np.array([(f["t_rise_us"] / 1e6 - off) / rate for f in sub])
        m_w = np.array([f["width_us"] / 1e6 for f in sub])
        x, y = align.pair_sync(m_rise, m_w, fx)
        a, b, rms, n = align.fit_linear(x, y / 1e6)
        assert abs(a - rate) < 1e-9 and abs(b - off) < 1e-6 and n == len(sub)


def test_alignment_rejects_missing_edges():
    fx = _fixture_sync(100)
    sub = fx[:40] + fx[41:80]
    with pytest.raises(ValueError):
        align.pair_sync(np.array([f["t_rise_us"] / 1e6 for f in sub]),
                        np.array([f["width_us"] / 1e6 for f in sub]), fx)


# ---------------- send-on-delta ----------------
def test_sod_reconstruction_bounded_without_loss_and_flags_loss():
    rng = np.random.default_rng(1)
    x = np.cumsum(rng.normal(0, 5, 20_000))
    idx, key = sod.sod_encode(x, 50.0, heartbeat_n=1280)
    t = np.arange(len(x)) / 128.0
    rec, unc, gaps = sod.reconstruct_zoh(t, t[idx], x[idx], np.arange(len(idx)), key)
    err = np.abs(rec - x)
    assert np.nanmax(err) < 50.0 + 1e-9 and gaps == 0
    keep = np.ones(len(idx), bool)
    keep[100:110] = False
    rec2, unc2, gaps2 = sod.reconstruct_zoh(t, t[idx][keep], x[idx][keep], np.arange(len(idx))[keep], key[keep])
    assert gaps2 == 1 and unc2.any()


def test_packet_decode_roundtrip():
    b = struct.pack("<BBHIBBh", 2, 1, 513, 123456, 0, 1, -42)
    d = sod.decode(b.hex())
    assert d["type"] == 2 and d["seq"] == 513 and d["values"] == [-42] and d["keyframe"]


# ---------------- fixture log and runlog ----------------
def _frame(t, payload):
    hdr = bytes([0xA5, 0x5A, t, len(payload) & 0xFF, len(payload) >> 8])
    c = t ^ hdr[3] ^ hdr[4]
    for x in payload:
        c ^= x
    return hdr + payload + bytes([c])


def test_fixture_log_parse_and_unwrap():
    data = _frame(5, struct.pack("<5I", 200000, 9, 0xABCD, 3, 1))
    data += _frame(2, struct.pack("<III", 0, 0xFFFFFF00, 30000))
    data += b"\x00garbage"
    data += _frame(2, struct.pack("<III", 1, 0x00000100, 10000))
    data += _frame(1, struct.pack("<I256h", 0, *range(256)))
    r = fixture_log.parse(data)
    assert r["start"]["seed"] == 9
    assert r["sync"][1]["t_rise_us"] - r["sync"][0]["t_rise_us"] == 0x200
    assert len(r["ref"]) == 1 and r["framing_errors_bytes"] > 0


def test_runlog_decode():
    head = [0x48303152, 4, 2, 0, 256, 205] + [0] * 6 + [2, 0, 0, 0, 0, 0, 0] + [327680, 327680]
    blob = struct.pack(f"<{len(head)}I", *head)
    blob += readout.REC.pack(1000, 1700, 340, 30, 5, 210, 0, 0, 0, 0x21, 3, 0)
    blob += readout.REC.pack(2000, 1690, 170, 25, 5, 205, 12, 0, 0, 0x21, 3, 1)
    blob += bytes(readout.REC.size * (readout.LOG_N - 2))
    d = readout.decode(blob)
    assert d["header"]["arm"] == 4 and len(d["records"]) == 2 and d["records"][1]["precursor"] == 12
    assert d["header"]["clock_mark_period_ticks"] == 327680


def test_clock_marker_alignment_preserves_one_way_latency_arrival_fit_does_not():
    """Synthetic: node LFXO runs 30 ppm fast, meter and fixture clocks differ by offset and rate,
    true one-way delay is 1.8 ms + jitter. Independent marker chain recovers it; a fit against
    arrivals absorbs it into the offset."""
    rng = np.random.default_rng(5)
    node_rate = 32768 * (1 + 30e-6)                    # node ticks per true second
    m_off, m_rate = 3.21, 1 - 12e-6                     # meter_s = (true_s - m_off) * m_rate
    f_off = 0.2                                          # fixture_s = true_s + f_off
    true_to_meter = lambda t: (t - m_off) * m_rate
    # clock-marker edges (node ticks t0 + kP) observed by the meter
    t0, P = 327680, 327680
    k = np.arange(400)
    edge_true = (t0 + k * P) / node_rate
    ticks, e = align.node_clock_edges(true_to_meter(edge_true) + rng.normal(0, 2e-6, len(k)), t0, P)
    node_fit = align.fit_linear(ticks, e)
    # coded sync (fixture) observed by the meter
    fx = _fixture_sync(4000)
    sync_true = np.array([f["t_rise_us"] / 1e6 - f_off for f in fx])
    x, y = align.pair_sync(true_to_meter(sync_true), np.array([f["width_us"] / 1e6 for f in fx]), fx)
    meter_fit = align.fit_linear(x, y / 1e6)
    # packets: sampled at node tick n, address match 1.8 ms (+ jitter) later
    n_ticks = np.sort(rng.integers(500_000, 100_000_000, 300))
    delay = 1.8e-3 + rng.exponential(0.2e-3, len(n_ticks))
    arrival_us = 1e6 * (n_ticks / node_rate + delay + f_off)
    lat = align.arrival_latency_us(n_ticks, arrival_us, node_fit, meter_fit)
    assert abs(np.mean(lat) / 1e3 - np.mean(delay) * 1e3) < 0.05      # ms, recovered
    absorbed = align.arrival_fit_offset(n_ticks, arrival_us)
    assert abs(np.mean(absorbed)) < 1.0                                  # µs: delay vanished
    with pytest.raises(ValueError):
        align.node_clock_edges(np.delete(e, 50), t0, P)
