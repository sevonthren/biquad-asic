# Design decisions log

Keep this file current: change the line when a decision changes, and add results to the
verification log. Last full update: 2026-12-06.

## 1. Scope

- Personal learning project: a programmable audio-range filter chip, SPI-controlled.
- **No shuttle and no tapeout** (budget). Tiny Tapeout TTSKY27a was researched and dropped on cost
  (2 analog pins, about 160 x 225 um for a 1x2 tile, minimum EUR 220). Verification is by
  simulation, DRC, LVS and post-layout simulation. Report results as "simulation predicts ...".
- Habits that keep a later shuttle possible: analog on met1-met4 only, power as wide vertical met4
  stripes, analog macro and digital control kept separate, modest area.
- PDK: SkyWater sky130A. RTL-to-GDS flow: LanEx (LibreLane + Yosys) with its GUI "cockpit".

## 2. Environment

- Windows 11 + WSL2 Ubuntu (WSLg works for Magic/xschem windows).
- Magic 8.3.685, ngspice 45.2, xschem, KLayout, Netgen (command is `netgen-lvs`).
- PDK at `/usr/local/share/pdk` (`PDK=sky130A`).
- Repository lives in the Linux home (`~/biquad-asic`), not under `/mnt/c`.
  LanEx projects live on the Windows side (`/mnt/c/Users/<user>/LanEx-Projects/...`).

## 3. Filter

- Topology: KHN state-variable biquad (summer + two inverting integrators), plus a fourth op-amp
  summing HP and LP for the band-stop. ("Band-gap" in the first brief meant band-stop.)
- Active-RC (not Gm-C or switched-capacitor) for the first design.
- Supply 1.8 V, common mode VCM = 0.9 V, usable swing about 0.5 Vpp (the band-pass node peaks at
  Q x input).
- f0: 1 kHz to 20 kHz. Q: 0.7 to 2 (capped on purpose; keeps GBW and notch-depth demands modest).
- f0 = 1/(2 pi R C) set by the two integrators; Q = 1/(3k) set by one resistor divider
  (k = Rb/(Ra+Rb)): Q = 1 needs k = 1/3, Q = 2 needs k = 1/6, Q = 0.7 needs k = 0.476.
- Component sketch: C about 10 pF per integrator; R from 0.8 MOhm (20 kHz) to 16 MOhm (1 kHz) using
  the 2000 ohm/sq poly resistor; summing resistors free (100 kOhm to 1 MOhm); MIM caps on met3-met4
  only (2 fF/um^2).
- Trim: about 7 bits for f0 (process spread untrimmed about -18 % to +28 % at 3 sigma for R +-20 %,
  C +-10 %), switches at the virtual-ground node, transmission gates (NMOS-only is too weak near
  0.9 V). Q select: 2 bits (optional; fixing Q = 1 is acceptable).
- Outputs: four separate pins preferred (no analog mux in the signal path). Not yet confirmed.

## 4. Op-amp (current design: `analog/sim/opamp/opamp_2stage.spice`)

- Two-stage Miller, **NMOS input pair** (a PMOS pair cannot take VCM = 0.9 V: measured |Vsg| about
  1.0-1.14 V), PMOS mirror load, PMOS common-source second stage, NMOS tail and sink.
- Sizes (um): M1/M2 12/1, M3/M4 8/1, M5 5/1, M8 5/1, M6 = 10 parallel copies of 10/0.5,
  M7 = 5 parallel copies of 13/1. Cc = 2 pF in series with Rz = 1 kOhm. Ideal 10 uA bias source
  inside the subcircuit (to be replaced by a real bias generator).
- Spec: DC gain >= 65 dB, GBW >= 5 MHz in the worst corner, phase margin >= 60 deg,
  load 12 pF + 100 kOhm to VCM.
