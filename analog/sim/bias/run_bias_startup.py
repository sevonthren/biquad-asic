#!/usr/bin/env python3
"""Start-up, stability and supply-ripple test of the Vgs/R bias generator (circuit C).

One ngspice launch per MOS corner and temperature (15), two netlists each (AC and transient). Each holds, for 3 supplies x 3 resistor values:
  dead   supply already on, every transistor off                  (must recover)
  stuck  supply on, the latched state a ground-referenced kick had (must recover)
  ramp1u / ramp1m   supply rises from 0 V in 1 us / 1 ms
  nokick same as dead but without start-up circuit: CONTROL, shows the dead state is real
  loop   feedback broken at the gate of XC5, AC loop gain -> phase margin
  psr    closed loop, 1 V AC on the supply
"started" = current at 3 ms within 2 % of the DC value and steady over the last 1 ms.
The resistor spread is applied by scaling the length of res_xhigh_po_1p41 by 0.85 / 1 / 1.15.

  ./run_bias_startup.py          all, writes results_bias_startup.csv
  ./run_bias_startup.py sf -40   one corner and temperature
"""
import csv, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
LIB = Path(os.environ.get("SKY130_LIB") or
           f"{os.environ.get('PDK_ROOT', '/usr/local/share/pdk')}/"
           f"{os.environ.get('PDK', 'sky130A')}/libs.tech/ngspice/sky130.lib.spice")
CORNERS, TEMPS, VDDS = ["tt", "ss", "ff", "sf", "fs"], [-40, 27, 125], [1.62, 1.8, 1.98]
SCALES = [0.85, 1.0, 1.15]
L_R = 43.90                      # um, 9.5 uA at tt, 27 C, 1.8 V
N, PL, PS = ("sky130_fd_pr__nfet_01v8", "sky130_fd_pr__pfet_01v8_lvt",
             "sky130_fd_pr__pfet_01v8")


def core(s, vdd, scale, kick=True, loop=False):
    """One generator. s = node/instance suffix."""
    gate = f"gm{s}" if loop else f"cg{s}"
    lines = [
        f"XC1{s} cg{s} cp{s} {vdd} {vdd} {PL} W=32 L=2",
        f"XC2{s} cp{s} cp{s} {vdd} {vdd} {PL} W=32 L=2",
        f"XC3{s} xc{s} cp{s} {vdd} {vdd} {PL} W=32 L=2",
        f"XC4{s} cg{s} cs{s} 0 0 {N} W=30 L=1",
        f"XC5{s} cp{s} {gate} cs{s} 0 {N} W=30 L=1",
        f"XR{s} cs{s} 0 0 sky130_fd_pr__res_xhigh_po_1p41 l={L_R * scale:.3f}",
        f"Vm{s} xc{s} nc{s} 0",
        f"XMc{s} nc{s} nc{s} 0 0 {N} W=5 L=1"]
    if kick:   # start-up: weak pull-up, sense transistor, kick from cp INTO cs (not to ground)
        lines += [f"XS1{s} su{s} 0 {vdd} {vdd} {PS} W=0.42 L=8",
                  f"XS2{s} su{s} cs{s} 0 0 {N} W=30 L=1",
                  f"XS3{s} cp{s} su{s} cs{s} 0 {N} W=1 L=1"]
    return lines


def netlist(corner, temps, part):
    """part "ac" = operating point, loop gain, ripple; part "tran" = the start-up cases."""
    n = [f"* bias start-up / stability, corner {corner} (run_bias_startup.py)",
         f".lib {LIB} {corner}"]
    keys = []
    for iv, v in enumerate(VDDS):
        n += [f"Vdc{iv} vdc{iv} 0 {v}", f"Vac{iv} vac{iv} 0 DC {v} AC 1",
              f"Vr1{iv} r1u{iv} 0 PWL(0 0 1u {v})", f"Vr2{iv} r1m{iv} 0 PWL(0 0 1m {v})"]
        for ir, sc in enumerate(SCALES):
            k = f"_{iv}{ir}"
            keys.append((k, v, sc))
            off = f"v(cg{{s}})=0 v(cs{{s}})=0 v(su{{s}})=0 v(nc{{s}})=0"
            for tag, supply, kick, ic in (
                    ("d", f"vdc{iv}", True, f"v(cp{{s}})={v} " + off),
                    ("s", f"vdc{iv}", True, f"v(cp{{s}})=0.36 v(cs{{s}})=0.355 v(cg{{s}})={v} "
                                            f"v(su{{s}})={v} v(nc{{s}})=0"),
                    ("u", f"r1u{iv}", True, "v(cp{s})=0 " + off),
                    ("m", f"r1m{iv}", True, "v(cp{s})=0 " + off),
                    ("n", f"vdc{iv}", False, f"v(cp{{s}})={v} v(cg{{s}})=0 v(cs{{s}})=0 v(nc{{s}})=0")):
                if part != "tran":
                    continue
                if tag == "n" and sc != 1.0:
                    continue
                s = tag + k
                n += core(s, supply, sc, kick)
                n.append(".ic " + ic.format(s=s))
            if part != "ac":
                continue
            for tag, supply, loop in (("l", f"vdc{iv}", True), ("p", f"vac{iv}", False)):
                s = tag + k
                n += core(s, supply, sc, True, loop)
                n.append(f".nodeset v(cs{s})=0.64 v(cg{s})=1.41 v(cp{s})={v - 0.68:.2f} v(su{s})=0.01")
            # break the loop: DC closed through the inductor, AC injected at the gate;
            # the dummy transistor keeps the gate load on node cg
            n += [f"Lb{k} cgl{k} gml{k} 1G", f"Ci{k} inj{k} gml{k} 1G", f"Vi{k} inj{k} 0 DC 0 AC 1",
                  f"XD{k} 0 cgl{k} 0 0 {N} W=30 L=1"]

    c = [".control", "set units=degrees"]
    for t in temps:
        c.append(f"set temp = {t}")
        if part == "ac":
            c.append("op")
            for k, v, sc in keys:
                c += [f"let x = i(vml{k})", f"echo OP {t} {k} $&x"]
            c.append("ac dec 20 1 1G")
            for k, v, sc in keys:
                c += [f"meas ac fu when vdb(cgl{k})=0", f"meas ac pm find vp(cgl{k}) when vdb(cgl{k})=0",
                      f"let m = mag(i(vmp{k}))", "meas ac r1 find m at=1k", "meas ac r2 find m at=1meg",
                      "let rp = vecmax(m)",
                      f"echo AC {t} {k} $&fu $&pm $&r1 $&r2 $&rp"]
        else:
            c.append("tran 1u 3m 0 5u uic")
            for k, v, sc in keys:
                for tag in "dsumn":
                    if tag == "n" and sc != 1.0:
                        continue
                    c += [f"meas tran e find i(vm{tag}{k}) at=3m",
                          f"meas tran hi max i(vm{tag}{k}) from=2m to=3m",
                          f"meas tran lo min i(vm{tag}{k}) from=2m to=3m",
                          f"echo TR {t} {k} {tag} $&e $&hi $&lo"]
        c.append("destroy all")
    c.append(".endc")
    return "\n".join(n + c + [".end", ""]), keys


