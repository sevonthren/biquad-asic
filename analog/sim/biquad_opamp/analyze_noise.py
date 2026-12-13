#!/usr/bin/env python3
"""Analyse the biquad noise spectra written by run_noise.sh and compare them with the resistor-only prediction.

usage: analyze_noise.py TAG --case c1|c2|c3 [--temp 27] [--amp 0.25] [--outdir out]
Reads out/noise_TAG_<node>.dat (columns: frequency, output noise V/rtHz, input-referred noise V/rtHz) for hp, bp, lp,
notch and the RES totals in out/noise_TAG.log. Prints, per node: output noise density at 100 Hz, 1 kHz, f0 and 10 kHz,
integrated rms over 10 Hz-100 kHz and over the full sweep (1 Hz-10 MHz), the ratio to the resistor-only prediction and the
implied transistor contribution, and for LP/BP/HP the signal-to-noise ratio for a sine of the given amplitude at f0.
|H(f)| (input to node) is taken as output noise / input-referred noise, which is how ngspice defines the latter.
"""
import argparse, os, re, sys
import numpy as np

import predict_noise as pn

NODES = ["hp", "bp", "lp", "notch"]


def read_table(path, nvec=2):
    rows = []
    with open(path) as f:
        for line in f:
            try:
                vals = [float(t) for t in line.split()]
            except ValueError:
                continue
            if vals:
                rows.append(vals)
    a = np.array(rows); nc = a.shape[1]
    if nc == nvec + 1:
        return a[:, 0], a[:, 1:]
    if nc == 2 * nvec:
        return a[:, 0], a[:, 1::2]
    raise ValueError(f"{path}: {nc} columns, expected {nvec + 1} or {2 * nvec}")


def band_rms_fine(f, d, lo, hi, ppd=200):
    """integrate density^2 over [lo, hi] with log-log interpolation onto a fine grid"""
    lo, hi = max(lo, f[0]), min(hi, f[-1])
    g = np.logspace(np.log10(lo), np.log10(hi), int(ppd * np.log10(hi / lo)) + 2)
    dd = 10 ** np.interp(np.log10(g), np.log10(f), np.log10(d))
    p = dd ** 2
    return float(np.sqrt(np.sum(0.5 * (p[1:] + p[:-1]) * np.diff(g))))


def trapz_total(f, d):
    p = d ** 2
    return float(np.sqrt(np.sum(0.5 * (p[1:] + p[:-1]) * np.diff(f))))


def at(f, d, x):
    return float(10 ** np.interp(np.log10(x), np.log10(f), np.log10(d)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag"); ap.add_argument("--case", required=True, choices=list(pn.CASES))
    ap.add_argument("--temp", type=float, default=27.0); ap.add_argument("--amp", type=float, default=0.25)
    ap.add_argument("--outdir", default="out")
    a = ap.parse_args()
    f0, Rint, Rqa, Q = pn.CASES[a.case]

    meas = {}
    for n in NODES:
        p = os.path.join(a.outdir, f"noise_{a.tag}_{n}.dat")
        if os.path.exists(p) and os.path.getsize(p) > 0:
            f, y = read_table(p); meas[n] = (f, y[:, 0], y[:, 1])
    if not meas:
        raise SystemExit("no spectrum files found")
    tot = {}
    logp = os.path.join(a.outdir, f"noise_{a.tag}.log")
    if os.path.exists(logp):
        for line in open(logp, errors="replace"):
            m = re.match(r"RES\s+(\S+)\s+(\S+)\s+(\S+)", line.strip())
            if m:
                try: tot[(m.group(1), m.group(2))] = float(m.group(3))
                except ValueError: pass

    fp, dp, gp = pn.run(a.case, a.temp)
    print(f"== NOISE [{a.tag}]  case {a.case}: f0 = {f0:g} Hz, Q = {Q}  (density in nV/rtHz, rms in uV)")
    print(f"{'node':>6} {'100Hz':>8} {'1kHz':>8} {'f0':>8} {'10kHz':>8} | {'rms 10-100k':>11} {'resistor-only':>13} {'ratio':>6} {'transistors':>11} | {'rms 1-10M':>10}")
    for n in NODES:
        if n not in meas:
            print(f"{n:>6}  (no data)"); continue
        f, on, inn = meas[n]
        dens = [at(f, on, x) * 1e9 for x in (100, 1000, f0, 10000)]
        r_m = band_rms_fine(f, on, 10, 1e5) * 1e6
        r_p = pn.band_rms(fp, dp[n], 10, 1e5) * 1e6
        extra = np.sqrt(max(r_m ** 2 - r_p ** 2, 0.0))
        full = band_rms_fine(f, on, f[0], f[-1]) * 1e6
        print(f"{n:>6} " + "".join(f"{v:8.1f}" for v in dens) + f" | {r_m:11.2f} {r_p:13.2f} {r_m / r_p:6.2f} {extra:11.2f} | {full:10.2f}")
    print("('transistors' = sqrt(measured^2 - resistor-only^2): what the transistors add, assuming independent sources)")

    print(f"\nsignal-to-noise for a {a.amp:g} V-amplitude sine at f0 ({2 * a.amp:g} Vpp), noise integrated over 10 Hz-100 kHz:")
    for n in ("lp", "bp", "hp"):
        if n not in meas: continue
        f, on, inn = meas[n]
        h = at(f, on, f0) / at(f, inn, f0)                      # |H(f0)| from the two noise spectra
        sig = a.amp * h / np.sqrt(2)
        r = band_rms_fine(f, on, 10, 1e5)
        print(f"  {n:>3}: |H(f0)| = {h:6.3f}, signal {sig * 1e3:7.2f} mV rms, noise {r * 1e6:7.2f} uV rms -> SNR {20 * np.log10(sig / r):5.1f} dB")

    print("\ninput-referred noise density (nV/rtHz) = output noise / |H| of that node; large where |H| is small:")
    for n in NODES:
        if n not in meas: continue
        f, on, inn = meas[n]
        print(f"  {n:>6}: 1 kHz {at(f, inn, 1000) * 1e9:9.1f}   f0 {at(f, inn, f0) * 1e9:9.1f}   10 kHz {at(f, inn, 10000) * 1e9:9.1f}")

    print("\ncross-check against ngspice's own totals over the whole sweep (uV rms):")
    for n in NODES:
        if n not in meas or (n, "onoise_total") not in tot: continue
        f, on, inn = meas[n]
        mine = trapz_total(f, on) * 1e6; theirs = tot[(n, "onoise_total")] * 1e6
        print(f"  {n:>6}: ngspice {theirs:9.2f}   this script (trapezoid on the same points) {mine:9.2f}   difference {100 * (mine / theirs - 1):+5.1f} %")
    if not tot:
        print("  (no RES lines in the log: the totals could not be read; the spectra above are unaffected)")


if __name__ == "__main__":
    main()
