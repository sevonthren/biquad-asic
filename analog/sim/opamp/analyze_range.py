#!/usr/bin/env python3
"""Analyse the follower (input range) and inverting (output swing) sweeps of opamp2.

usage: analyze_range.py {follower|swing} TAG [--limit 0.010] [--brief] [--outdir out]

follower: x = input voltage,  error = Vout - Vin
swing   : x = output voltage, error = Vout - (1.8 - Vin)   (inverting, gain -1, + input at VCM)
The usable range is the contiguous stretch around 0.9 V where |error| < limit.
A device counts as saturated where |Vds| > |Vdsat| (the model's own Vdsat; it can differ
from the textbook value by tens of mV, so treat the margins as indications).
"""
import argparse, os, sys
import numpy as np

VCM = 0.9
DEVS = [("m1", "n"), ("m2", "n"), ("m3", "p"), ("m4", "p"), ("m5", "n"), ("m6a", "p"), ("m7a", "n")]
QTY = ["id", "vds", "vdsat"]
NEED = {"follower": (0.80, 1.00), "swing": (0.40, 1.40)}   # what the KHN biquad needs
PROBE = {"follower": [0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4],
         "swing":    [0.1, 0.2, 0.3, 0.4, 0.9, 1.4, 1.5, 1.6, 1.7]}


def read_table(path, nvec):
    rows = []
    with open(path) as f:
        for line in f:
            try:
                vals = [float(t) for t in line.split()]
            except ValueError:
                continue                      # header or junk line
            if vals:
                rows.append(vals)
    a = np.array(rows)
    nc = a.shape[1]
    if nc == nvec + 1:                        # wr_singlescale: x, y1..yn
        return a[:, 0], a[:, 1:]
    if nc == 2 * nvec:                        # default wrdata: x1,y1,x2,y2,...
        return a[:, 0], a[:, 1::2]
    raise ValueError(f"{path}: {nc} columns, expected {nvec + 1} or {2 * nvec}")


def load_merged(outdir, kind, tag, suffix, nvec):
    xs, ys = [], []
    for d in ("up", "dn"):
        p = os.path.join(outdir, f"{kind}_{tag}_{d}_{suffix}.dat")
        if os.path.exists(p) and os.path.getsize(p) > 0:
            x, y = read_table(p, nvec)
            xs.append(x); ys.append(y)
    if not xs:
        return None, None
    x = np.concatenate(xs); y = np.vstack(ys)
    _, idx = np.unique(np.round(x, 6), return_index=True)   # drops the duplicated 0.9 V point
    return x[idx], y[idx]


def contiguous(axis, g, centre=VCM):
    """Range around `centre` where g > 0. Returns (lo, hi, lo_hit, hi_hit); *_hit is True when
    the range ended at a real crossing, False when it just reached the end of the sweep."""
    i0 = int(np.argmin(np.abs(axis - centre)))
    if g[i0] <= 0:
        return None
    def edge(i, j):                           # g[i] > 0 >= g[j]; interpolate the zero crossing
        t = g[i] / (g[i] - g[j])
        return axis[i] + t * (axis[j] - axis[i])
    i = i0
    while i + 1 < len(axis) and g[i + 1] > 0:
        i += 1
    hi, hi_hit = (edge(i, i + 1), True) if i + 1 < len(axis) else (axis[i], False)
    i = i0
    while i - 1 >= 0 and g[i - 1] > 0:
        i -= 1
    lo, lo_hit = (edge(i, i - 1), True) if i - 1 >= 0 else (axis[i], False)
    return lo, hi, lo_hit, hi_hit


def usable_range(axis, err, p, limit):
    """Usable range = |error| < limit AND every device saturated. Returns (lo, hi, who_lo, who_hi, notes)."""
    win = contiguous(axis, limit - np.abs(err))
    if win is None:
        return None
    lo, hi, who_lo, who_hi = win[0], win[1], "error", "error"
    if p is not None:
        for k, (n, _) in enumerate(DEVS):
            r = contiguous(axis, np.abs(p[:, 3 * k + 1]) - np.abs(p[:, 3 * k + 2]))
            if r is None:
                return None
            if r[0] > lo:
                lo, who_lo = r[0], n.upper()
            if r[1] < hi:
                hi, who_hi = r[1], n.upper()
    return lo, hi, who_lo, who_hi


def fmt(r, need):
    if r is None:
        return "none (fails at 0.9 V)", False
    lo, hi, lh, hh = r
    s = f"{lo:6.3f} .. {hi:6.3f} V" + ("" if lh and hh else "   (>= : sweep end reached)")
    return s, (lo <= need[0] and hi >= need[1])


