# Smart Zigbee Knob — hardware

Custom board powered by a rechargeable LiPo battery (USB-C charging), built around an **ESP32-C6-MINI-1** module,
with a high-quality encoder as the only control (presets via gestures), an RGB status LED, a motion sensor
to wake from deep sleep and a J4 connector to measure power consumption with a Nordic PPK2.

## Why a module and not the bare chip

The bare ESP32-C6 (QFN40) requires an RF matching network, a 40 MHz crystal, external flash
and a designed and tuned antenna: without RF instruments the Zigbee range suffers.
The **ESP32-C6-MINI-1-N4** module (13.2 × 16.6 mm, 4 MB flash, PCB antenna) already includes all
of this, is certified and can be hand-soldered (0.8 mm pitch, side pads + central ground pad:
solder paste on the central pad and hot air, or a hot plate, is recommended).
The **-1U** variant with a U.FL connector is available if the enclosure is metal.

## Schematic (KiCad 10)

- [PCB/SmartZigbeeKnob.kicad_pro](../PCB/SmartZigbeeKnob.kicad_pro): KiCad project
- [PCB/SmartZigbeeKnob_schema.pdf](../PCB/SmartZigbeeKnob_schema.pdf): schematic in PDF (A3)
- [PCB/genera_schema.py](../PCB/genera_schema.py): generates the schematic. Component values
  are in the `P` dictionary and footprints in `FP`. After a change:
  `python PCB/genera_schema.py`. ERC: 0 violations.

The schematic uses only symbols and footprints from the official KiCad 10 libraries, with footprint and
manufacturer part number (MPN) already assigned. The regulator is drawn with the XC6220B331MR symbol, which has
the same pinout as the RT9080-33GJ5; the encoder uses the ALPS EC11E footprint, compatible with the PEC11R.
Connections are made with net labels: in KiCad *Tools → Update PCB from Schematic*
brings everything into the PCB.

## PCB (KiCad 10)

- [PCB/SmartZigbeeKnob.kicad_pcb](../PCB/SmartZigbeeKnob.kicad_pcb): **round Ø60 mm**, 2 layers, 1.6 mm thick
- Renders: [top](../PCB/render/pcb_sopra.png), [bottom](../PCB/render/pcb_sotto.png),
  [3D top](../PCB/render/pcb_3d_sopra.png), [3D bottom](../PCB/render/pcb_3d_sotto.png);
  layers in PDF: [pcb_strati.pdf](../PCB/render/pcb_strati.pdf)
- **Complete 3D model** for designing the enclosure: [PCB/3d/SmartZigbeeKnob_PCB.step](../PCB/3d/SmartZigbeeKnob_PCB.step)
  (board + all components, Ø30 knob included). The knob (a placeholder for the enclosure) and the
  BOOT/RESET buttons are generated parametrically by
  [PCB/3d/genera_modelli_3d.py](../PCB/3d/genera_modelli_3d.py) with FreeCAD:
  `& "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" genera_modelli_3d.py`, then `genera_pcb.py models`.
- Encoder SW1: **real** model from the LCSC catalog (`easyeda2kicad --3d --lcsc_id C143790`, file
  `SW-TH_5P-L12.5-W13.4-P2.50-LS14.5.step`), rotated by -90° and moved onto the axis of the ALPS EC11E footprint
  (offset 7.5 ; -2.5 ; 5.5 mm: the model has the shaft at the origin and the bottom of the body at z = -5.5).
  Shaft: 15 mm above the body, i.e. about 21.5 mm from the PCB; the knob spans 12.5 to 24.5 mm.
- ESP32-C6-MINI-1 module: **official Espressif** 3D model (repository github.com/espressif/kicad-libraries,
  file in `PCB/3d/espressif/`), aligned to the KiCad footprint with offset (-6.55 ; -5.6 ; 0.5) mm.
  USB-C GCT USB4105 and JST-SH (J3, J4): official KiCad models. J2 (JST-PH SMD) and LED1 (SK6812MINI-E):
  models from the LCSC/EasyEDA catalog downloaded with `easyeda2kicad --3d --lcsc_id C295747 C5149201`
  into `PCB/3d/lcsc/` (J2 aligned to the KiCad footprint with offset +1.0 ; -2.45 mm).
