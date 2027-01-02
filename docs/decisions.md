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
- Outputs: four separate pins (no analog mux in the signal path); confirmed by the user in Dec 2026 after briefly considering one muxed output.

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
| Dec 2026 | Op-amp input range (unity-gain follower), typical corner; usable = error < 10 mV AND every device saturated | 0.738-1.326 V (low edge set by M5, high by M1); needed about 0.82-0.98 V (summer + input) |
| Dec 2026 | Op-amp output swing (inverting, gain -1, + input at VCM), typical corner | 0.131-1.631 V (M7 low, M6 high); needed 0.40-1.40 V |
| Dec 2026 | Op-amp range and swing, 45-point corner/temperature/supply sweep (`analog/sim/opamp/run_range.sh all`) | worst input low edge 0.789 V (fs, -40 C, 1.62 V), worst input high edge 0.9825 V (sf, -40 C, 1.62 V); worst output edges 0.170 V (fs, 125 C, 1.62 V) and 1.422 V (sf, 125 C, 1.62 V). All at the 1.62 V supply |
| Dec 2026 | Biquad large-signal transient, typical corner (0.5 Vpp sine at f0, c1-c3; `analog/sim/biquad_opamp/run_tran.sh`) | THD 0.001-0.010 % (BP/LP/HP), fundamentals within 0.014 dB of the model, every device saturated for the whole cycle (tightest: summer M5, about 60 mV) |
| Dec 2026 | Biquad large-signal transient, stress corners (`run_tran.sh stress`) | sf, -40 C, 1.62 V: THD 0.09-0.42 % (HP worst), gain -0.04 to -0.07 dB, summer M1 at -0.3 to -0.5 mV margin. fs, -40 C, 1.62 V: THD <= 0.017 %, summer M5 about 20 mV margin. sf, 125 C, 1.62 V: THD 0.012-0.058 %, c2 summer M6A 5.7 mV margin |
| Dec 2026 | Biquad transient versus supply, c2 at sf, -40 C (`run_tran.sh supply sf -40`) | VDD 1.62 / 1.68 / 1.71 / 1.76 / 1.80 V: HP-node THD 0.36 / 0.045 / 0.024 / 0.013 / 0.010 %; worst device margin -0.3 / 57.6 / 73.3 / 73.6 / 73.8 mV (summer M1 up to 1.68 V, summer M5 from 1.71 V) |
| Dec 2026 | Op-amp supply rejection, follower, typical corner (`analog/sim/opamp/run_psrr.sh`) | PSRR+ 95.6 / 77.8 / 51.8 / 37.8 / 17.8 dB at 100 Hz / 1 kHz / 20 kHz / 100 kHz / 1 MHz; PSRR- 84 dB up to 20 kHz, 62 dB at 1 MHz |
| Dec 2026 | Op-amp PSRR, 45 corner/temperature/supply points (`results_psrr.csv`) | worst PSRR+ 55.4 dB at 1 kHz (sf, 27 C, 1.62 V), 49.4 dB at 20 kHz, 35.7 dB at 100 kHz; worst PSRR- 72.7-73.0 dB (fs, -40 C, 1.62 V) |
| Dec 2026 | Op-amp PSRR+ at 1 kHz versus supply, sf, 27 C | 55.4 / 65.0 / 68.4 / 72.6 / 74.9 / 77.9 dB at 1.62 / 1.68 / 1.71 / 1.76 / 1.80 / 1.98 V (gradual); flat within 2 dB at 20 and 100 kHz |
| Dec 2026 | Biquad PSRR for four VCM assumptions (`analog/sim/biquad_opamp/run_psrr_biquad.sh`), c2, VDD ripple to LP at 1 kHz | quiet VCM -69.5 dB; unfiltered divider 0.0 dB; divider + 1 nF -5.5 dB; quiet reference + opamp2 buffer -64.5 dB (100 mV ripple gives 0.03 / 100 / 53 / 0.06 mV) |
| Dec 2026 | Biquad noise, tt/27 C/1.8 V (`analog/sim/biquad_opamp/run_noise.sh`, resistor-only floor from `predict_noise.py`) | output noise 10 Hz-100 kHz: LP 110.8 / 146.9 / 92.1 uV rms for c1 / c2 / c3 (floor 36.7 / 54.5 / 34.3, ratio 2.7-3.0); BP quietest (57.6-110.9), notch noisiest (170-177); SNR for 0.5 Vpp at f0: LP 64.1 / 67.8 / 62.6 dB, BP 67.9 / 70.3 / 66.6 dB; input-referred via LP at 1 kHz 1.31 / 1.23 / 1.88 uV/rtHz |
| Dec 2026 | Op-amp noise breakdown, follower, tt/27 C/1.8 V (`analog/sim/opamp/run_opamp_noise.sh`) | input-referred 38.7 uV rms over 10 Hz-100 kHz; 1016 / 379 / 144 nV/rtHz at 100 Hz / 1 kHz / 10 kHz, no white floor; input pair M1+M2 86-92 % of the noise power, mirror M3+M4 8-14 %, rest under 1 % |
| Dec 2026 | Op-amp size variants, noise and margins (tt, and sf/-40 C/1.62 V) | pair x2: noise 0.75 / 0.74, M1 margin -19 / -16 mV; pair x4: 0.58 / 0.57, -38 / -31 mV; M3/M4 twice as long: 0.97 / 0.96, M1 -20 mV and offset 0.72 mV at the sf corner |
| Dec 2026 | Biquad noise with larger input pairs (`run_noise.sh` with `LABEL`, `P_SUM`, `P_I1`, `P_I2`, `P_N`; `compare_noise.py`) | LP SNR change for c1 / c2 / c3: integrators and notch x2 +0.5 / +0.4 / +0.7 dB; all four x2 +2.2 / +2.1 / +2.0 dB; summer carries about 60-76 % of the transistor noise power |
| Dec 2026 | Mismatch model probe (`analog/sim/mc/run_mc_probe.sh`, ngspice 45.2) | `.param mc_mm_switch=1` after the `.lib` line switches device mismatch on (a library copy with the switch set to 1 gives the same); switch off: spread exactly 0; `reset` in a loop redraws the draws; instances are independent; 20 + 20 diode-connected NFETs (W=12 at 10 uA and W=48 at 40 uA, L=1): Vgs sigma about 1.6 and 0.86 mV (pooled over 6 repeats of 20), ratio about 1.9 (Pelgrom: 2). Whether `set rndseed` makes a run reproducible was not tested |
| Dec 2026 | Op-amp input offset Monte Carlo, tt/27 C/1.8 V, follower, 200 samples (`analog/sim/opamp/run_mc_offset.sh`) | sigma (mV, error about 5 %): base 3.40, pair x2 2.70, pair x4 2.21, M3/M4 twice as long 2.64, pair x2 and mirror 2.19; means within 1.5 standard errors of the systematic offsets (0.07-0.24 mV); fit sigma^2 = a/(W1 L1) + b/(W3 L3): a = 83, b = 28 mV^2 um^2, baseline variance 66 % pair / 34 % mirror (split about +-20 %); effective A of one pair device 6.45 mV um against 3.36 from `vth0` alone |
| Dec 2026 | Biquad DC output offsets, transistor-level, Q = 1, tt/27 C/1.8 V, 150 samples, three op-amp sizings (`analog/sim/biquad_opamp/run_mc_biquad_dc.sh`) | sigma (mV) HP / BP / LP / notch: all baseline 3.1 / 3.3 / 11.0 / 13.4; all w1=48 2.5 / 2.1 / 7.4 / 10.2; summer + notch w1=48 3.5 / 3.1 / 8.2 / 9.5. Measured / predicted 0.90-1.13 (prediction: op-amp sigmas with LP = 3 o1 - o2 + o3/Q, notch = 3 o4 - 3 o1 - o3/Q) |
| Dec 2026 | Resistor and MIM mismatch probe (`analog/sim/mc/run_mc_rc_probe.sh`, ngspice 45.2, 10 repeats x 20 devices per size) | measured / formula sigma (error about 0.05): xhigh poly w = 0.69 / 1.41 / 2.85 um (l/w 50 / 100 / 25) 0.92 / 1.06 / 1.09, MIM 10 x 10 and 20 x 20 um 0.96 / 1.00. So resistor sigma = 0.0347 / sqrt(w l) (body term) and capacitor sigma = 0.028 / sqrt(w l), w and l in um. Fits: rsh = 2001 ohm/sq, end resistance 182 ohm in total, MIM 2.00 fF/um^2 plus 0.161 fF/um of perimeter |
| Dec 2026 | f0, Q and notch spread from resistor and capacitor mismatch (`model/mismatch_rc.py`, closed form for ideal op-amps, checked against a nodal solve to 4e-7 and by Monte Carlo of the formulas; PDK sigmas above, body term only) | all resistors 0.69 um wide: sigma f0 about 0.5 %, sigma Q 0.6-0.7 %, notch depth at f0 median -34 to -44 dB (Q 2 to 0.7), 90th percentile 8 dB worse; summer, divider and notch resistors 1.41 um: 0.25-0.31 % and 0.29-0.39 %, depth -41 to -50 dB; 2.85 um: 0.13-0.22 % and 0.15-0.25 %. Almost independent of f0 (1, 5, 20 kHz) |

