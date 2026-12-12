#!/usr/bin/env python3
"""Turn the three AC logs (signal, VDD ripple, VSS ripple) into PSRR tables.

usage: analyze_psrr.py PREFIX TAG [--brief] [--detail] [--nodes lp,bp,hp]
       reads out/PREFIX_TAG_{sig,vdd,vss}.log, lines of the form  RES <node> <freq_Hz> <gain_dB>

Each log holds the gain from ONE 1 V AC source to each node, so
  PSRR+ = signal gain - gain(VDD ripple -> node),   PSRR- = signal gain - gain(VSS ripple -> node)
(dB, higher is better). 'ripple gain' is the absolute dB level at the node for 1 V of ripple.
--brief prints PSRR+/PSRR- at 1 kHz, 20 kHz, 100 kHz of node 'out' (for the corner CSV).
"""
import argparse, math, os, re, sys

RUNS = ("sig", "vdd", "vss")


def parse(path):
    d = {}
    if not os.path.exists(path):
        return d
    with open(path, errors="replace") as f:
        for line in f:
            m = re.match(r"RES\s+(\S+)\s+(\S+)\s+(\S+)", line.strip())
            if not m:
                continue
            try:
                d[(m.group(1), float(m.group(2)))] = float(m.group(3))
            except ValueError:
                pass                              # measurement failed, value not a number
    return d


def fmt(x, w=7):
    return f"{x:{w}.1f}" if x is not None and not math.isnan(x) else " " * (w - 3) + "n/a"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix"); ap.add_argument("tag")
    ap.add_argument("--outdir", default="out")
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--nodes", default=None)
    a = ap.parse_args()

    data = {r: parse(os.path.join(a.outdir, f"{a.prefix}_{a.tag}_{r}.log")) for r in RUNS}
    empty = [r for r in RUNS if not data[r]]
    if empty:
        print(f"no RES lines in the logs for run(s): {', '.join(empty)} (check out/{a.prefix}_{a.tag}_*.log)", file=sys.stderr)
        if a.brief:
            print("nan nan nan nan nan nan")
        sys.exit(1)

    nodes = sorted({k[0] for k in data["sig"]}, key=lambda n: ["out", "lp", "bp", "hp", "notch"].index(n) if n in ("out", "lp", "bp", "hp", "notch") else 9)
    if a.nodes:
        nodes = [n for n in a.nodes.split(",") if n in nodes]
    freqs = sorted({k[1] for k in data["sig"]})

    def g(run, n, f):
        return data[run].get((n, f))

    def psrr(sup, n, f):
        s, r = g("sig", n, f), g(sup, n, f)
        return None if s is None or r is None else s - r

    if a.brief:
        vals = []
        for sup in ("vdd", "vss"):
            for f in (1000.0, 20000.0, 100000.0):
                p = psrr(sup, "out", f)
                vals.append("nan" if p is None else f"{p:.2f}")
        print(" ".join(vals))
        return

    print(f"== SUPPLY REJECTION [{a.tag}]   (PSRR = signal gain minus ripple gain; higher is better)")
    if a.detail:
        for n in nodes:
            print(f"\nnode {n}:")
            print(f"{'f Hz':>10} {'signal dB':>10} {'VDD->node':>10} {'VSS->node':>10} {'PSRR+ dB':>9} {'PSRR- dB':>9}")
            for f in freqs:
                print(f"{f:10.0f} {fmt(g('sig', n, f), 10)} {fmt(g('vdd', n, f), 10)} {fmt(g('vss', n, f), 10)} "
                      f"{fmt(psrr('vdd', n, f), 9)} {fmt(psrr('vss', n, f), 9)}")
            if n == "notch":
                print("  (notch: the signal gain collapses near f0, so PSRR there is not meaningful; read the ripple columns)")
    else:
        head = f"{'':>7}" + "".join(f"{f:>8.0f}" for f in freqs) + "   <- f in Hz"
        for label, sup in (("PSRR+ (VDD ripple), dB", "vdd"), ("PSRR- (VSS ripple), dB", "vss")):
            print(f"\n{label}\n{head}")
            for n in nodes:
                print(f"{n:>7}" + "".join(f"{fmt(psrr(sup, n, f), 8)}" for f in freqs))
        print("\n(ripple gain in absolute dB per node: rerun the analysis with --detail)")


if __name__ == "__main__":
    main()
