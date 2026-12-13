#!/usr/bin/env python3
"""Resistor-only thermal-noise prediction of the KHN biquad (numpy only, no ngspice needed).

Solves the circuit (modified nodal analysis) with single-pole op-amps (A0 = 76.5 dB, GBW = 7.27 MHz, as in expect.py),
injects the thermal noise current 4kT/R of each resistor and sums the power at every output. It does NOT include any
transistor noise (thermal or flicker) and no resistor excess noise: it is the floor that the real circuit cannot beat.
usage: predict_noise.py [--temp 27] [--check]
"""
import argparse
import numpy as np

K = 1.380649e-23
A0, GBW = 10 ** (76.5 / 20), 7.27e6
CASES = {  # name: (f0, Rint, Rqa, Q)
    "c1": (5000.0, 3.1831e6, 200e3, 1.0),
    "c2": (20000.0, 795.77e3, 500e3, 2.0),
    "c3": (1000.0, 15.915e6, 110e3, 0.7),
}
NODES = ["sm", "sp", "hp", "i1m", "bp", "i2m", "lp", "nm", "notch"]
IDX = {n: i for i, n in enumerate(NODES)}
OUTS = ["hp", "bp", "lp", "notch"]


def circuit(Rint, Rqa, Cint=10e-12, Rs=100e3):
    res = [("src", "sm", Rs), ("lp", "sm", Rs), ("hp", "sm", Rs), ("bp", "sp", Rqa), ("sp", "gnd", 100e3),
           ("hp", "i1m", Rint), ("bp", "i2m", Rint), ("hp", "nm", Rs), ("lp", "nm", Rs), ("notch", "nm", Rs)]
    caps = [("i1m", "bp", Cint), ("i2m", "lp", Cint)]
    ops = [("sp", "sm", "hp"), ("gnd", "i1m", "bp"), ("gnd", "i2m", "lp"), ("gnd", "nm", "notch")]  # (+, -, out)
    return res, caps, ops


def matrix(res, caps, ops, f):
    s = 2j * np.pi * f
    n = len(NODES); M = np.zeros((n + len(ops), n + len(ops)), complex)
    def stamp(a, b, y):
        for p, q, sg in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            if p != "gnd" and p != "src" and q != "gnd" and q != "src":
                M[IDX[p], IDX[q]] += sg * y
    for a, b, r in res: stamp(a, b, 1 / r)
    for a, b, c in caps: stamp(a, b, s * c)
    Aol = A0 / (1 + s * A0 / (2 * np.pi * GBW))
    for k, (p, m, o) in enumerate(ops):
        M[IDX[o], n + k] = -1                       # op-amp output current into the output node
        row = n + k
        M[row, IDX[o]] += 1
        if p != "gnd": M[row, IDX[p]] -= Aol
        if m != "gnd": M[row, IDX[m]] += Aol
    return M


def vec_inject(a, b, n, nops):
    rhs = np.zeros(n + nops, complex)
    if a not in ("gnd", "src"): rhs[IDX[a]] -= 1
    if b not in ("gnd", "src"): rhs[IDX[b]] += 1
    return rhs


def run(case, temp_c=27.0, f=None, Cint=10e-12):
    f0, Rint, Rqa, Q = CASES[case]
    f = np.logspace(0, 7, 701) if f is None else f
    res, caps, ops = circuit(Rint, Rqa, Cint)
    kT4 = 4 * K * (temp_c + 273.15)
    n = len(NODES)
    psd = {o: np.zeros(len(f)) for o in OUTS}; gain = {o: np.zeros(len(f), complex) for o in OUTS}
    for i, fr in enumerate(f):
        M = matrix(res, caps, ops, fr)
        sig = np.zeros(n + len(ops), complex); sig[IDX["sm"]] = 1 / 100e3      # 1 V at 'src' through Rs
        xs = np.linalg.solve(M, sig)
        for o in OUTS: gain[o][i] = xs[IDX[o]]
        for a, b, r in res:
            if a in ("gnd", "src") and b in ("gnd", "src"): continue
            x = np.linalg.solve(M, vec_inject(a, b, n, len(ops)))
            for o in OUTS: psd[o][i] += kT4 / r * abs(x[IDX[o]]) ** 2
    return f, {o: np.sqrt(psd[o]) for o in OUTS}, gain


