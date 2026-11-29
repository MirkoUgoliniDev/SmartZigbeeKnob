# Smart Zigbee Knob

*English · [Italiano](README.it.md)*

A **rechargeable, battery-powered Zigbee knob**: one control, a quality rotary encoder
(turn and press), with 4 presets recalled by gestures. Built on the ESP32-C6
(ESP32-C6-MINI-1 module on a custom round Ø60 mm board).
ESP-IDF firmware; works with **Zigbee2MQTT** and **ZHA** and, through Zigbee bindings,
controls the lights even when Home Assistant is off.

<p align="center">
  <img src="Case/render/case_montato.png" width="46%" alt="Assembled enclosure with knob">
  <img src="Case/render/case_esploso.png" width="46%" alt="Exploded view: base with PCB, lid, light pipe, knob">
</p>

| | |
|:---:|:---:|
| ![PCB, component side](PCB/render/pcb_3d_sotto.png) | ![PCB, knob side](PCB/render/pcb_3d_sopra.png) |
| *Solder side: ESP32-C6 module with protruding antenna, LiPo, USB-C* | *Knob side: PEC11R encoder and the LED light hole* |
| ![ESP32-C6 module and power section](PCB/render/pcb_modulo_esp32_dettaglio.png) | ![Open enclosure with the PCB](Case/render/case_aperto.png) |
| *Detail: module, LDO, charger and protections* | *Base with the PCB fitted, standoffs and battery bay* |

