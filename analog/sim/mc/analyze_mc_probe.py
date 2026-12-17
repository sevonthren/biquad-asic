#!/usr/bin/env python3
"""Analyse the mismatch probe log: spread of Vgs over 20 nominally identical diode-connected NFETs.
Usage: analyze_mc_probe.py LOG [MODE]"""
import re, sys, statistics as st
log = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else "?"
reps, cur = [], None
for line in open(log, errors="replace"):
    s = line.strip()
    if s == "MCREP":
        cur = {"A": {}, "B": {}}; reps.append(cur); continue
    m = re.fullmatch(r"MC (A|B) (\d+) (\S+)", s)
    if m and cur is not None:
        try: cur[m[1]][int(m[2])] = float(m[3])
        except ValueError: pass
if not reps or not reps[0]["A"]:
    sys.exit("No MC lines found in the log: did ngspice run? Read the log.")
print(f"mode {mode}: {len(reps)} repeat(s), {len(reps[0]['A'])} devices per size")
sd = {}
for i, r in enumerate(reps):
    out = []
    for g, lab in (("A", "W=12"), ("B", "W=48")):
        v = list(r[g].values())
        sd[(i, g)] = st.stdev(v) * 1e3 if len(v) > 1 else float("nan")
        out.append(f"{lab}: mean {st.mean(v):.5f} V, std {sd[(i, g)]:.3f} mV")
    ratio = f" | std ratio {sd[(i,'A')]/sd[(i,'B')]:.2f}" if sd[(i, 'B')] > 0 else ""
    print(f"  repeat {i+1}: " + " | ".join(out) + ratio)
if len(reps) > 1:
    same = all(reps[i]["A"] == reps[0]["A"] for i in range(1, len(reps)))
    print("RESULT: repeats are identical, so 'reset' does NOT redraw the mismatch" if same else
          "RESULT: repeats differ, so 'reset' redraws the mismatch")
print("reference, Vth only, Pelgrom sigma = A/sqrt(W*L), single device (mV):")
for A in (3.356, 7.356):
    print(f"  A_VT {A} mV.um: W=12 -> {A/12**.5:.3f}   W=48 -> {A/48**.5:.3f}   (expected std ratio 2 if one size bin)")
print("Vgs at fixed current also includes the voff and toxe terms, so the measured std is not exactly the Vth-only value.")
