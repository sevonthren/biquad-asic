#!/usr/bin/env python3
"""Summarise the op-amp noise breakdown written by run_opamp_noise.sh.

usage: analyze_opamp_noise.py TAG [--detail LABEL] [--outdir out]
Per size variant: input-referred noise integrated over 10 Hz-1 kHz and 1 kHz-100 kHz, density at a few frequencies, the 1/f corner,
and the operating-point quantities that decide the trade-off (offset, M5 and M1 saturation margins at 0.9 V).
Then, for the baseline (or --detail LABEL), the per-device / per-mechanism contributions in each band, read generically from the
raw files (units are detected: ngspice may store V or V^2).
"""
import argparse, os, re, sys
import numpy as np

BANDS = {"lo": "10 Hz-1 kHz", "mid": "1 kHz-100 kHz"}
LIMITS = {"lo": (10.0, 1e3), "mid": (1e3, 1e5)}
GROUPS = [("pair M1+M2", ("M1", "M2")), ("mirror M3+M4", ("M3", "M4")), ("tail M5", ("M5",)),
          ("stage 2 M6", ("M6A", "M6B", "M6C", "M6D", "M6E", "M6F", "M6G", "M6H", "M6I", "M6J", "M6")),
          ("sink M7", ("M7A", "M7B", "M7C", "M7D", "M7E", "M7", "M7A")), ("bias M8", ("M8",))]


def read_table(path, nvec=2):
    rows = []
    for line in open(path):
        try:
            vals = [float(t) for t in line.split()]
        except ValueError:
            continue
        if vals: rows.append(vals)
    a = np.array(rows); nc = a.shape[1]
    if nc == nvec + 1: return a[:, 0], a[:, 1:]
    if nc == 2 * nvec: return a[:, 0], a[:, 1::2]
    raise ValueError(f"{path}: {nc} columns")


def clean(name):
    """ngspice writes names like v(onoise_total): strip the wrapper"""
    m = re.match(r"^[vi]\((.*)\)$", name)
    return m.group(1) if m else name


def read_raw_multi(path):
    """ascii raw file -> (names, array points x variables); real data only (complex parts are dropped)"""
    names, toks, mode = [], [], None
    for ln in open(path, errors="replace").read().splitlines():
        if ln.startswith("Variables:"): mode = "v"
        elif ln.startswith("Values:"): mode = "x"
        elif mode == "v" and ln.strip(): names.append(clean(ln.split()[1]))
        elif mode == "x" and ln.strip(): toks += ln.split()
    nv = len(names); step = nv + 1
    pts = len(toks) // step
    arr = np.array([[float(t.split(",")[0]) for t in toks[p * step + 1:(p + 1) * step]] for p in range(pts)])
    return names, arr


def read_raw(path):
    names, arr = read_raw_multi(path)
    return dict(zip(names, arr[0])) if len(arr) else {}


def spectral_contributions(path, lo, hi):
    """per-device power in [lo, hi] from a multi-point spectra raw file, or None"""
    names, arr = read_raw_multi(path)
    if "frequency" not in names or "onoise_spectrum" not in names: return None, "no frequency/onoise_spectrum in the spectra raw file"
    f = arr[:, names.index("frequency")]; spec = arr[:, names.index("onoise_spectrum")]
    skip = ("frequency", "onoise_spectrum", "inoise_spectrum")
    cand = [k for k in names if "noise" in k.lower() and k not in skip]
    on = [k for k in cand if k.lower().startswith("onoise")]
    cand = on or cand
    if not cand: return None, "names in the spectra raw file: " + ", ".join(names[:14])
    i = int(np.argmin(abs(f - 1000.0)))
    s1 = sum(arr[i, names.index(k)] for k in cand); s2 = sum(arr[i, names.index(k)] ** 2 for k in cand)
    sq = spec[i] ** 2
    if abs(s1 - sq) / sq < 0.15: pw, note = (lambda v: v), "spectral values are V^2/Hz"
    elif abs(s2 - sq) / sq < 0.15: pw, note = (lambda v: v * v), "spectral values are V/rtHz"
    else: pw, note = (lambda v: v), "unit unclear; assuming V^2/Hz"
    m = (f >= lo) & (f <= hi); out = {}
    for k in cand:
        y = pw(arr[m, names.index(k)]); ff = f[m]
        out[k] = float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(ff)))
    return out, note


def at(f, d, x):
    return float(10 ** np.interp(np.log10(x), np.log10(f), np.log10(d)))