### Findings from the verification so far

- The single-pole Python model predicts the transistor-level filter to within 0.01 % in f0 and
  0.2 % in Q (typical corner). The op-amp's second pole adds no lag beyond what the model counts
  (phase margin about 71 deg). The model is slightly pessimistic, which is the safe direction.
- Model prediction at the worst op-amp corner (gain 66.4 dB, GBW 5.75 MHz): Q error
  +0.34 % (c1), +3.37 % (c2, the stress case at 20 kHz / Q 2), -0.01 % (c3); f0 shift
  -0.21 %, -0.47 %, -0.14 %. The Q error is systematic and its corner-to-corner spread is small
  (c2: 2.75 % typical to 3.37 % worst), so it can be pre-compensated in the divider (set Q a few
  percent low) instead of trimmed. A Q trim is therefore optional; the Monte Carlo mismatch (section 7) gives sigma(Q) of 0.3-0.7 %, so no Q trim is needed for mismatch.
- Input range: the DC error alone is a poor criterion (typical corner: error < 10 mV down to
  0.074 V, but M5 leaves saturation below 0.738 V and the tail current halves). The usable range is
  where the error is small AND every device is saturated; `analyze_range.py` reports that.
- The summer's + input sits at VCM +/- 0.5 Vpp / 6 = +/- 0.083 V (k x Q = 1/3, so this does not
  depend on Q); the needed window is about 0.817-0.983 V. At the worst corners the DC margins are
  about 28 mV (low edge) and about 0 mV (high edge); the output top has about 22 mV.
