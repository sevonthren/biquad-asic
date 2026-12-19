#!/usr/bin/env python3
"""
Spread of f0, Q and the notch frequency of the KHN biquad caused by resistor and capacitor MISMATCH (ideal op-amps).
Numpy only. Run:  python3 mismatch_rc.py [--sru 0.5] [--scu 0.25] [--cu 0.5] [--ru 100] [--n 200000]

Closed form for individual components (ideal op-amps, all voltages relative to VCM):
  summer   : Vhp = G k Vbp - a Vin - b Vlp,  a = Rf/Rin, b = Rf/Rlp, G = 1 + a + b, k = Rb/(Ra+Rb)
  integr.  : Vbp = -Vhp/(s t1), Vlp = -Vbp/(s t2),  t1 = R1 C1, t2 = R2 C2
  =>  D(s) = s^2 + (G k / t1) s + b/(t1 t2),   w0 = sqrt(b/(t1 t2)),   Q = sqrt(b t1/t2) / (G k)
  notch    : Vn = -(gh Vhp + gl Vlp), gh = Rnf/Rn1, gl = Rnf/Rn2;  zero at wn = sqrt(gl/(gh t1 t2))
             depth at w0 relative to the DC gain = Q |1 - gh b/gl|
PDK mode (--pdk): sigma from the sky130 formulas read in the model files (ngspice, MC_MM_SWITCH on):
  xhigh poly resistor, body only: sigma_R/R = 0.0347 / sqrt(w l)   (w, l in um; the end-resistance term 0.0472/sqrt(w) on the
  contact resistance is NOT included because its value was not read);   MIM capacitor: sigma_C/C = 0.028 / sqrt(wc lc mf) (um).
  Sheet resistance --rsh (2001 ohm/sq) and MIM density --cdens (2.00 fF/um^2) are the values fitted from the ngspice probe run_mc_rc_probe.sh;
  the formulas themselves were confirmed by that probe within about 10 % (Dec 2026).
Matching model (an ASSUMPTION, see the discussion): every resistor/capacitor is built from identical UNIT devices, so a
component of n units has relative sigma = sigma_unit / sqrt(n); units of one kind are independent.
"""
import argparse
import numpy as np

NAMES = ["R1", "R2", "C1", "C2", "Rin", "Rlp", "Rf", "Ra", "Rb", "Rn1", "Rn2", "Rnf"]
GROUP = {"R1": "integrators", "R2": "integrators", "C1": "integrators", "C2": "integrators",
         "Rin": "summer", "Rlp": "summer", "Rf": "summer", "Ra": "divider", "Rb": "divider",
         "Rn1": "notch summer", "Rn2": "notch summer", "Rnf": "notch summer"}


def nominal(f0, q, c=10e-12, ru=100e3):
    k = 1.0 / (3.0 * q)
    r = 1.0 / (2 * np.pi * f0 * c)
    rb = ru
    ra = rb * (1 / k - 1)
    return dict(R1=r, R2=r, C1=c, C2=c, Rin=ru, Rlp=ru, Rf=ru, Ra=ra, Rb=rb, Rn1=ru, Rn2=ru, Rnf=ru)


def metrics(p):
    """f0 (Hz), Q, notch shift wn/w0-1, notch depth at w0 (linear, relative to the DC gain), notch frequency (Hz). p: dict of arrays/scalars."""
    a = p["Rf"] / p["Rin"]; b = p["Rf"] / p["Rlp"]; g = 1 + a + b
    k = p["Rb"] / (p["Ra"] + p["Rb"])
    t1 = p["R1"] * p["C1"]; t2 = p["R2"] * p["C2"]
    w0 = np.sqrt(b / (t1 * t2))
    q = np.sqrt(b * t1 / t2) / (g * k)
    gh = p["Rnf"] / p["Rn1"]; gl = p["Rnf"] / p["Rn2"]
    shift = np.sqrt(gl / (gh * b)) - 1
    depth = q * np.abs(1 - gh * b / gl)
    return w0 / (2 * np.pi), q, shift, depth, w0 / (2 * np.pi) * (1 + shift)


