"""Parse the fixture's binary UART log (firmware/fixture/src/main.c, frame_put) into tables.

Frame: A5 5A | type | len (LE16) | payload | xor(type, len bytes, payload). Microsecond fields
are 32-bit TIMER1 values and are unwrapped here (sync frames arrive every second, so gaps
never exceed one wrap).

CLI: python -m h01.fixture_log fixture.bin --out run_dir/
writes fixture_sync.csv, fixture_ref.csv, fixture_rx.csv, fixture_stim.csv, fixture_status.csv,
fixture_start.json and reports framing errors.
"""
import argparse
import csv
import json
import struct
from pathlib import Path

FR_REF, FR_SYNC, FR_RX, FR_STIM, FR_START, FR_STATUS = 1, 2, 3, 4, 5, 6
REF_BLOCK = 256


class Unwrapper:
    def __init__(self):
        self.last = None
        self.wraps = 0

    def __call__(self, v):
        if self.last is not None and v < self.last and (self.last - v) > 0x80000000:
            self.wraps += 1
        self.last = v
        return v + (self.wraps << 32)


def frames(data):
    i, n, bad = 0, len(data), 0
    while i + 6 <= n:
        if data[i] != 0xA5 or data[i + 1] != 0x5A:
            i += 1
            bad += 1
            continue
        t = data[i + 2]
        ln = data[i + 3] | (data[i + 4] << 8)
        if i + 5 + ln + 1 > n:
            break
        payload = data[i + 5:i + 5 + ln]
        chk = t ^ data[i + 3] ^ data[i + 4]
        for b in payload:
            chk ^= b
        if chk != data[i + 5 + ln]:
            bad += 1
            i += 1
            continue
        yield t, bytes(payload)
        i += 6 + ln
    frames.bad_bytes = bad


def parse(data):
    uw = Unwrapper()   # one unwrapper: frames are written in time order per source
    out = dict(sync=[], ref=[], rx=[], stim=[], status=[], start=None)
    for t, p in frames(data):
        if t == FR_SYNC:
            idx, tr, w = struct.unpack("<III", p)
            out["sync"].append(dict(index=idx, t_rise_us=uw(tr), width_us=w))
        elif t == FR_REF:
            first = struct.unpack_from("<I", p)[0]
            vals = struct.unpack_from(f"<{REF_BLOCK}h", p, 4)
            out["ref"].append((first, vals))
        elif t == FR_RX:
            ta, rssi, crc, acked, deaf, ln = struct.unpack_from("<IbBBBB", p)
            out["rx"].append(dict(t_addr_us=uw(ta), rssi_dbm=rssi, crc_ok=crc, acked=acked, deaf=deaf,
                                  len=ln, payload_hex=p[9:9 + ln].hex()))
        elif t == FR_STIM:
            idx, tus, first_tick = struct.unpack("<III", p)
            out["stim"].append(dict(seq=idx, t_seqstart_us=uw(tus), first_tick=first_tick))
        elif t == FR_START:
            a = struct.unpack("<5I", p)
            out["start"] = dict(start_at_us=a[0], seed=a[1], schedule_crc32=f"{a[2]:08x}",
                                n_events=a[3], fw_version=a[4])
        elif t == FR_STATUS:
            a = struct.unpack("<4I", p)
            out["status"].append(dict(seq=a[0], underruns=a[1], uart_overflows=a[2], ref_blocks=a[3]))
    out["framing_errors_bytes"] = getattr(frames, "bad_bytes", 0)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    r = parse(Path(a.log).read_bytes())
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    for name in ("sync", "rx", "stim", "status"):
        rows = r[name]
        with open(o / f"fixture_{name}.csv", "w", newline="") as f:
            if rows:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
    start = r["start"] or {}
    t0 = start.get("start_at_us", 200_000)
    with open(o / "fixture_ref.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["index", "t_fixture_us", "ref_counts"])
        for first, vals in r["ref"]:
            for k, v in enumerate(vals):
                i = first + k
                w.writerow([i, t0 + 500 * (i + 1), v])   # TIMER2 first compare 500 us after start
    (o / "fixture_start.json").write_text(json.dumps(dict(start, framing_errors_bytes=r["framing_errors_bytes"]), indent=1))
    print(f"sync {len(r['sync'])}, ref blocks {len(r['ref'])}, rx {len(r['rx'])}, "
          f"stim {len(r['stim'])}, framing errors {r['framing_errors_bytes']} bytes")


if __name__ == "__main__":
    main()
