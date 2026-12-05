# Programmable audio biquad (sky130A)

A mixed-signal learning project: an SPI-controlled state-variable filter with low-pass,
high-pass, band-pass and band-stop outputs, 1 kHz to 20 kHz, built with open-source tools
(xschem, ngspice, Magic, Netgen, KLayout) and the LanEx RTL-to-GDS flow.

## Status
| Step | State |
|---|---|
| 0. Toolchain + test macro through LanEx (DRC/LVS clean) | done (`test-macro/`) |
| 1. Python model of the biquad | done (`model/`) |
| 2. ngspice with ideal op-amps | next |
| 3. Op-amp design, corners | |
| 4. Full biquad with trim, Monte Carlo | |
| 5. Layout, DRC, LVS, post-layout simulation | |
| 6. SPI block (RTL, cocotb), integration in LanEx | |
| 7. Write-up | |

## Layout of the repository
- `docs/` - decisions log and notes
- `model/` - Python model (`python3 model/biquad_model.py`)
- `analog/` - xschem, simulation, layout, exported macro views
- `rtl/` - SPI block and its tests
- `flow/` - LanEx config / macro overlay (no absolute paths)
- `test-macro/` - the small analog macro used to prove the flow
- `scripts/` - helpers

## Setup
    pip install -r model/requirements.txt
    python3 model/biquad_model.py

Needs the sky130A PDK installed separately (not stored here).
