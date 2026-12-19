#!/usr/bin/env python3
"""Statistics of the resistor / MIM capacitor mismatch probe. Usage: analyze_mc_rc_probe.py LOG"""
import re, sys, math
log = sys.argv[1]
GROUPS = {  # label: (kind, w um, l um)
    "RA": ("R", 0.69, 34.5), "RB": ("R", 1.41, 141.0), "RC": ("R", 2.85, 71.25),
    "CD": ("C", 10.0, 10.0), "CE": ("C", 20.0, 20.0)}
data = {g: [] for g in GROUPS}
bad = []
for line in open(log, errors="replace"):
    m = re.fullmatch(r"MC (R[ABC]|C[DE]) (\d+) (\S+)", line.strip())
    if m:
        try: data[m[1]].append(float(m[3]))
        except ValueError: bad.append(line.strip())
if bad: print(f"WARNING: {len(bad)} MC lines had a value that is not a plain number, first: {bad[0]!r}")
if not any(data.values()): sys.exit("No usable MC lines in the log: did ngspice run? Read the log (first lines with 'MC' or 'Error').")
def mean(x): return sum(x) / len(x)
def std(x):
    mu = mean(x); return math.sqrt(sum((v - mu) ** 2 for v in x) / (len(x) - 1))
print("Measured against the formulas read in the model files (body term only for resistors; wc = w assumed for capacitors)")
print(f"{'group':<6}{'device':<26}{'n':>5}{'mean':>14}{'sigma %':>9}{'+-':>7}{'formula %':>10}{'ratio':>7}")
stat = {}
for g, (kind, w, l) in GROUPS.items():
    x = data[g]
    if len(x) < 3: print(f"{g:<6}too few samples ({len(x)})"); continue
    mu, sd = mean(x), std(x)
    pred = (0.0347 if kind == "R" else 0.028) / math.sqrt(w * l)
    unit = "ohm" if kind == "R" else "F"
    dev = f"xhigh_po w={w} l={l}" if kind == "R" else f"mim_m3_1 w=l={w:g}"
    print(f"{g:<6}{dev:<26}{len(x):>5}{mu:>12.4g} {unit[0]}{100*sd/mu:>9.3f}{100*sd/mu/math.sqrt(2*(len(x)-1)):>7.3f}{100*pred:>10.3f}{(sd/mu)/pred:>7.2f}")
    stat[g] = mu
# sheet resistance and end resistance from R = rsh * l/w + Rends (needs >= 2 resistor groups)
pts = [(GROUPS[g][2] / GROUPS[g][1], stat[g]) for g in ("RA", "RB", "RC") if g in stat]
if len(pts) >= 2 and max(p[0] for p in pts) - min(p[0] for p in pts) > 1e-6:
    n = len(pts); sx = sum(p[0] for p in pts); sy = sum(p[1] for p in pts)
    sxx = sum(p[0] ** 2 for p in pts); sxy = sum(p[0] * p[1] for p in pts)
    rsh = (n * sxy - sx * sy) / (n * sxx - sx ** 2); rend = (sy - rsh * sx) / n
    print(f"\nResistor fit R = rsh * l/w + Rends: rsh = {rsh:.0f} ohm/sq, Rends = {rend:.0f} ohm   (the earlier scripts ASSUMED 2000 ohm/sq)")
cp = [(GROUPS[g][1] * GROUPS[g][2], 2 * (GROUPS[g][1] + GROUPS[g][2]), stat[g]) for g in ("CD", "CE") if g in stat]
if len(cp) == 2:
    (a1, p1, c1), (a2, p2, c2) = cp
    det = a1 * p2 - a2 * p1
    if abs(det) > 1e-9:
        dens = (c1 * p2 - c2 * p1) / det; perim = (a1 * c2 - a2 * c1) / det
        print(f"Capacitor fit C = dens * area + perim * 2(w+l): dens = {dens*1e15:.2f} fF/um^2, perimeter term = {perim*1e15:.3f} fF/um   (assumed 2 fF/um^2 before)")
        print(f"Effective density of a 10 pF capacitor of this family (area-only plus perimeter, square): about {(dens*400+perim*80)/400*1e15:.2f} fF/um^2 at 20 x 20 um")
print("\nratio about 1 +- the statistical error confirms the formula reading; a clearly larger ratio would mean the end-resistance or another term adds spread.")
