#!/usr/bin/env python3
"""VCM buffer = opamp2 as a follower, driven by an external 0.89 V (pin VREF).

Part 1 (stability): for each capacitance on the VCM node, loop phase margin and output impedance.
Part 2 (in the filter): c2 (f0 20 kHz, Q 2, the most demanding case) with a perfect VCM and with
the buffered one side by side: ripple on VCM, band-pass and low-pass gain, supply rejection.
Bias: ideal 9.5 uA per op-amp.

  ./run_vcm_buffer.py           9 key points
  ./run_vcm_buffer.py all       45 points
  ./run_vcm_buffer.py sf,-40,1.62 ...
"""
import csv, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OPAMP = HERE.parent / "opamp" / "opamp_2stage.spice"
LIB = Path(os.environ.get("SKY130_LIB") or
           f"{os.environ.get('PDK_ROOT', '/usr/local/share/pdk')}/"
           f"{os.environ.get('PDK', 'sky130A')}/libs.tech/ngspice/sky130.lib.spice")
VREF, IB = 0.89, 9.5
CAPS = [0, 2, 5, 10, 20, 50, 100]          # pF on the VCM node
KEY = ["tt,27,1.8", "sf,-40,1.62", "fs,-40,1.62", "ss,-40,1.62", "ss,125,1.62",
       "sf,125,1.62", "ff,-40,1.98", "ff,125,1.98", "fs,-40,1.98"]


def biquad(s, vcm):
    """Same circuit as tb_biquad_psrr.cir, case c2; nodes get the suffix s."""
    lines = [f"Rsin{s} src sm{s} 100k", f"Rslp{s} lp{s} sm{s} 100k", f"Rsfb{s} hp{s} sm{s} 100k",
             f"Rqa{s} bp{s} sp{s} 500k", f"Rqb{s} sp{s} {vcm} 100k",
             f"Xsum{s} sp{s} sm{s} hp{s} vdd 0 opamp2 ib={IB}u",
             f"Ri1{s} hp{s} i1{s} 795.77k", f"Ci1{s} i1{s} bp{s} 10p",
             f"Xi1{s} {vcm} i1{s} bp{s} vdd 0 opamp2 ib={IB}u",
             f"Ri2{s} bp{s} i2{s} 795.77k", f"Ci2{s} i2{s} lp{s} 10p",
             f"Xi2{s} {vcm} i2{s} lp{s} vdd 0 opamp2 ib={IB}u",
             f"Rn1{s} hp{s} nm{s} 100k", f"Rn2{s} lp{s} nm{s} 100k", f"Rnf{s} notch{s} nm{s} 100k",
             f"Xn{s} {vcm} nm{s} notch{s} vdd 0 opamp2 ib={IB}u",
             f".nodeset v(hp{s})={VREF} v(bp{s})={VREF} v(lp{s})={VREF} v(notch{s})={VREF}"]
    return lines


def netlist(c, t, v):
    n = [f"* VCM buffer {c} {t} C {v} V", f".lib {LIB} {c}", f".include {OPAMP}", f".temp {t}",
         ".option klu",   # the default solver gives wrong loop gains on this netlist
         f"Vdd vdd 0 DC {v}", f"Vref vref 0 {VREF}"]
    for k, cap in enumerate(CAPS):
        # loop gain: feedback closed for DC through L, AC injected at the - input through C
        n += [f"Xl{k} vref n{k} o{k} vdd 0 opamp2 ib={IB}u",
              f"L{k} o{k} n{k} 1Meg", f"Ci{k} inj{k} n{k} 1k", f"Vi{k} inj{k} 0 DC 0 AC 1",
              f".nodeset v(o{k})={VREF} v(n{k})={VREF} v(z{k})={VREF}",
              f"XD{k} 0 o{k} 0 0 sky130_fd_pr__nfet_01v8 W=12 L=1",   # load of the - input gate
              # closed-loop follower for output impedance
              f"Xz{k} vref z{k} z{k} vdd 0 opamp2 ib={IB}u", f"Iz{k} 0 z{k} DC 0 AC 0"]
        if cap:
            n += [f"Co{k} o{k} 0 {cap}p", f"Cz{k} z{k} 0 {cap}p"]
    # the filters: perfect VCM (p) and buffered VCM (b), one shared input
    n += [f"Vin src 0 DC {VREF} AC 0", f"Vcmp vcmp 0 {VREF}",
          f"Xbuf vref vcmb vcmb vdd 0 opamp2 ib={IB}u", f".nodeset v(vcmb)={VREF}"]
    n += biquad("p", "vcmp") + biquad("b", "vcmb")

    ctl = [".control", "set units=degrees", "op"]
    ctl += ["let x = v(vcmb)", "echo OP $&x"]
    ctl.append("ac dec 40 1 1G")
    for k in range(len(CAPS)):
        ctl += [f"meas ac fu{k} when vdb(o{k})=0", f"meas ac pm{k} find vp(o{k}) when vdb(o{k})=0",
                f"echo PM {k} $&fu{k} $&pm{k}"]
    for k in range(len(CAPS)):                     # output impedance, one follower at a time
        ctl += [f"alter vi{j} ac = 0" for j in range(len(CAPS))]
        ctl += [f"alter iz{k} ac = 1", "ac dec 40 10 100meg", f"let m = mag(v(z{k}))",
                "let top = vecmax(m)", "meas ac r1 find m at=20k", f"echo Z {k} $&r1 $&top",
                f"alter iz{k} ac = 0"]
    ctl += ["alter vin ac = 1", "ac dec 100 100 2meg",
            "let c = mag(v(vcmb))", "let top = vecmax(c)", "meas ac c1 find c at=20k",
            "meas ac bpp find vdb(bpp) at=20k", "meas ac bpb find vdb(bpb) at=20k",
            "meas ac lpp find vdb(lpp) at=1k", "meas ac lpb find vdb(lpb) at=1k",
            "echo SIG $&c1 $&top $&bpp $&bpb $&lpp $&lpb",
            "alter vin ac = 0", "alter vdd ac = 1", "ac dec 20 100 100k",
            "meas ac p1 find vdb(lpp) at=1k", "meas ac b1 find vdb(lpb) at=1k",
            "meas ac p2 find vdb(lpp) at=20k", "meas ac b2 find vdb(lpb) at=20k",
            "echo PSR $&p1 $&b1 $&p2 $&b2", ".endc", ".end", ""]
    return "\n".join(n + ctl)


