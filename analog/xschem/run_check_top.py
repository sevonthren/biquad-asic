#!/usr/bin/env python3
"""Checks the wiring of khn_top.sch (one bias_gen, four filter opamp2 and one more as VCM buffer), then simulates it.
Each op-amp is compared with a reference copy fed by an ideal source of the SAME current.
Usage: ./run_check_top.py [netlist]   (default ~/.xschem/simulations/khn_top.spice)"""
import re, subprocess, sys, time
from pathlib import Path
from run_check_sim import LIB, OUT, junctions

NET = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / ".xschem/simulations/khn_top.spice"
POINTS = [("tt", 27, 1.8), ("sf", -40, 1.62), ("ff", 125, 1.98)]
for p in (NET, LIB):
    if not p.exists():
        sys.exit(f"not found: {p}")

# ---- read the netlist: instances of the two blocks, and the blocks themselves
bias, amps, subckts, inside = [], [], {}, None
for line in re.sub(r"\n\+", " ", NET.read_text()).splitlines():
    f = line.split()
    if not f:
        continue
    low = f[0].lower()
    if low == ".subckt" and f[1] in ("bias_gen", "opamp2"):
        inside = f[1]
        subckts[inside] = [line]
    elif inside:
        if low == ".ends":
            subckts[inside].append(line)
            inside = None
        elif low[0] in "xrc":
            subckts[inside].append(junctions(line))
    elif low[0] == "x" and f[-1] in ("bias_gen", "opamp2"):
        (bias if f[-1] == "bias_gen" else amps).append([x.lower() for x in f[1:-1]])

# pin order is whatever the symbols have: match by NAME, using each block's .subckt line
PINS = {"bias_gen": "vdd vss iout0 iout1 iout2 iout3 iout4".split(), "opamp2": "inp inn out ib vdd vss".split()}
order = {k: [x.lower() for x in v[0].split()[2:]] for k, v in subckts.items()}


def call(name, block, nets):
    """An instance line with the nets placed in the block's own pin order."""
    return f"{name} " + " ".join(nets[p] for p in order[block]) + f" {block}"


errors = [f"block {k}: ports are {v}, expected {PINS[k]}" for k, v in order.items()
          if sorted(v) != sorted(PINS[k])]
if not errors:
    bias = [dict(zip(order.get("bias_gen", []), x)) for x in bias]
    amps = [dict(zip(order.get("opamp2", []), x)) for x in amps]
if len(bias) != 1 or len(amps) != 5:
    errors.append(f"expected 1 bias_gen and 5 opamp2, found {len(bias)} and {len(amps)}")
for name, n in (("bias_gen", 18), ("opamp2", 23)):
    if name not in subckts or len(subckts[name]) - 2 != n:
        errors.append(f"block {name}: missing or wrong device count (want {n})")
if not errors:
    b = bias[0]
    amps = [[a[p] for p in PINS["opamp2"]] for a in amps]
    ibs = [b[f"iout{i}"] for i in range(5)]
    if (b["vdd"], b["vss"]) != ("vdd", "vss"):
        errors.append(f"bias_gen supply pins are on {b['vdd']}, {b['vss']}")
    if sorted(a[3] for a in amps) != sorted(ibs) or len(set(ibs)) != 5:
        errors.append(f"each iout must feed exactly one ib: outputs {ibs}, op-amp ib {[a[3] for a in amps]}")
    for a in amps:
        if a[4:] != ["vdd", "vss"]:
            errors.append(f"op-amp {a}: supply pins are {a[4:]}")
    # the buffer is the op-amp with + on vref and output tied back to -
    buf = [a for a in amps if a[0] == "vref" and a[1] == a[2] == "vcm"]
    if len(buf) != 1:
        errors.append("VCM buffer: need exactly one opamp2 with inp = vref and inn = out = vcm")
    else:
        amps.remove(buf[0])
        buf = buf[0]
    signals = [n for a in amps for n in a[:3]]
    if len(amps) == 4 and len(set(signals)) != 12:
        errors.append(f"the 12 inp/inn/out nets must all be different: {signals}")
if errors:
    sys.exit("\n".join(errors))
print("wiring OK: four op-amps and the VCM buffer, each on its own bias output")


