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

## Op-amp targets (first pass)
- DC gain >= 60 dB, GBW >= 5 MHz in the worst corner, phase margin about 60 degrees.
- Model check (model/biquad_model.py): Q error about 3.7 % worst case at 20 kHz, Q = 2.

## Digital
- SPI mode 0, 16-bit frame (R/W, 7-bit address, 8-bit data), shift register clocked by sck,
  outputs latched when cs_n rises so the block is quiet while idle.
- Registers: 0x00 ID, 0x01 F0_TRIM, 0x02 F0_RANGE, 0x03 Q_SEL, 0x04 CTRL.
