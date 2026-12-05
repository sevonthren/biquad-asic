#!/usr/bin/env python3
"""
State-variable (KHN) biquad model: ideal formulas vs. a node-by-node solve
with real (single-pole) op-amps.

Circuit (all voltages relative to VCM):
  summer   : Vin, Vlp, Vhp through equal resistors into its inverting input;
             Vbp reaches the + input through a divider of ratio k  (Q = 1/(3k))
  integr. 1: Vhp -> R -> inverting node, C from Vbp back      (output Vbp)
  integr. 2: Vbp -> R -> inverting node, C from Vlp back      (output Vlp)
  notch    : inverting summer, Vn = -(Vhp + Vlp)

Op-amp: A(s) = A0 / (1 + s/wp),  wp = 2*pi*GBW/A0  (GBW = A0 * fp)

Run:  python3 biquad_model.py        (prints tables, writes biquad_responses.png)
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PI2 = 2 * np.pi


def opamp_gain(s, a0, gbw):
    """Single-pole open-loop gain. a0=inf means ideal."""
    if np.isinf(a0):
        return 1e12 + 0j * s            # numerically 'infinite'
    wp = PI2 * gbw / a0
    return a0 / (1 + s / wp)


def solve_khn(f, f0, q, a0=np.inf, gbw=np.inf,
              hp_gain=1.0, lp_gain=1.0, r=1.0e6):
    """Return Vhp, Vbp, Vlp, Vnotch for Vin = 1 at frequencies f (array).

    hp_gain / lp_gain scale the two paths into the notch summer
    (their mismatch limits the notch depth).
    """
    c = 1.0 / (PI2 * f0 * r)             # R*C = 1/w0
    k = 1.0 / (3.0 * q)
    out = np.zeros((len(f), 4), dtype=complex)
    for i, fi in enumerate(f):
        s = 1j * PI2 * fi
        A = opamp_gain(s, a0, gbw)
        g = 1.0 / r + s * c              # admittance of R || C
        # unknowns x = [Vhp, Vbp, Vlp]
        #   summer :  Vhp = A (k Vbp - (Vin + Vlp + Vhp)/3)
        #   integ1 :  Vbp = -A (Vhp/R + sC Vbp)/g
        #   integ2 :  Vlp = -A (Vbp/R + sC Vlp)/g
        m = np.array([
            [1 + A / 3,      -A * k,            A / 3],
            [A / (r * g),    1 + A * s * c / g, 0],
            [0,              A / (r * g),       1 + A * s * c / g],
        ], dtype=complex)
        rhs = np.array([-A / 3, 0, 0], dtype=complex)
        vhp, vbp, vlp = np.linalg.solve(m, rhs)
        # notch: inverting summer, Vn = -A (Vhp*hp + Vlp*lp + Vn)/3
        vsum = hp_gain * vhp + lp_gain * vlp
        vn = -A * vsum / 3.0 / (1 + A / 3.0)
        out[i] = [vhp, vbp, vlp, vn]
    return out


def measured_f0_q(f0, q, a0, gbw):
    """Find the band-pass peak: its frequency ~ f0, its height ~ Q."""
    f = np.geomspace(f0 / 3, f0 * 3, 1500)
    bp = np.abs(solve_khn(f, f0, q, a0, gbw)[:, 1])
    i = int(np.argmax(bp))
    return f[i], bp[i]


def main():
    # ---------- 1. ideal responses ----------------------------------
    f0, q = 5e3, 1.0
    f = np.geomspace(100, 200e3, 600)
    ideal = solve_khn(f, f0, q)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for col, name in enumerate(["high-pass", "band-pass", "low-pass", "notch"]):
        ax.semilogx(f, 20 * np.log10(np.abs(ideal[:, col]) + 1e-12), label=name)
    ax.set_ylim(-60, 12)
    ax.set_xlabel("frequency (Hz)")
    ax.set_ylabel("gain (dB)")
    ax.set_title(f"Ideal KHN biquad, f0 = {f0/1e3:.0f} kHz, Q = {q}")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig("biquad_responses.png", dpi=130)

    # ---------- 2. real op-amp: f0 and Q errors ----------------------
    print("\n== Q and f0 error with a real op-amp (A0 = 1000, GBW as shown) ==")
    print("   est. = my first-order rule 5*Q*f0/GBW (Q up) minus 2*Q/A0 (Q down)\n")
    for gbw in (5e6, 10e6):
        print(f"GBW = {gbw/1e6:.0f} MHz")
        print(f"{'f0 (kHz)':>9} {'Q':>5} {'Q meas':>8} {'Q err %':>8} "
              f"{'est. %':>8} {'f0 err %':>9}")
        for f0d in (1e3, 5e3, 10e3, 20e3):
            for qd in (0.7, 1.0, 2.0):
                fm, qm = measured_f0_q(f0d, qd, 1000.0, gbw)
                est = 100 * (5 * qd * f0d / gbw - 2 * qd / 1000.0)
                print(f"{f0d/1e3:9.0f} {qd:5.1f} {qm:8.3f} "
                      f"{100*(qm/qd-1):8.2f} {est:8.2f} {100*(fm/f0d-1):9.2f}")
        print()

    # ---------- 3. what finite gain alone does ----------------------
    print("== Finite DC gain only (GBW ideal), f0 = 5 kHz, Q = 2 ==")
    for a0 in (100, 300, 1000, 3000):
        # model gain as flat: pick a huge GBW so the pole is far away
        fm, qm = measured_f0_q(5e3, 2.0, float(a0), a0 * 1e9)
        print(f"  A0 = {a0:5d} ({20*np.log10(a0):4.0f} dB): "
              f"Q error {100*(qm/2.0-1):6.2f} %   (2Q/A0 = {100*2*2.0/a0:5.2f} %)")

    # ---------- 4. notch depth vs. path mismatch --------------------
    print("\n== Notch depth at f0 vs. HP/LP path mismatch (ideal op-amps) ==")
    print(f"{'Q':>5} {'mismatch %':>11} {'depth (dB)':>11} {'eps*Q (dB)':>11}")
    for qd in (0.7, 1.0, 2.0, 5.0):
        for eps in (0.001, 0.01, 0.05):
            fN = np.array([5e3])
            vn = solve_khn(fN, 5e3, qd, hp_gain=1 + eps)[0, 3]
            print(f"{qd:5.1f} {100*eps:11.1f} {20*np.log10(abs(vn)):11.1f} "
                  f"{20*np.log10(eps*qd):11.1f}")

    # ---------- 5. process spread of f0 -----------------------------
    rng = np.random.default_rng(1)
    n = 20000
    res = rng.normal(1.0, 0.20 / 3, n)    # +-20 % at 3 sigma
    cap = rng.normal(1.0, 0.10 / 3, n)    # +-10 % at 3 sigma
    f0s = 1.0 / (res * cap)
    print("\n== f0 spread with R +-20 %, C +-10 % (3 sigma), no trim ==")
    print(f"  mean {100*(f0s.mean()-1):+.2f} %, std {100*f0s.std():.2f} %, "
          f"3-sigma range {100*(np.percentile(f0s,0.135)-1):+.1f} % ... "
          f"{100*(np.percentile(f0s,99.865)-1):+.1f} %")
    print("  trim steps for a +-40 % range at ~1 % resolution: "
          f"{int(np.ceil(np.log2(0.8 / 0.01)))} bits")
    print("\nWrote biquad_responses.png")


if __name__ == "__main__":
    main()