def run(point):
    c, t, v = point.split(",")
    t, v = int(t), float(v)
    cir, log = OUT / f"buf_{c}_{t}_{v}.cir", OUT / f"buf_{c}_{t}_{v}.log"
    cir.write_text(netlist(c, t, v))
    log.unlink(missing_ok=True)
    subprocess.run(["ngspice", "-b", "-o", log.name, cir.name], cwd=OUT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    text = log.read_text(errors="replace") if log.exists() else ""
    got = {}
    for line in text.splitlines():
        f = line.split()
        if f and f[0] in ("OP", "SIG", "PSR"):
            got[f[0]] = [float(x) for x in f[1:]]
        elif f and f[0] in ("PM", "Z"):
            got[f[0], int(f[1])] = [float(x) for x in f[2:]]
    try:
        row = dict(corner=c, temp_C=t, vdd=v, vcm_V=round(got["OP"][0], 4))
        for k, cap in enumerate(CAPS):
            fu, pm = got["PM", k]
            if fu < 1e5:                     # loop gain "crossing" at a few Hz = wrong DC point
                sys.exit(f"bad operating point for the {cap} pF copy at {point}, see {log}")
            z20, ztop = got["Z", k]
            row.update({f"pm_{cap}pF": round(pm - 360 if pm > 180 else pm, 1),
                        f"z20k_{cap}pF": round(z20, 1), f"zpeak_{cap}pF": round(ztop, 0)})
        c1, top, bpp, bpb, lpp, lpb = got["SIG"]
        p1, b1, p2, b2 = got["PSR"]
        row.update(vcm_ripple_20k_mV_per_V=round(c1 * 1e3, 3), vcm_ripple_peak_mV_per_V=round(top * 1e3, 3),
                   bp20k_change_dB=round(bpb - bpp, 4), lp1k_change_dB=round(lpb - lpp, 4),
                   psr_lp1k_perfect_dB=round(-p1, 1), psr_lp1k_buffered_dB=round(-b1, 1),
                   psr_lp20k_perfect_dB=round(-p2, 1), psr_lp20k_buffered_dB=round(-b2, 1))
    except (KeyError, ValueError):
        sys.exit(f"incomplete results, end of {log}:\n" + "\n".join(text.splitlines()[-25:]))
    return row


def main():
    args = sys.argv[1:]
    if args == ["all"]:
        points = [f"{c},{t},{v}" for c in ("tt", "ss", "ff", "sf", "fs")
                  for t in (-40, 27, 125) for v in (1.62, 1.8, 1.98)]
    else:
        points = args or KEY
    for p in (LIB, OPAMP):
        if not p.exists():
            sys.exit(f"not found: {p}")
    OUT.mkdir(parents=True, exist_ok=True)
    rows, start = [], time.time()
    for n, p in enumerate(points, 1):
        print(f"[{n}/{len(points)}] {p} ...", flush=True)
        rows.append(run(p))
        print(f"[{n}/{len(points)}] done, about {(time.time() - start) / n * (len(points) - n) / 60:.1f} min left")

    lo = lambda k: min(r[k] for r in rows)
    hi = lambda k: max(r[k] for r in rows)
    print("\n== stability and output impedance, worst over the points run")
    print("  C on VCM (pF) | phase margin deg | Zout at 20 kHz ohm | Zout peak ohm")
    for cap in CAPS:
        print(f"  {cap:13d} | {lo(f'pm_{cap}pF'):16.1f} | {hi(f'z20k_{cap}pF'):18.1f} | {hi(f'zpeak_{cap}pF'):.0f}")
    print("\n== in the filter (c2), buffered VCM against a perfect one")
    print(f"  VCM voltage                  : {lo('vcm_V'):.4f} .. {hi('vcm_V'):.4f} V")
    print(f"  ripple on VCM at 20 kHz      : up to {hi('vcm_ripple_20k_mV_per_V')} mV per V of input")
    print(f"  ripple on VCM, worst freq.   : up to {hi('vcm_ripple_peak_mV_per_V')} mV per V of input")
    print(f"  BP gain change at 20 kHz     : {lo('bp20k_change_dB')} .. {hi('bp20k_change_dB')} dB")
    print(f"  LP gain change at 1 kHz      : {lo('lp1k_change_dB')} .. {hi('lp1k_change_dB')} dB")
    for f in ("1k", "20k"):
        print(f"  supply rejection to LP, {f:>3s}  : perfect VCM {lo(f'psr_lp{f}_perfect_dB')} dB, "
              f"buffered {lo(f'psr_lp{f}_buffered_dB')} dB (worst point)")
    name = HERE / "results_vcm_buffer.csv" if args == ["all"] else OUT / "vcm_buffer_last.csv"
    with open(name, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"\nwritten: {name}")


if __name__ == "__main__":
    main()