- **Enclosure** (folder `Case/`, parametric FreeCAD with a "Parametri" sheet, script
  `genera_contenitore.py`): Ø76 disc (2 mm wall, Ø72 inside to make room for the antenna), height
  25.3 mm without the knob: floor 2 + 12.6 below the PCB (J2 JST-PH 5.6 + 603450 battery at 6 + 1 clearance)
  + PCB 1.6 + 7.1 above (encoder body 6.6 + 0.5) + plate 2. With a 103450 (10 mm) just change `batt_t`. Two parts: *Fondo* (standoffs for the 4 M2.5
  screws from below, battery seat, USB-C slot) and *Coperchio* (plate with a hole for the encoder's M7
  bushing, bosses for the self-tapping screws, light pipe boss with 2 pins Ø2.3 in the holes
  H5/H6), plus the *GuidaOttica* Ø3 and 9 mm long. The encoder nut tightens the plate onto the bushing.
  Interference check against the assembled PCB (`verifica_interferenze.py`, imports the KiCad STEP): 0;
  `Contenitore_con_PCB.FCStd` also contains the PCB for visual inspection. Dimensioned ISO E 2×2 drawing sheets
  with references to the parameters (`crea_tavola.py` + `esporta_tavola.py`): `Contenitore_Tavola1_Fondo.pdf`,
  `Contenitore_Tavola2_Coperchio.pdf`, `Contenitore_Tavola3_Pomello.pdf`.
- **Knob** (same script, part *Pomello*): Ø30 × 14 mm, filleted edge R2.5, 1 mm above the lid.
  From below: Ø13 seat up to height 11.8 that covers the M7 nut and bushing, then a D-shaped hole for the PEC11R shaft
  (Ø6 with a 4.5 flat on the +X side, measured on the LCSC model: the flat starts 15 mm from the PCB, below it
  the shaft is round), a Ø2.5 radial hole along +X for an M3 grub screw that presses on the flat. Interference check with
  the encoder: 0. No visible screws on the top side: the 4 M2.5 go in from the base.
- **Centering**: the lid has a lip (ring 1 mm × 2 mm, 0.25 clearance) that enters the base below the
  parting plane, so the two shells stay aligned and the screws are not loaded in shear.
- Final checks: every part is a single, closed and valid solid (Fondo 17.3 cm³, Coperchio 13.1,
  Pomello 9.2); no shared volume between the parts or with the assembled PCB.
- Overall dimensions: knob up to 28.5 mm above the PCB; below the PCB at most 5.6 mm (J2),
  and about 3 mm for the J2 and J4 connectors.
- [PCB/genera_pcb.py](../PCB/genera_pcb.py): placement (`PLACE` table), outline, GND planes,
  routing with Freerouting, stitching vias. It must be run with KiCad's Python:

```powershell
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\PCB
& "C:\Program Files\KiCad\10.0\bin\python.exe" genera_pcb.py place               # ricrea la scheda da zero
& "C:\Program Files\KiCad\10.0\bin\python.exe" genera_pcb.py route 60 00:06:00   # sbroglio (parte dalle piste esistenti)
& "C:\Program Files\KiCad\10.0\bin\python.exe" genera_pcb.py fill                # solo riempimento piani
```

Before `place`, regenerate the netlist from the schematic:
`kicad-cli sch export netlist --format kicadsexpr -o SmartZigbeeKnob.net SmartZigbeeKnob.kicad_sch`.
`place` **deletes the traces**: after routing by hand it must no longer be re-run.

**Layout**
- Top side: only the knob. The status LED is reverse-mounted on the bottom side, at 12 o'clock
  (center 4.2 mm from the edge): the light comes out through the hole in the PCB. The front stays clean, "dial" style,
  and JLCPCB assembly is single-sided (Bottom); the THT encoder is hand-soldered.