- Large-signal behaviour: at typical conditions the filter is clean (THD <= 0.01 %). At the
  extreme corner (sf, -40 C, 1.62 V) THD rises to 0.4 % (HP node) while the summer's M1 touches
  the edge of saturation at the + input peak. That agrees with the DC high edge of 0.983 V, so
  the two tests are consistent. Gain compression stays below 0.08 dB everywhere tested, and no
  device leaves saturation by more than 0.5 mV. All of this is a model-based indication, not a
  sign-off (the Vdsat used is the model's own definition).
- Supply dependence (c2, sf, -40 C): the distortion is confined to the very bottom of the supply
  range. HP-node THD is 0.36 % at 1.62 V, 0.045 % at 1.68 V and 0.024 % or less from 1.71 V up,
  with at least 57 mV of device margin from 1.68 V. The crossover lies between 1.62 and 1.68 V
  (not resolved). Not yet known: transient behaviour at 1.98 V, at the other 42 of the 45 corner
  points, and for other amplitudes and frequencies.
- Supply rejection: PSRR+ of the op-amp falls like the open-loop gain above about 5 kHz (about 18 dB at 1 MHz), so
  ripple at megahertz frequencies passes almost unattenuated: that calls for decoupling or a separate analog supply.
  In band it is 50 dB or better (worst corner 49 dB at 20 kHz); PSRR- is 73 dB or better everywhere tested.
  PSRR+ at 1 kHz degrades gradually at low supply (55 dB at 1.62 V, 68 dB at 1.71 V).
- The VCM generation dominates the supply rejection of the whole filter: a VCM that follows the supply moves the
  outputs one-for-one (LP) or by half (BP, HP); a plain RC on the divider adds only about 5 dB at 1 kHz; a quiet
  reference through an opamp2 buffer costs only 4-7 dB against a perfect VCM. All of this uses the ideal bias, the
  typical corner for the biquad, and the 'tracking' case is a pessimistic bound (quiet input, no filter capacitor).
- Noise: the transistors dominate; measured noise over 10 Hz-100 kHz is 2.0-3.5 times the resistor-only thermal floor, and the
  density rises towards low frequency (flicker-like; LP and notch, after two integrators, are worst). SNR for a 0.5 Vpp sine at f0 is
  60-70 dB (about 10-11 bits). 100 mV of supply ripple would have to be attenuated by about 57 dB to equal the c2 LP noise, which
  the quiet-VCM case does at 1 kHz but not at 20 kHz. Typical corner only; ideal resistors, VCM, supply and bias.
- Op-amp noise: the input pair is the source (86-92 % of the power), flicker-like and without a white floor up to at least 300 kHz;
  the mirror adds 8-14 %. Doubling the input pair cuts the noise amplitude to 0.75 and costs about 16-19 mV of M1 margin (high side
  of the input range, which is already about 0 mV at the summer in the worst corner); the tail node rises, so M5 gains margin. The
  integrators and the notch op-amp contribute little: enlarging only them gives +0.4-0.7 dB of LP SNR, while all four give about +2 dB,
  because the summer dominates. Lengthening M3/M4 is not worth it (3 % less noise, 20 mV of M1 margin and a 0.7 mV offset at the sf corner).
- Mismatch and offset: the sky130 ngspice models put Pelgrom-type mismatch on `vth0`, `voff` and `toxe` (sigma = slope / sqrt(W L); slope
  3.356 mV um for `vth0` in the bin of our W=12, L=1 pair). The much larger `voff` slope (7 mV um) probably explains why the pair spread
  (effective A about 6.5 mV um) exceeds the `vth0`-only value (an inference, not isolated). The op-amp input offset is 3.4 mV (1 sigma,
  about 10 mV at 3 sigma) at the baseline sizing, 66 % from the pair. At DC the integrators pin HP = o2 and BP = o3, so the output
  offsets are LP = 3 o1 - o2 + o3/Q and notch = 3 o4 - 3 o1 - o3/Q (checked by an independent nodal solve and by the transistor-level
  Monte Carlo): the summer and notch op-amps have DC noise gain 3 and dominate. At Q = 1 the output offset sigma is 3 mV for HP and BP,
  11 mV for LP and 13 mV for the notch (3 sigma about 33 and 40 mV); with the summer and notch pairs at w1=48 about 8 and 10 mV. The
  summer is therefore the critical op-amp three times over: noise (60-76 % of the transistor noise), offset (weight 3) and the tightest
  M1 margin. Typical corner and Q = 1 only. In the summer + notch scenario the sample means (LP +2.3 mV, notch -3.1 mV) are 3-4 standard
  errors from zero and unexplained (one fluctuation of the summer's sample mean would account for both).
- Resistor and capacitor mismatch (model level, Dec 2026): the PDK carries mismatch for `res_xhigh_po*` and `cap_mim_m3_1` in their own model files (the library's
  `r+c.mrp1monte.spice` include is commented out and covers plain poly only); the probe confirmed sigma_R = 0.0347 / sqrt(w l) and sigma_C = 0.028 / sqrt(w l). With
  omega0 = sqrt(b / (t1 t2)) and Q = sqrt(b t1 / t2) / (G k), b = Rf/Rlp, G = 1 + Rf/Rin + Rf/Rlp, k = Rb / (Ra + Rb), about 96 % of the f0 variance comes from the
  three summing resistors and about 78 % of the Q variance (Q = 1) from the two divider resistors; capacitor mismatch is negligible (0.04 % for one 10 pF capacitor) and
  the integrator resistors are well matched because they are long. Q depends only on ratios of same-type parts, so the absolute R and C spread that the f0 trim absorbs
  mostly cancels in Q. Matching improves as 1/w for a fixed value (area as w squared): body area of the 8 small resistors about 210 um^2 at w = 0.69 um, 890 at 1.41, 3650 at 2.85,
  against about 10000 um^2 for two 10 pF MIM capacitors and 380-7600 um^2 for the integrator resistors (20 kHz to 1 kHz). Not covered: the real op-amp's deterministic Q error, the
  resistor end-resistance mismatch (not visible in the probe), gradients, layout parasitics, any circuit-level ngspice run with mismatched resistors.

## 8. Known limitations of the results so far

- Ideal 10 uA bias source in the op-amp (real bias will add spread).
- Filter AC run only at the typical corner; large-signal transient at typical conditions and 3
  stress corners only. Monte Carlo mismatch only for the op-amp offset and the biquad DC offsets (tt, 27 C, 1.8 V, Q = 1, ideal bias), resistors and capacitors only at the model level (ideal op-amps, body term, no layout effects) and not in ngspice at circuit level, no offsets at other corners; noise only at the typical corner; supply rejection (section 7) was measured with the ideal bias, so real PSRR will be lower.
  Input range, output swing and distortion have been checked (section 7) with the ideal bias.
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
- Input-range pass/fail must include saturation of all devices, not only |error| < 10 mV.
- In the run-script templates, `sed s|x|y|` replaces only the first match on a line (add `g`), and
  placeholder names must not appear in comment lines (the substitution also hits them).
- The `scipy` package is not installed on the user's machine: keep the analysis scripts numpy-only.
- Each ngspice launch takes about 130 s on the user's machine even for one op-amp (model loading): batch several
  circuit copies into one netlist and loop Monte Carlo samples inside one ngspice session. Run scripts must show
  visible progress (start and done lines, counters).
- When converting dB to millivolts, double-check: -69.5 dB of 100 mV is 0.03 mV.
- Check a prediction script against a known answer, not against itself (the first noise self-check compared a formula with itself).
- Per-device noise vectors in ngspice 45.2 exist only when `noise` is given `pts_per_summary`; they are in volts rms and listed twice.
- A larger input pair RAISES the tail node (more M5 margin) and lowers M1's margin; the first prediction had the sign wrong.
- Measure before assuming which op-amp dominates the biquad noise: the integrators were expected to, the summer does.
- sky130 mismatch in ngspice 45.2: `.param mc_mm_switch=1` after the `.lib` line works (the library's own `=0` inside each corner section does not win);
  `reset` inside `repeat` redraws every `AGAUSS`; draws are independent per instance, also per parallel copy. The formulas are in the device models
  (`libs.ref/sky130_fd_pr/spice/*__mismatch.corner.spice` and `*.pm3.spice`), not in `parameters/montecarlo.spice` (the first guess).
- A DC Monte Carlo sample is NOT cheap: about 2.9 s for five op-amps and 9.5 s for twelve, on top of 110-130 s start-up, because `reset`
  re-evaluates the models (the first estimate was milliseconds). Test with N=20 before a long run.
- Resistor and capacitor mismatch lives in the device model files (`libs.ref/sky130_fd_pr/spice/sky130_fd_pr__res_xhigh_po*.model.spice`, `__cap_mim_m3_1.model.spice`), not in the
  library file that was commented out. Measure sigma in ngspice rather than trusting a formula reading (the probe agreed within 10 %). Probe pitfalls: equal l/w values make a
  sheet and end resistance fit degenerate; a sorted, truncated error summary hid the first error (print errors in order of occurrence); the first version of the probe (an AC
  point pair with indexed complex vectors) produced no data, the version with `op` for resistors and a single-point `ac` for capacitors worked.

## 10. Open decisions

- Outputs: DECIDED, four separate pins (section 3). The digital block (SPI) only sets trim, range, Q select and output enables.
- Fixed Q = 1 versus the 2-bit Q select: the op-amp Q error is predictable and mismatch gives sigma(Q) of only 0.3-0.7 %, so no Q trim is needed; a Q select is purely a feature choice.
- Exact trim architecture and number of bits: pass marks agreed, comparison under way (section 16).
- Bias generator DECIDED (section 12). VCM buffer decided and drawn (section 14). From the PSRR results (section 7) VCM should be a
  quiet reference through a buffer, not an unfiltered supply divider.
- Noise target and op-amp input-pair sizing: DECIDED for now, no change. The measured SNR is 60-70 dB (about 10 dB worse than the
  resistor floor); all four pairs at w1=24 would add about 2 dB but cost about 16 mV of M1 margin at the summer in the worst corner.
  Revisit if the Monte Carlo offset spread also argues for a larger pair, or if a noise target above about 70 dB is set; then sizing
  is not enough and a lower-flicker input device type (not measured) would have to be examined, which reopens the NMOS-input choice.
- Output DC offsets (Dec 2026, section 7): DECIDED by the user: no change to the op-amp. The deliverable is four analog output pins of a
  learning and portfolio project with no DC-accuracy specification; 11-13 mV (1 sigma) at LP and notch is typical of a single-ended filter
  without trim and is documented here. The effective remedy, a larger pair at the summer (and notch), costs about 16-38 mV of M1 margin at the
  summer in the worst corner, where the margin is already about 0 mV. Alternatives: AC coupling outside the chip; an offset trim (not planned);
  w1=48 at summer + notch only (LP 11.0 -> 8.2 mV, notch 13.4 -> 9.5 mV). Revisit if a DC specification appears or if corner runs show clipping.
- Width of the summer, divider and notch resistors: DECIDED by the user (Dec 2026): option B, all eight at w = 1.41 um (`res_xhigh_po_1p41`), Q = 1, f0 = 5 kHz, integrators 0.69 um, body area
  of the 8 resistors only: sigma f0 0.26 %, Q 0.33 %, notch frequency 0.26 %, notch depth at f0 -47 dB median / -39 dB 90th percentile, 894 um^2. Compared options (summer / divider / notch, um):
  A 0.69 / 0.69 / 0.69 gives 0.51 / 0.66 / 0.51 % and -40 / -33 dB at 214 um^2; C 1.41 / 1.41 / 0.69 gives 0.26 / 0.33 / 0.51 % and -43 / -35 dB at 668 um^2 (notch resistors matter as much as the summer for the
  notch frequency and depth: about 50 % of the depth error each); D 1.41 / 2.85 / 0.69 gives Q 0.22 % at 1587 um^2; E 2.85 / 2.85 / 0.69 gives 0.15 / 0.18 / 0.51 % at 2507 um^2; F all 2.85 gives
  0.15 / 0.18 / 0.15 % and -53 / -45 dB at 3653 um^2. Reasons: halves every spread against A for about 680 um^2; F buys little more (the integrators, about 0.13 % each, set a floor); one resistor cell
  makes common-centroid layout simpler. Design notes: R = 2001 ohm/sq x l/w + 182 ohm, so l is about 70.3 um for 100 kOhm and about 140.8 um for 200 kOhm (hand arithmetic, to be checked in
  simulation); build the divider's 200 kOhm as TWO identical series copies of the 100 kOhm resistor so the ratio is exactly 2 despite the end resistance (use dummies and common centroid in layout).
  Natural Q values for unit-ratio dividers (Ra/Rb = 3Q - 1): 2/3, 1, 4/3, 5/3, 2; a 2-bit Q select would be cleanest if it picks from these (a note for the Q-select decision, not a decision).
  Not covered: area overhead of spacing, contact heads and dummies (unknown factor), gradients, 1/f noise of poly.
- Whether to separate the analog supply (limited by the LanEx power-net handling). The PSRR results favour it, or
  at least strong decoupling, because ripple above about 100 kHz passes the op-amps almost unattenuated.
- Supply and temperature range to claim: the transient data (section 7) gives THD <= 0.05 % for
  VDD >= 1.68 V and about 0.4 % at 1.62 V in the worst corner (sf, -40 C). Options: state a minimum
  supply of about 1.7 V (-5 %), accept 0.4 % at -10 %, reduce the input amplitude (the summer's +
  input excursion scales with it), or resize the input pair.

## 11. Next steps (in order)

1. DONE (Dec 2026, section 7): op-amp input-range and output-swing sweeps, and a large-signal
   transient of the biquad with FFT, and THD versus supply at sf, -40 C.
2. Supply rejection and noise (with the op-amp noise breakdown and sizing study) DONE (Dec 2026, section 7). Monte Carlo of the offsets and the resistor and capacitor
   mismatch (model level) DONE (Dec 2026, section 7). Still open: the offsets at other corners and an optional circuit-level ngspice check of the resistor mismatch.
3. Bias generator: explored and decided in ngspice (section 12); still to draw, connect and re-test. VCM
   buffer: not started. Rebuild M5/M7/M8 from identical unit transistors.
4. Draw the op-amp and biquad in xschem; biquad with trim banks and switches; corners and Monte
   Carlo of the full filter.
5. Layout (Magic), DRC, LVS, extraction, post-layout simulation.
6. SPI block in RTL, cocotb tests, hardening and macro integration in LanEx.
7. Write-up of what simulation shows and what it cannot show.

## 12. Bias generator (Dec 2026, ngspice exploration, not yet drawn)

### Decided
- Topology: Vgs/R current source (I = Vgs/R) with its own start-up circuit. No bias trim.
- Nominal 9.5 uA (tt, 27 C, 1.8 V).
- Four separate current outputs, one per op-amp, each with 5 pF from its M8 gate node to ground.

### Netlist (W/L in um; lvt = pfet_01v8_lvt)
    M1, M2, M3a..M3d  lvt PMOS 32/2, gates on cp, sources on VDD; drains: M1 cg, M2 cp, M3x one op-amp's M8
    M4   NMOS 30/1    d=cg g=cs s=gnd
    M5   NMOS 30/1    d=cp g=cg s=cs
    R    res_xhigh_po_1p41 l=43.9, cs to gnd
    S1   pfet_01v8 0.42/8   d=su g=gnd s=VDD      (weak pull-up, about 1.4 uA)
    S2   NMOS 30/1    d=su g=cs s=gnd             (copy of M4, switches the start-up off)
    S3   NMOS 1/1     d=cp g=su s=cs              (kick; source on cs, NOT ground)
Only one output was simulated; M3b..M3d are untested.

### Requirement on the bias current (analog/sim/bias/run_bias_sens.py)
Aim 8-12 uA, at most about 10 uA at 1.62 V and -40 C (M1 headroom and gain at sf). Less current costs
bandwidth (c2 Q error 3.4 % at 10 uA, 4.1 % at 8 uA). The full 45-point table was run only in Claude's
sandbox; the user's machine reproduced 2 points exactly.

### Why Vgs/R (run_bias_gen.py, 135 points, first sizing, generic resistor; reproduced by the user)
| | resistor from VDD | beta multiplier | Vgs/R |
|---|---|---|---|
| current, untrimmed (uA) | 6.3-15.9 | 5.2-24.6 | 7.6-13.7 |
| ripple (% per volt of VDD) | 80-91 | 13-24 | 5-13 |

### Results with the final sizes (user's machine matches)
- run_bias_startup.py, 135 combinations (5 corners, 3 T, 3 VDD, R length x0.85/1/1.15): starts 135/135
  from the dead state, from the latched state, with 1 us and 1 ms supply ramps. Without the start-up
  circuit only 23/45 start. Current 7.39-12.55 uA. Loop phase margin >= 59.5 deg.
- Against the op-amp table: gain >= 66.2 dB; one point 1.0 mV out of saturation (sf, -40 C, 1.62 V,
  low R). Accepted.
- run_bias_cap.py: worst ripple 15.6 % per volt at 1 kHz; peak up to 1 GHz 291 % without a capacitor,
  15.7 % with 5 pF. Ideal capacitor, not the MIM model. Start-up not rerun with the capacitor.

### Two faults found on the way
- A kick transistor returned to ground latched the generator near 90 uA at cold corners.
- M4/M5 at 10/1 and mirror 16/2 ran out of headroom (ripple up to 62 %); hence 30/1 and 32/2.

### Resistor models (affects the filter too)
- res_xhigh_po_1p41 (99.9 kOhm at l=70.3) changes only +2 % at the hh corner; the generic
  res_xhigh_po w=1.41 (103.9 kOhm) changes +15 %. So hh/ll runs with _1p41 do not show resistor spread.
- Keep _1p41 in the schematic; for spread tests scale its length by 0.85/1/1.15.
- Of the simulation files outside analog/sim/bias, only the mismatch probe uses these PDK resistors.

### Not yet done
Schematic; four outputs; op-amp AC, range, PSRR and noise with the real generator; generator noise;
mirror mismatch (Monte Carlo); MIM model for the 5 pF.

## 13. xschem schematics (Jan 2027; netlists verified on the user's machine)

| File (analog/xschem) | Contents | Checked with |
|---|---|---|
| bias_gen.sch | section 12 circuit, now FIVE outputs iout0-iout4, each with an ideal 5 pF | check_bias_gen.py (18 devices), run_check_sim.py |
| opamp2.sch | two-stage op-amp; the ideal 10 uA source is gone, M8's gate is pin ib | check_opamp2.py (23 devices), run_check_opamp2.py |
| khn_top.sch | XB (bias_gen), X0-X3 (filter op-amps, no R or C yet), X4 (VCM buffer) | run_check_top.py |

Results: op-amp from the schematic with ideal 10 uA: 76.55 dB, 7.264 MHz, 70.80 deg (tt, 27 C, 1.8 V).
Top level: bias 9.501 / 8.554 / 9.391 uA and VCM 0.8901 / 0.8901 / 0.8902 V at tt 27 C 1.8 V /
sf -40 C 1.62 V / ff 125 C 1.98 V. Generator-fed op-amps match an ideal-fed copy (PSRR within 0.1 dB, phase
margin within 0.3 deg). All start from the dead state at sf -40 C 1.62 V. The schematic netlists include
junction capacitances, which raise the bias ripple peak (up to about 18 % per volt).

## 14. VCM and its buffer (Jan 2027)

### Decided
- VCM = 0.89 V (was 0.9 V in all earlier tests), from an EXTERNAL pin vref with an off-chip capacitor.
  Cost: the chip depends on an outside voltage. A bandgap could drive the same buffer input later.
- Buffer = opamp2 as follower, fed by the fifth generator output. No capacitor on the VCM node.

### Why
- Window (analog/sim/vcm/run_vcm_window.py, 0.5 Vpp, outputs VCM +/- 0.5 V): about 0.866-0.911 V at a
  1.62 V supply (M5 below, M1 above); 0.9 V has 7 mV left on the upper side. VDD/2 fails at 1.62 V.
  Current x resistor was rejected on an estimate (about +/-10 %), not simulated. 45 points were run in
  Claude's sandbox; the user's 9 key points matched.
- Load on VCM in the filter is under 1 uA peak (three gates and one 100 k resistor).

### Buffer results (run_vcm_buffer.py, 9 points, user's machine matches)
- Phase margin 87.8 / 72.2 / 60.8 / 43.4 / 32.3 deg with 0 / 10 / 20 / 50 / 100 pF: keep VCM under 20 pF.
- In the c2 filter: VCM ripple <= 0.036 mV per V of input; BP gain change 0.0002 dB.
- Supply rejection to LP, worst point: 45.1 dB against 50.2 dB with a perfect VCM (1 kHz), 34.4 against
  39.0 dB (20 kHz). Ideal 9.5 uA bias in this test.
- Offset: op-amp sigma 3.4 mV (earlier Monte Carlo) fits inside the window.

### Not done
Generator noise, mirror mismatch, MIM model for the 5 pF, filter-level PSRR and noise with the real bias,
simulation from inside xschem (blocked by the expr() problem), input protection or filtering of vref.

## 15. Filter stage 1: ideal R and C (Jan 2027, user's machine)

analog/xschem/biquad.sch: khn_top.sch plus 10 resistors and 2 capacitors, case c2 (f0 20 kHz, Q 2), real
bias generator and VCM buffer, vref 0.89 V. check_biquad.py checks wiring and AC response.

| Corner | f0 (Hz) | Q | gain LP / HP / notch | BP at f0 | notch output at its dip |
|---|---|---|---|---|---|
| tt, 27 C, 1.8 V | 19942 (-0.29 %) | 2.054 (+2.72 %) | 1.000 / 1.011 / 1.000 | 2.054 | 0.0129 |
| sf, -40 C, 1.62 V | 19941 (-0.30 %) | 2.047 (+2.36 %) | 1.000 / 1.010 / 0.999 | 2.047 | 0.0118 |
| ss, 125 C, 1.62 V | 19928 (-0.36 %) | 2.066 (+3.28 %) | 1.000 / 1.010 / 0.999 | 2.066 | 0.0165 |

Not yet checked for this schematic: distortion, noise, PSRR, output loads (none were attached).

## 16. Tuning scheme (Jan 2027)

### Pass marks (agreed by the user)
- f0 reaches every value from 1 to 20 kHz with no gaps, with resistors +/-15 % and capacitors +/-10 %.
- Steps of 2 % at most.
- Switches shift f0 only by a small, predictable amount.
- Distortion little above the present 0.05 % or less.
- Then smaller area and fewer control bits.

### Step 1, hand estimates (R and C bodies of the two integrators only; no switches or spacing; not simulated)
| Option | Largest C each | Largest R each | Area |
|---|---|---|---|
| A: switched C, fixed R | 261 pF | 0.8 MOhm | about 262,000 um^2 |
| B: switched R, fixed 10 pF | 10 pF | 21 MOhm | about 19,000 um^2 |
| C: 4 R ranges (2 bits) + C fine trim (7 bits) | 16 pF | 13 MOhm | about 21,000 um^2 |

A is out on area. B and C are decided by the switches. Expected, not tested: C.
Integrator resistors 0.69 um wide (section 10); capacitors 2 fF/um^2.
