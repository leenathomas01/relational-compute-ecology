"""Compile firmware/common/*.c into a host shared library (ctypes) so that analysis code uses the
same arithmetic as the firmware. Requires a C compiler (`cc`)."""
import ctypes
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMMON = ROOT / "firmware" / "common"
SOURCES = ["stim_synth.c", "detector.c", "evfeat.c"]


def build(force=False):
    srcs = [COMMON / s for s in SOURCES]
    h = hashlib.sha256()
    for s in srcs + sorted(COMMON.glob("*.h")):
        h.update(s.read_bytes())
    cache = Path(os.environ.get("H01_CACHE", Path(tempfile.gettempdir()) / "h01_cache"))
    cache.mkdir(parents=True, exist_ok=True)
    lib = cache / f"libh01common_{h.hexdigest()[:16]}.so"
    if force or not lib.exists():
        cc = os.environ.get("CC", "cc")
        subprocess.run([cc, "-O2", "-std=c11", "-shared", "-fPIC", "-I", str(COMMON),
                        *map(str, srcs), "-lm", "-o", str(lib)], check=True)
    return ctypes.CDLL(str(lib))


# ---- ctypes mirrors of firmware/common structs ----
class StimEvent(ctypes.Structure):
    _fields_ = [("onset", ctypes.c_uint32), ("amp_uv", ctypes.c_int32), ("rise", ctypes.c_uint32),
                ("hold", ctypes.c_uint32), ("fall", ctypes.c_uint32), ("pre_amp_uv", ctypes.c_int32),
                ("pre_ticks", ctypes.c_uint32), ("event_id", ctypes.c_uint16), ("cls", ctypes.c_uint8),
                ("burst_id", ctypes.c_uint8)]


class StimNoise(ctypes.Structure):
    _fields_ = [("start", ctypes.c_uint32), ("sigma_uv", ctypes.c_int32)]


class StimBase(ctypes.Structure):
    _fields_ = [("t", ctypes.c_uint32), ("uv", ctypes.c_int32)]


class Stim(ctypes.Structure):
    _fields_ = [("ev", ctypes.POINTER(StimEvent)), ("n_ev", ctypes.c_uint32),
                ("ns", ctypes.POINTER(StimNoise)), ("n_ns", ctypes.c_uint32),
                ("bp", ctypes.POINTER(StimBase)), ("n_bp", ctypes.c_uint32),
                ("seed", ctypes.c_uint32), ("tick", ctypes.c_uint32), ("i_ev", ctypes.c_uint32),
                ("i_ns", ctypes.c_uint32), ("i_bp", ctypes.c_uint32), ("rng", ctypes.c_uint32)]


class DetCfg(ctypes.Structure):
    _fields_ = [("delta", ctypes.c_int32), ("hyst", ctypes.c_int32), ("a_b_q16", ctypes.c_uint32),
                ("a_p_q16", ctypes.c_uint32), ("p_trip_q16", ctypes.c_uint32),
                ("p_hyst_q16", ctypes.c_uint32), ("refract", ctypes.c_uint32),
                ("protect_baseline", ctypes.c_uint8)]


class DetState(ctypes.Structure):
    _fields_ = [("base_q8", ctypes.c_int64), ("prev_x", ctypes.c_int32), ("p_q16", ctypes.c_uint32),
                ("since_fire", ctypes.c_uint32), ("c1", ctypes.c_uint8), ("c2", ctypes.c_uint8),
                ("primed", ctypes.c_uint8), ("n_samples", ctypes.c_uint32),
                ("n_c1_rises", ctypes.c_uint32), ("n_fires", ctypes.c_uint32)]


class FeatIn(ctypes.Structure):
    _fields_ = [("hist", ctypes.c_int), ("pre", ctypes.POINTER(ctypes.c_int16)),
                ("n_pre", ctypes.c_uint32), ("fs_pre", ctypes.c_float),
                ("post", ctypes.POINTER(ctypes.c_int16)), ("n_post", ctypes.c_uint32),
                ("fs_post", ctypes.c_float), ("trace_fast", ctypes.c_int32),
                ("trace_slow", ctypes.c_int32), ("state_baseline", ctypes.c_int32),
                ("noise_sigma", ctypes.c_int32)]


class FeatOut(ctypes.Structure):
    _fields_ = [("baseline", ctypes.c_int32), ("amplitude", ctypes.c_int32),
                ("onset_offset_ms", ctypes.c_int32), ("rise_ms", ctypes.c_int32),
                ("duration_ms", ctypes.c_int32), ("precursor", ctypes.c_int32),
                ("slow", ctypes.c_uint8), ("truncated", ctypes.c_uint8), ("flags", ctypes.c_uint8)]
