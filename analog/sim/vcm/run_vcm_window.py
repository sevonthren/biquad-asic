#!/usr/bin/env python3
"""How far may VCM be from 0.9 V before an op-amp device leaves saturation?

For each VCM value, four op-amp copies at the signal extremes of the filter (0.5 Vpp input):
  inlo / inhi    follower at VCM -/+ 0.083 V   (what the summer's + input sees)
  outlo / outhi  inverting amplifier, + input at VCM, output held at VCM -/+ 0.5 V
Bias current at each point = what the generator gives there (results_bias_startup.csv).
"margin" = |Vds| - |Vdsat|, smallest over the op-amp's devices. Negative = out of saturation.

  ./run_vcm_window.py             9 key points
  ./run_vcm_window.py all         45 points, writes results_vcm_window.csv
  ./run_vcm_window.py sf,-40,1.62 ...
"""
import csv, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OPAMP = HERE.parent / "opamp" / "opamp_2stage.spice"
BIAS = HERE.parent / "bias" / "results_bias_startup.csv"
LIB = Path(os.environ.get("SKY130_LIB") or
           f"{os.environ.get('PDK_ROOT', '/usr/local/share/pdk')}/"
           f"{os.environ.get('PDK', 'sky130A')}/libs.tech/ngspice/sky130.lib.spice")
VCMS = [0.80, 0.84, 0.88, 0.90, 0.92, 0.96, 1.00]
DEVS = [("m1", "n"), ("m2", "n"), ("m3", "p"), ("m4", "p"), ("m5", "n"), ("m6a", "p"), ("m7a", "n")]
TESTS = ["inlo", "inhi", "outlo", "outhi"]
KEY = ["tt,27,1.8", "sf,-40,1.62", "fs,-40,1.62", "ss,-40,1.62", "ss,125,1.62",
       "sf,125,1.62", "fs,125,1.62", "sf,27,1.8", "fs,-40,1.98"]


def bias_current(c, t, v):
    with open(BIAS) as f:
        for r in csv.DictReader(f):
            if (r["corner"], int(r["temp_C"]), float(r["vdd"]), float(r["r_scale"])) == (c, t, v, 1.0):
                return float(r["i_dc_uA"])
    sys.exit(f"no bias current for {c} {t} {v} in {BIAS}")


def run(point):
    c, t, v = point.split(",")
    t, v = int(t), float(v)
    ib = bias_current(c, t, v)
    n = [f"* VCM window {c} {t} C {v} V", f".lib {LIB} {c}", f".include {OPAMP}", f".temp {t}",
         f"Vdd vdd 0 {v}"]
    ctl = [".control", "op"]
    for k, vcm in enumerate(VCMS):
        n.append(f"Vcm{k} vcm{k} 0 {vcm}")
        level = {"inlo": vcm - 0.083, "inhi": vcm + 0.083, "outlo": vcm + 0.5, "outhi": vcm - 0.5}
        for tag in TESTS:
            s = f"{tag}{k}"
            n.append(f"Vs{s} s{s} 0 {level[tag]:.3f}")
            if tag.startswith("in"):
                n.append(f"X{s} s{s} o{s} o{s} vdd 0 opamp2 ib={ib}u")
            else:
                n += [f"X{s} vcm{k} m{s} o{s} vdd 0 opamp2 ib={ib}u",
                      f"Ri{s} s{s} m{s} 100k", f"Rf{s} m{s} o{s} 100k"]
            n += [f"Cl{s} o{s} 0 12p", f"Rl{s} o{s} vcm{k} 100k"]
            for name, typ in DEVS:
                d = f"@m.x{s}.x{name}.msky130_fd_pr__{typ}fet_01v8"
                ctl += [f"let x = abs({d}[vds]) - abs({d}[vdsat])", f"echo RES {k} {tag} {name} $&x"]
    cir, log = OUT / f"vcm_{c}_{t}_{v}.cir", OUT / f"vcm_{c}_{t}_{v}.log"
    cir.write_text("\n".join(n + ctl + [".endc", ".end", ""]))
    log.unlink(missing_ok=True)
    subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    text = log.read_text(errors="replace") if log.exists() else ""
    res = {}
    for line in text.splitlines():
        f = line.split()
        if len(f) == 5 and f[0] == "RES":
            res.setdefault((int(f[1]), f[2]), []).append((float(f[4]), f[3].upper()))
    if len(res) != len(VCMS) * len(TESTS) or any(len(x) != len(DEVS) for x in res.values()):
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(text.splitlines()[-25:]))
    rows = []
    for k, vcm in enumerate(VCMS):
        row = dict(corner=c, temp_C=t, vdd=v, ib_uA=ib, vcm_V=vcm)
        for tag in TESTS:
            val, dev = min(res[k, tag])
            row[f"{tag}_mV"], row[f"{tag}_dev"] = round(val * 1e3, 1), dev
        rows.append(row)
    return rows


def main():
    args = sys.argv[1:]
    if args == ["all"]:
        points = [f"{c},{t},{v}" for c in ("tt", "ss", "ff", "sf", "fs")
                  for t in (-40, 27, 125) for v in (1.62, 1.8, 1.98)]
    else:
        points = args or KEY
    for p in (LIB, OPAMP, BIAS):
        if not p.exists():
            sys.exit(f"not found: {p}")
    OUT.mkdir(parents=True, exist_ok=True)
    rows, start = [], time.time()
    for n, p in enumerate(points, 1):
        print(f"[{n}/{len(points)}] {p} ...", flush=True)
        rows += run(p)
        print(f"[{n}/{len(points)}] done, about {(time.time() - start) / n * (len(points) - n) / 60:.1f} min left")

    print("\n== worst margin (mV) over the points run")
    print("  VCM_V |  in low  in high  out low  out high | points with a margin below -2 mV")
    for vcm in VCMS:
        s = [r for r in rows if r["vcm_V"] == vcm]
        bad = sum(min(r[f"{t}_mV"] for t in TESTS) < -2 for r in s)
        print(f"  {vcm:5.2f} |" + "".join(f"  {min(r[f'{t}_mV'] for r in s):7.1f}" for t in TESTS)
              + f" | {bad} of {len(s)}")
    name = HERE / "results_vcm_window.csv" if args == ["all"] else OUT / "vcm_window_last.csv"
    with open(name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"\nwritten: {name}")


if __name__ == "__main__":
    main()
