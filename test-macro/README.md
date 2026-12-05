# Mixed-signal macro test (sky130) - Stage B and C

**Honest status:** I could not run Magic, ngspice, Netgen or LanEx where I wrote these
files. The files are written carefully but untested. Expect to fix small things
(a menu name, a flag). When something fails, copy the exact error text and ask.

You will build `dummy_macro`: a 200 x 200 um analog block with 5 pins.

| Pin | Meaning | Layer |
|---|---|---|
| VDDA / VSSA | analog supply / ground | met4 stripes |
| ctrl | digital input (from a flip-flop) | met3 |
| ain / aout | analog in / out | met3 |

Circuit: inverter (ctrl -> ctrl_n), a series poly resistor ain -> aout, and an NMOS
that shunts aout to VSSA when ctrl is 0.

---------------------------------------------------------------------------
## Step 0. Unpack and check the environment (in Ubuntu/WSL)

    cd ~ && unzip mstest.zip && cd mstest
    chmod +x *.sh */*.sh
    ./check_env.sh

All lines must say [ OK ]. If PDK files are missing, install the sky130A PDK
(`ciel` or `volare`) and set `export PDK_ROOT=...` in `~/.bashrc`.

---------------------------------------------------------------------------
## Step 1. Simulate the schematic

    ./sim/run_sim.sh            # batch: prints numbers and PASS/CHECK
    ./sim/run_sim.sh plot       # interactive: then type  plot v(ain) v(aout) v(ctrl)

Expected: pp(aout) with ctrl=1 close to pp(ain) (about 1 V); with ctrl=0 roughly
0.1 V; RESULT: PASS. The netlist is `macro/dummy_macro_schematic.spice`. It was
written by hand for this first test. For the real filter you will draw it in
xschem and export the netlist instead.

---------------------------------------------------------------------------
## Step 2. Draw the layout

### 2a. Create the frame by script (boundary, pins, power stripes)

    ./mag/magic.sh frame

This writes `mag/dummy_macro.mag`. Open it:

    ./mag/magic.sh gui
    # if it errors about OpenGL:   MAGIC_DISPLAY=X11 ./mag/magic.sh gui

### 2b. Magic survival kit

- Click in the layout window first, so it has keyboard focus.
- Press `:` to type a command (this is the "colon prompt"). Press `v` to view everything.
- The "box" is the cursor rectangle: left-click sets one corner, right-click sets
  the opposite corner.
- Paint a layer into the box: middle-click the layer in the palette on the side,
  or type `:paint met2`. Erase with `:erase met2`.
- `u` = undo. `:save` = save. `:drc check` then `:drc find` jumps to the next error;
  `:drc why` explains the error under the box.
- Layer names: li1 (local interconnect), met1..met4. Contacts between them are
  `mcon` (li1-met1), `via` (met1-met2), `via2` (met2-met3), `via3` (met3-met4).
  In the palette they may appear as viali / m1contact / m2contact / m3contact / m4contact.

### 2c. Place the four devices with the PDK's parameterised cells

Never draw transistor layers by hand. Use the **Devices** menu in the Magic window
menu bar (it may be named "Devices 1" / "Devices 2"). Choosing an entry opens a
dialog; fill in the values and press Draw. The device appears with its lower-left
corner at the box corner, so position the box first.

| Device | Menu entry | Width | Length | Notes |
|---|---|---|---|---|
| XMP | sky130_fd_pr__pfet_01v8 | 2 | 0.15 | enable guard ring / N-well tap |
| XMN | sky130_fd_pr__nfet_01v8 | 1 | 0.15 | enable guard ring / substrate tap |
| XMS | sky130_fd_pr__nfet_01v8 | 2 | 0.15 | enable guard ring / substrate tap |
| XR1 | sky130_fd_pr__res_high_po_1p41 | 1.41 | 10 | 1 finger |

If you do not find the menu, try the console command
`:magic::gencell sky130::sky130_fd_pr__nfet_01v8` (it should open the same dialog).
I cannot see your Magic version, so if neither works, tell me what the menu bar shows.

Suggested floor plan (keep everything between the two met4 stripes, x = 43..157 um,
and leave 5 um between devices):

    top    : XR1 (resistor)
    middle : XMS (shunt NMOS)
    bottom : XMP above XMN (the inverter), side by side with XMS if space allows

Why taps matter: the N-well must be tied to VDDA and the substrate to VSSA. Without
a tap, extraction invents a net called VSUBS and LVS fails. The guard-ring option in
the device dialog gives you the tap.

### 2d. Wire it up

Draw with the box + paint method. Every connection below is one net:

| Net | Connect together |
|---|---|
| VDDA | XMP source, XMP N-well tap, then to the VDDA met4 stripe |
| VSSA | XMN source, XMS source, all substrate taps, XR1 body tap, then to the VSSA met4 stripe |
| ctrl | XMP gate + XMN gate (poly), then to the ctrl pin |
| ctrl_n | XMP drain + XMN drain, and XMS gate |
| ain | XR1 end 1, then to the ain pin |
| aout | XR1 end 2 + XMS drain, then to the aout pin |

Recipe for one wire from a device terminal up to a pin: paint met1 over the terminal's
li1 contact (via `mcon`), run met1 sideways, change layers with `via`/`via2`/`via3`
as you go up to met3 (signals) or met4 (power). The power stripes are already on met4;
reach them with a met3 wire plus a `via3`. A `via3` stack touching the stripe is enough.

Keep power wires wide (at least 0.5 um), signal wires 0.3 um or wider.

### 2e. Clean DRC

    :drc check
    :drc count        (want 0)
    :drc find         (jumps to the next error)
    :drc why          (says what rule is broken)

Common beginner errors: metal too close to other metal (spacing), via not fully
covered by metal (enclosure), tiny metal pieces (min area). Fix, repeat, `:save`.

---------------------------------------------------------------------------
## Step 3. Export and LVS

    ./mag/magic.sh export        # DRC count, extraction, GDS, LEF
    ./scripts/inspect_lef.sh     # sanity-check the LEF
    ./scripts/run_lvs.sh         # Netgen compares layout vs schematic

Want: "Circuits match uniquely". If not, read `lvs/comp.out`:

| Symptom in comp.out | Likely cause |
|---|---|
| Extra net/pin `VSUBS` | missing substrate tap, or tap not connected to VSSA |
| Pin names differ or are missing | label typo; check `ain aout ctrl VDDA VSSA` exactly |
| Device count differs | a device missing/duplicated, or the resistor in the layout is a different type |
| Device parameters differ | W/L in layout dialog differ from the schematic file |
| Two nets merged ("shorted") | a wire touches the wrong stripe; find it with `:select net` |
| Pins not on any device | PFET/NFET body or well not tied to the right supply |

---------------------------------------------------------------------------
## Step 4. Put the macro into LanEx

Files you now have: `macro/dummy_macro.gds .lef .lib .v` and the schematic netlist.
RTL: `lanex/src/top.v`. Config template: `lanex/config.json` (LibreLane-style names).
Compare each key with LanEx's GitHub docs: names may differ. The ones to look for:

| In config.json | Purpose |
|---|---|
| MACROS.dummy_macro.gds/lef/lib/vh/spice | the macro views |
| instances.u_macro.location | fixed lower-left position in um |
| PDN_MACRO_CONNECTIONS | "instance  chip_vdd  chip_gnd  macro_vdd_pin  macro_gnd_pin" |
| FP_MACRO_*_HALO | keep-out margin around the macro |

Notes:
- top.v does NOT list VDDA/VSSA. In LibreLane flows the power-delivery network
  connects macro power pins. For this first test, VDDA/VSSA share the chip's VPWR/VGND.
  Separate analog supplies are a later step.
- Run your usual LanEx command with this config, then open the final GDS in KLayout
  and check: macro present at (150,150); met5 straps over it touch the met4 stripes;
  no digital wire crosses it; ain/aout reach chip pins; DRC and LVS reports.

| Symptom | Likely cause / fix |
|---|---|
| Liberty parse error | simplify: change the `inout` analog pins to `input` / `output` in the .lib |
| LVS: macro appears empty / not matched | LanEx did not get the macro SPICE (check the `spice` key / equivalent) |
| LVS: floating VDDA/VSSA | PDN never connected: no strap crosses the pins; adjust location/pitch |
| Router cannot reach ain/aout | pin layer unreachable; try moving the pins to met2 in `draw_frame.tcl`, re-export |
| Config key rejected | LanEx names differ: check its docs |