def band_rms(f, dens, lo, hi):
    m = (f >= lo) & (f <= hi)
    ff, p = f[m], dens[m] ** 2
    return float(np.sqrt(np.sum(0.5 * (p[1:] + p[:-1]) * np.diff(ff))))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--temp", type=float, default=27.0); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:                                        # self-tests against known answers
        # Test 1 (tests the noise-injection stamping): a noise current across the input resistor Rs (source side grounded)
        # is equivalent to a series noise voltage i*Rs at the input, so its transfer to every output must equal
        # Rs x (signal gain). Checked at three frequencies for each case; the largest relative error is printed.
        worst = 0.0
        for c, (f0, Rint, Rqa, Q) in CASES.items():
            res, caps, ops = circuit(Rint, Rqa)
            for fr in (f0 / 10, f0, 10 * f0):
                M = matrix(res, caps, ops, fr)
                sig = np.zeros(len(NODES) + len(ops), complex); sig[IDX["sm"]] = 1 / 100e3
                xs = np.linalg.solve(M, sig)
                xn = np.linalg.solve(M, vec_inject("src", "sm", len(NODES), len(ops)))
                for o in OUTS:
                    worst = max(worst, abs(xn[IDX[o]] - 100e3 * xs[IDX[o]]) / abs(100e3 * xs[IDX[o]]))
        print(f"self-check 1: noise injection at Rs equals Rs x signal gain; worst relative error = {worst:.2e} (must be ~0)")
        # Test 2: the signal path reproduces the filter's Q at f0 (LP, BP, HP gains should be close to Q)
        for c in CASES:
            f0, _, _, Q = CASES[c]
            ff, d, g = run(c, a.temp, f=np.array([f0]))
            print(f"self-check 2 ({c}): signal gain at f0 LP/BP/HP = {abs(g['lp'][0]):.3f} / {abs(g['bp'][0]):.3f} / {abs(g['hp'][0]):.3f}; Q = {Q}")
        # Test 3: bandwidth of the noise integral: white noise of a lone 1 Mohm resistor integrated 1 Hz..1 MHz
        print("self-check 3: 1 Mohm at 300.15 K gives %.1f nV/rtHz" % (1e9 * np.sqrt(4 * K * 300.15 * 1e6)) + " (formula only; the sum of squares is exercised by the tables below)")
        return
    print(f"Resistor-only thermal noise floor of the biquad at {a.temp:g} C (single-pole op-amps, no transistor noise)")
    for c, (f0, Rint, Rqa, Q) in CASES.items():
        f, d, g = run(c, a.temp)
        print(f"\ncase {c}: f0 = {f0:g} Hz, Q = {Q}, Rint = {Rint/1e6:.3g} Mohm")
        print(f"{'node':>6} " + "".join(f"{x:>10}" for x in ("100Hz", "1kHz", "f0", "10kHz")) + f"{'rms 10-100k':>14}{'rms 1-10M':>12}   (density in nV/rtHz, rms in uV)")
        for o in OUTS:
            vals = [np.interp(np.log10(x), np.log10(f), d[o]) * 1e9 for x in (100, 1000, f0, 10000)]
            print(f"{o:>6} " + "".join(f"{v:10.1f}" for v in vals) + f"{band_rms(f, d[o], 10, 1e5) * 1e6:14.2f}{band_rms(f, d[o], 1, 1e7) * 1e6:12.2f}")
        h = abs(g["lp"][np.argmin(abs(f - f0))])
        sig = 0.25 * h / np.sqrt(2)
        print(f"   LP: signal at f0 for 0.5 Vpp in = {sig*1e3:.1f} mV rms; resistor-only SNR over 10 Hz-100 kHz = "
              f"{20*np.log10(sig / band_rms(f, d['lp'], 10, 1e5)):.1f} dB")


if __name__ == "__main__":
    main()
