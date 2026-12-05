#!/usr/bin/env python3
"""Reads out/char_{n,p}_L<L>.txt (columns: id, gm, gds; ngspice wrdata format)
and prints, for several gm/Id targets, the numbers needed for sizing (W = 10 um data)."""
import sys
import numpy as np

W_UM = 10.0
TARGETS = (8, 12, 16, 20)


def load(path):
    a = np.loadtxt(path)
    # wrdata writes (x, y) pairs per vector; some versions write one x then the y columns
    if a.shape[1] % 2 == 0:
        x, cols = a[:, 0], [a[:, k] for k in range(1, a.shape[1], 2)]
    else:
        x, cols = a[:, 0], [a[:, k] for k in range(1, a.shape[1])]
    return x, cols[0], cols[1], cols[2]


def table(dev, L):
    vg, i, gm, gds = load(f"out/char_{dev}_L{L}.txt")
    ok = (i > 1e-12) & (gm > 0) & (gds > 0)
    vg, i, gm, gds = vg[ok], i[ok], gm[ok], gds[ok]
    gmid = gm / i
    rows = []
    for t in TARGETS:
        k = int(np.argmin(np.abs(gmid - t)))
        if abs(gmid[k] - t) > 1.5:
            rows.append(f"   gm/Id = {t:2d}: not reached")
            continue
        vgs = vg[k] if dev == "n" else 1.8 - vg[k]
        rows.append(f"   gm/Id = {t:2d}: |Vgs| {vgs:5.3f} V   Id/W {1e6*i[k]/W_UM:7.3f} uA/um"
                    f"   gm/gds {gm[k]/gds[k]:6.1f}   Vdsat~{2/gmid[k]:5.3f} V")
    return rows


def main():
    for dev, name in (("n", "NMOS sky130_fd_pr__nfet_01v8"), ("p", "PMOS sky130_fd_pr__pfet_01v8")):
        for L in ("0.5", "1", "2"):
            print(f"{name}, L = {L} um, Vds = 0.9 V")
            try:
                print("\n".join(table(dev, L)))
            except OSError:
                print("   (no data)")
            print()


if __name__ == "__main__":
    main()
