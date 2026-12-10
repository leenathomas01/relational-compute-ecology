"""Experiment A — mathematical and physical ground truth for the three structures."""
import argparse
import os
import sys

import numpy as np
from scipy.signal import freqz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, save_json  # noqa: E402
from core import borrow as Bw  # noqa: E402
from core import structures as St  # noqa: E402
from core import tasks as Tk  # noqa: E402


def rk4_ladder(S, u, n_sub=64):
    A, Bu, Ba = S.continuous()
    x = np.zeros(S.N)
    out = []
    h = 1.0 / n_sub
    for t in range(len(u)):
        out.append(x[0])
        for _ in range(n_sub):
            f = lambda z: A @ z + Bu * u[t]  # noqa: E731
            k1 = f(x)
            k2 = f(x + 0.5 * h * k1)
            k3 = f(x + 0.5 * h * k2)
            k4 = f(x + h * k3)
            x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="g1g/results/A")
    ap.add_argument("--seed", type=int, default=606)
    a = ap.parse_args()
    cfg = load()
    rng = np.random.default_rng(a.seed)
    chk = {}
    # A1 exact discretization and linearity of the ladder
    S = St.make_ladder(rng, cfg)
    u = rng.normal(size=300)
    zoh = S.run(u, np.zeros(300))["y_u"]
    chk["A1_ladder_zoh_vs_rk4"] = float(np.max(np.abs(zoh - rk4_ladder(S, u))))
    u2 = rng.normal(size=300)
    chk["A1_ladder_superposition"] = float(np.max(np.abs(S.run(u + u2, np.zeros(300))["y_u"] - S.run(u, np.zeros(300))["y_u"] - S.run(u2, np.zeros(300))["y_u"])))
    # A2 the ladder performs a half-order integration: impulse response vs Grünwald–Letnikov weights
    rat = []
    for i in range(10):
        Si = St.make_ladder(np.random.default_rng(a.seed + i), cfg)
        Si.g_s = 0.0                                   # the structure itself, without sensor loading (see A5)
        Si._cache.clear()
        hu, _ = Si.impulse()
        g = Tk.gl_weights(1000)
        k = hu[1:1001, 0] / Si.kappa
        rat.append([float(k[n] / g[n]) for n in (10, 100, 300, 500, 800)])
    chk["A2_ladder_kernel_over_gl_at_10_100_300_500_800"] = np.median(np.array(rat), 0).round(4).tolist()
    # A3 the line delays by D: cross-correlation peak and attenuation
    errs = []
    for i in range(10):
        r = np.random.default_rng(a.seed + 100 + i)
        L = St.make_line(r, cfg)
        x = Tk.task_input("DELAY", r, 8192)
        L.traffic_sd, L.noise = 0.0, 0.0
        y = L.run(x, r)["y"]
        Dhat, _ = Bw.align_delay(x, y, cfg, 300, 420)
        errs.append(Dhat - L.D)
    chk["A3_line_delay_within_1"] = [int(sum(abs(e) <= 1 for e in errs)), len(errs)]
    chk["A3_line_delay_errors"] = [int(e) for e in errs]
    # A4 the resonator is a bandpass at f0 with Q = 1/(2ζ) (velocity output)
    q = []
    for i in range(10):
        R = St.make_res(np.random.default_rng(a.seed + 200 + i), cfg)
        Ad, Bu, _ = R.tf()
        from scipy.signal import ss2tf
        b, aa = ss2tf(Ad, Bu[:, None], np.array([[0, 1.0]]), np.zeros((1, 1)))
        w, H = freqz(b[0], aa, worN=8192)
        f = w / (2 * np.pi)
        pk = f[np.argmax(np.abs(H))]
        q.append(abs(pk - R.f0) / R.f0)
    chk["A4_resonator_peak_rel_err_max"] = float(max(q))
    # A5 loading: a sensor's conductance changes the transformation; reset/restoration times; passive is not free
    S0 = St.make_ladder(np.random.default_rng(1), cfg)
    S0.g_s = 0.0
    S0._cache.clear()
    S1 = St.make_ladder(np.random.default_rng(1), cfg)
    S1.g_s = 0.2
    S1._cache.clear()
    h0, _ = S0.impulse()
    h1, _ = S1.impulse()
    chk["A5_loading_changes_kernel_rel"] = float(np.linalg.norm(h1[:, 0] - h0[:, 0]) / np.linalg.norm(h0[:, 0]))
    chk["A5_settle_samples"] = dict(ladder=St.make_ladder(np.random.default_rng(2), cfg).settle_time(),
                                    line=cfg["delay"]["D_nom"], resonator=St.make_res(np.random.default_rng(2), cfg).settle_time())
    s = {t: Bw.drive_scale(t, cfg) for t in ("DELAY", "FRAC", "BAND")}
    imp = {}
    for t in ("DELAY", "FRAC", "BAND"):
        r = np.random.default_rng(5)
        Sx = Bw.make(t, r, cfg)
        x = Tk.task_input(t, r, 8192)
        _, im = Bw.observe(t, Sx, s[t] * x, r)
        imp[t] = dict(drive_power=float(np.mean((s[t] * x) ** 2)), impairment=im)
    chk["A5_borrowing_cost_nonzero"] = imp
    # A6 internal realizations: exactness / reduced-order accuracy
    x = Tk.task_input("FRAC", np.random.default_rng(3), 20000)
    tgt = Tk.target("FRAC", x, cfg)
    chk["A6_frac_internal"] = {m: float(Bw.nrmse(Tk.internal("FRAC", m, x, cfg)[0][2048:], tgt[2048:])) for m in ("INT_FIR", "INT_OPT", "INT_ROM")}
    os.makedirs(a.out, exist_ok=True)
    save_json(f"{a.out}/checks.json", chk)
    for k, v in chk.items():
        print(k, v)


if __name__ == "__main__":
    main()
