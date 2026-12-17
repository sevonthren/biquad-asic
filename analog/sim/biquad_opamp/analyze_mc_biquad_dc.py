#!/usr/bin/env python3
"""Output-offset statistics of the biquad DC Monte Carlo, compared with the prediction from the op-amp offsets.
Usage: analyze_mc_biquad_dc.py LOG QRA MM
Prediction (hand derivation, checked against a nodal solve): with offsets o1 (summer), o2, o3 (integrators), o4 (notch),
  HP = o2, BP = o3, LP = 3 o1 - o2 + o3/Q, NOTCH = 3 o4 - 3 o1 - o3/Q   (Q = 1/(3k), k = Rqb/(Rqa+Rqb), Rqb = 100k)."""
import re, sys, math
log, qra, mm = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "1")
def val(s):
    s = s.strip().lower(); mult = {"k": 1e3, "meg": 1e6, "m": 1e-3, "u": 1e-6}
    for suf in ("meg", "k", "m", "u"):
        if s.endswith(suf): return float(s[:-len(suf)]) * mult[suf]
    return float(s)
k = 100e3 / (val(qra) + 100e3); Q = 1 / (3 * k)
# op-amp sigma (mV) from the 200-sample op-amp run at tt/27C/1.8V: base 3.402 +- 0.17, w1x4 2.211 +- 0.11. Edit if re-measured.
SB, S4 = 3.402, 2.211
scen = {"A": ("all baseline", [SB, SB, SB, SB]), "B": ("all w1=48", [S4, S4, S4, S4]),
        "C": ("summer+notch w1=48, integrators baseline", [S4, SB, SB, S4])}
rows = {"A": [], "B": [], "C": []}
for line in open(log, errors="replace"):
    m = re.fullmatch(r"MC ([ABC]) (\S+) (\S+) (\S+) (\S+)", line.strip())
    if m:
        try: rows[m[1]].append([float(m[i]) for i in range(2, 6)])
        except ValueError: pass
if not any(rows.values()): sys.exit("No MC lines in the log: did ngspice run? Read the log.")
S = [[0, 1, 0, 0], [0, 0, 1, 0], [3, -1, 1 / Q, 0], [-3, 0, -1 / Q, 3]]
names = ["HP", "BP", "LP", "NOTCH"]
print(f"Biquad DC output offsets, Q = {Q:.2f} (QRA {qra}), mismatch switch {mm}   (mV, relative to VCM)")
for c, (desc, sg) in scen.items():
    r = rows[c]; n = len(r)
    print(f"\nScenario {c}: {desc}   n = {n}")
    if n < 3: print("  too few samples"); continue
    print(f"  {'output':<7}{'mean':>8}{'sigma':>8}{'+-':>7}{'predicted':>11}{'ratio':>7}{'max|Vo|':>9}")
    for j, nm in enumerate(names):
        x = [row[j] for row in r]; mu = sum(x) / n
        sd = math.sqrt(sum((v - mu) ** 2 for v in x) / (n - 1))
        pred = math.sqrt(sum((S[j][i] * sg[i]) ** 2 for i in range(4)))
        pr = f"{pred:>11.2f}{sd / pred:>7.2f}" if mm != "0" else f"{'-':>11}{'-':>7}"
        print(f"  {nm:<7}{mu:>8.2f}{sd:>8.2f}{sd / math.sqrt(2 * (n - 1)):>7.2f}{pr}{max(abs(v) for v in x):>9.1f}")
if mm != "0":
    print("\nratio = measured / predicted sigma. About 1 +- 0.1 (the statistical error is shown in the +- column) confirms the independent-offset picture;")
    print("a clearly different ratio means a correlation or a modelling assumption is off. The predicted sigmas use the op-amp sigmas from the earlier run, themselves +-5 %.")
