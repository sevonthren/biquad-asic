#!/usr/bin/env python3
"""Compares three bias-current generators. EXPLORATION ONLY: ideal wires, no start-up circuits
(.nodeset gives the solver a hint instead), no stability check.

  A  resistor from VDD into a diode NMOS           I ~ (VDD - Vgs) / R
  B  beta multiplier (NMOS 1:4, resistor in the source of the big one)
  C  Vgs-referenced: one NMOS Vgs forced across R  I ~ Vgs / R

Each delivers its current into a copy of the op-amp's bias diode M8 (W5 L1).
Sweep: 5 MOS corners x resistor -15/0/+15 % x 3 temperatures x 3 supplies (15 ngspice launches).

  ./run_bias_gen.py          full sweep, writes results_bias_gen.csv
  ./run_bias_gen.py tt 0     one launch (corner, resistor shift)
"""
import csv, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
LIB = Path(os.environ.get("SKY130_LIB") or
           f"{os.environ.get('PDK_ROOT', '/usr/local/share/pdk')}/"
           f"{os.environ.get('PDK', 'sky130A')}/libs.tech/ngspice/sky130.lib.spice")
CORNERS, SHIFTS = ["tt", "ss", "ff", "sf", "fs"], [-0.15, 0.0, 0.15]
TEMPS, VDDS = [-40, 27, 125], [1.62, 1.8, 1.98]
CANDS = ["a", "b", "c"]
FREQS = ["1k", "100k", "1meg"]
NAMES = {"a": "A resistor from VDD", "b": "B beta multiplier", "c": "C Vgs / R"}

N, P, R = ("sky130_fd_pr__nfet_01v8", "sky130_fd_pr__pfet_01v8_lvt",
           "sky130_fd_pr__res_xhigh_po")
# resistor lengths in um (w = 1.41), tuned for 10 uA at tt, 27 C, 1.8 V
LA, LB, LC = 74.3, 5.50, 44.27

CIRCUIT = f"""Vdd vdd 0 DC 1.8 AC 1
* probe: shows that the resistor shift really reaches the model
Vpr pr 0 0.5
Xpr pr 0 0 {R} w=1.41 l=70.3
* A
Xra vdd xa 0 {R} w=1.41 l={LA}
Vma xa na 0
XMa na na 0 0 {N} W=5 L=1
* B
XB1 b1 b2 vdd vdd {P} W=8 L=2
XB2 b2 b2 vdd vdd {P} W=8 L=2
XB3 xb b2 vdd vdd {P} W=8 L=2
XB4 b1 b1 0 0 {N} W=5 L=2
XB5a b2 b1 bs 0 {N} W=5 L=2
XB5b b2 b1 bs 0 {N} W=5 L=2
XB5c b2 b1 bs 0 {N} W=5 L=2
XB5d b2 b1 bs 0 {N} W=5 L=2
Xrb bs 0 0 {R} w=1.41 l={LB}
Vmb xb nb 0
XMb nb nb 0 0 {N} W=5 L=1
* C
XC1 cg cp vdd vdd {P} W=16 L=2
XC2 cp cp vdd vdd {P} W=16 L=2
XC3 xc cp vdd vdd {P} W=16 L=2
XC4 cg cs 0 0 {N} W=10 L=1
XC5 cp cg cs 0 {N} W=10 L=1
Xrc cs 0 0 {R} w=1.41 l={LC}
Vmc xc nc 0
XMc nc nc 0 0 {N} W=5 L=1
.nodeset v(b1)=0.73 v(b2)=1.02 v(bs)=0.08 v(cs)=0.64 v(cg)=1.42 v(cp)=1.11
"""


def netlist(corner, shift):
    c = [".control"]
    for t in TEMPS:
        for v in VDDS:
            c += [f"set temp = {t}", f"alter Vdd dc = {v}", "op",
                  "let ia = i(vma)", "let ib = i(vmb)", "let ic = i(vmc)",
                  "let rp = -0.5 / i(vpr)",
                  f"echo DC {t} {v} $&ia $&ib $&ic $&rp"]
            if v == 1.8:                      # supply-ripple sensitivity at nominal supply
                for f in FREQS:
                    c += [f"ac lin 1 {f} {f}",
                          "let sa = mag(i(vma))", "let sb = mag(i(vmb))", "let sc = mag(i(vmc))",
                          f"echo AC {t} {f} $&sa $&sb $&sc"]
    c.append(".endc")
    head = [f"* bias generator compare: {corner}, resistor shift {shift:+.2f} (run_bias_gen.py)",
            f".lib {LIB} {corner}",
            f".param sky130_fd_pr__res_xhigh_po__var_mult = {shift}"]
    return "\n".join(head) + "\n" + CIRCUIT + "\n".join(c + [".end", ""])


