#!/usr/bin/env python3
"""Simulates the netlist xschem made from bias_gen.sch and compares it with the committed results.
For each point: four output currents, supply ripple (capacitors included), start from the dead state.
Usage: ./run_check_sim.py [netlist]"""
import csv, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIAS = HERE.parent / "sim" / "bias"
OUT = HERE.parent / "sim" / "bias" / "out"
LIB = Path(os.environ.get("SKY130_LIB") or
           f"{os.environ.get('PDK_ROOT', '/usr/local/share/pdk')}/"
           f"{os.environ.get('PDK', 'sky130A')}/libs.tech/ngspice/sky130.lib.spice")
NET = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".xschem/simulations/bias_gen.spice"
POINTS = [("tt", 27, 1.8), ("sf", -40, 1.62), ("ss", -40, 1.62), ("fs", -40, 1.62), ("ff", 125, 1.98)]


def expected(name, col, c, t, v, extra=None):
    with open(BIAS / name) as f:
        for r in csv.DictReader(f):
            if (r["corner"], int(r["temp_C"]), float(r["vdd"]), float(r["r_scale"])) == (c, t, v, 1.0):
                if not extra or all(float(r[k]) == x for k, x in extra.items()):
                    return float(r[col])


def junctions(line):
    """Rewrites a transistor line with numeric junction values. xschem 3.4.4 leaves the symbols'
    expr(...) formulas unevaluated and ngspice cannot read them. Same formulas, computed here."""
    f = line.split()
    if "fet_" not in line:
        return line
    par = {k: float(re.search(rf"\b{k}=([0-9.]+)", line, re.I).group(1)) for k in ("W", "L", "nf")}
    w, l, nf = par["W"], par["L"], int(par["nf"])
    nd, ns = (nf + 1) // 2, (nf + 2) // 2
    return (f"{' '.join(f[:6])} L={l:g} W={w:g} nf={nf} "
            f"ad={nd * w / nf * 0.29:g} as={ns * w / nf * 0.29:g} "
            f"pd={2 * nd * (w / nf + 0.29):g} ps={2 * ns * (w / nf + 0.29):g} "
            f"nrd={0.29 / w:g} nrs={0.29 / w:g} sa=0 sb=0 sd=0 mult=1 m=1")


def main():
    for p in (NET, LIB):
        if not p.exists():
            sys.exit(f"not found: {p}")
    text = re.sub(r"\n\+", " ", NET.read_text())
    devs = [junctions(l) for l in text.splitlines() if l[:1] in ("X", "C", "x", "c")]
    if len(devs) != 18:
        sys.exit(f"expected 18 devices in {NET}, found {len(devs)}: run check_bias_gen.py")
    OUT.mkdir(exist_ok=True)
    worst = 0
    for k, (c, t, v) in enumerate(POINTS, 1):
        n = [f"* schematic check {c} {t} C {v} V", f".lib {LIB} {c}", f".temp {t}",
             ".subckt bias_gen vdd vss iout0 iout1 iout2 iout3 iout4", *devs, ".ends",
             f"Va va 0 DC {v} AC 1", f"Vd vd 0 {v}"]
        for s, supply in (("a", "va"), ("d", "vd")):
            n.append(f"X{s} {supply} 0 " + " ".join(f"{s}{i}" for i in range(5)) + " bias_gen")
            for i in range(5):
                n += [f"Vm{s}{i} {s}{i} n{s}{i} 0",
                      f"XM8{s}{i} n{s}{i} n{s}{i} 0 0 sky130_fd_pr__nfet_01v8 W=5 L=1"]
        n.append(f".nodeset v(xa.cs)=0.64 v(xa.cg)=1.41 v(xa.cp)={v - 0.68:.2f} v(xa.su)=0.01")
        n.append(f".ic v(xd.cp)={v} v(xd.cg)=0 v(xd.cs)=0 v(xd.su)=0 v(d0)=0 v(d1)=0 v(d2)=0 v(d3)=0 v(d4)=0")
        n += [".control", "op"]
        for i in range(5):
            n += [f"let x = i(vma{i})", f"echo OP {i} $&x"]
        n += ["let g = @m.xm8a0.msky130_fd_pr__nfet_01v8[gm] / @m.xm8a0.msky130_fd_pr__nfet_01v8[id]",
              "let y = g", "echo G 0 $&y",
              "ac dec 20 100 1G", "let m = mag(v(na0))", "let pk = vecmax(m)",
              "meas ac r find m at=1k", "echo AC $&r $&pk",
              "tran 1u 3m 0 5u uic"]
        for i in range(5):
            n += [f"meas tran e{i} find i(vmd{i}) at=3m", f"echo TR {i} $&e{i}"]
        n += [".endc", ".end", ""]
        cir, log = OUT / f"sch_{c}_{t}.cir", OUT / f"sch_{c}_{t}.log"
        cir.write_text("\n".join(n))
        log.unlink(missing_ok=True)
        print(f"[{k}/{len(POINTS)}] {c} {t} C {v} V running ...", flush=True)
        t0 = time.time()
        subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out = log.read_text(errors="replace") if log.exists() else ""
        f = [l.split() for l in out.splitlines()]
        try:
            op = [float(x[2]) * 1e6 for x in f if x[:1] == ["OP"]]
            tr = [float(x[2]) * 1e6 for x in f if x[:1] == ["TR"]]
            g = next(float(x[2]) for x in f if x[:1] == ["G"])
            r, pk = next((float(x[1]), float(x[2])) for x in f if x[:1] == ["AC"])
            assert len(op) == 5 and len(tr) == 5
        except (StopIteration, AssertionError, ValueError, IndexError):
            sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(out.splitlines()[-30:]))
        ref = expected("results_bias_startup.csv", "i_dc_uA", c, t, v)
        diff = max(abs(x / ref - 1) for x in op + tr) * 100
        worst = max(worst, diff)
        cap = {"cap_pF": 5}
        print(f"      done in {time.time() - t0:.0f} s")
        print(f"      current, five outputs : {min(op):.3f} .. {max(op):.3f} uA   (before: {ref:.3f})")
        print(f"      after dead-state start: {min(tr):.3f} .. {max(tr):.3f} uA")
        print(f"      ripple 1 kHz / peak   : {100 * g * r:.1f} / {100 * g * pk:.1f} % per volt   (before: "
              f"{expected('results_bias_cap.csv', 'at_1k_pct_per_V', c, t, v, cap):.1f} / "
              f"{expected('results_bias_cap.csv', 'peak_pct_per_V', c, t, v, cap):.1f})")
    print(f"\nlargest current difference from the committed results: {worst:.2f} %")


if __name__ == "__main__":
    main()