def corner_1f(f, d):
    """frequency where density^2 = 2 x white floor^2 (floor = minimum between 3 kHz and 300 kHz)"""
    m = (f >= 3e3) & (f <= 3e5)
    fl = d[m].min(); ifl = np.where(m)[0][np.argmin(d[m])]
    if at(f, d, 3e4) / at(f, d, 3e5) > 1.25: return float("nan")   # still falling by more than 25 % over the last decade: no white floor
    p = d ** 2 / (2 * fl ** 2)
    for i in range(ifl, 0, -1):
        if p[i - 1] >= 1 > p[i] or p[i] >= 1:
            j = i
            while j > 0 and p[j] >= 1: j -= 1
            if p[j] >= 1: return float(f[0])
            t = (1 - p[j]) / (p[j + 1] - p[j]) if p[j + 1] != p[j] else 0
            return float(10 ** (np.log10(f[j]) + t * (np.log10(f[j + 1]) - np.log10(f[j]))))
    return float(f[0])


def group_pw(pw):
    out = {}
    for k, v in pw.items():
        dm = re.search(r"(?:^|[._])x?(m\d+[a-z]?)(?=[._]|$)", k, re.I)
        dev = dm.group(1).upper() if dm else re.sub(r"^onoise_?(total_?)?", "", k, flags=re.I)
        mech = k.rsplit("_", 1)[-1].lower()
        mech = {"id": "thermal", "1overf": "flicker"}.get(mech, mech if mech in ("rd", "rs", "sc", "fn") else "total")
        out[(dev, mech)] = out.get((dev, mech), 0.0) + v
    return out


