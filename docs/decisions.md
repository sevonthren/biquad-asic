# Design decisions log

Add a line whenever a decision changes. Newest at the bottom.

## Scope
- Personal learning project. No shuttle or tapeout planned (budget). Verification is by
  simulation, DRC, LVS and post-layout simulation. Results are "simulation predicts ...".
- PDK: SkyWater sky130A. Flow: LanEx (LibreLane + Yosys) for RTL-to-GDS and macro integration.

## Filter
- Topology: KHN state-variable biquad, three op-amps plus a fourth for the notch.
- Outputs: low-pass, high-pass, band-pass, band-stop (the "band-gap" in the first brief).
- Supply 1.8 V, common mode VCM = 0.9 V, usable swing about 0.5 Vpp.
- f0: 1 kHz to 20 kHz, trimmed by switched capacitors/resistors (about 7 bits).
- Q: 0.7 to 2, 2-bit selectable divider (Q = 1 / (3k)).
- Active-RC, 2000 ohm/sq poly resistors for the two integrator resistors.

## Op-amp (updated after device characterisation)
- Topology: two-stage Miller, NMOS input pair, PMOS mirror load, PMOS common-source second stage.
- Why NMOS input: measured |Vsg| of the sky130 pfet is about 1.0-1.14 V in moderate inversion,
  so a PMOS pair cannot take VCM = 0.9 V. NMOS pair needs a gate of at least about 0.8 V.
  Check the input range in simulation; raise VCM to 1.0 V if the margin is too small.
- Targets: DC gain >= 65 dB, GBW >= 5 MHz worst corner (about 8 MHz typical),
  phase margin about 60 deg, load about 12 pF (integrator capacitor plus parasitics).
- Starting point: Cc = 2 pF, input pair L = 1 um, about 5 uA per side, output stage about 130 uA.
- Summing resistors are a free parameter (100 kohm to 1 Mohm): larger = lighter op-amp load,
  slightly more noise.
- Device data: analog/sim/charz/results_tt.txt (typical corner, Vds = 0.9 V).

## Verification log
- Python model matches ngspice (behavioural op-amps) to 5 digits:
  f0 4982.6 Hz, Q 1.003 at A0 = 1000, GBW = 5 MHz, nominal f0 = 5 kHz, Q = 1.

## Digital
- SPI mode 0, 16-bit frame (R/W, 7-bit address, 8-bit data), shift register clocked by sck,
  outputs latched when cs_n rises so the block is quiet while idle.
- Registers: 0x00 ID, 0x01 F0_TRIM, 0x02 F0_RANGE, 0x03 Q_SEL, 0x04 CTRL.
