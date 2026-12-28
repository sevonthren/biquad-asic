# Handoff: programmable audio biquad chip (sky130A, no shuttle)

Written 2026-12-06 at the end of a long chat; updated 2026-12-12 at the end of a second chat
(op-amp range/swing tests and large-signal biquad tests). A new Claude has no memory of that chat and cannot
see the files created in it. This document plus the Git repository are the whole handoff.

## 0. How to use this document

**For the user:** start the new chat by uploading this file (and, if the repository is private, a
zip of it), then paste the opening message in section 14. Fill in the boxes marked **USER TO FILL**.

**For the new Claude:**
1. Read this whole file before answering anything.
2. The repository is the source of truth for files; `docs/decisions.md` is the source of truth for
   decisions. If this file and the repository disagree, ask the user to run `git log --oneline`
   and `git status` and paste the output.
3. Do not claim a file works unless it was run. See section 4 for what has actually been run.
4. In the previous chat's sandbox, ngspice, Magic and Netgen were NOT available; only Python
   (numpy, scipy, matplotlib) was. Every netlist and script was therefore tested by the user, not
   by Claude. Check which tools your own sandbox has.
   The same was true in the second chat: scripts were checked there only against a fake ngspice
   that writes synthetic data (good for plumbing and analysis maths, useless for physics). Every
   real result in this file came from the user's own runs. The user's Python has no scipy: keep
   analysis scripts numpy-only.
5. In the second chat the GitHub URL could not be fetched (rate limit), so the user sent a zip:
   `cd ~ && zip -r biquad-asic.zip biquad-asic -x 'biquad-asic/.git/*'`. Try `web_fetch` first.

## 1. The user and how to work with them

- A beginner at chip design. They want the reasoning ("why"), small steps, and exact commands.
  They asked for theory in depth before building, and they like to understand each block.
- They run everything themselves and paste results or screenshots back. The best progress came from
  comparing their numbers with predicted numbers and explaining any difference.
- Windows 11 with WSL2 Ubuntu (machine `DEATHSTAR`, user `gowkatme`). Magic windows work through WSLg.
- They commit to Git after each checkpoint and keep `docs/decisions.md` updated.
- Style that worked: state clearly when something is untested; when a number from an earlier
  message was wrong, say so and correct it (section 10 lists the corrections).
- One question at a time at most; do not bury them in options.
- Give complete, literal commands. A placeholder such as `cp <new file> .` gets typed literally
  (it happened once). Scripts copied from Windows may need `sed -i 's/\r$//' file`. Run
  `git status --short` before every commit and `git add` only named files.
- When asked to explain results "in layman terms": verdict first, then a short table, then what
  is not covered. They paste real outputs back, so ask for the exact command output.

## 2. Goal and constraints

- Build a mixed-signal ASIC design: a programmable audio filter with four responses
  (low-pass, high-pass, band-pass, band-stop; "band-gap" in the first message meant band-stop),
  f0 from 1 kHz to 20 kHz, controlled over SPI.
- **No shuttle and no budget.** Tiny Tapeout TTSKY27a was researched and dropped on cost
  (it allows 2 cheap analog pins, about 160 x 225 um for a 1x2 tile, minimum about EUR 220).
  The deliverable is a design proven by simulation, DRC, LVS and post-layout simulation, written up
  honestly ("simulation predicts ..."). Nothing will be fabricated.
- The user wants the SPI/digital block kept, because it makes the project mixed-signal and exercises
  the LanEx flow.
- It is a learning project meant to show evidence of knowledge of analog circuits and their applications in VLSI (stated Dec 2026). The outputs stay four separate
  analog pins: the digital block (SPI registers) only sets the f0 trim, range, Q select and output enables and is not in the signal path.
- Habits that keep a later shuttle possible: analog on met1-met4 only, power as wide vertical met4
  stripes, analog macro and digital control separate, modest area.

## 3. Environment

| Item | Value |
|---|---|
| OS | Windows 11 + WSL2 Ubuntu |
| Tools | Magic 8.3.685 (`/usr/local/bin/magic`), ngspice 45.2, xschem, KLayout, Netgen (command **`netgen-lvs`**) |
| PDK | `PDK_ROOT=/usr/local/share/pdk`, `PDK=sky130A` |
| Python | system `python3` with numpy and matplotlib; **no scipy** |
| Magic launch | with `-rcfile $PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc`; GUI `-d XR` works |
| Repository | `~/biquad-asic` (Linux home, pushed to GitHub over SSH). https://github.com/sevonthren/biquad-asic |
| Original macro project | `~/mstest` (copied into the repo under `test-macro/`) |
| LanEx | GUI "cockpit"; projects at `/mnt/c/Users/kgowt/LanEx-Projects/` (the test project is `test-macro`) |

LanEx is built on LibreLane and Yosys. Its docs are on GitHub and were not readable by the previous
Claude. The cockpit's macro form and overlay JSON are in section 11.

## 4. Repository layout and what has been run

```
biquad-asic/
  README.md, LICENSE(?), .gitignore, .gitattributes
  docs/decisions.md            decisions + verification log (kept current)
  model/biquad_model.py        node-by-node Python model of the KHN biquad (real op-amps)
  analog/
    sim/
      biquad_ideal_opamp.cir, run_biquad_sim.sh      behavioural op-amps (ran, matches Python)
      charz/    charz_gmid.cir, run_charz.sh, gmid_table.py, results_tt.txt   (ran)
      opamp/    opamp_2stage.spice, tb_opamp_ac.cir, run_opamp.sh,
                tb_opamp_corner.cir, run_corners.sh, results_corners.csv      (ran)
                tb_range_follower.cir, tb_swing_inverting.cir, run_range.sh,
                analyze_range.py, results_range.csv                           (ran, Dec 2026)
                tb_psrr_opamp.cir, run_psrr.sh, analyze_psrr.py, results_psrr.csv  (ran, Dec 2026)
                tb_noise_opamp.cir, run_opamp_noise.sh, analyze_opamp_noise.py  (ran, Dec 2026)
      biquad_opamp/  biquad_opamp.cir, run_biquad_opamp.sh, expect.py        (ran, matches model)
                tb_biquad_tran.cir, run_tran.sh, analyze_tran.py              (ran, Dec 2026)
                tb_biquad_psrr.cir, run_psrr_biquad.sh  (uses ../opamp/analyze_psrr.py)  (ran, Dec 2026)
                tb_biquad_noise.cir, run_noise.sh, analyze_noise.py, predict_noise.py, compare_noise.py  (ran, Dec 2026)
    xschem/, mag/, macro/      empty so far (no schematics drawn yet)
  rtl/                         empty (SPI block not written)
  flow/                        empty (LanEx config/overlay to be copied here, no absolute paths)
  test-macro/                  the dummy_macro project (see below)
  scripts/import_mstest.sh
```

`test-macro/` contains: `mag/` (dummy_macro.mag, four pcell .mag files, wirelib.tcl, w1..w6 wiring
scripts, fix_bbox/fix_enclosure/fix_notches.tcl, export_macro.tcl, drc_report.tcl, magic.sh),
`macro/` (exported GDS, LEF, Liberty stub, Verilog black box, schematic and LVS netlists),
`scripts/` (run_lvs.sh, flat_drc.sh, inspect_lef.sh), `sim/` (tb_dummy), `lanex/` (config template).
Git state at the end of the second chat: HEAD `463cb63` (pushed), before it `f1cb9bf` (ignore
rules) and `bf440cb`; tag `v0.1-test-macro` exists. `.gitignore` now also ignores `**/sim/*/out/`
(generated run output) and `*:Zone.Identifier` (Windows download markers, untracked with
`git rm --cached`). Still verify with `git log --oneline` and `git status` at the start.