def run(corner, shift):
    tag = f"gen_{corner}_{int(round(shift * 100)):+d}"
    cir, log = OUT / f"{tag}.cir", OUT / f"{tag}.log"
    cir.write_text(netlist(corner, shift))
    log.unlink(missing_ok=True)
    subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    text = log.read_text(errors="replace") if log.exists() else ""
    dc, ac = [], []
    for line in text.splitlines():
        f = line.split()
        if len(f) == 7 and f[0] == "DC":
            dc.append(dict(corner=corner, rshift=shift, temp_C=int(f[1]), vdd=float(f[2]),
                           **{f"i{k}_uA": round(float(x) * 1e6, 3) for k, x in zip(CANDS, f[3:6])},
                           r_probe_kohm=round(float(f[6]) / 1e3, 2)))
        elif len(f) == 6 and f[0] == "AC":
            ac.append((corner, shift, int(f[1]), f[2], [float(x) * 1e6 for x in f[3:6]]))
    if len(dc) != 9 or len(ac) != 3 * len(FREQS):
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(text.splitlines()[-25:]))
    return dc, ac


def span(x):
    return f"{min(x):6.2f} .. {max(x):6.2f}"


def summary(dc, ac):
    print(f"\nresistor probe (l = 70.3 um) over the run: {span([r['r_probe_kohm'] for r in dc])} kohm")
    nom = {(r["corner"], r["rshift"]): r for r in dc if r["temp_C"] == 27 and r["vdd"] == 1.8}
    for k in CANDS:
        key = f"i{k}_uA"
        i = [r[key] for r in dc]
        # what is left if each chip is trimmed to exactly 10 uA at 27 C, 1.8 V
        trimmed = [10 * r[key] / nom[(r["corner"], r["rshift"])][key] for r in dc]
        cold = [r[key] for r in dc if r["temp_C"] == -40 and r["vdd"] == 1.62]
        cold_t = [t for r, t in zip(dc, trimmed) if r["temp_C"] == -40 and r["vdd"] == 1.62]
        print(f"\n== {NAMES[k]}")
        print(f"  untrimmed, all points      : {span(i)} uA   "
              f"inside 8..12: {sum(8 <= x <= 12 for x in i)}/{len(i)}")
        print(f"  untrimmed, -40 C and 1.62 V: {span(cold)} uA   (want <= 10)")
        print(f"  trimmed at 27 C / 1.8 V    : {span(trimmed)} uA   "
              f"inside 8..12: {sum(8 <= x <= 12 for x in trimmed)}/{len(trimmed)}")
        print(f"  trimmed, -40 C and 1.62 V  : {span(cold_t)} uA")
        for f in FREQS:
            pct = [100 * s[CANDS.index(k)] / nom_i for c, sh, t, fr, s in ac if fr == f
                   for nom_i in [next(r[key] for r in dc if r["corner"] == c and r["rshift"] == sh
                                      and r["temp_C"] == t and r["vdd"] == 1.8)]]
            print(f"  ripple on VDD at {f:>4s}: current changes by {span(pct)} % per volt")


def main():
    if not LIB.exists():
        sys.exit(f"not found: {LIB}")
    OUT.mkdir(exist_ok=True)
    one = len(sys.argv) == 3
    jobs = [(sys.argv[1], float(sys.argv[2]))] if one else [(c, s) for c in CORNERS for s in SHIFTS]
    dc, ac, start = [], [], time.time()
    for n, (c, s) in enumerate(jobs, 1):
        print(f"[{n}/{len(jobs)}] corner {c}, resistor {s:+.2f} ...", flush=True)
        d, a = run(c, s)
        dc += d
        ac += a
        print(f"[{n}/{len(jobs)}] done, about {(time.time() - start) / n * (len(jobs) - n) / 60:.1f} min left")
    if one:
        for r in dc:
            print("  ", r)
    summary(dc, ac)
    name = OUT / "bias_gen_last.csv" if one else HERE / "results_bias_gen.csv"
    with open(name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=dc[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(dc)
    print(f"\nwritten: {name}")


if __name__ == "__main__":
    main()