def contributions(raw):
    """-> (dict (device, mechanism) -> power V^2, total V^2, note)"""
    tot = raw.get("onoise_total")
    cand = {k: v for k, v in raw.items() if "noise" in k.lower() and k not in ("onoise_total", "inoise_total")}
    on = {k: v for k, v in cand.items() if k.lower().startswith("onoise")}
    cand = on or cand
    if tot is None or not cand:
        return None, tot, "names in the raw file: " + ", ".join(list(raw)[:12])
    s1 = sum(cand.values()); s2 = sum(v * v for v in cand.values()); T2 = tot ** 2
    if abs(s1 - T2) / T2 < 0.15:
        pw, note = dict(cand), "values are V^2"
    else:
        kf = s2 / T2; kr = round(kf)
        if kr >= 1 and abs(kf - kr) / kr < 0.1:                       # volts rms; each contribution may be listed kr times
            pw = {n: v * v / kr for n, v in cand.items()}
            note = "values are V rms" + (f", every contribution is listed {kr}x (powers divided by {kr})" if kr > 1 else "")
        else:
            pw = {n: v * v for n, v in cand.items()}
            note = f"unit unclear (sum {s1:.3g}, sum of squares {s2:.3g}, total^2 {T2:.3g}); assuming V rms, shares not reliable"
    return group_pw(pw), tot, note


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--detail", default=None); ap.add_argument("--outdir", default="out")
    a = ap.parse_args(); od = a.outdir
    variants = [l.strip().split("|", 1) for l in open(os.path.join(od, "onz_variants.txt")) if l.strip()]
    res, op = {}, {}
    for line in open(os.path.join(od, f"onz_{a.tag}.log"), errors="replace"):
        t = line.split()
        try:
            if len(t) == 5 and t[0] == "RES": res[(t[1], t[2])] = float(t[4])
            if len(t) == 4 and t[0] == "OP": op[(t[1], t[2])] = float(t[3])
        except ValueError:
            pass
    base = variants[0][0]
    print(f"== OP-AMP NOISE (unity-gain follower, input-referred), size variants   [{a.tag}]")
    print(f"{'variant':>10} {'parameters':<22} {'pair um2':>8} | {'10-1k uV':>8} {'1k-100k':>8} {'10-100k':>8} {'vs base':>7} | "
          f"{'100Hz':>6} {'1kHz':>6} {'10kHz':>6} {'1/f fc Hz':>9} | {'offs mV':>7} {'M5 mrg':>7} {'(d)':>6} {'M1 mrg':>7}")
    ref = None
    for label, params in variants:
        p = dict(w1=12.0, l1=1.0); p.update({k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", params)})
        lo, mid = res.get((label, "lo")), res.get((label, "mid"))
        comb = None if lo is None or mid is None else np.sqrt(lo ** 2 + mid ** 2) * 1e6
        if label == base: ref = comb
        sp = os.path.join(od, f"onz_{a.tag}_{label}_spec.dat")
        if os.path.exists(sp):
            f, y = read_table(sp); d = y[:, 1]
            dens = [at(f, d, x) * 1e9 for x in (100, 1000, 10000)]; fc = corner_1f(f, d)
        else:
            dens, fc = [float("nan")] * 3, float("nan")
        m5 = op.get((label, "m5_margin_mV")); m5b = op.get((base, "m5_margin_mV"))
        print(f"{label:>10} {params or '(defaults)':<22} {2 * p['w1'] * p['l1']:8.0f} | "
              f"{(lo or float('nan')) * 1e6:8.2f} {(mid or float('nan')) * 1e6:8.2f} {comb if comb is not None else float('nan'):8.2f} "
              f"{(comb / ref if (comb is not None and ref) else float('nan')):7.2f} | {dens[0]:6.1f} {dens[1]:6.1f} {dens[2]:6.1f} {('no floor' if fc != fc else format(fc, '9.0f')):>9} | "
              f"{op.get((label, 'offset_mV'), float('nan')):7.2f} {m5 if m5 is not None else float('nan'):7.1f} "
              f"{(m5 - m5b) if (m5 is not None and m5b is not None) else float('nan'):6.1f} {op.get((label, 'm1_margin_mV'), float('nan')):7.1f}")
    print("(noise in uV rms and densities in nV/rtHz, referred to the input; 'M5 mrg' = |Vds|-|Vdsat| of the tail transistor at 0.9 V input, "
          "typical corner margin was about 129 mV; 'd' = change against the baseline)")

    comb = {}
    for label_, params_ in variants:
        lo_, mid_ = res.get((label_, "lo")), res.get((label_, "mid"))
        if lo_ is not None and mid_ is not None: comb[label_] = float(np.sqrt(lo_ ** 2 + mid_ ** 2))
    if all(k in comb for k in (base, "w1x2", "w1x4")):
        x = np.array([1.0, 0.5, 0.25]); y = np.array([(comb[k] / comb[base]) ** 2 for k in (base, "w1x2", "w1x4")])
        (ca, cb), *_ = np.linalg.lstsq(np.column_stack([x, np.ones(3)]), y, rcond=None)
        print(f"\ninferred from the input-pair scaling (power = a/area + b over 10 Hz-100 kHz): {100 * ca / (ca + cb):.0f} % of the baseline noise power "
              f"scales as 1/(pair area), {100 * cb / (ca + cb):.0f} % does not; largest fit residual {np.max(abs(np.column_stack([x, np.ones(3)]) @ [ca, cb] - y)):.3f} (in baseline power units)")
    if "m3l2" in comb:
        r = comb["m3l2"] / comb[base]
        print(f"inferred mirror share (doubling M3/M4 area should halve their flicker power): about {100 * 2 * (1 - r * r):.0f} % of the baseline power")

    label = a.detail or base
    print(f"\n== per-device contributions for variant '{label}' (share of the noise POWER in each band)")
    for band, title in BANDS.items():
        rp = os.path.join(od, f"onz_{a.tag}_{label}_{band}.raw")
        if not os.path.exists(rp):
            print(f"  [{title}] no raw file"); continue
        contrib, tot, note = contributions(read_raw(rp))
        sp = os.path.join(od, f"onz_{a.tag}_{label}_specplot.raw")
        if contrib is None and os.path.exists(sp):
            pw, note2 = spectral_contributions(sp, *LIMITS[band])
            if pw:
                contrib = group_pw(pw); tot = float(np.sqrt(sum(contrib.values()))); note = note2 + ", taken from the spectra plot"
            else:
                note = note + "; " + str(note2)
        if contrib is None:
            print(f"  [{title}] could not read per-device vectors ({note})"); continue
        tp = sum(contrib.values())
        print(f"\n  [{title}]  total {tot * 1e6:.2f} uV rms; {note}; vectors found: {len(contrib)}")
        rows = sorted(contrib.items(), key=lambda kv: -kv[1])[:8]
        for (dev, mech), v in rows:
            print(f"    {dev:>8} {mech:<8} {np.sqrt(v) * 1e6:8.2f} uV  {100 * v / tp:5.1f} %")
        grp = {}
        for (dev, mech), v in contrib.items():
            g = next((gn for gn, mem in GROUPS if dev in mem), "other / resistors")
            grp[g] = grp.get(g, 0.0) + v
        print("    by group: " + ", ".join(f"{g} {100 * v / tp:.0f} %" for g, v in sorted(grp.items(), key=lambda kv: -kv[1]) if v > 0))


if __name__ == "__main__":
    main()