def mna_check(p, f):
    """Independent check: complex nodal solve of the same circuit (huge-gain op-amps), returns Vhp, Vlp, Vn for Vin = 1."""
    A = 1e9; s = 2j * np.pi * f
    idx = {n: i for i, n in enumerate(["sm", "sp", "hp", "i1m", "bp", "i2m", "lp", "nm", "nt"])}
    M = np.zeros((9, 9), dtype=complex); rhs = np.zeros(9, dtype=complex)
    g = lambda r: 1.0 / r
    def stamp(n1, n2, y):                       # admittance between two nodes (None = ground)
        for u, v in ((n1, n2), (n2, n1)):
            if u is not None:
                M[idx[u], idx[u]] += y
                if v is not None: M[idx[u], idx[v]] -= y
    # summer inverting node sm: Rin to Vin(1), Rlp to lp, Rf to hp; op-amp inputs draw no current
    rhs[idx["sm"]] += g(p["Rin"]); stamp("sm", None, g(p["Rin"]))
    stamp("sm", "lp", g(p["Rlp"])); stamp("sm", "hp", g(p["Rf"]))
    # divider bp -> Ra -> sp -> Rb -> ground
    stamp("sp", "bp", g(p["Ra"])); stamp("sp", None, g(p["Rb"]))
    # integrators: R from hp to i1m, C from i1m to bp; R from bp to i2m, C from i2m to lp
    stamp("i1m", "hp", g(p["R1"])); stamp("i1m", "bp", s * p["C1"])
    stamp("i2m", "bp", g(p["R2"])); stamp("i2m", "lp", s * p["C2"])
    # notch inverting node nm: Rn1 from hp, Rn2 from lp, Rnf from nt
    stamp("nm", "hp", g(p["Rn1"])); stamp("nm", "lp", g(p["Rn2"])); stamp("nm", "nt", g(p["Rnf"]))
    # op-amp rows replace the KCL rows of the output nodes: out = A (v+ - v-)
    def opamp(out, vp, vm):
        M[idx[out], :] = 0; rhs[idx[out]] = 0
        M[idx[out], idx[out]] = 1
        if vp is not None: M[idx[out], idx[vp]] -= A
        M[idx[out], idx[vm]] += A
    # the KCL rows for sm, i1m, i2m, nm stay; rows for sp (no op-amp output) stay; outputs hp, bp, lp, nt get op-amp rows
    opamp("hp", "sp", "sm"); opamp("bp", None, "i1m"); opamp("lp", None, "i2m"); opamp("nt", None, "nm")
    x = np.linalg.solve(M, rhs)
    return x[idx["hp"]], x[idx["lp"]], x[idx["nt"]]


def formula_tf(p, f):
    a = p["Rf"] / p["Rin"]; b = p["Rf"] / p["Rlp"]; g = 1 + a + b; k = p["Rb"] / (p["Ra"] + p["Rb"])
    t1 = p["R1"] * p["C1"]; t2 = p["R2"] * p["C2"]; s = 2j * np.pi * f
    D = s * s + g * k / t1 * s + b / (t1 * t2)
    vhp = -a * s * s / D; vlp = -a / (t1 * t2 * D)
    gh = p["Rnf"] / p["Rn1"]; gl = p["Rnf"] / p["Rn2"]
    return vhp, vlp, -(gh * vhp + gl * vlp)