# ---- simulate
def run(c, t, v, kind):
    n = [f"* top-level check {kind} {c} {t} C {v} V", f".lib {LIB} {c}", f".temp {t}",
         *subckts["bias_gen"], *subckts["opamp2"],
         f"Vdd vdd 0 DC {v}", "Vss vss 0 0", "Vmid vmid 0 0.9", "Vref vref 0 0.89",
         call("XB", "bias_gen", dict(zip(PINS["bias_gen"], ["vdd", "vss", *ibs])))]
    for i, a in enumerate(amps):
        inp, inn, out, ib = a[:4]
        n += [f"Vm{i} {ib} m{i} 0", call(f"X{i}", "opamp2", dict(zip(PINS["opamp2"], [inp, inn, out, f"m{i}", "vdd", "vss"]))),
              f"Vp{i} {inp} 0 DC 0.9 AC 1", f"Cl{i} {out} 0 12p", f"Rl{i} {out} vmid 100k"]
        n += ([f"Lf{i} {out} {inn} 1G", f"Cg{i} {inn} 0 1G"] if kind == "ac"
              else [f"Rf{i} {out} {inn} 1"])
    n += [f"Vm4 {buf[3]} m4 0",
          call("Xbuf", "opamp2", dict(zip(PINS["opamp2"], ["vref", "vcm", "vcm", "m4", "vdd", "vss"])))]
    if kind == "ac":
        n += [call("Xref", "opamp2", dict(zip(PINS["opamp2"], ["rp", "rn", "ro", "rib", "vdd", "vss"]))), "Iref vdd rib 10u", "Vrp rp 0 DC 0.9 AC 1",
              "Lrf ro rn 1G", "Crg rn 0 1G", "Clr ro 0 12p", "Rlr ro vmid 100k"]
        outs = [a[2] for a in amps] + ["ro"]
        c_ = [".control", "set units=degrees", "op", "let iav = (i(vm0)+i(vm1)+i(vm2)+i(vm3))/4"]
        for i in range(4):
            c_ += [f"let x = i(vm{i})", f"echo I {i} $&x"]
        c_ += ["let x = i(vm4)", "echo I 4 $&x", "let w = v(vcm)", "echo VCM 0 $&w"]
        c_ += ["let y = iav", "set iset = $&y", "alter Iref dc = $iset", "ac dec 50 0.1 1G"]
        for i, o in enumerate(outs):
            c_ += [f"meas ac a{i} find vdb({o}) at=1", f"meas ac g{i} when vdb({o})=0",
                   f"meas ac p{i} find vp({o}) when vdb({o})=0",
                   f"meas ac d{i} find vdb({o}) at=1k", f"meas ac e{i} find vdb({o}) at=100k"]
        for k in range(5):
            c_.append(f"alter v{'p' + str(k) if k < 4 else 'rp'} ac = 0")
        c_ += ["alter Vdd ac = 1", "ac dec 20 100 1meg"]
        for i, o in enumerate(outs):
            c_ += [f"meas ac s{i} find vdb({o}) at=1k", f"meas ac u{i} find vdb({o}) at=100k",
                   f"echo RES {i} $&ac1.a{i} $&ac1.g{i} $&ac1.p{i} $&ac1.d{i} $&ac1.e{i} $&s{i} $&u{i}"]
        c_ += ["meas ac bf find vdb(vcm) at=1k", "echo BUF 0 $&bf"]
    else:
        n.append(f".ic v(xb.cp)={v} v(xb.cg)=0 v(xb.cs)=0 v(xb.su)=0 v(vcm)=0")
        c_ = [".control", "tran 1u 3m 0 5u uic"]
        for i, a in enumerate(amps):
            c_ += [f"meas tran c{i} find i(vm{i}) at=3m", f"meas tran o{i} find v({a[2]}) at=3m",
                   f"echo TR {i} $&c{i} $&o{i}"]
        c_ += ["meas tran c4 find i(vm4) at=3m", "meas tran o4 find v(vcm) at=3m", "echo TR 4 $&c4 $&o4"]
    cir, log = OUT / f"top_{kind}_{c}_{t}.cir", OUT / f"top_{kind}_{c}_{t}.log"
    cir.write_text("\n".join(n + c_ + [".endc", ".end", ""]))
    log.unlink(missing_ok=True)
    t0 = time.time()
    subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = log.read_text(errors="replace") if log.exists() else ""
    rows = {}
    for line in out.splitlines():
        f = line.split()
        if f and f[0] in ("I", "RES", "TR", "VCM", "BUF"):
            rows[f[0], int(f[1])] = [float(x) for x in f[2:]]
    want = [("TR", i) for i in range(5)] if kind == "tr" else \
           [("I", i) for i in range(5)] + [("RES", i) for i in range(5)] + [("VCM", 0), ("BUF", 0)]
    if any(k not in rows for k in want) or any(len(rows[k]) != {"I": 1, "RES": 7, "TR": 2, "VCM": 1, "BUF": 1}[k[0]] for k in want):
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(out.splitlines()[-30:]))
    print(f"      done in {time.time() - t0:.0f} s")
    return rows


OUT.mkdir(parents=True, exist_ok=True)
for c, t, v in POINTS:
    print(f"\n{c} {t} C {v} V, AC ...", flush=True)
    r = run(c, t, v, "ac")
    cur = [r["I", i][0] * 1e6 for i in range(5)]
    print(f"      bias current, five outputs: {min(cur):.3f} .. {max(cur):.3f} uA")
    print(f"      VCM {r['VCM', 0][0]:.4f} V, supply ripple to VCM at 1 kHz {r['BUF', 0][0]:.1f} dB")
    print("               gain_dB  GBW_MHz  PM_deg  PSRR_1k_dB  PSRR_100k_dB")
    for name, i in (("generator", 0), ("generator", 1), ("generator", 2), ("generator", 3), ("ideal", 4)):
        a, g, p, d, e, s, u = r["RES", i]
        print(f"      {name:<9s} {a:7.2f}  {g / 1e6:7.3f}  {180 + p:6.2f}  {d - s:10.1f}  {e - u:12.1f}")
c, t, v = POINTS[1]
print(f"\n{c} {t} C {v} V, start from the dead state (followers) ...", flush=True)
r = run(c, t, v, "tr")
for i in range(4):
    print(f"      op-amp {i}: bias {r['TR', i][0] * 1e6:.3f} uA, output {r['TR', i][1]:.4f} V")
print(f"      buffer  : bias {r['TR', 4][0] * 1e6:.3f} uA, VCM    {r['TR', 4][1]:.4f} V")