- Supply current about 184 uA per op-amp (about 0.33 mW); the output stage (164 uA) dominates.
- Known to-do for layout: build M5, M7, M8 from identical unit transistors (13 copies of the
  M8 unit for M7). Simulated mirror ratio was 17x instead of 13x because the widths differ.
- Op-amp noise (about 25-30 nV/rtHz) is small next to resistor noise (a 16 MOhm resistor is
  about 515 nV/rtHz); noise at 1 kHz still needs a check.

## 5. Digital control (planned)

- SPI mode 0, 16-bit frame (R/W bit, 7-bit address, 8-bit data). Shift register clocked by `sck`;
  outputs latched when `cs_n` rises, so the block is quiet while idle (no clock noise into the
  analog part). Plus a reset pin.
- Registers: 0x00 ID (read-only), 0x01 F0_TRIM (7 bits), 0x02 F0_RANGE (2 bits), 0x03 Q_SEL
  (2 bits), 0x04 CTRL (output enables / power-down).
- Provide both polarities of each trim bit (or an inverter per bit in the macro) for the
  transmission gates. Trim changes cause a settling transient; check it in simulation.
- Verification plan: cocotb/Verilator for the RTL; ngspice with sources mimicking the register
  outputs for the analog side.

## 6. Flow and integration (LanEx)

- Test macro `dummy_macro` (200 x 200 um, pins VSSA/VDDA on met4, ctrl/ain/aout on met3) was
  drawn by hand and passed through LanEx.
- Cockpit macro form: drop GDS, LEF, Liberty and SPICE; the `vh` (Verilog black box) view must come
  in through the form, because the cockpit overwrites hand edits of its overlay JSON.
- Use the LVS copy of the macro netlist (no `w=1.41` on the 1p41 resistor; Magic omits it).
- Project config: `FP_SIZING: "absolute"` and `DIE_AREA` must be at the top level (not only inside
  a `pdk::gf180mcu*` block). Macro power connection:
  `"u_macro VPWR VGND VDDA VSSA"` (macro supply shares the chip rails; a separate analog supply is
  not supported simply). Instance placement is manual (lower-left, um). Keep-out 10 um.
- `top.v` must not connect VDDA/VSSA; Verilator warns PINMISSING (harmless).
- Liberty stub needs eight threshold attributes (input/output threshold 50 %, slew 20 %/80 %).

## 7. Verification log (what has been shown)

| Date | Item | Result |
|---|---|---|
| Dec 2026 | Test macro: Magic DRC, flat DRC (GDS) | 0 errors |
| Dec 2026 | Test macro: Netgen LVS (layout vs LVS schematic) | match, no property errors |
| Dec 2026 | LanEx run with macro, 500 x 500 um die | Magic DRC 0, KLayout DRC 0 (257 rules), router DRC 3 -> 0, LVS match (8 devices, 10 nets, 7 pins), XOR 0 differences |
| Dec 2026 | Python model vs ngspice, behavioural op-amps (f0 5 kHz, Q 1, A0 1000, GBW 5 MHz) | f0 4982.56 Hz, Q 1.00297, LP 0.999201, HP@200 kHz 0.994139: agree to 5 digits |
| Dec 2026 | Device characterisation (typical corner, Vds 0.9 V) | `analog/sim/charz/results_tt.txt`; NMOS L=1: gm/gds about 210; PMOS L=1: about 370-460 |
| Dec 2026 | Op-amp, typical corner | 76.5 dB, GBW 7.27 MHz, PM 71.0 deg, out 0.9001 V |
| Dec 2026 | Op-amp, 45-point corner/temperature/supply sweep | gain >= 66.36 dB (sf, -40 C, 1.62 V); GBW >= 5.748 MHz (ss, 125 C, 1.62 V); PM 69.73-73.23 deg |
| Dec 2026 | Transistor-level biquad (4 x opamp2, typical corner) vs Python single-pole model | c1 (5 kHz, Q 1): f0 4994.56 Hz / Q 1.00273 / LP 1.00001 (model 4994.7 / 1.0031 / 1.0001). c2 (20 kHz, Q 2): 19939.9 / 2.05174 / 1.00026 (model 19937.8 / 2.0551 / 1.0003). c3 (1 kHz, Q 0.7): 999.451 / 0.700015 / 0.99972 (model 999.5 / 0.7002 / 0.9998). Notch depth -59.9 / -39.9 / -88.9 dB (model -59.4 / -39.5 / -95.3; c3 is far below any practical depth) |

