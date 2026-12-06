#!/usr/bin/env python3
"""Prints what the single-pole Python model predicts for the three test cases,
using the op-amp numbers measured in analog/sim/opamp (A0 = 76.5 dB, GBW = 7.27 MHz)."""
import importlib.util, os, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
path = os.environ.get("BIQUAD_MODEL", os.path.join(here, "..", "..", "..", "model", "biquad_model.py"))
spec = importlib.util.spec_from_file_location("bm", path)
bm = importlib.util.module_from_spec(spec); spec.loader.exec_module(bm)
A0, GBW = 10 ** (76.5 / 20), 7.27e6
print("Python model (single-pole op-amp, A0 = 76.5 dB, GBW = 7.27 MHz)")
print(f"{'case':>5} {'f0 design':>10} {'Q design':>9} | {'f0 (BP phase=0)':>16} {'Q':>7} {'LP@f0/50':>9} {'notch dB':>9}")
for name, f0, q in (("c1", 5e3, 1.0), ("c2", 20e3, 2.0), ("c3", 1e3, 0.7)):
    f = np.linspace(0.9 * f0, 1.1 * f0, 40001)
    o = bm.solve_khn(f, f0, q, A0, GBW)
    k = int(np.argmin(np.abs(np.unwrap(np.angle(o[:, 1])))))
    lp = abs(bm.solve_khn(np.array([f0 / 50]), f0, q, A0, GBW)[0, 2])
    print(f"{name:>5} {f0:10.0f} {q:9.2f} | {f[k]:16.1f} {abs(o[k,1]):7.4f} {lp:9.4f} "
          f"{20*np.log10(np.abs(o[:,3]).min()):9.1f}")