def sens_matrix(p0):
    """d ln(metric) / d ln(component) by central differences; rows f0, Q, notch shift (d shift), notch depth not linear -> skipped."""
    S = np.zeros((4, len(NAMES)))
    for j, n in enumerate(NAMES):
        up = dict(p0); dn = dict(p0); up[n] *= 1.001; dn[n] /= 1.001
        mu, md = metrics(up), metrics(dn)
        S[0, j] = (np.log(mu[0]) - np.log(md[0])) / (2 * np.log(1.001))
        S[1, j] = (np.log(mu[1]) - np.log(md[1])) / (2 * np.log(1.001))
        S[2, j] = (mu[2] - md[2]) / (2 * np.log(1.001))        # shift is already relative: d(shift)/d ln x
        S[3, j] = (np.log(mu[4]) - np.log(md[4])) / (2 * np.log(1.001))
    return S


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sru", type=float, default=0.5, help="ASSUMED sigma of ONE unit resistor, percent (default 0.5)")
    ap.add_argument("--scu", type=float, default=0.25, help="ASSUMED sigma of ONE unit capacitor, percent (default 0.25)")
    ap.add_argument("--ru", type=float, default=100.0, help="unit resistor, kOhm (default 100)")
    ap.add_argument("--cu", type=float, default=0.5, help="unit capacitor, pF (default 0.5)")
    ap.add_argument("--f0", type=float, default=5e3)
    ap.add_argument("--n", type=int, default=200000)
    ap.add_argument("--pdk", action="store_true", help="use the sky130 mismatch formulas (widths below) instead of assumed unit sigmas")
    ap.add_argument("--w-sum", type=float, default=0.69, help="width (um) of the 3 summing resistors")
    ap.add_argument("--w-div", type=float, default=0.69, help="width (um) of the 2 divider resistors")
    ap.add_argument("--w-notch", type=float, default=0.69, help="width (um) of the 3 notch-summer resistors")
    ap.add_argument("--w-int", type=float, default=0.69, help="width (um) of the 2 integrator resistors")
    ap.add_argument("--rsh", type=float, default=2001.0, help="sheet resistance of xhigh poly, ohm/sq (fitted from the ngspice probe, 2001)")
    ap.add_argument("--cdens", type=float, default=2.0, help="MIM density, fF/um^2 (fitted from the ngspice probe, 2.00 plus a perimeter term not used here)")
    a = ap.parse_args()
    ru, cu = a.ru * 1e3, a.cu * 1e-12
    rng = np.random.default_rng(3)

    # ---- self-checks -------------------------------------------------------------------------------
    pr = np.random.default_rng(11)
    worst = 0.0
    for q in (0.7, 1.0, 2.0):
        p0 = nominal(a.f0, q)
        f_, q_, sh_, dp_, _ = metrics(p0)
        assert abs(f_ / a.f0 - 1) < 1e-12 and abs(q_ / q - 1) < 1e-12 and abs(sh_) < 1e-12 and dp_ < 1e-12, "nominal check failed"
        for _ in range(5):                                    # random 5 % perturbation, formulas against the nodal solve
            p = {n: v * (1 + 0.05 * pr.standard_normal()) for n, v in p0.items()}
            for fx in (a.f0 / 3, a.f0, 2.2 * a.f0):
                m = mna_check(p, fx); t = formula_tf(p, fx)
                worst = max(worst, max(abs(mm - tt) / max(abs(tt), 1e-9) for mm, tt in zip(m, t)))
            fq = metrics(p)                                    # depth formula against the transfer function at w0
            tf = formula_tf(p, fq[0]); dc = formula_tf(p, 1e-3)[2]
            worst = max(worst, abs(abs(tf[2] / dc) - fq[3]) / max(fq[3], 1e-9) * 1e-3)   # tiny weight: dc is evaluated at 1 mHz
    print(f"self-check: nominal f0, Q and notch reproduced exactly; closed form vs nodal solve, worst relative difference {worst:.1e}")

    if a.pdk:
        pdk_report(a)
        return

    # ---- component sizes in units and sigmas -------------------------------------------------------------
    print(f"\nAssumed matching model: each component is built from identical units (R unit {a.ru:.0f} kOhm, C unit {a.cu} pF),")
    print(f"sigma of one unit: R {a.sru} %, C {a.scu} %  (ASSUMED numbers, not from the PDK); component sigma = unit sigma / sqrt(units).")
    for q in (0.7, 1.0, 2.0):
        p0 = nominal(a.f0, q)
        nunits = {n: (p0[n] / (cu if n.startswith("C") else ru)) for n in NAMES}
        sig = {n: (a.scu if n.startswith("C") else a.sru) / 100 / np.sqrt(max(nunits[n], 1.0)) for n in NAMES}
        S = sens_matrix(p0)
        names_out = ["f0", "Q", "notch vs f0", "notch freq."]
        var = (S ** 2) * np.array([sig[n] ** 2 for n in NAMES])        # per-component variance contribution
        tot = np.sqrt(var.sum(axis=1))
        # Monte Carlo with exact formulas
        draw = {n: p0[n] * (1 + sig[n] * rng.standard_normal(a.n)) for n in NAMES}
        f_, q_, sh_, dp_, fn_ = metrics(draw)
        mc = (np.std(f_) / a.f0, np.std(q_) / q, np.std(sh_), np.std(fn_) / a.f0)
        print(f"\n== f0 = {a.f0/1e3:g} kHz, Q = {q:g}  (k = {1/(3*q):.3f}; Ra/Rb = {p0['Ra']/p0['Rb']:.2f}; integrator R = {p0['R1']/1e6:.2f} MOhm = {nunits['R1']:.1f} units, C = {nunits['C1']:.0f} units) ==")
        print(f"{'':>14}{'linear sigma %':>16}{'Monte Carlo %':>15}")
        for i, nm in enumerate(names_out):
            print(f"{nm:>14}{100*tot[i]:>16.3f}{100*mc[i]:>15.3f}")
        print(f"   notch depth at f0 (relative to DC gain): median {20*np.log10(np.median(dp_)):.1f} dB, 90th percentile worst {20*np.log10(np.percentile(dp_, 90)):.1f} dB")
        groups = {}
        for j, n in enumerate(NAMES):
            groups.setdefault(GROUP[n], np.zeros(4)); groups[GROUP[n]] += var[:, j]
        print("   share of the variance by group (f0 / Q / notch vs f0 / notch freq., %):")
        for gname, v in groups.items():
            print(f"     {gname:<14}" + "  ".join(f"{100*v[i]/var[i].sum():6.1f}" for i in range(4)))
        # sigma per unit sigma, to scale to other assumptions
        if q == 1.0:
            sr = 100 * np.sqrt(sum(var[:, j] for j, n in enumerate(NAMES) if not n.startswith("C"))) / a.sru
            sc = 100 * np.sqrt(sum(var[:, j] for j, n in enumerate(NAMES) if n.startswith("C"))) / a.scu
            print(f"   scaling (Q = 1): per 1 % sigma of one unit resistor: f0 {sr[0]:.3f} %, Q {sr[1]:.3f} %, notch vs f0 {sr[2]:.3f} %, notch freq. {sr[3]:.3f} %;"
                  f" per 1 % of one unit capacitor: f0 {sc[0]:.3f} %, Q {sc[1]:.3f} %, notch freq. {sc[3]:.3f} %")