### Findings from the verification so far

- The single-pole Python model predicts the transistor-level filter to within 0.01 % in f0 and
  0.2 % in Q (typical corner). The op-amp's second pole adds no lag beyond what the model counts
  (phase margin about 71 deg). The model is slightly pessimistic, which is the safe direction.
- Model prediction at the worst op-amp corner (gain 66.4 dB, GBW 5.75 MHz): Q error
  +0.34 % (c1), +3.37 % (c2, the stress case at 20 kHz / Q 2), -0.01 % (c3); f0 shift
  -0.21 %, -0.47 %, -0.14 %. The Q error is systematic and its corner-to-corner spread is small
  (c2: 2.75 % typical to 3.37 % worst), so it can be pre-compensated in the divider (set Q a few
  percent low) instead of trimmed. A Q trim is therefore optional; decide after Monte Carlo.

## 8. Known limitations of the results so far

- Ideal 10 uA bias source in the op-amp (real bias will add spread).
- Filter run only at the typical corner. No Monte Carlo mismatch yet, and no noise,
  supply-rejection, output-swing, input-range or distortion tests.
- No xschem schematics yet: all netlists are hand-written text.
- Simulation with foundry models is good for trends and comparisons, weaker for absolute noise
  and distortion; not a sign-off. The cockpit itself says "not a sign-off tool".

## 9. Corrections made along the way (so they are not repeated)

- Q error with finite GBW is about 5 Q f0 / GBW (two integrators plus the summer, noise gain 3),
  minus about 2 Q / A0 for finite gain. Confirmed against the node-by-node model within 0.1 %.
- Notch depth is about epsilon x Q for a gain mismatch epsilon between the HP and LP paths.
- PMOS input pair rejected (see section 4). The 18 error tiles inside the pcells disappear
  in a flat DRC; they are artefacts of per-cell checking.
- `FIXED_BBOX` units: the `property` command doubles what it is given; 20000 gives 200 um.
- sky130 ngspice models ignored `mult=`; use explicit parallel copies.
- Expressions such as `{1/(2*pi*1k*...)}` failed; use plain numbers inside braces.

## 10. Open decisions

- Four output pins versus one muxed output.
- Fixed Q = 1 versus the 2-bit Q select (the op-amp Q error is predictable; decide after Monte Carlo).
- Exact trim architecture (capacitor bank versus resistor + capacitor split) and number of bits.
- Real bias generator and a common-mode (VCM) buffer design.
- Whether to separate the analog supply (limited by the LanEx power-net handling).

## 11. Next steps (in order)

1. Op-amp robustness: input-range and output-swing sweeps (unity-gain follower; tail headroom is
   only about 0.1 V; the band-pass node needs about 0.4-1.4 V at Q = 2), then a closed-loop
   transient of the biquad (c2) with FFT for distortion and clipping.
2. Monte Carlo mismatch (offset, f0/Q spread), supply rejection (digital noise shares the supply),
   noise at 1 kHz.
3. Real bias generator and VCM buffer replacing the ideal 10 uA source; rebuild M5/M7/M8 from
   identical unit transistors.
4. Draw the op-amp and biquad in xschem; biquad with trim banks and switches; corners and Monte
   Carlo of the full filter.
5. Layout (Magic), DRC, LVS, extraction, post-layout simulation.
6. SPI block in RTL, cocotb tests, hardening and macro integration in LanEx.
7. Write-up of what simulation shows and what it cannot show.