def run(corner, temp):
    out = ""
    for part in ("ac", "tran"):
        text, keys = netlist(corner, [temp], part)
        stem = f"startup_{corner}_{temp}_{part}"
        cir, log = OUT / f"{stem}.cir", OUT / f"{stem}.log"
        cir.write_text(text)
        log.unlink(missing_ok=True)
        subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out += log.read_text(errors="replace") if log.exists() else ""
    op, ac, tr = {}, {}, {}
    for line in out.splitlines():
        f = line.split()
        if len(f) == 4 and f[0] == "OP":
            op[int(f[1]), f[2]] = float(f[3])
        elif len(f) == 8 and f[0] == "AC":
            ac[int(f[1]), f[2]] = [float(x) for x in f[3:]]
        elif len(f) == 7 and f[0] == "TR":
            tr[int(f[1]), f[2], f[3]] = [float(x) for x in f[4:]]
    rows = []
    try:
        for t in [temp]:
            for k, v, sc in keys:
                i0 = op[t, k]
                fu, pm, r1, r2, rp = ac[t, k]
                row = dict(corner=corner, temp_C=t, vdd=v, r_scale=sc, i_dc_uA=round(i0 * 1e6, 3),
                           loop_fu_MHz=round(fu / 1e6, 3), pm_deg=round(pm, 1),
                           ripple_1k_pct_per_V=round(100 * r1 / i0, 2),
                           ripple_1meg_pct_per_V=round(100 * r2 / i0, 2),
                           ripple_peak_pct_per_V=round(100 * rp / i0, 2))
                for tag, name in zip("dsumn", ("dead", "stuck", "ramp1u", "ramp1m", "nokick")):
                    if (t, k, tag) in tr:
                        e, hi, lo = tr[t, k, tag]
                        row[f"{name}_uA"] = round(e * 1e6, 3)
                        row[f"{name}_ok"] = int(abs(e / i0 - 1) < 0.02 and (hi - lo) / i0 < 0.01)
                    else:
                        row[f"{name}_uA"] = row[f"{name}_ok"] = ""
                rows.append(row)
    except (KeyError, ValueError):
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(out.splitlines()[-30:]))
    return rows


def main():
    if not LIB.exists():
        sys.exit(f"not found: {LIB}")
    OUT.mkdir(exist_ok=True)
    one = sys.argv[1:]
    jobs = [(one[0], int(one[1]))] if one else [(c, t) for c in CORNERS for t in TEMPS]
    rows, start = [], time.time()
    for n, (c, t) in enumerate(jobs, 1):
        print(f"[{n}/{len(jobs)}] corner {c}, {t} C ...", flush=True)
        t0 = time.time()
        rows += run(c, t)
        print(f"[{n}/{len(jobs)}] done in {time.time() - t0:.0f} s, about {(time.time() - start) / n * (len(jobs) - n) / 60:.1f} min left")

    def span(key):
        x = [r[key] for r in rows if r[key] != ""]
        return f"{min(x):7.2f} .. {max(x):7.2f}"

    print(f"\n{len(rows)} combinations")
    print(f"  DC current          : {span('i_dc_uA')} uA")
    for name in ("dead", "stuck", "ramp1u", "ramp1m", "nokick"):
        x = [r[name + "_ok"] for r in rows if r[name + "_ok"] != ""]
        note = "  (control: should NOT all start)" if name == "nokick" else ""
        print(f"  started, {name:<11s}: {sum(x)}/{len(x)}{note}")
    print(f"  loop unity gain     : {span('loop_fu_MHz')} MHz")
    print(f"  loop phase margin   : {span('pm_deg')} deg")
    for f in ("1k", "1meg", "peak"):
        print(f"  supply ripple {f:<6s}: {span(f'ripple_{f}_pct_per_V')} % per volt")
    name = OUT / "bias_startup_last.csv" if one else HERE / "results_bias_startup.csv"
    with open(name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"\nwritten: {name}")


if __name__ == "__main__":
    main()