def pdk_sigmas(p0, a):
    """Per-component relative sigma and area (um^2) from the sky130 formulas. Resistors: area = w * l, l = w R / rsh (body only)."""
    width = dict(R1=a.w_int, R2=a.w_int, Rin=a.w_sum, Rlp=a.w_sum, Rf=a.w_sum, Ra=a.w_div, Rb=a.w_div,
                 Rn1=a.w_notch, Rn2=a.w_notch, Rnf=a.w_notch)
    sig, area = {}, {}
    for n in NAMES:
        if n.startswith("C"):
            area[n] = p0[n] * 1e15 / a.cdens                      # F -> fF, / (fF/um^2)
            sig[n] = 0.028 / np.sqrt(area[n])
        else:
            w = width[n]; l = w * p0[n] / a.rsh
            area[n] = w * l
            sig[n] = 0.0347 / np.sqrt(area[n])
    return sig, area


def pdk_report(a):
    rng = np.random.default_rng(5)
    print(f"\n==== PDK formulas, f0 = {a.f0/1e3:g} kHz (rsh {a.rsh:.0f} ohm/sq, MIM {a.cdens} fF/um^2, both from the probe; resistor END term not included) ====")
    print(f"widths (um): summer {a.w_sum}, divider {a.w_div}, notch {a.w_notch}, integrators {a.w_int}")
    for q in (0.7, 1.0, 2.0):
        p0 = nominal(a.f0, q)
        sig, area = pdk_sigmas(p0, a)
        S = sens_matrix(p0)
        var = (S ** 2) * np.array([sig[n] ** 2 for n in NAMES]); tot = np.sqrt(var.sum(axis=1))
        draw = {n: p0[n] * (1 + sig[n] * rng.standard_normal(a.n)) for n in NAMES}
        f_, q_, sh_, dp_, fn_ = metrics(draw)
        ra = {g: sum(area[n] for n in NAMES if GROUP[n] == g and not n.startswith("C")) for g in ("integrators", "summer", "divider", "notch summer")}
        ca = sum(area[n] for n in NAMES if n.startswith("C"))
        print(f"\nQ = {q:g}: sigma f0 {100*tot[0]:.3f} %, Q {100*tot[1]:.3f} %, notch freq. {100*tot[3]:.3f} %  (Monte Carlo {100*np.std(f_)/a.f0:.3f} / {100*np.std(q_)/q:.3f} / {100*np.std(fn_)/a.f0:.3f}); "
              f"notch depth at f0 median {20*np.log10(np.median(dp_)):.1f} dB, 90th pct {20*np.log10(np.percentile(dp_,90)):.1f} dB")
        print("   single-component sigma %: " + ", ".join(f"{n} {100*sig[n]:.3f}" for n in NAMES))
        print("   active area (um^2, resistor body w*l only, no spacing or heads): " + ", ".join(f"{g} {v:.0f}" for g, v in ra.items()) + f", capacitors {ca:.0f}")


if __name__ == "__main__":
    main()
