#!/usr/bin/env python3
"""Compare finished biquad noise runs side by side.
usage: compare_noise.py LABEL [LABEL ...] [--corner tt] [--temp 27] [--vdd 1.8] [--amp 0.25] [--outdir out]
LABEL 'base' means the run without a label; any other label is the LABEL used for run_noise.sh.
Prints, per case, the integrated output noise 10 Hz-100 kHz per node (uV rms), the LP signal-to-noise ratio for a sine of the given
amplitude at f0, and the change against the first label.
"""
import argparse, os
import numpy as np
import predict_noise as pn
from analyze_noise import read_table, band_rms_fine, at

NODES = ["hp", "bp", "lp", "notch"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("labels", nargs="+")
    ap.add_argument("--corner", default="tt"); ap.add_argument("--temp", default="27"); ap.add_argument("--vdd", default="1.8")
    ap.add_argument("--amp", type=float, default=0.25); ap.add_argument("--outdir", default="out")
    a = ap.parse_args()
    for case, (f0, *_rest) in pn.CASES.items():
        res = {}
        for lab in a.labels:
            tag = f"{case}_{'' if lab == 'base' else lab + '_'}{a.corner}_{a.temp}_{a.vdd}"
            row = {}
            for n in NODES:
                p = os.path.join(a.outdir, f"noise_{tag}_{n}.dat")
                if os.path.exists(p) and os.path.getsize(p) > 0:
                    f, y = read_table(p); row[n] = (f, y[:, 0], y[:, 1])
            if row: res[lab] = row
        if not res:
            print(f"case {case}: no data for the requested labels"); continue
        print(f"\ncase {case} (f0 = {f0:g} Hz): output noise 10 Hz-100 kHz in uV rms, LP SNR for {2 * a.amp:g} Vpp at f0")
        print(f"{'label':>10} " + "".join(f"{n:>9}" for n in NODES) + f"{'LP SNR dB':>11}{'dSNR':>7}")
        ref = None
        for lab, row in res.items():
            vals = [band_rms_fine(*row[n][:2], 10, 1e5) * 1e6 if n in row else float("nan") for n in NODES]
            snr = float("nan")
            if "lp" in row:
                f, on, inn = row["lp"]
                sig = a.amp * (at(f, on, f0) / at(f, inn, f0)) / np.sqrt(2)
                snr = 20 * np.log10(sig / band_rms_fine(f, on, 10, 1e5))
            if ref is None: ref = snr
            print(f"{lab:>10} " + "".join(f"{v:9.2f}" for v in vals) + f"{snr:11.1f}{snr - ref:+7.1f}")


if __name__ == "__main__":
    main()