How to rerun the tests (all run by the user, in the folders shown):

```bash
cd ~/biquad-asic/analog/sim/opamp
./run_range.sh            # typical corner: follower (input range) + inverting (output swing)
./run_range.sh all        # 45 corner/temperature/supply points -> results_range.csv + worst cases
python3 analyze_range.py follower sf_-40_1.62    # re-report one finished point (tag = corner_temp_vdd)
cd ~/biquad-asic/analog/sim/biquad_opamp
./run_tran.sh             # c1, c2, c3 at tt/27 C/1.8 V: 0.5 Vpp sine at f0, FFT, THD, device margins
./run_tran.sh stress      # 3 cases x (sf -40 1.62, fs -40 1.62, sf 125 1.62), summary table
./run_tran.sh supply sf -40    # c2 at 1.62/1.68/1.71/1.76/1.80 V
cd ~/biquad-asic/analog/sim/opamp
./run_psrr.sh             # op-amp PSRR, typical corner (3 simulations)
./run_psrr.sh all         # 45 points = 135 simulations at about 130 s each; PAR=1 runs the 3 of a point in parallel
./run_psrr.sh supply sf 27     # PSRR versus supply 1.62-1.98 V (18 simulations); 'one CORNER TEMP VDD' = one point
cd ~/biquad-asic/analog/sim/biquad_opamp
./run_psrr_biquad.sh [filtered|buffered|all] [detail]   # biquad PSRR; VCM = ideal, tracking (default), filtered, buffered
python3 predict_noise.py [--check]    # resistor-only noise floor, no ngspice needed
./run_noise.sh [CORNER TEMP VDD]      # noise of c1, c2, c3 (3 launches, about 7 min); default tt 27 1.8
LABEL=allx2 P_SUM="w1=24" P_I1="w1=24" P_I2="w1=24" P_N="w1=24" ./run_noise.sh   # op-amp size variant per instance (summer, int1, int2, notch)
python3 compare_noise.py base intx2 allx2    # compare finished runs side by side
cd ../opamp && ./run_opamp_noise.sh [CORNER TEMP VDD]   # op-amp noise, 5 size variants in one launch (about 2.5 min)
cd ../opamp && ./run_mc_offset.sh [CORNER TEMP VDD]     # Monte Carlo op-amp offset, 5 size variants, N=200 (about 12 min); MM=0 control, SEED=n, N=...
cd ../biquad_opamp && ./run_mc_biquad_dc.sh [CORNER TEMP VDD]   # Monte Carlo DC output offsets, 3 sizing scenarios, N=150 (about 26 min); QRA=110k / 500k for Q 0.7 / 2
cd ../mc && ./run_mc_probe.sh off|param|libcopy [REP] [SEED]    # mismatch-switch probe (each launch about 2 min of start-up)
cd ../mc && ./run_mc_rc_probe.sh [REP]                          # xhigh-poly resistor and MIM mismatch probe (REP=10, about 2.5 min)
cd ~/biquad-asic/model && python3 mismatch_rc.py [--pdk --w-sum 1.41 --w-div 1.41 --w-notch 1.41]   # f0, Q, notch spread from R and C mismatch (numpy only, seconds)
```

## 5. Design decisions (full list in docs/decisions.md)

