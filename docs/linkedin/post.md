# LinkedIn: Smart Zigbee Knob

Image: `smart_zigbee_knob_linkedin.png` (1600×900, regenerate with `componi_immagine.py`).
Repository: https://github.com/MirkoUgoliniDev/SmartZigbeeKnob

Two versions below. The **post** is what people actually read in the feed (LinkedIn cuts the preview after
about 3 lines, so the first sentence does all the work; keep it under 1,300 characters and put the link in the
text, not only in a comment). The **article** is for the "Write article" feature or for a follow-up post once
the boards arrive.

---

## Post (short, feed)

One knob. No app, no cloud, no screen. Just turn it and the lights follow.

I designed a battery-powered Zigbee rotary controller from scratch and I'm releasing the whole thing as open
source and open hardware: firmware, PCB, enclosure.

What's inside:
• ESP32-C6 module on a custom Ø60 mm round board, 49 parts assembled by JLCPCB on one side
• LiPo charged over USB-C, reverse-polarity protection, a dedicated header to measure current with a Nordic PPK2
• An accelerometer wakes it up when you touch it, so by the time you turn the knob it is already awake
• Reverse-mounted RGB LED: the light goes through a hole in the PCB and up a light pipe in the lid
• Gestures instead of buttons: turn, press-and-turn for colour temperature, triple-click for presets, hold to store a scene
• Zigbee bindings: it talks to the lights directly, Home Assistant can be off

Firmware in ESP-IDF, board in KiCad 10, enclosure fully parametric in FreeCAD, everything verified
(ERC 0, DRC 0, 0 interferences between PCB and case) and ready to order.

Licensed MIT + CERN-OHL-P v2. Repo, schematics, Gerbers, STEP, 3D-printable STLs and the Mermaid
architecture diagrams are here:
https://github.com/MirkoUgoliniDev/SmartZigbeeKnob

Next step: boards on order, then real-world battery life numbers with the PPK2. I'll share them.

#OpenHardware #OpenSource #Zigbee #ESP32 #KiCad #FreeCAD #HomeAssistant #IoT #EmbeddedSystems #HardwareDesign

---

## Article (long form)

### I wanted a light switch that feels good. So I designed one.

Every smart home ends up with the same problem: the lights are smart, the way you control them is not. A
phone app, a voice assistant, or a wall of identical plastic buttons. I wanted the opposite: one physical
control, with the feel of a good volume knob, that works whether or not the home server is running.

The result is the **Smart Zigbee Knob**, and today I'm publishing it in full as open source and open hardware.

#### One control, many gestures

There are no buttons to learn. The knob does everything:

- turn: brightness, with acceleration (a quick spin makes bigger steps);
- press and turn: colour temperature, warm to cold;
- click: on/off; double click: full brightness; long press: night light;
- triple click: next preset, the LED shows the preset colour;
- hold for 3 seconds: store the current state of the lights into that preset.

Presets are Zigbee scenes stored in the lamps themselves. The knob sends standard commands through Zigbee
bindings, so the lights answer directly: Home Assistant can be switched off and the knob keeps working.
Zigbee2MQTT and ZHA are both supported.

#### The hardware

- **ESP32-C6-MINI-1** module on a custom round Ø60 mm 2-layer board; the antenna sticks out past the board
  edge, the enclosure leaves it room.
- **Power**: 1000 mAh LiPo, MCP73831 charger at 210 mA over USB-C, load sharing so the radio is never fed by
  the charger, a P-MOS against reversed battery connectors, and a low-quiescent LDO.
- **Input**: Bourns PEC11R encoder counted in hardware (PCNT), with its push button.
- **Wake on touch**: an LIS3DH accelerometer wakes the chip from deep sleep when you touch the device, so
  the first command after a long idle still feels instant.
- **Feedback**: an SK6812MINI-E RGB LED mounted upside down; the light passes through a hole in the PCB and up
  a 3 mm light pipe in the lid. The LED is switched off at the transistor when idle: 0 µA.
- **Measurement built in**: a JST-SH header in series with the battery for a Nordic PPK2, a solder jumper to
  bypass it in normal use, and a debug UART header that keeps working in deep sleep when the native USB is off.
- **Assembly**: all 49 SMD parts on one side, every one in the LCSC catalogue, assembled by JLCPCB. The only
  through-hole part is the encoder, five pins by hand.

#### The firmware

ESP-IDF 6.1 with Espressif's Zigbee SDK. The device is a Sleepy End Device: light sleep after 1.5 s, deep
sleep after 10 minutes, wake sources are the knob, the accelerometer, the USB cable and a 6-hour timer for the
battery report. State and presets survive in RTC memory. The gesture engine is a small state machine; the
whole thing was reviewed for race conditions between the input, application and Zigbee tasks.

#### The enclosure

Three printed parts plus the light pipe, fully parametric in FreeCAD: change the battery thickness in the
spreadsheet and everything follows. Screws only from the bottom, a registration lip between base and lid,
the knob with a D-shaped bore and a grub screw. The STEP of the assembled PCB is imported into the CAD and
checked for interferences on every change: zero. Dimensioned drawing sheets are generated automatically.

#### What "ready" means here

ERC 0, DRC 0, schematic/PCB/firmware pinout consistency checked by script, a CPL file with exactly one row per
component (I found and fixed a bug where range designators like C1-C3 silently dropped six parts), firmware
compiled, Gerbers, BOM and CPL in the repository. Boards are about to be ordered; real battery life numbers
will come from the PPK2 and I will publish them.

#### Open, properly

- Firmware and scripts: MIT.
- Schematic, PCB and enclosure: CERN-OHL-P v2, the permissive open hardware licence.
- Documentation and renders: CC BY 4.0.

Everything, including the architecture diagrams and the step-by-step JLCPCB ordering guide, is at
https://github.com/MirkoUgoliniDev/SmartZigbeeKnob

If you build one, or want to adapt it (a 10 mm battery, a different knob, a metal case with the U.FL
module variant), the repository is set up for exactly that.

#OpenHardware #OpenSource #Zigbee #ESP32 #KiCad #FreeCAD #HomeAssistant #IoT #EmbeddedSystems

---

## Notes before posting

- Post it from your profile with the image attached; LinkedIn shows a 1.91:1 image without cropping.
- Everything above is true as of 2026-11-28: the design is complete and verified, no board has been built yet.
  Do not add battery-life figures until measured.
- If you want to mention the AI-assisted workflow (Claude Code for scripting, reviews and documentation), one
  line in the article is enough; it is your call.