- **Light pipe**: a Ø3 mm transparent rod (PMMA) in the shell carries the LED light flush with the
  enclosure surface. Base resting on the PCB around the hole (the LED is underneath), top face
  frosted for a uniform point of light, hole in the shell in opaque material. The Ø3 circle
  on the PCB comments layer marks its position.  The light pipe is held by a **3D-printed
  support** fixed to the PCB with two Ø2.5 mm non-plated holes (H5, H6) symmetric about the LED:
  centers at (24.5 ; 4.45) and (35.5 ; 4.45) mm, spacing 11 mm, for 2.5 mm screws or pins
  (position found by `scripts/aggiungi_fori_led.py`, constant `LED_FIX_HOLES` in `genera_pcb.py`).
- Bottom side: all the electronics. The ESP32-C6 module sits on the right edge with the **antenna protruding
  5.5 mm** beyond the board, as Espressif recommends: the enclosure must leave room for it and
  must not be metal at that point.
- USB-C on the bottom edge (6 o'clock), with BOOT and RESET at the sides; LiPo connector on the left,
  with the entry facing down; above it is J4 (JST-SH for the PPK2, entry toward the edge) and next to it JP1 (solder bridge).
- The LIS3DH motion sensor sits under the knob, between the encoder pins.
- 4 M2.5 holes on the diagonals, 25.5 mm from the center.

**Rules**: signal traces 0.2 mm, power 0.3 mm (for about 0.5 A it is enough: a 0.3 mm outer trace
carries about 1 A), clearance 0.15 mm, via 0.6/0.3 mm, hole-to-copper distance 0.19 mm (required by the official
land pattern of the GCT USB4105 USB-C between pads and locating holes). Within the standard capabilities of
JLCPCB/PCBWay. GND planes on both sides, stitched by about 150 vias.

**Status**: fully routed (Freerouting + the last trace with `scripts/route_one.py`, a small A*
router that uses pcbnew collisions), **DRC with no errors and no missing connections**
(only cosmetic warnings remain on the silkscreen and on the thermal spokes of the mechanical pads of the USB-C shield).
Automatic consistency check (ERC, 30 electrical checks on the netlist, firmware pinout ↔ schematic,
footprints/values/nets of every PCB pad ↔ schematic): `scripts/verifica_schema.py`, to be run with KiCad's Python. Before ordering it is still advisable to open it in KiCad,
take a look at the traces and re-run *Inspect → Design Rules Checker*.

If you edit the PCB by hand, from then on do not re-run `genera_pcb.py place`
(it recreates the board from scratch and deletes the traces).

## Block diagram

```
USB-C ──┬── VBUS ──► MCP73831 (4.2 V charge) ──► BAT+ ── LiPo 1S (with PCM protection)
        │                │ STAT ─► divider ─► GPIO14 (charge state)
        │                ▼
        │        load sharing (P-MOS + Schottky)
        │                ▼
        │              VSYS ──► RT9080-33 (LDO, Iq 2 µA) ──► 3V3
        │
        ├── VBUS ── 100k/150k ──► GPIO7 (USB present, wakes from deep sleep)
        └── D-/D+ ──► USBLC6-2 ──► GPIO12 / GPIO13 (USB Serial/JTAG: flash and logs)

3V3 ── P-MOS Q2 (gate = GPIO23, pull-up 100k) ──► SK6812MINI ◄── GPIO22 (data, 33 Ω)

BAT+ ── 1 MΩ ──┬── 1 MΩ ── GND         (battery divider, ~2 µA)
               └── 100 nF ── GND ──► GPIO6 (ADC)
```

## Pinout (firmware default, configurable via menuconfig)

| GPIO | Function | Notes |
|---|---|---|
| 0-3 | free | LP: available for future additions |
| 4 | Encoder push | LP (JTAG pin MTMS, harmless with pull-up) |
| 5 | LIS3DH INT1 (or vibration sensor) | LP (JTAG pin MTDI: the firmware configures it as a digital input) |
| 6 | Battery divider | ADC1_CH6 |
| 7 | USB present (VBUS 100k/150k) | LP: plugging in the cable wakes from deep sleep |
| 8 | free | strapping: left unconnected (internal pull-up) |
| 9 | BOOT button to GND | strapping: pressed at power-up = download mode |
| 12 / 13 | USB D- / D+ | |
| 14 | Charge status (STAT 82k/150k) | low = charging, high = done (82k: the VOH of STAT stays above VIH even with VBUS at 4.5 V) |
| 16 / 17 | UART0 TX / RX | **J3** JST-SH 3-pin (1 GND, 2 TX from the chip, 3 RX to the chip), 3.3 V levels: analysis serial port, active even in deep sleep when the native USB is off |
| 18 | Encoder A | |
| 19 | Encoder B | |
| 20 / 21 | I2C SDA / SCL (LIS3DH) | 4.7 kΩ to 3V3 |
| 22 | SK6812 LED data (33 Ω in series) | |
| 23 | LED power supply (P-MOS gate, active low) | 100 kΩ pull-up: LED off in deep sleep |
| EN | Reset: 10 kΩ to 3V3 + 1 µF to GND + RESET button | |

Encoder push, sensor INT and USB present are on **GPIO 0-7 (LP domain)**, the only ones
that can wake the ESP32-C6 from deep sleep. The push closes to GND (internal pull-up).

## Bill of materials

| Ref. | Component | Notes |
|---|---|---|
| U1 | ESP32-C6-MINI-1-N4 (LCSC C5736265) | respect the keep-out zone under the antenna (no copper on any layer) |
| U2 | MCP73831T-2ACI/OT (SOT-23-5, LCSC C424093) | 4.2 V LiPo charger; R PROG 4.7 kΩ = ~210 mA (cautious choice: at 500 mA the SOT-23 would go into thermal limiting in the closed enclosure; 1000 mAh in ~5 h). GND pad with a solid connection to the plane and 2 vias next to it, to dissipate heat |
| U3 | RT9080-33GJ5 (TSOT-23-5, LCSC C841192) | 600 mA LDO, Iq 2 µA. Alternative: XC6220B331MR |
| U4 | LIS3DHTR (LGA-16 3×3, LCSC C15134) | address 0x19: SDO/SA0 and CS to 3V3 via R15 10 kΩ (with SDO to GND the internal pull-up would draw current). Soldered with hot air; for an alternative see below |
| U5 | USBLC6-2SC6 (LCSC C7519) | ESD protection on the USB lines |
| Q1 | AO3401A (P-MOS SOT-23, LCSC C15127, Basic) | load sharing: gate on VBUS with 10 kΩ to GND, source on VSYS, drain on BAT |
| Q3 | AO3401A (P-MOS SOT-23, LCSC C15127, Basic) | **battery reverse-polarity protection**: in series on the positive (drain toward J2, source toward J4/JP1, gate to GND). Correct cell: Vgs = -Vbat, conducts (~50 mΩ); reversed cell: off, body diode blocked. Downstream net: BATT_PROT |
| D1 | B5819W (Schottky SOD-123, LCSC C8598, Basic) | from VBUS to VSYS |
| J1 | USB-C 16-pin GCT USB4105-GF-A (LCSC C3020560) | CC1 and CC2 with 5.1 kΩ to GND; official KiCad footprint and 3D model |
| J2 | JST-PH 2.0 mm 2-pin **SMD** S2B-PH-SM4-TB (LCSC C295747) | battery: same JST-PH lead as commercial LiPo cells, surface mount with anchoring tabs |
| J4 | JST-SH SM03B-SRSS-TB (3-pin, 1 mm, SMD, LCSC C160403) | 1 battery, 2 circuit, 3 GND: with JP1 open you connect the PPK2 (Ampere meter) to it |
| JP1 | solder bridge | **to be closed with solder for normal use**; opened only to measure consumption |
| BT1 | LiPo 1S 1000 mAh (e.g. 603450) **with integrated PCM** | **Polarity**: pin 1 of J2 = + ("+" sign on the silkscreen). LiPo cells with JST-PH have leads whose polarity is not standardized: check with a multimeter anyway; if it is reversed Q3 blocks everything and nothing breaks. |
| SW1 | Bourns PEC11R-4215F-S0024 encoder (LCSC C143790) | 24 detents / 24 pulses, with push button, D-shaft 15 mm (the 4220K with a 20 mm knurled shaft has almost no stock). See note |
| SW6, SW7 | BOOT and RESET | XKB TS-1187A-B-A-B (LCSC C318884, Basic) |
| LED1 | SK6812MINI-E (3.2×2.8 mm, LCSC C5149201) | addressable RGB LED **reverse-mounted on the bottom side**: it emits through a 3.0×2.6 mm light hole (corners r 0.3) milled in the PCB toward the light pipe. The hole is drawn on Edge.Cuts at board level by `genera_pcb.py` (constant `LED_HOLE`), in place of the one in the KiCad footprint (3.5×3.1, too close to the pads): do not "Update footprint from library" on LED1, otherwise the large hole comes back. Powered at 3.3 V (OPSCO datasheet Rev 02: VDD 3.7-5.5 V, so below spec; common practice, to be verified on the prototype) |
| Q2 | AO3401A (P-MOS SOT-23, LCSC C15127, Basic) | cuts the LED power when it is off (powered at idle it would draw ~1 mA) |
| C | 1 µF on the LED, 10 µF + 100 nF on 3V3 near the module, 4.7 µF in/out of LDO and charger, 1 µF on EN, 100 nF divider, 2× 10 nF encoder | |
| R | 2× 1 MΩ divider, 2× 4.7 kΩ I2C, 2× 5.1 kΩ CC, 10 kΩ EN, 10 kΩ gate Q1 (discharges VBUS in ~40 ms on unplugging: otherwise VSYS stays on the body diode of Q1 and 3V3 drops below 3.0 V for 150 ms with a low cell), 100 kΩ gate Q2, 2× 1 kΩ encoder series, 4.7 kΩ PROG, 100 kΩ + 150 kΩ VBUS_DET and 82 kΩ + 150 kΩ CHG_DET, 33 Ω LED data | |

### Encoder: why the PEC11R 24/24

- The firmware counts the encoder in **hardware (PCNT) in x4 quadrature**, with a glitch filter
  and a hysteresis of 3 edges out of 4: no missed or doubled detents, even when turning quickly.
- With a "pulses = detents" encoder, at rest the A and B contacts are **open**:
  the pull-ups draw nothing while sleeping. **Check it with a multimeter on the part you buy**:
  if a contact stays closed at rest, each pull-up draws ~70 µA.
- Recommended filter: 1 kΩ in series on A and B, 10 nF to GND on the GPIO side.
- Encoder with 2 edges per detent (e.g. 30 detents/15 pulses): set
  `Fronti per scatto = 2` in menuconfig.

### Wake-up sensor: LIS3DH

- **LIS3DH**: ~3 µA, detects a touch of the knob in any orientation (high-pass filter),
  adjustable threshold. If you do not want to solder the LGA package you can use a small breakout module
  (GY-LIS3DH / Adafruit 2809) wired to the same pins. The firmware still supports, as a menuconfig
  option, an SW-18010P vibration sensor on the same pin, but the board no longer has
  its pad.

## JLCPCB production and assembly

All components are in the LCSC/JLCPCB catalog (verified on 2026-11-27 with the JLCPCB parts API,
script `scripts/jlc_api.py`). The code is in the **LCSC** property of each schematic symbol.

- **Basic** (no loading fee): all resistors and capacitors, Q1/Q2, D1, SW6/SW7.
- **Extended** (3 $ one-time each): U1, U2, U3, U4, U5, J1, J2, J3+J4 (same code), LED1, SW1 (10 codes).
- **Single-sided assembly (Bottom)**: everything mounted is on the bottom, LED included (reverse mounting).
- **THT**: only the encoder SW1 on the top side: JLCPCB assembles it for a surcharge, or it is hand-soldered (5 pins).
- J3 (UART) uses the same JST-SH as J4 (C160403): no additional Extended part.
- JP1 is copper only: it does not go in the BOM.

Files for the order (folder `PCB/bom/`): `SmartZigbeeKnob_BOM_JLCPCB.csv` (columns Comment,
Designator, Footprint, LCSC Part #) and `SmartZigbeeKnob_CPL_JLCPCB.csv` (positions). Gerbers and drill files
with `kicad-cli pcb export gerbers` / `drill` (see README).

## Estimated power consumption (to be measured on the prototype)

| State | Current | When |
|---|---|---|
| Active (knob in use) | 20-40 mA | a few seconds per interaction |
| Light sleep on the network (Sleepy End Device) | ~0.15-0.3 mA | up to 10 min after the last touch |
| Deep sleep | ~15 µA (chip 7 + LDO 2 + LIS3DH 3 + divider 2 + charger) | the rest of the time |

With 1000 mAh and typical home use (tens of interactions per day) the theoretical estimate
exceeds one year; in practice count on **6-12 months**, until you have measured the real consumption.

To further reduce light sleep consumption you can enable
`CONFIG_PM_POWER_DOWN_PERIPHERAL_IN_LIGHT_SLEEP`: in that case only GPIO 0-7 can
wake the chip, so encoder A/B would also have to be moved to the LP pins.

## Electrical review (2026-11-28)

Outcome: topology correct (load sharing, charger, LDO, USB, ADC, LIS3DH, C6 strapping, LED, J4/JP1
verified). Changes applied: R3 2 k → 4.7 k (charge ~210 mA), R5 100 k → 10 k (VBUS discharge), R20
100 k → 82 k (CHG_DET margin), Q3 AO3401A for battery reverse-polarity protection (BATT_RAW → Q3 → BATT_PROT → J4/JP1), GND pad of U2 with a solid connection to the plane + 2 thermal vias, battery traces 0.3 mm, "+" sign on J2, discarding of the first ADC reading in the firmware (GPIO6 is a
JTAG pin with a pull-up at reset). Open notes, to be evaluated on the prototype:
- D1 B5819W: reverse current of a few µA when hot (tens at 60 °C) with USB unplugged, it counts toward the deep
  sleep budget; alternative MBR0520 / PMEG2010 if the PPK2 shows more than ~10 µA.
- No fuse or TVS on VBUS (only the USBLC6): acceptable for home use; a 0.5 A PTC and a 5 V
  TVS can be added in a later revision if needed.
- IO8: Espressif recommends a 10 k external pull-up (internal active at reset): optional.
- Recommended "battery low" threshold 3.4-3.5 V: below that, the LDO is in dropout and 3V3 follows the cell.

## Layout review (2026-11-28)

Measurements made with pcbnew on the routed file (dedicated agent), then verified and corrected:
- **Thermal pad of U1 without vias**: `stitch()` excluded the whole module rectangle. Added 8 vias 0.6/0.3
  at the centers of the sub-pads of pad 49 (via-in-pad as on the Espressif DevKits; one sub-pad is
  occupied by a +3V3 trace on the F side). It is the RF reference of the module.
- **Band x > 47 mm without stitching**: 16 GND vias between the module body and the edge (y ~ 18-22 and 38-44, plus two
  next to the corner pads 50/53) and 8 vias in the islands of the B.Cu plane (C6/C7/C8/C9/C10/C12). Script
  `scripts/aggiungi_via_gnd.py` (checks copper of other nets, holes, keep-outs, edge).
- **C7 (100 nF of U1)** moved from 13 mm to 1.9 mm from the module's 3V3 pin: (55.8; 38.6) under the module, direct
  trace. **C13 (1 µF LED_VDD)** from 8 mm to 3.3 mm from the LED's VDD pin: (31.5; 9.0). Script `scripts/sposta_comp.py`
  (removes only the trace branch of the pad, checks the L-shaped courtyard of U1 and copper under the pads), then
  `route_one.py` (now accepts the width as the 8th argument; the 7th can be `-`).
- **Standoff H1 against J3**: with a Ø6 standoff 0.17 mm remained from the J3 courtyard. `d_torretta` 5.5 in the enclosure.
- **USB-C inside the wall**: the receptacle is on the PCB edge, but the wall is 6 mm further out (room for
  the antenna). The 10x5.6 slot did not let the cable connector shell through: now 13x7.5 (`usb_l`,
  `usb_h`, `usb_z` -6.6). To be tried with the cable that will be used.
- Verified with no problems: antenna keep-out (no copper from x = 59), trace widths (power 0.3,
  signals 0.2), decoupling of U3/U4, VBAT_SENSE away from switched nets, I2C, holes, silkscreen, JLCPCB rules.
- Left as is: USB D+/D- not coupled (40 vs 51 mm, 3 vias each): Full-Speed 12 Mb/s, tolerable;
  BOOT/RESET (SW6/SW7) under the battery: not needed, the C6's USB Serial/JTAG enters download mode by itself
  with esptool; in an emergency, remove the 4 screws.
Outcome: DRC 0 errors, 0 unconnected, schematic/PCB check 0/0, CPL 49 rows, enclosure 0 interferences.

## Re-check (2026-11-29)

Full re-run of the checks (ERC, schematic/PCB check, DRC) plus an independent pass with the kicad-happy analyzers
(schematic, PCB, cross-domain, EMC, Gerber). Pinouts checked against the standard parts: AO3401A (G-S-D),
MCP73831, RT9080, USBLC6-2SC6, LIS3DH. LED1 was checked against the OPSCO datasheet (Rev 02) and the LCSC/EasyEDA
footprint that JLCPCB places from: same numbering as the KiCad one (1 GND, 2 DIN, 3 VDD, 4 DOUT), GND on the
chamfer mark.
- **CPL rotations and J1 position** (found in the JLCPCB "Component Placements" viewer before ordering): with the
  raw KiCad rotations JLCPCB placed U2, U3, U5 turned by 90° and U4, LED1, Q3, J1, J2 by 180°, and J1 1.3 mm off
  its pads. Causes: JLCPCB mirrors bottom-side parts on the other axis (rotation = 180° - KiCad rotation), its
  SOT-23 / SOT-23-5 / SOT-23-6 footprints are rotated by 180° / 270° / 270° against the KiCad ones, and its USB-C
  footprint (C3020560) has its origin 1.3 mm closer to the SMD pads. The CPL is now generated by
  `scripts/cpl_jlcpcb.py`, which applies the three corrections; after the upload every polarized part was checked
  in the viewer (pin 1 of the JLCPCB model on the silkscreen mark, J1 locating pegs on the board holes).
  Corrections made by hand in the viewer are lost when the page reloads: fix the CPL file, not the viewer.
- **Open vias inside SMD pads** (solder wicking into the hole): moved just outside the pad with a short B.Cu stub,
  script `scripts/sposta_via_pad.py` (dry run with `prova`). C2, C12, SW6, SW7 (GND), R14 (I2C_SCL, via now on
  the existing B.Cu trace, F.Cu zigzag replaced by one segment) and R24 (LED_DATA, via south of the pad).
  The vias in the thermal pad of U1 stay where they are (intentional).
- Analyzer reports checked and dismissed: "+3V3 split in two islands" (KiCad connectivity: U1 pin 3 is connected
  to U3 VOUT; the analyzer is confused by track ends not centered on vias), missing pull-up on STAT (the 82k/150k
  divider covers all three states), no fiducials (JLCPCB adds them on the panel rails).
- Left as is: the nearest GND via to the GND pad of U5 is 2.6 mm away; the pad goes straight into the B.Cu plane.
Outcome: DRC 0 errors, 0 unconnected, schematic/PCB check 0/0; Gerbers, drill, zip, STEP and renders regenerated
(only copper and PTH drill changed); BOM unchanged, CPL regenerated with `scripts/cpl_jlcpcb.py`.
