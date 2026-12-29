#!/usr/bin/env python3
"""Supply ripple reaching the op-amp bias, against a capacitor from the bias node (M8 gate) to ground.

Ripple here = change of M8's channel current, gm * v(nc) / I, in % per volt of ripple on VDD.
(The capacitor is outside the generator's feedback loop.) Same circuit as run_bias_startup.py.

  ./run_bias_cap.py          all corners (15 launches), writes results_bias_cap.csv
  ./run_bias_cap.py ff -40   one corner and temperature
"""
import csv, subprocess, sys, time
import run_bias_startup as B

CAPS = [0, 1, 2, 5, 10]          # pF
FREQS = ["1k", "1meg", "10meg"]


def run(corner, temp):
    n = [f"* bias ripple vs capacitor: {corner} {temp} C", f".lib {B.LIB} {corner}", f".temp {temp}"]
    keys = []
    for iv, v in enumerate(B.VDDS):
        n.append(f"Vac{iv} vac{iv} 0 DC {v} AC 1")
        for ir, sc in enumerate(B.SCALES):
            for cap in CAPS:
                s = f"_{iv}{ir}_{cap}"
                keys.append((s, v, sc, cap))
                n += B.core(s, f"vac{iv}", sc)
                if cap:
                    n.append(f"Cf{s} nc{s} 0 {cap}p")
                n.append(f".nodeset v(cs{s})=0.64 v(cg{s})=1.41 v(cp{s})={v - 0.68:.2f} v(su{s})=0.01")
    c = [".control", "op"]
    for s, *_ in keys:
        dev = f"@m.xmc{s}.msky130_fd_pr__nfet_01v8"
        c += [f"let g{s} = {dev}[gm] / {dev}[id]", f"let y{s} = g{s}", f"echo G {s} $&y{s}"]
    c.append("ac dec 20 100 1G")
    for s, *_ in keys:
        c += [f"let m = mag(v(nc{s}))", "let pk = vecmax(m)", "meas ac fpk max_at m from=100 to=1g"]
        c += [f"meas ac r{i} find m at={f}" for i, f in enumerate(FREQS)]
        c.append(f"echo A {s} $&pk $&fpk $&r0 $&r1 $&r2")
    c.append(".endc")
    stem = f"cap_{corner}_{temp}"
    cir, log = B.OUT / f"{stem}.cir", B.OUT / f"{stem}.log"
    cir.write_text("\n".join(n + c + [".end", ""]))
    log.unlink(missing_ok=True)
    subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=B.OUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    text = log.read_text(errors="replace") if log.exists() else ""
    g, a = {}, {}
    for line in text.splitlines():
        f = line.split()
        if len(f) == 3 and f[0] == "G":
            g[f[1]] = float(f[2])
        elif len(f) == 7 and f[0] == "A":
            a[f[1]] = [float(x) for x in f[2:]]
    rows = []
    try:
        for s, v, sc, cap in keys:
            pk, fpk, *r = a[s]
            row = dict(corner=corner, temp_C=temp, vdd=v, r_scale=sc, cap_pF=cap,
                       peak_pct_per_V=round(100 * g[s] * pk, 2), peak_MHz=round(fpk / 1e6, 2))
            for name, x in zip(FREQS, r):
                row[f"at_{name}_pct_per_V"] = round(100 * g[s] * x, 2)
            rows.append(row)
    except (KeyError, ValueError):
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(text.splitlines()[-30:]))
    return rows


def main():
    if not B.LIB.exists():
        sys.exit(f"not found: {B.LIB}")
    B.OUT.mkdir(exist_ok=True)
    one = sys.argv[1:]
    jobs = [(one[0], int(one[1]))] if one else [(c, t) for c in B.CORNERS for t in B.TEMPS]
    rows, start = [], time.time()
    for k, (c, t) in enumerate(jobs, 1):
        print(f"[{k}/{len(jobs)}] corner {c}, {t} C ...", flush=True)
        rows += run(c, t)
        print(f"[{k}/{len(jobs)}] done, about {(time.time() - start) / k * (len(jobs) - k) / 60:.1f} min left")
    print("\n== worst over the points run, % of bias current per volt of VDD ripple")
    print("  cap_pF   at 1k  at 1meg  at 10meg     peak   peak frequency range (MHz)")
    for cap in CAPS:
        s = [r for r in rows if r["cap_pF"] == cap]
        print(f"  {cap:6d}" + "".join(f"  {max(r[f'at_{f}_pct_per_V'] for r in s):7.1f}" for f in FREQS)
              + f"  {max(r['peak_pct_per_V'] for r in s):7.1f}   "
              f"{min(r['peak_MHz'] for r in s):.3g} .. {max(r['peak_MHz'] for r in s):.3g}")
    name = B.OUT / "bias_cap_last.csv" if one else B.HERE / "results_bias_cap.csv"
    with open(name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"\nwritten: {name}")


if __name__ == "__main__":
    main()