def analyse(outdir, kind, tag, limit):
    x, v = load_merged(outdir, kind, tag, "v", 2)
    if x is None:
        raise SystemExit(f"no voltage data for {kind} {tag} in {outdir}/")
    vin, vout, vtail = x, v[:, 0], v[:, 1]
    p = None
    xp, pv = load_merged(outdir, kind, tag, "p", 3 * len(DEVS))
    if xp is not None and len(xp) == len(x) and np.allclose(xp, x, atol=1e-6):
        p = pv
    elif xp is not None:
        print("warning: device-quantity data does not match the voltage sweep; ignoring it", file=sys.stderr)
    if kind == "follower":
        axis, err = vin, vout - vin
    else:
        axis, err = vout, vout - (2 * VCM - vin)
    o = np.argsort(axis, kind="stable")
    axis, err, vtail, vin, vout = axis[o], err[o], vtail[o], vin[o], vout[o]
    if p is not None:
        p = p[o]
    return axis, err, vtail, vin, vout, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["follower", "swing"])
    ap.add_argument("tag")
    ap.add_argument("--limit", type=float, default=0.010)
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--outdir", default="out")
    a = ap.parse_args()

    axis, err, vtail, vin, vout, p = analyse(a.outdir, a.kind, a.tag, a.limit)
    need = NEED[a.kind]
    win = contiguous(axis, a.limit - np.abs(err))          # error criterion only
    use = usable_range(axis, err, p, a.limit)              # error AND all devices saturated
    s, _ = fmt(win, need)
    if a.brief:
        if use is None:
            print("nan nan FAIL")
        else:
            ok = use[0] <= need[0] and use[1] >= need[1]
            print(f"{use[0]:.4f} {use[1]:.4f} {'PASS' if ok else 'FAIL'}")
        return

    name = "INPUT RANGE (unity-gain follower)" if a.kind == "follower" else "OUTPUT SWING (inverting, gain -1)"
    xname = "Vin" if a.kind == "follower" else "Vout"
    print(f"== {name}   [{a.tag}]   limit |error| < {a.limit * 1e3:.0f} mV")
    print(f"{xname} range, error criterion only        : {s}   (lenient: DC accuracy survives long after a device leaves saturation)")
    if use is None:
        print(f"{xname} range, error AND all saturated      : none")
    else:
        ok = use[0] <= need[0] and use[1] >= need[1]
        note = "" if p is not None else "   (no device data: error criterion only)"
        print(f"{xname} range, error AND all saturated      : {use[0]:6.3f} .. {use[1]:6.3f} V   <- the one to trust"
              f"   [low edge set by {use[2]}, high edge by {use[3]}]{note}")
        print(f"needed by the biquad                       : {need[0]:.2f} .. {need[1]:.2f} V   ->  {'PASS' if ok else 'FAIL'}"
              f"   (margin low {need[0] - use[0]:+.3f} V, high {use[1] - need[1]:+.3f} V)")

    if p is not None:
        print("\nsaturation range per device (|Vds| > |Vdsat|), same axis:")
        for k, (n, t) in enumerate(DEVS):
            vds, vdsat = p[:, 3 * k + 1], p[:, 3 * k + 2]
            r = contiguous(axis, np.abs(vds) - np.abs(vdsat))
            txt = "not saturated at 0.9 V" if r is None else f"{r[0]:6.3f} .. {r[1]:6.3f} V" + \
                  ("" if r[2] and r[3] else "   (to sweep end)")
            print(f"  {n.upper():4s}  {txt}")
    else:
        print("\n(no device-quantity data: pass 2 of the testbench failed; see the log in out/)")

    print(f"\n{xname:>6s} {'err mV':>8s} {'Vtail':>7s}", end="")
    if p is not None:
        print(f" {'M5 uA':>7s} {'M6 uA':>7s} {'M7 uA':>7s}  tightest device (margin mV)")
    else:
        print()
    for xv in PROBE[a.kind]:
        if xv < axis[0] - 1e-9 or xv > axis[-1] + 1e-9:
            continue
        ip = lambda y: float(np.interp(xv, axis, y))
        line = f"{xv:6.2f} {ip(err) * 1e3:8.2f} {ip(vtail):7.3f}"
        if p is not None:
            m5 = ip(p[:, 3 * 4]) * 1e6
            m6 = ip(p[:, 3 * 5]) * 1e6 * 10        # M6 is 10 parallel copies
            m7 = ip(p[:, 3 * 6]) * 1e6 * 5         # M7 is 5 parallel copies
            margins = [(ip(np.abs(p[:, 3 * k + 1]) - np.abs(p[:, 3 * k + 2])) * 1e3, DEVS[k][0].upper())
                       for k in range(len(DEVS))]
            mm = min(margins)
            line += f" {abs(m5):7.2f} {abs(m6):7.1f} {abs(m7):7.1f}  {mm[1]} ({mm[0]:.0f})"
        print(line)


if __name__ == "__main__":
    main()