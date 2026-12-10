#!/usr/bin/env python3
"""FFT / THD / headroom analysis of the large-signal biquad transient.

usage: analyze_tran.py TAG --f0 HZ --q Q [--amp 0.25] [--brief] [--outdir out] [--periods 10]

Takes the last N periods (default 10) of the input frequency, resamples them uniformly with a cubic
Hermite interpolation (ngspice's time steps are not uniform), and does an FFT. Because exactly N periods are used,
harmonic h of the input falls exactly on FFT bin h*N, so no window function is needed.
Reports per node: DC level, min/max, fundamental amplitude vs the single-pole Python model,
THD (harmonics 2..9) and 'other' (everything that is not a harmonic: unsettled start-up or
numerical noise; if it is not small, the THD number is unreliable).
Also reports, for 28 devices, the minimum of |Vds|-|Vdsat| over the window and the fraction of time
the device is below that line.
"""
import argparse, importlib.util, os, sys
import numpy as np

VNAMES = ["in", "sp", "hp", "bp", "lp", "notch"]
AMPS = ["sum", "i1", "i2", "n"]
DEVN = ["m1", "m2", "m3", "m4", "m5", "m6a", "m7a"]
PPP = 256                                   # resampled points per period
A0, GBW = 10 ** (76.5 / 20), 7.27e6         # op-amp numbers used by expect.py


def hermite(t, y, grid):
    """Cubic Hermite interpolation with derivatives from np.gradient (numpy only; no scipy needed).
    ngspice's time points are not uniform, so we resample before the FFT."""
    d = np.gradient(y, t)
    i = np.clip(np.searchsorted(t, grid) - 1, 0, len(t) - 2)
    h = t[i + 1] - t[i]
    s = (grid - t[i]) / h
    return ((2 * s**3 - 3 * s**2 + 1) * y[i] + (s**3 - 2 * s**2 + s) * h * d[i]
            + (-2 * s**3 + 3 * s**2) * y[i + 1] + (s**3 - s**2) * h * d[i + 1])


def read_table(path, nvec):
    rows = []
    with open(path) as f:
        for line in f:
            try:
                vals = [float(t) for t in line.split()]
            except ValueError:
                continue
            if vals:
                rows.append(vals)
    a = np.array(rows)
    nc = a.shape[1]
    if nc == nvec + 1:
        return a[:, 0], a[:, 1:]
    if nc == 2 * nvec:
        return a[:, 0], a[:, 1::2]
    raise ValueError(f"{path}: {nc} columns, expected {nvec + 1} or {2 * nvec}")


def load_model():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.environ.get("BIQUAD_MODEL", os.path.join(here, "..", "..", "..", "model", "biquad_model.py"))
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("bm", path)
    bm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bm)
    return bm


