#!/usr/bin/env python3
"""Statistics of the Monte Carlo input offset and a split into input-pair and mirror contributions.
Usage: analyze_mc_offset.py LOG VARIANTS_FILE TAG MM
Model of the spread:  sigma^2 = a/(W1*L1) + b/(W3*L3)   (Pelgrom: variance ~ 1/area), fitted over the size variants."""
import re, sys, math
log, varfile, tag, mm = sys.argv[1], sys.argv[2], sys.argv[3], (sys.argv[4] if len(sys.argv) > 4 else "1")
labels, params = [], {}
for line in open(varfile):
    lab, _, p = line.rstrip("\n").partition("|")
    d = dict(w1=12.0, l1=1.0, w3=8.0, l3=1.0)
    for tok in p.split():
        k, _, v = tok.partition("="); d[k] = float(v)
    labels.append(lab); params[lab] = d
data = {l: [] for l in labels}
for line in open(log, errors="replace"):
    m = re.fullmatch(r"MC (\S+) (\S+)", line.strip())
    if m and m[1] in data:
        try: data[m[1]].append(float(m[2]))
        except ValueError: pass
if not any(data.values()):
    sys.exit("No MC lines in the log: did ngspice run? Read the log.")
def mean(x): return sum(x) / len(x)
def std(x):
    mu = mean(x); return math.sqrt(sum((v - mu) ** 2 for v in x) / (len(x) - 1))
print(f"Op-amp input offset, {tag}, mismatch switch {mm}   (mV; sigma error = sigma/sqrt(2(n-1)))")
print(f"{'variant':<10}{'n':>5}{'mean':>9}{'sigma':>9}{'+-':>7}{'max|Vos|':>10}{'3 sigma':>9}")
sig = {}
for l in labels:
    x = data[l]
    if len(x) < 2: print(f"{l:<10}{len(x):>5}  (too few samples)"); continue
    s = std(x); sig[l] = s
    print(f"{l:<10}{len(x):>5}{mean(x):>9.3f}{s:>9.3f}{s/math.sqrt(2*(len(x)-1)):>7.3f}{max(abs(v) for v in x):>10.3f}{3*s:>9.3f}")
if mm != "0" and sig and all(s < 1e-9 for s in sig.values()):
    print("WARNING: switch is on but there is no spread at all: the mismatch is not active (or 'reset' did not redraw).")
if mm == "0":
    print("Control run (switch 0): sigma should be 0 and the mean is the systematic offset."); sys.exit()
rows = [(l, params[l]["w1"] * params[l]["l1"], params[l]["w3"] * params[l]["l3"], sig[l] ** 2, len(data[l])) for l in labels if l in sig and sig[l] > 0]
if len(rows) < 3: sys.exit("Fewer than 3 usable variants: no fit.")
# weighted least squares on sigma^2 with weight 1/sigma^4 (equal relative error), no intercept, two unknowns a, b
def solve(cols):
    n = len(cols)
    A = [[0.0] * n for _ in range(n)]
    B = [0.0] * n
    for r in rows:
        w = 1.0 / r[3] ** 2; f = [1.0 / r[1], 1.0 / r[2]]; f = [f[c] for c in cols]
        for i in range(n):
            B[i] += w * f[i] * r[3]
            for j in range(n): A[i][j] += w * f[i] * f[j]
    if n == 1: return [B[0] / A[0][0]]
    det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    return [(B[0] * A[1][1] - B[1] * A[0][1]) / det, (A[0][0] * B[1] - A[1][0] * B[0]) / det]
a, b = solve([0, 1])
if a < 0: a, b = 0.0, solve([1])[0]
elif b < 0: b, a = 0.0, solve([0])[0]
print(f"\nFit sigma^2 = a/(W1*L1) + b/(W3*L3):  a = {a:.2f} mV^2.um^2   b = {b:.2f} mV^2.um^2")
for l, A1, A3, v, n in rows:
    fit = a / A1 + b / A3
    print(f"  {l:<10} measured sigma {math.sqrt(v):.3f} mV   fitted {math.sqrt(fit):.3f} mV   pair {a/A1:.2f} + mirror {b/A3:.2f} mV^2")
base = next(r for r in rows if r[0] == labels[0])
print(f"\nBaseline split of the variance: input pair {100*(a/base[1])/(a/base[1]+b/base[2]):.0f} %, mirror {100*(b/base[2])/(a/base[1]+b/base[2]):.0f} %")
print(f"Effective A for ONE input device: sqrt(a/2) = {math.sqrt(a/2):.2f} mV.um (compare 5.6 from the Vgs probe)")
print("The fit has 5 points and ~10 % error on each sigma^2: treat the split as +-20 % at best. Variants with a longer mirror also shift the MEAN (systematic offset).")