**At a glance**
- Round Ø60 mm board, 2 layers, 49 components assembled by JLCPCB on one side only; encoder soldered by hand.
- 1000 mAh LiPo charged over USB-C (210 mA), reverse-polarity protection, in-circuit current measurement with a PPK2.
- Sleepy End Device: light sleep after 1.5 s, deep sleep after 10 min, wake on touch (LIS3DH).
- Reverse-mount RGB LED: the light comes out through a hole in the PCB and up a light pipe in the lid.
- Ø76 mm enclosure in three printed parts, screws from the bottom only, fully parametric in FreeCAD.
- Architecture diagrams (hardware, firmware, Zigbee): [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Ready for production

The [PCB/](PCB/) folder holds everything needed to have the board made and assembled by JLCPCB,
already verified (ERC 0, DRC 0, schematic/PCB/firmware consistency 0, one CPL row per component):

| File | Purpose |
|---|---|
| [gerber/SmartZigbeeKnob_gerber.zip](PCB/gerber/SmartZigbeeKnob_gerber.zip) | 2-layer Gerbers + separate PTH/NPTH drill files, ready to upload |
| [bom/SmartZigbeeKnob_BOM_JLCPCB.csv](PCB/bom/SmartZigbeeKnob_BOM_JLCPCB.csv) | BOM with LCSC codes, 29 rows / 49 components, single supplier |
| [bom/SmartZigbeeKnob_CPL_JLCPCB.csv](PCB/bom/SmartZigbeeKnob_CPL_JLCPCB.csv) | positions and rotations for assembly (Bottom side) |
| [SmartZigbeeKnob_schema.pdf](PCB/SmartZigbeeKnob_schema.pdf) | A3 schematic |
| [3d/SmartZigbeeKnob_PCB.step](PCB/3d/SmartZigbeeKnob_PCB.step) | full 3D model with the real components |
| [SmartZigbeeKnob.kicad_pro](PCB/SmartZigbeeKnob.kicad_pro) | KiCad 10 source project |

Single-side assembly, Basic parts except 10 Extended ones, component cost about $11 per board.
The step-by-step procedure is in [Ordering assembled boards from JLCPCB](#ordering-assembled-boards-from-jlcpcb);
the encoder (the only THT part, knob side) is soldered by hand.

## Layout

| Folder | Contents |
|---|---|
| [Firmware/](Firmware/) | ESP-IDF v6.1 project (`main/`, `sdkconfig`), [Zigbee2MQTT](Firmware/zigbee2mqtt/) converter, firmware `.claude` |
| [PCB/](PCB/) | KiCad 10 project: schematic and round Ø60 mm PCB, BOM/CPL/Gerbers for JLCPCB, STEP, renders, scripts |
| [Case/](Case/) | enclosure, light pipe and knob, parametric in FreeCAD: STEP/STL and dimensioned drawings |
| [docs/HARDWARE.md](docs/HARDWARE.md) | block diagram, pinout, bill of materials, power budget, PCB, enclosure, reviews |

## Commands

| Gesture | Zigbee command | Z2M action |
|---|---|---|
| Turn | Level Control *step with on/off* | `brightness_step_up` / `_down` |
| Turn while holding the knob down | Color Control *step color temperature* | `color_temperature_step_up` / `_down` |
| Click | On/Off *toggle* | `toggle` |
| Double click | *move to level* 254 | `brightness_move_to_level` |
| Long press (0.8-3 s, no turning) | *move to level* 25 (night light) | `brightness_move_to_level` |
| Triple click | next preset 1→2→3→4→1: Scenes *recall*, the LED lights up in the preset colour | `recall_1` … `recall_4` |
| Hold 3 s, then release | Scenes *store* into the current preset (saves the current state of the lights); it saves on release, so holding all the way to the reset (10 s) does not overwrite a preset | `store_1` … `store_4` |
| Click BOOT (on the board) | report the battery right away | — |
| Knob held 10 s, or BOOT 5 s | factory reset and new pairing | — |

Preset colours: 1 cyan, 2 purple, 3 yellow, 4 white. The current preset survives deep sleep.

Rotation: commands go out at most every 80 ms, accumulating the detents, with acceleration
(fast turn = bigger steps). Clockwise = brighter / cooler light.

## Status LED (RGB SK6812MINI-E, reverse mount)

| Colour | Meaning |
|---|---|
| Orange, slow breathing | USB connected, **charging** |
| Dim steady green | USB connected, **charge complete** |
| Blue breathing | looking for a Zigbee network (pairing) |
| Green, 3 blinks | joined the network |
| One long flash in the preset colour | preset recalled (triple click) |
| 2 blinks in the preset colour (1 cyan, 2 purple, 3 yellow, 4 white) | preset stored |
| One green / yellow / red flash when waking from deep sleep with a push (not with a bump) | battery > 50 % / 20-50 % / < 20 % |
| Red, 2 short flashes | battery below 10 %: recharge |
| Steady white, 1 s | factory reset |

Plugging in the USB cable wakes the device even from deep sleep and shows the charge state at once;
while the cable stays connected it never enters deep sleep. The LED is powered only while it is on
(0 µA when off); the maximum brightness is set in menuconfig (`Luminosita' massima`).

## Measuring the current draw (Nordic PPK2)

The board has **J4**, a 3-pin **JST-SH** connector (1 mm pitch, SMD, low profile) next to the LiPo
connector, mouth towards the edge: pin 1 = battery (BATT_RAW), pin 2 = circuit (+BATT), pin 3 = GND.
Next to it is **JP1**, a solder bridge between pins 1 and 2.

> **Important:** in normal use **JP1 must be closed** with a drop of solder, otherwise the battery
> does not power the circuit (with USB connected it works anyway).

To measure the current:

1. Unplug the USB (with USB connected the device does not sleep and runs from the cable).
2. Open JP1 (remove the solder with desoldering braid).
3. Connect the PPK2 in **Ampere meter** mode with a 3-pin JST-SH lead (sold pre-crimped,
   "JST SH 1.0 mm 3 pin"): VIN to pin 1, VOUT to pin 2, GND to pin 3.
4. In nRF Connect → Power Profiler start the measurement: you will see the radio peaks, the light
   sleep between polls and, after 10 minutes without touching it, deep sleep.
5. When done, close JP1 again.

If you measure often you can leave JP1 open and keep a JST-SH plug in J4 with wires 1 and 2 joined:
it acts as a jumper and comes off in a second.

## Power management

1. **Active**: while in use the chip is awake and the encoder is counted in hardware (PCNT).
2. **Light sleep** after 1.5 s of inactivity: it stays in the network as a *Sleepy End Device* and
   any movement or button wakes it in a few ms. No command is lost, response is immediate.
3. **Deep sleep** after 10 minutes without touching it. It wakes on:
   - the **knob push**: the command runs as soon as the device rejoins the network (~0.5-1 s);
   - the **USB cable**: plugging it in wakes the device and shows the charge state;
   - the **LIS3DH motion sensor**: just touch the device and by the time you turn the knob it is
     ready. If it is not used within 60 s of a motion wake-up it goes back to deep sleep;
   - a **timer every 6 hours** to report the battery and stay in the network.

All timings are set in `idf.py menuconfig` → **Smart Zigbee Knob**.

## Ordering assembled boards from JLCPCB

Every component is in the LCSC/JLCPCB catalogue (codes in the `LCSC` property of the symbols; details
and Basic/Extended in [docs/HARDWARE.md](docs/HARDWARE.md)). The order files are in `PCB/gerber/`
and `PCB/bom/`, regenerated with:

```powershell
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\PCB
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --no-x2 --no-netlist --subtract-soldermask -o gerber/ SmartZigbeeKnob.kicad_pcb
```
```powershell
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb export drill --format excellon --excellon-units mm --excellon-separate-th -o gerber/ SmartZigbeeKnob.kicad_pcb
```

Procedure:
1. On [jlcpcb.com/quote](https://cart.jlcpcb.com/quote) upload `PCB/gerber/SmartZigbeeKnob_gerber.zip`.
   Settings: 2 layers, 1.6 mm, any colour, **ENIG** finish recommended (LGA pads of the LIS3DH and
   the fine pads of the module), "Remove order number: specify a location" if you do not want the code on the board.
2. Enable **PCB Assembly**: **Bottom** side, *Economic*. Everything assembled sits underneath, LED
   included (reverse mount, the light exits through a hole in the PCB). On top only the through-hole
   encoder remains: tick "THT assembly" or solder it yourself (5 pins, 2 minutes).
3. Upload `PCB/bom/SmartZigbeeKnob_BOM_JLCPCB.csv` and `PCB/bom/SmartZigbeeKnob_CPL_JLCPCB.csv`
   (49 components: check that JLCPCB recognises them all, no "not found" row).
4. Check the placement preview. The CPL already carries the JLCPCB rotation and position corrections
   (`PCB/scripts/cpl_jlcpcb.py`): pin 1 of every JLCPCB model must sit on the silkscreen mark (U1, U2-U5,
   Q1-Q3, D1, LED1, J1-J4). If something is off, fix the CPL and upload it again: edits made in the viewer
   are lost on reload.
5. The 10 Extended parts cost $3 each, one-off; Basic parts are free.

After assembly: close **JP1** with a drop of solder (otherwise the battery does not power the circuit),
connect the LiPo to J2, flash the firmware over USB-C.

## Build and flash

Requires ESP-IDF ≥ 5.3 (tested with **ESP-IDF v6.1**). The Zigbee libraries
(`esp-zigbee-lib` / `esp-zboss-lib` 1.6.9) are downloaded automatically.

```powershell
. C:\Espressif\tools\Microsoft.v6.1.PowerShell_profile.ps1
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\Firmware
idf.py set-target esp32c6
idf.py build
idf.py -p COMx flash monitor
```

Programming and logs go over USB-C (native USB Serial/JTAG): esptool puts the C6 into download mode
by itself, even on a blank board. BOOT and RESET (SW6/SW7, solder side, under the battery) are for
emergencies only: hold **BOOT**, press and release **RESET**, then release BOOT. With the USB
connected to the PC the device does not enter light sleep, so the logs stay stable.

To erase the Zigbee pairing as well: `idf.py -p COMx erase-flash flash`.

To watch the behaviour during deep sleep too, when the native USB is off, there is **J3**: a 3-pin
JST-SH (1 GND, 2 TX, 3 RX, 3.3 V levels) for a USB-to-serial adapter (J3 TX → adapter RX). Same
connector and same lead as J4.

## Pairing with Zigbee2MQTT

1. Copy [Firmware/zigbee2mqtt/smart_zigbee_knob.mjs](Firmware/zigbee2mqtt/smart_zigbee_knob.mjs) into
   `<z2m-data>/external_converters/` and restart Zigbee2MQTT.
2. Enable *Permit join*.
3. Power the knob: if it has never been paired, the LED **breathes blue** while it looks for the
   network and gives **3 green blinks** when it joins.
4. In Z2M open the device and press **Reconfigure** while keeping it awake (turn the knob):
   this creates the bindings to the coordinator and configures the battery reporting.

With **ZHA** no converter is needed: the commands arrive as `zha_event`.

### Controlling lights without Home Assistant (binding)

In Z2M → device → **Bind**: bind endpoint 1 to a lamp or a group for the *OnOff*, *LevelCtrl*,
*ColorCtrl* and *Scenes* clusters. Commands go straight to the lights and the knob keeps working
with Home Assistant off.

### Presets (scenes)

The 4 presets are scenes with IDs 1-4 stored in the bound lamps. A **triple click** moves to the next
preset (the LED shows its colour); to save one, set the lights as you like and **hold the knob for
3 s**: the current state is stored into the current preset (2 blinks).
If you use a Zigbee group, set its ID in menuconfig (`Group ID usato per le scene`).

### Home Assistant automation example (Z2M, MQTT)

```yaml
alias: Knob - preset 1 opens the relax scene
triggers:
  - trigger: mqtt
    topic: zigbee2mqtt/SmartZigbeeKnob/action
    payload: recall_1
actions:
  - action: scene.turn_on
    target:
      entity_id: scene.relax
mode: single
```

## Code structure

| File | Role |
|---|---|
| `Firmware/main/main.c` | application logic: events → Zigbee commands, battery, deep sleep |
| `Firmware/main/input.c` | encoder (PCNT), button sampling, wake-up from light sleep |
| `Firmware/main/buttons.c` | debounce and gestures (click, double click, long press, store, reset) |
| `Firmware/main/zb_knob.c` | Zigbee stack: endpoint, commissioning, sending commands, battery reports |
| `Firmware/main/power.c` | power management, wake-up causes, entering deep sleep |
| `Firmware/main/lis3dh.c` | accelerometer as a touch sensor |
| `Firmware/main/battery.c` | LiPo measurement with calibrated ADC |
| `Firmware/main/led.c` | SK6812 LED: animations, charge state, powered only while on |
| `Firmware/main/Kconfig.projbuild` | all parameters (pins, steps, timings, thresholds) |
| `Firmware/zigbee2mqtt/smart_zigbee_knob.mjs` | external Zigbee2MQTT converter |

Source code comments and the project's working documents are in Italian.

## License

Open source and open hardware:

| Part | License |
|---|---|
| Firmware (`Firmware/`) and scripts | [MIT](LICENSE) |
| Hardware: schematic, PCB, enclosure (`PCB/`, `Case/`) | [CERN-OHL-P v2](LICENSE-HARDWARE) (permissive open hardware) |
| Documentation, drawings and renders | [CC BY 4.0](LICENSE-DOCS) |

Third-party libraries, KiCad library parts and vendor 3D models keep their own terms: see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Copyright (c) 2026 Mirko Ugolini.
