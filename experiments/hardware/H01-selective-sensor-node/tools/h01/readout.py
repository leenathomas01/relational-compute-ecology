"""Decode the node's retained run log (symbol h01_runlog, firmware/node/src/node.h).

Read it AFTER the measurement window ends (attaching a debugger powers the debug domain and
changes the current; the run's energy window must already be closed). Example with nrfjprog:
    ADDR=$(arm-none-eabi-nm build/<variant>/<image>.elf | awk '/ h01_runlog$/{print $1}')
    nrfjprog --memrd 0x$ADDR --w 32 --n 9300 > runlog.txt      # 21*4 + 256*36 bytes
then: python -m h01.readout runlog.txt --out runlog.json
(Or dump binary with pyOCD/OpenOCD and pass --binary.) Layout sizes are enforced by
_Static_assert in node.h, so a firmware change that breaks this decoder fails to compile.
"""
import argparse
import json
import re
import struct

HEAD = ["magic", "arm", "c_hist", "comms", "fs_b", "delta_counts", "wakes", "limit_events",
        "candidates", "captures", "blocks", "trace_reads", "n_det", "n_dropped_log", "tx_attempts",
        "tx_failures", "tx_bytes_ota", "sod_sent", "sod_keyframes", "clock_mark_t0_ticks",
        "clock_mark_period_ticks"]
LOG_N = 256
REC = struct.Struct("<I6i3BxBBxx")       # t_trigger, feat_out_t (6 int32 + 3 uint8 + pad), hist, tx, pad
assert REC.size == 36


def parse_nrfjprog_text(txt):
    words = []
    for line in txt.splitlines():
        m = re.match(r"\s*0x[0-9A-Fa-f]+:\s*(.*)", line)
        if m:
            for w in m.group(1).split():
                if re.fullmatch(r"[0-9A-Fa-f]{8}", w):
                    words.append(int(w, 16))
    return struct.pack(f"<{len(words)}I", *words)


def decode(blob):
    head = dict(zip(HEAD, struct.unpack_from(f"<{len(HEAD)}I", blob)))
    if head["magic"] != 0x48303152:
        raise ValueError("bad magic: not an h01_runlog dump")
    recs = []
    off = 4 * len(HEAD)
    for k in range(min(head["n_det"], LOG_N)):
        r = REC.unpack_from(blob, off + k * REC.size)
        recs.append(dict(t_trigger_ticks=r[0], baseline=r[1], amplitude=r[2], onset_offset_ms=r[3],
                         rise_ms=r[4], duration_ms=r[5], precursor=r[6], slow=r[7], truncated=r[8],
                         flags=r[9], hist=r[10], tx_attempts=r[11]))
    return dict(header=head, records=recs)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dump")
    ap.add_argument("--binary", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    blob = open(a.dump, "rb").read() if a.binary else parse_nrfjprog_text(open(a.dump).read())
    d = decode(blob)
    json.dump(d, open(a.out, "w"), indent=1)
    print(json.dumps(d["header"], indent=1))


if __name__ == "__main__":
    main()
