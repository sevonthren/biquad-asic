#!/usr/bin/env python3
"""Open-loop gain, GBW and phase margin of the netlist xschem made from opamp2.sch, with an ideal
10 uA into pin ib. Same test circuit as tb_opamp_corner.cir; compared with results_corners.csv.
Usage: ./run_check_opamp2.py [netlist]"""
import csv, re, subprocess, sys, time
from pathlib import Path
from run_check_sim import LIB, OUT, HERE, junctions

NET = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".xschem/simulations/opamp2.spice"
POINTS = [("tt", 27, 1.8), ("sf", -40, 1.62), ("ss", 125, 1.62)]

for p in (NET, LIB):
    if not p.exists():
        sys.exit(f"not found: {p}")
text = re.sub(r"\n\+", " ", NET.read_text())
devs = [junctions(l) for l in text.splitlines() if l[:1] in ("X", "R", "C")]
if len(devs) != 23:
    sys.exit(f"expected 23 devices in {NET}, found {len(devs)}: run check_opamp2.py")
with open(HERE.parent / "sim" / "opamp" / "results_corners.csv") as f:
    ref = {(r["corner"], int(r["temp_C"]), float(r["vdd"])): r for r in csv.DictReader(f)}
OUT.mkdir(parents=True, exist_ok=True)

for k, (c, t, v) in enumerate(POINTS, 1):
    n = [f"* op-amp schematic check {c} {t} C {v} V", f".lib {LIB} {c}", f".temp {t}",
         ".subckt opamp2 inp inn out ib vdd vss", *devs, ".ends",
         f"Vdd vdd 0 {v}", "Vcm vcm 0 0.9", "Vp inp 0 DC 0.9 AC 1",
         "Xop inp inn out ib vdd 0 opamp2", "Ib vdd ib 10u",
         "Lfb out inn 1G", "Cg inn 0 1G", "Cl out 0 12p", "Rl out vcm 100k",
         ".control", "set units=degrees", "ac dec 50 0.1 1G",
         "meas ac a find vdb(out) at=1", "meas ac g when vdb(out)=0",
         "meas ac p find vp(out) when vdb(out)=0", "echo RES $&a $&g $&p", ".endc", ".end", ""]
    cir, log = OUT / f"schop_{c}_{t}.cir", OUT / f"schop_{c}_{t}.log"
    cir.write_text("\n".join(n))
    log.unlink(missing_ok=True)
    print(f"[{k}/{len(POINTS)}] {c} {t} C {v} V running ...", flush=True)
    t0 = time.time()
    subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = log.read_text(errors="replace") if log.exists() else ""
    res = [l.split() for l in out.splitlines() if l.startswith("RES ")]
    if not res or len(res[0]) != 4:
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(out.splitlines()[-30:]))
    gain, gbw, ph = (float(x) for x in res[0][1:])
    r = ref[c, t, v]
    print(f"      done in {time.time() - t0:.0f} s")
    print(f"      gain {gain:6.2f} dB    (before {float(r['gain_dB']):6.2f})")
    print(f"      GBW  {gbw / 1e6:6.3f} MHz   (before {float(r['gbw_MHz']):6.3f})")
    print(f"      PM   {180 + ph:6.2f} deg   (before {float(r['pm_deg']):6.2f})")