def spectrum(x, nper):
    X = np.fft.rfft(x) / len(x)
    A = 2 * np.abs(X); A[0] = abs(X[0])
    a1 = A[nper]
    harm = np.sqrt(sum(A[h * nper] ** 2 for h in range(2, 10)))
    other = np.sqrt(sum(A[k] ** 2 for k in range(1, 10 * nper + 1) if k % nper != 0))
    return X[0].real, a1, harm, other


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--f0", type=float, required=True)
    ap.add_argument("--q", type=float, required=True)
    ap.add_argument("--amp", type=float, default=0.25)
    ap.add_argument("--periods", type=int, default=10)
    ap.add_argument("--outdir", default="out")
    ap.add_argument("--brief", action="store_true")
    a = ap.parse_args()
    N = a.periods

    pv = os.path.join(a.outdir, f"tran_{a.tag}_v.dat")
    pm = os.path.join(a.outdir, f"tran_{a.tag}_m.dat")
    t, v = read_table(pv, len(VNAMES))
    t, idx = np.unique(t, return_index=True); v = v[idx]
    T = 1.0 / a.f0
    t0 = t[-1] - N * T
    if t[0] > t0:
        raise SystemExit(f"simulation ({t[-1]*1e3:.3f} ms) shorter than the {N}-period analysis window")
    grid = t0 + np.arange(N * PPP) * (T / PPP)
    sig = {n: hermite(t, v[:, i], grid) for i, n in enumerate(VNAMES)}

    marg = None
    if os.path.exists(pm) and os.path.getsize(pm) > 0:
        try:
            tm, m = read_table(pm, len(AMPS) * len(DEVN))
            tm, im = np.unique(tm, return_index=True); m = m[im]
            marg = np.array([np.interp(grid, tm, m[:, j]) for j in range(m.shape[1])]).T
        except ValueError as e:
            print(f"warning: {e}", file=sys.stderr)

    # expected small-signal amplitudes from the Python model (hp, bp, lp, notch)
    bm = load_model(); exp = {}
    if bm is not None:
        o = bm.solve_khn(np.array([a.f0]), a.f0, a.q, A0, GBW)[0]
        exp = {"hp": a.amp * abs(o[0]), "bp": a.amp * abs(o[1]), "lp": a.amp * abs(o[2]), "notch": a.amp * abs(o[3])}
        exp["in"] = a.amp; exp["sp"] = exp["bp"] / (3 * a.q)           # k = 1/(3Q)

    res = {}
    for n in VNAMES:
        dc, a1, harm, other = spectrum(sig[n], N)
        res[n] = dict(dc=dc, a1=a1, thd=100 * harm / a1 if a1 > 1e-6 else float("nan"),
                      other=100 * other / a1 if a1 > 1e-6 else float("nan"),
                      mn=sig[n].min(), mx=sig[n].max(),
                      comp=20 * np.log10(a1 / exp[n]) if n in exp and a1 > 1e-9 else float("nan"))

    worst = None; rows = []
    if marg is not None:
        names = [f"X{am}.{d.upper()}" for am in AMPS for d in DEVN]
        for j, nm in enumerate(names):
            rows.append((marg[:, j].min() * 1e3, 100 * np.mean(marg[:, j] < 0), nm))
        rows.sort(); worst = rows[0]

    if a.brief:
        w = f"{worst[0]:7.1f} ({worst[2]})" if worst else "n/a"
        print(f"{res['bp']['thd']:7.3f} {res['lp']['thd']:7.3f} {res['hp']['thd']:7.3f} | "
              f"{res['bp']['comp']:8.3f} | {w:22s} | {res['bp']['mn']:5.3f}..{res['bp']['mx']:5.3f}  "
              f"{res['sp']['mn']:5.3f}..{res['sp']['mx']:5.3f}")
        return

    print(f"== TRANSIENT [{a.tag}]  f = {a.f0:g} Hz, input amplitude {a.amp:g} V ({2*a.amp:g} Vpp), "
          f"last {N} periods analysed")
    print(f"{'node':>6} {'DC V':>7} {'min V':>7} {'max V':>7} {'fund V':>8} {'model V':>8} {'dB vs mdl':>9} {'THD %':>8} {'other %':>8}")
    for n in VNAMES:
        r = res[n]
        thd = "     --" if n == "notch" else f"{r['thd']:8.3f}"
        oth = "     --" if n == "notch" else f"{r['other']:8.3f}"
        print(f"{n:>6} {r['dc']:7.4f} {r['mn']:7.4f} {r['mx']:7.4f} {r['a1']:8.5f} "
              f"{exp.get(n, float('nan')):8.5f} {r['comp']:9.3f} {thd} {oth}")
    bad = [n for n in ("hp", "bp", "lp") if res[n]["other"] > 0.5]
    if bad:
        print(f"WARNING: 'other' > 0.5 % for {', '.join(bad)}: not settled, or time step too coarse; THD unreliable.")
    print("('dB vs mdl' = fundamental relative to the small-signal Python model; negative = gain compression)")
    if rows:
        print("\ndevice saturation margin |Vds|-|Vdsat| over the window (worst 10; negative = left saturation):")
        print(f"  {'device':10s} {'min mV':>8} {'% of time below 0':>18}")
        for mn, frac, nm in rows[:10]:
            print(f"  {nm:10s} {mn:8.1f} {frac:18.1f}")
    else:
        print("\n(no device margin data: the let/wrdata lines in the testbench failed; see the log in out/)")


if __name__ == "__main__":
    main()
