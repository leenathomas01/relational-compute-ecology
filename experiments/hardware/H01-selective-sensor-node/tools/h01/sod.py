"""Send-on-delta and periodic-transmission reconstruction at the receiver.

Inputs: received packets (fixture_rx.csv decoded: type, seq, node_ticks, value(s), t_addr_us,
crc_ok, acked, deaf), a node->fixture clock map built from the node's hardware clock marker and
the fixture sync pulses (align.node_to_fixture; never a fit against packet arrivals, which would
absorb the true one-way delay into the clock offset), and a
reference signal on the fixture timebase (expected S, from the commanded stimulus through the
calibrated sensor model, or S measured directly in a characterization run).

Receiver model (zero-order hold): the reconstructed value is the last value received. The
receiver cannot know when a lost packet would have been sent, so a sequence gap marks the
reconstruction UNCERTAIN over [time of the last good packet before the gap, time of the next
accepted packet]; a keyframe (heartbeat) bounds how long a silent loss can go unnoticed. Both
"time in error" (|error| > 2 delta, known only to the analyst) and "time flagged uncertain"
(known to the receiver) are reported, so the analysis can see whether the receiver's own
uncertainty flag is honest. Losses with no later packet before the next heartbeat are invisible
to the receiver until that heartbeat; that delay is the resynchronization time.
"""
import struct

import numpy as np

HDR = struct.Struct("<BBHI")


def decode(payload_hex):
    b = bytes.fromhex(payload_hex)
    typ, node, seq, ticks = HDR.unpack_from(b)
    rec = dict(type=typ, node_id=node, seq=seq, node_ticks=ticks)
    if typ == 2:            # SOD
        ch, flags, v = struct.unpack_from("<BBh", b, 8)
        rec.update(channel=ch, keyframe=bool(flags & 1), values=[v])
    elif typ == 3:          # PERIODIC
        ch, n = struct.unpack_from("<BB", b, 8)
        rec.update(channel=ch, values=list(struct.unpack_from(f"<{n}h", b, 10)))
    elif typ == 1:          # EVENT
        f = struct.unpack_from("<BBhhhHHh", b, 8)
        rec.update(channel=f[0], hist_flags=f[1], baseline=f[2], amplitude=f[3],
                   onset_offset_ms=f[4], rise_ms=f[5], duration_ms=f[6], precursor=f[7])
    return rec


def reconstruct_zoh(t_grid, pkt_t, pkt_v, pkt_seq, pkt_key):
    """Zero-order hold on t_grid from packets (times on the same timebase as t_grid, sorted).
    Returns (values, uncertain_mask, gap_count)."""
    pkt_t = np.asarray(pkt_t, float)
    order = np.argsort(pkt_t)
    pkt_t, pkt_v = pkt_t[order], np.asarray(pkt_v, float)[order]
    pkt_seq, pkt_key = np.asarray(pkt_seq)[order], np.asarray(pkt_key, bool)[order]
    idx = np.searchsorted(pkt_t, t_grid, side="right") - 1
    vals = np.where(idx >= 0, pkt_v[np.clip(idx, 0, None)], np.nan)
    unc = np.zeros(len(t_grid), bool)
    gaps = 0
    seq_diff = (np.diff(pkt_seq.astype(np.int64)) & 0xFFFF)
    for k in np.flatnonzero(seq_diff > 1):
        gaps += 1
        start = pkt_t[k]
        # uncertain until the next packet that is a keyframe or simply the next accepted packet
        nxt = pkt_t[k + 1]
        unc |= (t_grid >= start) & (t_grid < nxt)
    return vals, unc, gaps


def metrics(t_grid, ref, rec, unc, delta, n_sent, n_received, bytes_ota, payload_bytes, hours,
            arrival_latency_s):
    err = rec - ref
    ok = ~np.isnan(err)
    big = np.abs(err) > 2 * delta
    return dict(
        rmse=float(np.sqrt(np.mean(err[ok] ** 2))), max_abs_err=float(np.max(np.abs(err[ok]))),
        frac_time_err_gt_2delta=float(np.mean(big[ok])),
        frac_time_flagged_uncertain=float(np.mean(unc)),
        frac_err_gt_2delta_while_not_flagged=float(np.mean(big[ok] & ~unc[ok])),
        packets_sent=n_sent, packets_received=n_received,
        loss_rate=1 - n_received / n_sent if n_sent else float("nan"),
        packets_per_h=n_sent / hours, bytes_ota_per_h=bytes_ota / hours,
        payload_fraction=payload_bytes / bytes_ota if bytes_ota else float("nan"),
        arrival_latency_median_ms=float(np.median(arrival_latency_s) * 1e3) if len(arrival_latency_s) else float("nan"),
        arrival_latency_p95_ms=float(np.percentile(arrival_latency_s, 95) * 1e3) if len(arrival_latency_s) else float("nan"))


def sod_encode(x, delta, heartbeat_n=None):
    """Reference encoder (same rule as firmware arm_sod.c): emit when |x - last_sent| >= delta,
    plus a keyframe every heartbeat_n samples without an emission. Returns (indices, keyframe)."""
    last = x[0]
    out, key = [0], [True]
    since = 0
    for k in range(1, len(x)):
        since += 1
        if abs(x[k] - last) >= delta:
            out.append(k); key.append(False); last = x[k]; since = 0
        elif heartbeat_n and since >= heartbeat_n:
            out.append(k); key.append(True); last = x[k]; since = 0
    return np.array(out), np.array(key)
