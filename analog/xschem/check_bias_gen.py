#!/usr/bin/env python3
"""Compares the netlist xschem made from bias_gen.sch with the simulated circuit.
Usage: ./check_bias_gen.py [netlist]   (default ~/.xschem/simulations/bias_gen.spice)"""
import re, sys
from pathlib import Path

N, PL, P = "nfet_01v8", "pfet_01v8_lvt", "pfet_01v8"
# name: (model, nodes D G S B, W, L)
FETS = {
    "XM1": (PL, "cg cp vdd vdd", 32, 2), "XM2": (PL, "cp cp vdd vdd", 32, 2),
    **{f"XM3{x}": (PL, f"iout{i} cp vdd vdd", 32, 2) for i, x in enumerate("abcde")},
    "XM4": (N, "cg cs vss vss", 30, 1), "XM5": (N, "cp cg cs vss", 30, 1),
    "XMS1": (P, "su vss vdd vdd", 0.42, 8), "XMS2": (N, "su cs vss vss", 30, 1),
    "XMS3": (N, "cp su cs vss", 1, 1),
}

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".xschem/simulations/bias_gen.spice"
if not path.exists():
    sys.exit(f"no netlist at {path}: press the Netlist button in xschem first")
text = re.sub(r"\n\+", " ", path.read_text())
found = {}
for line in text.splitlines():
    f = line.split()
    if f and f[0][0].upper() in "XC":
        found[f[0].upper()] = f

errors = []


def num(params, key):
    try:
        return float(params[key])
    except (KeyError, ValueError):
        return None


def take(name):
    f = found.pop(name.upper(), None)
    if f is None:
        errors.append(f"{name}: missing")
    return f


for name, (model, nodes, w, l) in FETS.items():
    f = take(name)
    if not f:
        continue
    got_nodes, got_model = " ".join(f[1:5]).lower(), f[5]
    par = dict(x.split("=", 1) for x in f[6:] if "=" in x)
    if got_model != "sky130_fd_pr__" + model:
        errors.append(f"{name}: model {got_model}, expected {model}")
    if got_nodes != nodes:
        errors.append(f"{name}: D G S B = {got_nodes}, expected {nodes}")
    for key, want in (("W", w), ("L", l), ("nf", 1)):
        if num(par, key) != want:
            errors.append(f"{name}: {key}={par.get(key)}, expected {want}")

f = take("XR1")
if f:
    par = dict(x.split("=", 1) for x in f[5:] if "=" in x)
    if f[4] != "sky130_fd_pr__res_xhigh_po_1p41":
        errors.append(f"XR1: model {f[4]}")
    if {f[1].lower(), f[2].lower()} != {"cs", "vss"} or f[3].lower() != "vss":
        errors.append(f"XR1: nodes {f[1:4]}, expected cs and vss, body vss")
    if num(par, "L") != 43.9 or num(par, "mult") != 1:
        errors.append(f"XR1: L={par.get('L')} mult={par.get('mult')}, expected 43.9 and 1")

for i in range(5):
    f = take(f"C{i + 1}")
    if f:
        if {f[1].lower(), f[2].lower()} != {f"iout{i}", "vss"}:
            errors.append(f"C{i + 1}: between {f[1]} and {f[2]}, expected iout{i} and vss")
        if f[3].lower() != "5p":
            errors.append(f"C{i + 1}: value {f[3]}, expected 5p")

errors += [f"{n}: not part of the circuit" for n in found]
print("\n".join(errors) if errors else "OK: all 18 devices match the circuit (five outputs)")
sys.exit(1 if errors else 0)