| Area | Decision |
|---|---|
| Topology | KHN state-variable biquad: summer + 2 inverting integrators; 4th op-amp sums HP+LP for the notch; active-RC |
| Range | f0 1-20 kHz; Q 0.7 to 2 (deliberately capped); 1.8 V supply, VCM 0.9 V, about 0.5 Vpp swing |
| Setting f0 and Q | f0 = 1/(2 pi R C) (integrators); Q = 1/(3k), k = Rb/(Ra+Rb) (divider into the summer's + input) |
| Components | C about 10 pF; R 0.8 MOhm (20 kHz) to 16 MOhm (1 kHz) in 2000 ohm/sq poly; summing resistors 100 kOhm-1 MOhm; MIM on met3-met4 only |
| Trim | about 7 bits f0 (switches at the virtual-ground node, transmission gates); Q select 2 bits (optional) |
| Op-amp | two-stage Miller, **NMOS input**, PMOS mirror, PMOS CS second stage, Cc 2 pF + Rz 1 kOhm |
| SPI | mode 0, 16-bit frame (R/W, 7-bit addr, 8-bit data), shift register on `sck`, latch on `cs_n` rising; regs 0x00 ID, 0x01 F0_TRIM, 0x02 F0_RANGE, 0x03 Q_SEL, 0x04 CTRL |
| Outputs | four separate analog pins, no analog mux in the signal path (user, Dec 2026) |
| Open | fixed Q vs 2-bit select; trim architecture; real bias generator; separate analog supply |

## 6. Theory cheat-sheet (ideal op-amps unless stated; all voltages relative to VCM)

Summer with three equal resistors (Vin, Vlp, own output Vhp) and the Q divider at the + input;
integrators `H = -1/(sRC)`:

```
Vhp = 3k*Vbp - Vin - Vlp;  Vbp = -(w0/s)Vhp;  Vlp = -(w0/s)Vbp
D(s) = s^2 + 3k w0 s + w0^2        Q = 1/(3k),  w0 = 1/(RC)
HP = -s^2/D,   BP = +w0 s/D (peak gain = Q),   LP = -w0^2/D (DC gain -1)
Notch = -(Vhp+Vlp) = +(s^2+w0^2)/D ;  depth at w0 ~ eps*Q for HP/LP path gain mismatch eps
```

Real op-amp effects (confirmed numerically within 0.1 %):
`Q error ~ 5*Q*f0/GBW - 2*Q/A0` (GBW adds lag: Q rises; finite gain leaks: Q falls).
The summer (noise gain 3) counts about 3 of the "5". Instability near `GBW ~ 5*Q*f0`.
State-variable view: x1 = Vbp, x2 = Vlp; poles are the eigenvalues of A = [[-w0/Q, -w0],[w0, 0]];
mechanical analogy LP = position, BP = velocity, HP = acceleration, Q = 1/damping.

Summer + input excursion: the divider takes k x (Vbp - VCM) and the BP peak gain is Q, so the +
input moves by amp x Q x k = amp / 3 whatever Q is: +/- 0.083 V for a 0.5 Vpp input, i.e. about
0.817-0.983 V. (The first handoff said "about 0.1 V"; this is the derived figure.)

## 7. Results so far

**Test macro `dummy_macro` (200 x 200 um):** Magic DRC 0; flat DRC of the GDS 0; Netgen LVS match
with no property errors. In LanEx (500 x 500 um die, macro at (150,150)): Magic DRC 0, KLayout DRC 0
(257 rules), router DRC 3 -> 0, LVS "match uniquely" (8 devices, 10 nets, 7 pins), XOR 0 differences,
one harmless lint warning (PINMISSING for VDDA/VSSA).

**Behavioural biquad (ngspice) vs Python model (f0 5 kHz, Q 1, A0 1000, GBW 5 MHz):**
f0 4982.56 Hz (model 4982.55), Q 1.00297 (1.00298), LP@100 Hz 0.999201 (0.99920),
HP@200 kHz 0.994139 (0.99414): agreement to 5 digits.

**Op-amp (typical):** out 0.9001 V, node a 0.6787 V, node b 0.6876 V, tail 0.248 V, M1 4.73 uA,
M5 9.47 uA, M6 and M7 164 uA total each; **gain 76.5 dB, GBW 7.27 MHz, PM 71.0 deg.**
(First attempt had `mult=` ignored by the models: M6/M7 were 10x/5x too small, PM 29 deg.)

**Op-amp corners (5 process x 3 temperature x 3 supply = 45 points, ideal 10 uA bias):**
lowest gain 66.36 dB (sf, -40 C, 1.62 V); lowest GBW 5.748 MHz (ss, 125 C, 1.62 V);
PM 69.73 deg (sf, 27 C, 1.8 V) to 73.23 deg (fs, -40 C, 1.98 V). Full list in `results_corners.csv`.

**Device data** (`charz/results_tt.txt`, typical, Vds 0.9 V): NMOS L=1: gm/Id 16 at Vgs 0.665 V,
1.4 uA/um, gm/gds 213. PMOS L=1: |Vgs| 1.0-1.14 V at gm/Id 12-16, gm/gds 370-460.
Body effect seen: tail node 0.248 V with bodies at 0 V.

**Transistor-level biquad (4 x opamp2, typical corner) vs Python single-pole model:**

| Case | f0 ngspice / model | Q ngspice / model | LP gain at f0/50 ngspice / model | Notch ngspice / model |
|---|---|---|---|---|
| c1 (5 kHz, Q 1) | 4994.56 / 4994.7 Hz | 1.00273 / 1.0031 | 1.00001 / 1.0001 | -59.9 / -59.4 dB |
| c2 (20 kHz, Q 2) | 19939.9 / 19937.8 Hz | 2.05174 / 2.0551 | 1.00026 / 1.0003 | -39.9 / -39.5 dB |
| c3 (1 kHz, Q 0.7) | 999.451 / 999.5 Hz | 0.700015 / 0.7002 | 0.99972 / 0.9998 | -88.9 / -95.3 dB |

Conclusion: f0 within 0.01 %, Q within 0.2 %; the single-pole model is validated (slightly
pessimistic). Model at the worst op-amp corner (66.4 dB, 5.75 MHz): Q error +0.34 % / +3.37 % /
-0.01 % for c1 / c2 / c3, f0 shift -0.21 / -0.47 / -0.14 %. The error is systematic with a small
spread (c2: 2.75 % typical to 3.37 % worst), so it can be pre-compensated in the divider; a Q trim
is optional.

**Op-amp input range and output swing** (`run_range.sh`; usable range = |error| < 10 mV AND every
device saturated, |Vds| > |Vdsat| with the model's own Vdsat; M1-M5, M6a, M7a recorded):
- Typical: input 0.738-1.326 V (low edge set by M5, high by M1); output swing 0.131-1.631 V (M7
  low, M6 high). The error-only window is much wider (0.074-1.533 V) and misleading: below 0.738 V
  M5 is in triode and the tail current falls (9.5 uA at 0.9 V, 4.1 uA at 0.6 V).
- Needed: summer + input about 0.817-0.983 V; outputs 0.4-1.4 V. Typical margins: input about 60 mV
  low / 0.34 V high; swing 0.27 V / 0.23 V.
- 45 corners (`results_range.csv`): worst input low edge 0.789 V (fs, -40 C, 1.62 V), worst input
  high edge 0.9825 V (sf, -40 C, 1.62 V), worst output edges 0.170 V (fs, 125 C, 1.62 V) and 1.422 V
  (sf, 125 C, 1.62 V). All worst cases are at the 1.62 V supply. The one CSV "FAIL" is the sf,
  -40 C point against the rounded 1.00 V need; against the derived 0.983 V it is a tie. Worst-case
  margins: input low about 28 mV, input high about 0, output top about 22 mV.

**Large-signal biquad** (`run_tran.sh`; 0.5 Vpp sine at f0 for c1/c2/c3, last 10 periods, FFT;
"dB vs mdl" = fundamental against the small-signal Python model):
- Typical (tt, 27 C, 1.8 V): THD 0.001-0.010 % (BP 0.002/0.005/0.001, LP 0.001/0.002/0.001, HP
  0.003/0.010/0.002 % for c1/c2/c3); fundamentals within 0.014 dB of the model; no device leaves
  saturation (tightest: summer M5, about 60 mV); notch node about 4 mV out for c2.
- Stress corners at 1.62 V: sf, -40 C: THD 0.09-0.42 % (HP node worst; c3 0.416 %), gain -0.04 to
  -0.07 dB, summer M1 at -0.3 to -0.5 mV margin. fs, -40 C: THD <= 0.017 %, summer M5 about 20 mV.
  sf, 125 C: THD 0.012-0.058 %, c2 summer M6A 5.7 mV. Gain compression <= 0.08 dB everywhere.
- Supply sweep, c2 at sf, -40 C: VDD 1.62 / 1.68 / 1.71 / 1.76 / 1.80 V gives HP-node THD
  0.36 / 0.045 / 0.024 / 0.013 / 0.010 % and worst device margin -0.3 / 57.6 / 73.3 / 73.6 / 73.8 mV
  (summer M1 up to 1.68 V, then summer M5). The cliff lies between 1.62 and 1.68 V (not resolved).
- Interpretation: clean at typical conditions; distortion appears only when the summer's M1 reaches
  the edge of saturation at the + input peak (consistent with the DC high edge of 0.983 V).
  Model-based indication, not a sign-off.

**Supply rejection (PSRR)** (`run_psrr.sh`, `run_psrr_biquad.sh`; three AC runs per configuration with a 1 V
AC source on the input, on the VDD pin or on the VSS pin; PSRR = signal gain minus ripple gain, in dB; the
VSS test moves only the op-amps' own VSS pin; ideal 10 uA bias, so these are upper bounds):
- Op-amp alone (unity-gain follower, tt, 27 C, 1.8 V): PSRR+ 99.6 / 95.6 / 77.8 / 63.8 / 51.8 / 37.8 / 17.8 dB
  at 10 Hz / 100 Hz / 1 kHz / 5 kHz / 20 kHz / 100 kHz / 1 MHz; PSRR- 84.3 dB up to 20 kHz, 80.2 at 100 kHz,
  62.2 at 1 MHz. Above about 5 kHz PSRR+ equals the open-loop gain (within 0.6 dB): the output follows VDD.
- 45 corners (`results_psrr.csv`), worst case: PSRR+ 55.4 dB at 1 kHz (sf, 27 C, 1.62 V), 49.4 dB at 20 kHz
  (sf, 125 C, 1.62 V), 35.7 dB at 100 kHz (fs, 125 C, 1.62 V); PSRR- 73.0 / 73.0 / 72.7 dB (fs, -40 C, 1.62 V).
- PSRR+ at 1 kHz versus supply (sf, 27 C): 55.4 / 65.0 / 68.4 / 72.6 / 74.9 / 77.9 dB at 1.62 / 1.68 / 1.71 /
  1.76 / 1.80 / 1.98 V (a gradual slope, not a cliff); at 20 kHz and 100 kHz it is flat within 2 dB.
  PSRR- stays above 75 dB (a 107 dB peak at 1.71 V is probably a cancellation).
- Biquad, tt/27 C/1.8 V, PSRR at f0 for LP / BP / HP (VDD ripple): quiet VCM: c1 57.6/59.7/55.1, c2 47.6/50.4/47.0,
  c3 74.0/64.9/63.6 dB. VCM from an unfiltered divider (vcm = vss + 0.5 (vdd - vss)): c1 3.0/47.4/3.0,
  c2 5.2/11.8/5.1 dB (LP output follows VDD at 0 dB, BP/HP at -6 dB: the filter treats the moving VCM as an input).
- Absolute ripple gain VDD -> LP, c2, at 1 kHz / 20 kHz / 1 MHz: quiet VCM -69.5 / -41.4 / -17.8 dB; unfiltered
  divider 0.0 / +1.1 / -5.8; divider + 1 nF with 2 x 500 kOhm -5.5 / -31.1 / -17.9; quiet reference + opamp2 buffer
  -64.5 / -36.9 / -11.9 dB. So 100 mV of VDD ripple gives about 0.03 mV (quiet), 100 mV (divider), 53 mV (RC) or
  0.06 mV (buffered) at LP at 1 kHz.
- Conclusions: the VCM design dominates the system supply rejection; a plain RC on a supply divider cannot help
  below about 1 kHz (corner would need a few Hz); VCM should come from a quiet reference through a buffer (4-7 dB
  worse than a perfect VCM). Ripple above about 100 kHz passes the op-amps almost unattenuated (PSRR+ about
  18 dB at 1 MHz), so decoupling or a separate analog supply is the remedy there. All at the ideal bias and,
  for the biquad, at the typical corner only.
- Each ngspice launch took about 130 s on the user's machine even for one op-amp (model loading), so the 18-run
  supply table took about 40 minutes.

**Noise** (`run_noise.sh`; four `noise v(node) Vin dec 10 1 10Meg` analyses per launch; `predict_noise.py` solves the circuit
with single-pole op-amps and gives the resistor-only thermal floor; the solver passes two checks: noise injected at Rs equals Rs x
signal gain to 1e-12, and the signal gains at f0 reproduce Q). Typical corner (tt, 27 C, 1.8 V), ideal resistors, VCM, supply, bias:
- Output noise integrated over 10 Hz-100 kHz (uV rms, HP / BP / LP / notch): c1 117.7 / 71.5 / 110.8 / 172.8; c2 134.5 / 110.9 /
  146.9 / 170.2; c3 124.7 / 57.6 / 92.1 / 177.2. Resistor-only floor: 24-66 uV. Measured / floor = 2.0-3.5: the transistors dominate.
- Density rises towards low frequency (flicker-like): c1 LP 3.4 uV/rtHz at 100 Hz, 1.3 at 1 kHz (floor 0.35); notch 4.4 and 1.7.
  LP and notch (after two integrators) are worst at low frequency; BP is the quietest node, the notch the noisiest.
- SNR for a 0.5 Vpp sine at f0, noise 10 Hz-100 kHz (LP / BP / HP): c1 64.1 / 67.9 / 63.6 dB; c2 67.8 / 70.3 / 68.6; c3 62.6 / 66.6 / 59.9
  (resistor-only would give 71-77 dB for LP).
- Input-referred density through the LP path at 1 kHz: 1.31 / 1.23 / 1.88 uV/rtHz (c1 / c2 / c3).
- HP and notch outputs carry noise up to MHz: integrated 1 Hz-10 MHz 330-380 uV rms (c1).
- ngspice's own totals agree with a trapezoid integration of the written spectra within 1.4 %.
- Comparison with ripple: 100 mV of supply ripple must be attenuated by about 57 dB to equal the c2 LP noise (147 uV); the quiet-VCM
  ripple gain is -69.5 dB at 1 kHz but only -41 dB at 20 kHz.
- Op-amp alone (`run_opamp_noise.sh`, unity-gain follower, input-referred, tt/27 C/1.8 V): 22.0 uV rms over 10 Hz-1 kHz, 31.9 uV over
  1 kHz-100 kHz, 38.7 uV over 10 Hz-100 kHz; density 1016 / 379 / 144 nV/rtHz at 100 Hz / 1 kHz / 10 kHz, still falling at 300 kHz (no
  white floor; density goes as f^-0.42, i.e. a flicker-like PSD with an exponent below 1 that was not checked in the model). A hand
  estimate of the thermal floor was 20-25 nV/rtHz, six times below the value at 10 kHz. Per-device share of the noise power (volts rms,
  each vector listed twice in the raw file): input pair M1+M2 86 % (10 Hz-1 kHz) and 92 % (1-100 kHz); mirror M3+M4 14 % and 8 %;
  tail, bias, second stage under 1 %. The fit of the variant results (power = a/pair area + b) independently gives 88 % / 12 %.
  The vectors carry no thermal/flicker label, so the mechanism is inferred from the shape.
- Size variants (noise 10 Hz-100 kHz relative to the baseline; tt and sf/-40 C/1.62 V): input pair x2 0.75 and 0.74, x4 0.58 and 0.57;
  M3/M4 twice as long (w3=16 l3=2) 0.97 and 0.96. M1 margin at 0.9 V (tt / sf -40 C 1.62 V): base 359.5 / 68.2 mV, x2 340.7 / 52.4,
  x4 321.6 / 37.0, longer mirror 335.8 / 47.7 (offset rises from 0.06 to 0.72 mV at the sf corner). M5 margin rises with the pair
  (+30 / +57 mV tt, +25 / +46 mV sf): a larger pair needs less Vgs, so the tail node sits higher. The cost is on the HIGH side of the
  input range (M1). Estimated shift of the high input edge at the worst corner, using the earlier slope of about 0.8 mV of margin per mV
  of input: from 0.983 V to about 0.964 V (x2) or 0.945 V (x4); the summer's + input needs about 0.983 V.
- Biquad with larger input pairs (`LABEL=... ./run_noise.sh`, `compare_noise.py`): LP SNR change for a 0.5 Vpp sine at f0 against the
  baseline, c1 / c2 / c3: integrators and notch x2 (`intx2`) +0.5 / +0.4 / +0.7 dB; all four x2 (`allx2`) +2.2 / +2.1 / +2.0 dB.
  c2 LP noise 146.9 uV (base), 140.0 (intx2), 115.5 (allx2). The summer carries roughly 60-76 % of the transistor noise power at LP
  (derived; assumes independent sources and the op-amp-level scaling, which the c2 result supports: 0.747 against 0.75).
- Decision: the op-amp is NOT changed. All four at w1=24 would give about +2 dB SNR (a third of a bit) and cost about 16 mV of
  M1 margin at the summer at the worst corner, the tightest margin in the design. If a much higher SNR is ever required, sizing is
  the wrong lever; a different input device type with lower flicker noise would be the thing to examine (a hypothesis from general
  knowledge, not measured here; it would reopen the NMOS-input decision).

- Monte Carlo mismatch, typical corner (tt, 27 C, 1.8 V), ideal bias; ngspice 45.2 (details and lessons in section 10):
  - Model: `.param mc_mm_switch=1` after the `.lib` line switches device mismatch on; `reset` in a `repeat` loop redraws; draws are independent per
    instance. Mismatch is on `vth0`, `voff`, `toxe` with sigma = slope / sqrt(W L); our W=12, L=1 NFET pair uses `vth0_slope` 3.356 mV um, `voff` slope 7 mV um.
    Probe (`analog/sim/mc/run_mc_probe.sh`): switch off gives exactly 0 spread; Vgs sigma of W=12 / W=48 diode-connected NFETs about 1.6 / 0.86 mV (ratio about 1.9, Pelgrom 2).
  - Op-amp input offset (`analog/sim/opamp/run_mc_offset.sh`, follower, 200 samples, five size variants in one netlist, about 12 min): sigma (mV, +-5 %)
    base 3.40, pair x2 2.70, pair x4 2.21, M3/M4 twice as long 2.64, pair x2 plus long mirror 2.19; systematic offsets with the switch off 0.07-0.24 mV.
    Fit sigma^2 = a/(W1 L1) + b/(W3 L3): a = 83, b = 28 mV^2 um^2; baseline variance 66 % pair, 34 % mirror (about +-20 %); effective A of one pair
    device 6.45 mV um against 3.36 from `vth0` alone, probably because of the `voff` term (inference, not isolated).
  - Biquad DC output offsets (`analog/sim/biquad_opamp/run_mc_biquad_dc.sh`, transistor-level, Q = 1, 150 samples, 12 op-amps in one netlist, about 26 min):
    with HP = o2, BP = o3, LP = 3 o1 - o2 + o3/Q, notch = 3 o4 - 3 o1 - o3/Q (o1 summer, o2 and o3 integrators, o4 notch op-amp; derived by hand, checked
    with an independent nodal solve to 1e-5 and by this Monte Carlo), sigma in mV for HP / BP / LP / notch: all baseline 3.1 / 3.3 / 11.0 / 13.4;
    all w1=48 2.5 / 2.1 / 7.4 / 10.2; summer + notch w1=48 3.5 / 3.1 / 8.2 / 9.5. Measured / predicted 0.90-1.13, so the four offsets are independent and the
    DC formulas hold. 3 sigma at baseline: LP 33 mV, notch 40 mV (largest samples 30 and 44 mV). The summer carries the weight 3 in both LP and notch, so it
    is the critical op-amp for noise, offset and margin; enlarging it costs 16-38 mV of M1 margin where the margin is about 0 (section 7 above).
  - Unexplained: in the summer + notch scenario the sample means (LP +2.3, notch -3.1 mV) are 3-4 standard errors from zero (a +0.6 mV fluctuation of the
    summer's mean would explain both); not repeated. Not done: other corners and temperatures, Q = 0.7 and 2, resistor and capacitor mismatch, `set rndseed` reproducibility.
  - Decided by the user (Dec 2026): the op-amp is not changed for offset; see section 12.
- Resistor and capacitor mismatch (Dec 2026), PDK probe and model-level spread:
  - PDK: the library's `r+c.mrp1monte.spice` include is commented out (`*.include` in `sky130_fd_pr__model__r+c.model.spice`) and covers only plain poly `res_generic_po`, not our device.
    `sky130_fd_pr__res_xhigh_po*` and `sky130_fd_pr__cap_mim_m3_1` carry mismatch in their own files under `libs.ref/sky130_fd_pr/spice/`, switched by the same `mc_mm_switch`.
    Ports: resistor `r0 r1 b` (width fixed by the variant 0p35 / 0p69 / 1p41 / 2p85 / 5p73, `l` as instance parameter), capacitor `c0 c1` with `w l mf`.
  - Probe (`analog/sim/mc/run_mc_rc_probe.sh`, 10 repeats x 20 devices per size, ngspice 45.2, about 2.5 min): measured / formula 0.92, 1.06, 1.09 for xhigh poly w = 0.69 / 1.41 / 2.85 um
    (l/w 50, 100, 25) and 0.96, 1.00 for MIM 10 x 10 and 20 x 20 um (error about 0.05): sigma_R = 0.0347 / sqrt(w l) (body term; the end-resistance term 4.7 % / sqrt(w) of about 182 ohm is invisible)
    and sigma_C = 0.028 / sqrt(w l), w and l in um. Fits: rsh = 2001 ohm/sq, end resistance 182 ohm in total, MIM 2.00 fF/um^2 plus 0.161 fF/um of perimeter.
  - Model-level spread (`model/mismatch_rc.py`, numpy only; ideal op-amps; closed form omega0 = sqrt(b / (t1 t2)), Q = sqrt(b t1 / t2) / (G k), b = Rf/Rlp, G = 1 + Rf/Rin + Rf/Rlp,
    k = Rb/(Ra+Rb), checked against an independent nodal solve to 4e-7 and by Monte Carlo of the formulas; PDK sigmas above, body term only): all resistors 0.69 um wide: sigma(f0) about 0.5 %,
    sigma(Q) 0.6-0.7 %, notch depth at f0 median -34 to -44 dB (Q 2 to 0.7), 90th percentile 8 dB worse; summer, divider and notch resistors 1.41 um wide: 0.25-0.31 % and 0.29-0.39 %,
    depth -41 to -50 dB; 2.85 um: 0.13-0.22 % and 0.15-0.25 %; almost independent of f0 (1, 5, 20 kHz). Capacitor mismatch is negligible (0.04 % for one 10 pF capacitor). About 96 % of the f0
    variance comes from the three summing resistors (f0 depends on Rf/Rlp), about 78 % of the Q variance (Q = 1) from the two divider resistors. Q depends only on ratios, so the absolute R and C
    spread that the f0 trim absorbs mostly cancels in Q.
  - Areas (resistor body w x l only, rsh 2001 ohm/sq, no spacing or heads): the 8 small resistors about 210 um^2 at w = 0.69 um, 890 at 1.41, 3650 at 2.85; integrator resistors 7600 / 1500 / 380 um^2
    at 1 / 5 / 20 kHz (w = 0.69 um); two 10 pF MIM capacitors about 10000 um^2 (2 fF/um^2): the capacitors dominate.
  - Not done: the real op-amp's deterministic Q error is not in this model (it is in `model/biquad_model.py`); no gradients, layout parasitics, circuit-level ngspice run with mismatched resistors,
    MIM series resistance, trimmed capacitor bank. Decided by the user: the summer, divider and notch resistors at w = 1.41 um (section 12).

## 8. Current state

The transistor-level biquad step is **finished** (`analog/sim/biquad_opamp/`; cases c1-c3 as below).
Results are in section 7. Cases: C = 10 pF, summing resistors 100 kOhm.

| Case | f0 | Q | R (integrators) | Divider top resistor (bottom 100 kOhm) |
|---|---|---|---|---|
| c1 | 5 kHz | 1.0 | 3.1831 MOhm | 200 kOhm |
| c2 | 20 kHz | 2.0 | 795.77 kOhm | 500 kOhm |
| c3 | 1 kHz | 0.7 | 15.915 MOhm | 110 kOhm |

The op-amp robustness step (input range, output swing, large-signal transient with FFT, supply
dependence of THD) is also **finished** and committed (section 7).

Limits of the results: ideal 10 uA op-amp bias (no real bias generator, so the bias does not follow
the supply); mismatch only for the op-amp and biquad DC offsets (tt, 27 C, 1.8 V, Q = 1), resistors and capacitors only at the model level (section 7), not in ngspice at circuit level; noise measured at the typical corner only and with ideal resistors, VCM, supply and bias; PSRR measured (section 7) but with the ideal bias, so real PSRR will be lower; the transient was run at
typical conditions, 3 stress corners and a supply sweep at one corner only (not at 1.98 V and not at
the other 42 of the 45 corner points), at one amplitude (0.5 Vpp) and at f0 only; AC filter results
at the typical corner only.

## 9. Remaining work, in order

1. DONE (Dec 2026): op-amp input-range and output-swing sweeps, closed-loop transient of the biquad
   with FFT, THD versus supply (section 7).
2. PSRR and noise (including the op-amp noise breakdown and the sizing study) DONE (Dec 2026, section 7). Monte Carlo of the offsets and the resistor and capacitor
   mismatch (model level) DONE (Dec 2026, section 7). Still open: the offsets at other corners and an optional circuit-level ngspice check of the resistor mismatch.
3. Real bias generator and a VCM buffer; replace the ideal 10 uA source. Rebuild M5/M7/M8 from
   identical unit transistors (simulated mirror ratio was 17x, not 13x).
4. Draw op-amp and biquad in **xschem** (nothing drawn yet; all netlists are hand-written). The
   user wants to learn the xschem flow.
5. Biquad with trim banks and switches; corners and Monte Carlo of the full filter.
6. Layout in Magic (the macro workflow is proven), DRC, LVS, extraction, post-layout simulation.
7. SPI block in RTL, cocotb tests, hardening and integration in LanEx (analog macro + digital).
8. Write-up: what simulation predicts and what it cannot show.

## 10. Gotchas and corrections (do not relearn these)

**Magic / macro**
- Magic file units are 0.005 um. `property FIXED_BBOX {0 0 20000 20000}` gives 200 um (the command
  doubles). Boundary was wrongly 400 um for a while.
- Device cells are separate `.mag` files: save with `:writeall force`.
- Contacts need metal margin (0.1 um pads); solid fill between adjacent via pads avoids notch errors.
- The 18 DRC tiles inside the pcell cells disappear in a flat DRC (use `scripts/flat_drc.sh`).
- Magic omits `w` for the fixed-width `res_high_po_1p41`; the LVS copy of the schematic must drop `w=1.41`.
- Netgen command is `netgen-lvs`; `check_env.sh` and `run_lvs.sh` were patched accordingly.
- Liberty stub needs eight threshold attributes or STA refuses it.

**ngspice / models**
- sky130 models ignored `mult=`; use explicit parallel instances.
- `{1/(2*pi*1k*gbw/a0)}` failed; use plain numbers (`3.14159265*1000`).
- `wrdata` paths are relative to the directory ngspice runs in.
- `meas` results live in the plot where they were measured; echo them before starting another analysis.
- Notch depth measured on a coarse sweep is grid-limited; use a narrow `ac lin` sweep.
- f0 has several definitions (phase zero vs magnitude peak); phase-zero f0 shifts about -0.35 %
  with GBW 5 MHz at f0 5 kHz.
- Verified in the user's runs (ngspice 45.2): `save @m.xop.xm1.msky130_fd_pr__nfet_01v8[vds]` (also
  `[id]`, `[vdsat]`) works for DC sweeps and transients, and `let` on those vectors after the
  analysis works. Hierarchical names: `@m.x<opamp instance>.x<device>.m<model>[param]`.
- DC sweeps that start at 0.9 V and go outwards (two sweeps, up and down) converge; a sweep from 0
  was never tried. `wrdata` after `set wr_singlescale` writes x plus the vectors; the analysis
  scripts accept both that layout and the paired one.
- Long `save`/`wrdata` lists are generated by the run script (one `let` per quantity) to keep
  command lines short.
- `tran step stop 0 tmax` with tmax = step keeps ngspice's time steps near-uniform; the analysis
  resamples with cubic Hermite interpolation (numpy only) and uses exactly 10 input periods, so
  harmonic h falls on FFT bin 10h. Settling time used: 12 Q / (pi f0) before the window.

**Run scripts and templates**
- `sed 's|x|y|'` replaces only the first match on a line: use the `g` flag (a leftover
  `@TSTEP@` in `tran 1e-06 0.0028 0 @TSTEP@` made the first transient run fail).
- Placeholder names (`@TAG@` etc.) must not appear in comment lines: the substitution also hits
  them. The awk that inserts generated lines matches whole-line placeholders only.
- Inside `while read ... done <<< "$CASES"` loops run `ngspice ... </dev/null`, or it can swallow
  the remaining input lines.
- Print the tail of the ngspice log when a run produces no data; a keyword `grep` hid the real
  error once. No time limit on ngspice runs (the user asked for that); progress lines say which
  log to `tail -f`.
- Input-range pass/fail must require every device saturated, not just |error| < 10 mV.
- Git: generated `out/` folders and `:Zone.Identifier` files are ignored now; never `git add .`.
- Each ngspice launch takes about 130 s on the user's machine even for one small op-amp (model loading), so
  the cost is the NUMBER OF LAUNCHES, not the circuit size. Put several copies of the circuit (different sources
  or supplies) into one netlist, and run Monte Carlo loops inside one ngspice session. Not yet implemented.
- AC results are extracted with `meas ac mK find vdb(node) at=F` plus `echo "RES node F $&mK"` and parsed from
  the log (works in ngspice 45.2); this avoids `wrdata` on complex data.
- Never pipe a run script through `tail` or a `grep` that hides its progress lines. The user wants visible progress
  in every script (start and done lines with durations, a counter and an ETA). The older scripts (`run_range.sh`,
  `run_tran.sh`, the corner scripts) do not have counters or durations yet; add them when touched.
- Do not overwrite a run script while it is executing (bash reads the file as it runs).
- PSRR method: PSRR = signal gain minus ripple gain, both measured in the same circuit; VCM generation is a
  parameter (`ideal`, `tracking`, `filtered`, `buffered` in `run_psrr_biquad.sh`).
- Per-device noise in ngspice 45.2: without the `pts_per_summary` argument the totals plot holds only `onoise_total` and `inoise_total`;
  with it (`noise v(o1) Vp dec 20 10 1k 5`) it also holds one vector per noise source (51 groups here), in volts rms, each listed twice,
  named `v(onoise_total_...)` in the raw file (strip the `v(...)` wrapper). `set filetype=ascii` then `write file all` gives a parsable raw file.
- Op-amp size variants need no netlist edit: instance parameters (`Xa1 inp o1 o1 vdd 0 opamp2 w1=24`) override the subcircuit defaults.
- Monte Carlo with sky130A in ngspice 45.2: `.param mc_mm_switch=1` after the `.lib` line turns device mismatch on (the library sets 0 inside each corner section;
  the later line wins); `reset` inside `repeat N` redraws all `AGAUSS` values; draws are independent per instance (also per parallel copy). The formulas are in
  `libs.ref/sky130_fd_pr/spice/*__mismatch.corner.spice` and `*.pm3.spice`. Cost: about 110-130 s start-up plus 2.9 s per sample for five op-amps, 9.5 s for twelve.
  Smoke-test with N=20 first. Several circuit copies share one netlist and one launch (variants as `Xa1..Xa5`). `set rndseed=N` is untested.
- Resistor and capacitor mismatch is in the device model files (`res_xhigh_po*.model.spice`, `cap_mim_m3_1.model.spice`), not in the commented-out `r+c.mrp1monte.spice`. Probe pitfalls: equal l/w
  values make the sheet and end resistance fit degenerate; a sorted, truncated error summary hid the first error (print errors in order of occurrence); the first probe version (an AC point pair
  with indexed complex vectors) produced no data, `op` for resistors plus a single-point `ac` for capacitors worked.
- Several op-amp copies with different sizes can share one netlist and one launch (one `noise` analysis per copy).
- Check physical signs before predicting: a larger input pair lowers Vgs, which RAISES the tail node (more M5 margin) and lowers M1's
  margin (high side of the input range).
- Noise in ngspice 45.2: one session can run several `noise` analyses; the spectra plot of the i-th analysis is `noise<2i-1>` and
  its totals plot `noise<2i>`; `setplot` to them, then `wrdata file onoise_spectrum inoise_spectrum` and `echo "RES ... $&onoise_total"`
  work. |H| (input to node) = onoise / inoise. Check a prediction script against a known answer, not against itself.

**LanEx**
- `DIE_AREA` must be at top level (it was only in the gf180 block, so sky130 ignored it and sized
  the die itself, about 350 um, with the macro sticking out: GRT-0028 pin outside die).
- The cockpit overwrites hand edits of its overlay; add the `vh` view through the form.
- `top.v` must not connect the macro's VDDA/VSSA; the PDN does, via `PDN_MACRO_CONNECTIONS`.
- The clock period (10 ns) is not critical for the macro test.

**Claude's own earlier errors, now corrected:** the Q-error formula was first stated as
2Q f0/GBW (the right figure is 5Q f0/GBW); PMOS input pair recommended and then rejected; the claim
that wiring would clear the pcell DRC tiles; a first frame script that made the macro 400 um;
a `mult=` netlist and a `wrdata` path bug. Second chat: expected the slow-slow, cold, 1.62 V corner
to be the worst for range (the worst edges came from the skewed fs and sf corners); used a too
lenient error-only criterion for input range; rounded the needed summer range to 0.8-1.0 V (derived:
0.817-0.983 V); a `sed` without `g` and placeholder names in comments broke the first run scripts; an
analysis script imported scipy, which the user does not have. PSRR work: converted dB to mV wrongly twice (100 mV
of ripple at -69.5 dB is 0.03 mV, not 0.3 mV; 95.6 dB is about 1.7 uV, not 1.3 uV); guessed that a buffered VCM
would land within a few dB of ideal (it is 4-7 dB worse); gave a run command whose `grep -v` and `tail` hid all
progress. Noise work: the first self-check of the noise predictor compared a formula with itself (replaced by an injection test);
said the measured noise would be above the resistor-only floor but did not size it (it is 2-3.5 times higher). Op-amp noise study:
predicted that a larger input pair would shrink M5's headroom (the sign is the opposite; M1's high-side margin is what shrinks);
guessed that the integrators dominate the biquad noise (the summer does); the first unit detection of the per-device vectors was
wrong and printed misleading shares until corrected. Monte Carlo work: guessed a DC sample would take milliseconds (it takes 3-10 s because `reset` re-evaluates the
models); guessed the mismatch formulas lived in `parameters/montecarlo.spice` (they are in the device model files); expected the sample means to match the systematic
offsets everywhere (one scenario is 3-4 standard errors off, unexplained); guessed the summer's output offset weight only after deriving it (3, not 1).

## 11. LanEx cockpit specifics (the new Claude cannot read these docs)

- Macro form: "Add a macro" > Files tab: drop GDS, LEF (required), Liberty (for STA), SPICE/CDL (for
  LVS) and .V for the VH; the module name is read from the LEF. The card shows Views (`gds lef lib vh spice`), instance
  names found in the RTL, and the power mapping.
- Overlay (`.gui-macros.json`) uses LibreLane's `MACROS` format with keys `gds`, `lef`, `lib`
  (`{"*": [..]}`), `spice`, `vh`, `instances` (`{"u_macro": {"location": [x, y], "orientation": "N"}}`)
  and `PDN_MACRO_CONNECTIONS: ["u_macro VPWR VGND VDDA VSSA"]` (instance, chip power, chip ground,
  macro power pin, macro ground pin). There is no automatic macro placer: every instance needs a
  location. Keep-out default 10 um.
- Project config used for the test: `DESIGN_NAME top`, `CLOCK_PORT clk`, `CLOCK_PERIOD 10`,
  `FP_SIZING absolute`, `DIE_AREA [0,0,500,500]`, `PL_TARGET_DENSITY_PCT 55`.
- Checks shown in the cockpit: Magic DRC, KLayout DRC (257 rules), router DRC, Netgen LVS, XOR,
  Verilator lint. It carries the warning "not a sign-off tool".

## 12. Open decisions

- Outputs: DECIDED, four separate analog pins (the user briefly considered one muxed output in Dec 2026 and withdrew it). The digital block only sets trim, range, Q select and output enables.
- Fixed Q = 1 versus a 2-bit Q select (optional; the op-amp's Q error is predictable, and the Monte Carlo mismatch gives sigma(Q) of only 0.3-0.7 % (section 7), so no Q trim is needed; the user was initially confused by "Q select" versus
  "trim"; the explanation was: f0 bits do both calibration and selection, Q select is purely a choice).
- Trim architecture (capacitor bank vs resistor + capacitor split) and number of bits.
- Separate analog supply: the LanEx macro power connection assumes the chip's single rail.
- Output buffer / load assumptions for the real chip.
- VCM architecture: from the PSRR results it should be a quiet reference through a buffer, not an unfiltered
  supply divider. Supply decoupling or a separate analog supply is needed against ripple above about 100 kHz.
- Op-amp input-pair sizing for noise: decided NOT to change (section 7: about +2 dB SNR for about 16 mV of M1 margin at the summer in the
  worst corner). Revisit if the Monte Carlo offset spread argues for a larger pair or a noise target above about 70 dB is set.
- Width of the summer, divider and notch resistors: DECIDED by the user (Dec 2026): option B, all eight at w = 1.41 um (`res_xhigh_po_1p41`), Q = 1, f0 = 5 kHz, integrators 0.69 um, body area
  of the 8 resistors only: sigma f0 0.26 %, Q 0.33 %, notch frequency 0.26 %, notch depth at f0 -47 dB median / -39 dB 90th percentile, 894 um^2. Compared options (summer / divider / notch, um):
  A 0.69 / 0.69 / 0.69 gives 0.51 / 0.66 / 0.51 % and -40 / -33 dB at 214 um^2; C 1.41 / 1.41 / 0.69 gives 0.26 / 0.33 / 0.51 % and -43 / -35 dB at 668 um^2 (notch resistors matter as much as the summer for the
  notch frequency and depth: about 50 % of the depth error each); D 1.41 / 2.85 / 0.69 gives Q 0.22 % at 1587 um^2; E 2.85 / 2.85 / 0.69 gives 0.15 / 0.18 / 0.51 % at 2507 um^2; F all 2.85 gives
  0.15 / 0.18 / 0.15 % and -53 / -45 dB at 3653 um^2. Reasons: halves every spread against A for about 680 um^2; F buys little more (the integrators, about 0.13 % each, set a floor); one resistor cell
  makes common-centroid layout simpler. Design notes: R = 2001 ohm/sq x l/w + 182 ohm, so l is about 70.3 um for 100 kOhm and about 140.8 um for 200 kOhm (hand arithmetic, to be checked in
  simulation); build the divider's 200 kOhm as TWO identical series copies of the 100 kOhm resistor so the ratio is exactly 2 despite the end resistance (use dummies and common centroid in layout).
  Natural Q values for unit-ratio dividers (Ra/Rb = 3Q - 1): 2/3, 1, 4/3, 5/3, 2; a 2-bit Q select would be cleanest if it picks from these (a note for the Q-select decision, not a decision).
  Not covered: area overhead of spacing, contact heads and dummies (unknown factor), gradients, 1/f noise of poly.
- Output DC offsets: DECIDED by the user (Dec 2026): no change to the op-amp. The deliverable is four analog output pins of a learning and portfolio project with no
  DC-accuracy specification; 11-13 mV (1 sigma) at LP and notch is typical of a single-ended filter without trim and is documented (section 7). The effective remedy,
  a larger pair at the summer (and notch), costs 16-38 mV of M1 margin at the summer in the worst corner, where the margin is already about 0 mV. Alternatives:
  AC coupling outside the chip; an offset trim (not planned); w1=48 at summer + notch only (LP 11.0 -> 8.2 mV, notch 13.4 -> 9.5 mV).
  Revisit if a DC specification appears or corner runs show clipping.
- Supply and temperature range to claim: THD <= 0.05 % for VDD >= 1.68 V, about 0.4 % at 1.62 V in
  the worst corner (sf, -40 C). Options: state a minimum supply of about 1.7 V, accept 0.4 % at
  -10 %, reduce the input amplitude, or resize the input pair. 1.98 V was not run in transient.

## 13. Immediate next step

PSRR, noise, the op-amp offset Monte Carlo and the biquad DC-offset Monte Carlo are finished (section 7). The Monte Carlo scripts (`analog/sim/mc/` including `run_mc_rc_probe.sh` and `analyze_mc_rc_probe.py`,
`run_mc_offset.sh` and `analyze_mc_offset.py` in `analog/sim/opamp/`, `run_mc_biquad_dc.sh` and `analyze_mc_biquad_dc.py` in `analog/sim/biquad_opamp/`, `model/mismatch_rc.py`) and the
updated `docs/decisions.md` and this file must be committed: check `git status`. Remaining, in a suggested order:

1. **Resistor and capacitor mismatch is DONE at the model level (section 7), and the width of the summer, divider and notch resistors is DECIDED: all eight at 1.41 um (section 12).**
2. Optional: a circuit-level check of the resistor mismatch: replace the ideal resistors of the behavioural or the transistor-level biquad netlist by `res_xhigh_po_*` subcircuits
   (R = 2001 ohm/sq x l/w + 182 ohm) with `mc_mm_switch=1` and compare the f0, Q and notch spread with `model/mismatch_rc.py`. Expect a long run; the library start-up alone is about 2 min.
3. Optional: offsets at a worst corner (sf, -40 C, 1.62 V; cost 110 s plus 9.5 s per sample), together with the large-signal test, to see whether offset plus
   swing clips; N=500 to settle the unexplained sample means and the tails; the `set rndseed` reproducibility test (`./run_mc_probe.sh param 3 42` twice).
4. Optional: batch the PSRR, range and noise runs into fewer launches; noise at corners and temperatures; transient at 1.98 V and more corner points.
5. **NEXT (agreed Dec 2026): the real bias generator and VCM buffer, by the hybrid route described below.**

### Plan for the bias generator and VCM buffer (hybrid route, agreed Dec 2026)

Current bias (`analog/sim/opamp/opamp_2stage.spice`): an ideal 10 uA source `Ibias` into the diode-connected M8 (W5 L1), mirrored into the tail M5 (W5 L1, about 10 uA) and the second-stage sink M7
(five parallel copies of W13 L1, a much larger current); M6 is ten parallel copies of W10 L0.5. `ib` is a subcircuit parameter (default 10u), so an instance override such as `ib=8u` works like the size
variants (no netlist edit). HANDOFF section 9 item 3 asks that M5, M7 and M8 be rebuilt from identical unit transistors (the simulated mirror ratio was 17x, not 13x). All results so far assume this
ideal bias, so the PSRR and noise numbers are upper bounds.

The job: a current of about 10 uA from the 1.8 V rail (1.62 to 1.98 V over supply tolerance), with little dependence on supply and temperature, distributed to four op-amps, plus a VCM (0.9 V) that is a
quiet reference through a buffer (section 7: an unfiltered divider fails; a buffered quiet VCM is 4-7 dB worse than a perfect one). Topology candidates, not yet designed or simulated:
(a) resistor-referenced current, I = (Vdd - Vgs) / R: simple, but my rough arithmetic says about +-15 % over 1.62-1.98 V (untested); (b) self-biased beta multiplier with a start-up circuit: much less
supply-sensitive to first order, temperature dependence through mobility; (c) a bandgap is too heavy for this project. An external bias pin was not considered.

Hybrid route: (1) explore the topology in ngspice netlists (cheap iterations), reusing the existing benches with the generator in place of `Ibias`; (2) draw the settled op-amp plus bias in xschem, export the
netlist and check that it reproduces the known numbers (tt/27 C/1.8 V: gain 76.5 dB, unity-gain frequency 7.3 MHz, phase margin 71 deg, input offset sigma 3.4 mV from the Monte Carlo); (3) continue from the
schematic (this is the first xschem work: nothing is drawn yet). Suggested first experiment: a bias-sensitivity sweep with `ib` = 8 / 10 / 12 uA (and a supply sweep) to turn "how supply-independent must the bias be"
into a number before choosing the topology.

Same working pattern as before: a template with placeholders, a run script with visible progress, expected numbers computed beforehand
where possible, every netlist given as untested; the user runs it and pastes results. Check that your sandbox has ngspice before claiming
anything.

## 14. Opening message for the new chat (paste this)

> I'm continuing a project from another Claude chat; the attached HANDOFF.md has everything. It's a
> beginner-level mixed-signal chip project: an SPI-controlled KHN biquad (LP/HP/BP/notch, 1-20 kHz)
> in sky130A, no shuttle, using ngspice, xschem, Magic, Netgen and the LanEx flow, with the repository
> at <https://github.com/sevonthren/biquad-asic>. Please read HANDOFF.md fully, then ask me for the output of `git log --oneline`
> and `git status` before continuing. The op-amp range/swing tests, the large-signal biquad tests, the supply-rejection (PSRR) tests, the noise tests
> and the Monte Carlo offset tests (op-amp and biquad DC offsets) are done; check `git log` for what is committed. The resistor and capacitor mismatch (f0 and Q spread, model level) is also done. The small-resistor
> width is decided (all eight at 1.41 um). The next step is the bias generator and VCM buffer by the hybrid route (ngspice exploration, then xschem; section 13). Keep explaining the reasoning, and tell me clearly when something you give me is untested.
