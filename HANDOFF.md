# Handoff: programmable audio biquad chip (sky130A, no shuttle)

Written 2026-12-06 at the end of a long chat. A new Claude has no memory of that chat and cannot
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
- Habits that keep a later shuttle possible: analog on met1-met4 only, power as wide vertical met4
  stripes, analog macro and digital control separate, modest area.

## 3. Environment

| Item | Value |
|---|---|
| OS | Windows 11 + WSL2 Ubuntu |
| Tools | Magic 8.3.685 (`/usr/local/bin/magic`), ngspice 45.2, xschem, KLayout, Netgen (command **`netgen-lvs`**) |
| PDK | `PDK_ROOT=/usr/local/share/pdk`, `PDK=sky130A` |
| Magic launch | with `-rcfile $PDK_ROOT/sky130A/libs.tech/magic/sky130A.magicrc`; GUI `-d XR` works |
| Repository | `~/biquad-asic` (Linux home, pushed to GitHub over SSH). **USER TO FILL: repo URL: ______** |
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
      biquad_opamp/  biquad_opamp.cir, run_biquad_opamp.sh, expect.py        (ran, matches model)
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
**Check with `git status` / `git log` that the op-amp, corner and biquad_opamp files are committed.**
A tag `v0.1-test-macro` was suggested; confirm it exists.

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
| Open | 4 output pins vs 1 muxed; fixed Q vs 2-bit select; trim architecture; real bias generator; separate analog supply |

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

## 8. Current state

The transistor-level biquad step is **finished** (`analog/sim/biquad_opamp/`; cases c1-c3 as below).
Results are in section 7. Cases: C = 10 pF, summing resistors 100 kOhm.

| Case | f0 | Q | R (integrators) | Divider top resistor (bottom 100 kOhm) |
|---|---|---|---|---|
| c1 | 5 kHz | 1.0 | 3.1831 MOhm | 200 kOhm |
| c2 | 20 kHz | 2.0 | 795.77 kOhm | 500 kOhm |
| c3 | 1 kHz | 0.7 | 15.915 MOhm | 110 kOhm |

Limits of this result: typical corner only, ideal 10 uA op-amp bias, no mismatch, no noise,
no swing/range/distortion tests, no supply rejection. Check with `git log` that the
`biquad_opamp` folder was committed.

## 9. Remaining work, in order

1. Op-amp robustness: input-range and output-swing sweeps (tail headroom is only about 0.1 V),
   closed-loop transient of the biquad with FFT (distortion, clipping).
2. Monte Carlo mismatch, supply rejection (digital noise shares the supply), noise at 1 kHz.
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

**LanEx**
- `DIE_AREA` must be at top level (it was only in the gf180 block, so sky130 ignored it and sized
  the die itself, about 350 um, with the macro sticking out: GRT-0028 pin outside die).
- The cockpit overwrites hand edits of its overlay; add the `vh` view through the form.
- `top.v` must not connect the macro's VDDA/VSSA; the PDN does, via `PDN_MACRO_CONNECTIONS`.
- The clock period (10 ns) is not critical for the macro test.

**Claude's own earlier errors, now corrected:** the Q-error formula was first stated as
2Q f0/GBW (the right figure is 5Q f0/GBW); PMOS input pair recommended and then rejected; the claim
that wiring would clear the pcell DRC tiles; a first frame script that made the macro 400 um;
a `mult=` netlist and a `wrdata` path bug.

## 11. LanEx cockpit specifics (the new Claude cannot read these docs)

- Macro form: "Add a macro" > Files tab: drop GDS, LEF (required), Liberty (for STA), SPICE/CDL (for
  LVS); the module name is read from the LEF. The card shows Views (`gds lef lib vh spice`), instance
  names found in the RTL, and the power mapping.
- Overlay (`.gui-macros.json`) uses LibreLane's `MACROS` format with keys `gds`, `lef`, `lib`
  (`{"*": [..]}`), `spice`, `vh`, `instances` (`{"u_macro": {"location": [x, y], "orientation": "N"}}`)
  and `PDN_MACRO_CONNECTIONS: ["u_macro VPWR VGND VDDA VSSA"]` (instance, chip power, chip ground,
  macro power pin, macro ground pin). There is no automatic macro placer: every instance needs a
  location. Keep-out default 10 um.
- Project config used for the test: `DESIGN_NAME top`, `CLOCK_PORT clk`, `CLOCK_PERIOD 10`,
  `FP_SIZING absolute`, `DIE_AREA [0,0,500,500]`, `PL_TARGET_DENSITY_PCT 55`.
- **USER TO FILL (paste): the final overlay JSON and the project config; also whether the `vh` view
  ended up accepted through the form (it ran clean afterwards, but the exact fix was not confirmed in
  the chat).**
- Checks shown in the cockpit: Magic DRC, KLayout DRC (257 rules), router DRC, Netgen LVS, XOR,
  Verilator lint. It carries the warning "not a sign-off tool".

## 12. Open decisions

- Four output pins versus one muxed output (four preferred, unconfirmed).
- Fixed Q = 1 versus a 2-bit Q select (optional; the op-amp's Q error is predictable, so decide after Monte Carlo; the user was initially confused by "Q select" versus
  "trim"; the explanation was: f0 bits do both calibration and selection, Q select is purely a choice).
- Trim architecture (capacitor bank vs resistor + capacitor split) and number of bits.
- Separate analog supply: the LanEx macro power connection assumes the chip's single rail.
- Output buffer / load assumptions for the real chip.

## 13. Immediate next step

First commit the finished biquad results if not already done:

```bash
cd ~/biquad-asic
git add analog/sim/biquad_opamp/ docs/ HANDOFF.md
git commit -m "biquad with transistor-level op-amps matches Python model; handoff and decisions updated"
git push
```

Then op-amp robustness (section 9, item 1). Suggested first deliverable, a testbench for
`opamp2` in `analog/sim/opamp/`:

- Unity-gain follower (output tied to the inverting input), DC sweep of the input from 0 to 1.8 V.
  Report the input range where |out - in| < 10 mV, the tail current (M5) and the saturation of M1,
  M2, M5 across it. Needed range: the integrators' inverting inputs sit at VCM = 0.9 V, the summer's
  + input at VCM plus or minus about 0.1 V; the output must swing about 0.4-1.4 V (band-pass node at
  Q = 2 with a 0.5 Vpp input).
- Then a biquad transient (case c2, 20 kHz, Q 2, 0.5 Vpp input around 0.9 V) with an FFT of each
  output, to look for clipping and THD.
- All netlists must be given as untested; the user runs them and pastes results. Follow the same
  pattern as the earlier scripts: a template with placeholders, a run script that prints a short
  table, expected numbers computed beforehand where possible.

## 14. Opening message for the new chat (paste this)

> I'm continuing a project from another Claude chat; the attached HANDOFF.md has everything. It's a
> beginner-level mixed-signal chip project: an SPI-controlled KHN biquad (LP/HP/BP/notch, 1-20 kHz)
> in sky130A, no shuttle, using ngspice, xschem, Magic, Netgen and the LanEx flow, with the repository
> at <REPO URL>. Please read HANDOFF.md fully, then ask me for the output of `git log --oneline`
> and `git status` before continuing. The transistor-level biquad matches the Python model, so the
> next step is the op-amp input-range / output-swing tests (section 13). Keep explaining the
> reasoning, and tell me clearly when something you give me is untested.
