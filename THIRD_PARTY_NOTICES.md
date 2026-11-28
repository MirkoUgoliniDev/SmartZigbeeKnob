# Third-party notices

The Smart Zigbee Knob project is released under its own licenses (see [LICENSE](LICENSE),
[LICENSE-HARDWARE](LICENSE-HARDWARE) and [LICENSE-DOCS](LICENSE-DOCS)). It builds on, or redistributes,
the following third-party material, each under its own terms. Nothing in this repository changes those terms.

## Firmware (downloaded at build time, not redistributed here)

| Component | Source | License |
|---|---|---|
| ESP-IDF v6.1 | https://github.com/espressif/esp-idf | Apache-2.0 |
| esp-zigbee-lib / esp-zboss-lib 1.6.9 | https://components.espressif.com | Espressif's own license for the Zigbee SDK and the ZBOSS stack (binary libraries, see the license files inside the components) |
| led_strip 3.x | https://components.espressif.com/components/espressif/led_strip | Apache-2.0 |

The `managed_components/` folder is not part of the repository: the component manager fetches these
packages from the Espressif registry when the firmware is built.

## PCB design files (redistributed in `PCB/`)

| Item | Source | License / terms |
|---|---|---|
| KiCad symbol, footprint and 3D libraries (resistors, capacitors, SOT-23, USB-C GCT USB4105, JST-SH, LIS3DH LGA, SK6812MINI-E footprint, ...) | https://gitlab.com/kicad/libraries | CC-BY-SA 4.0 with the KiCad library exception (using them in a design does not make the design a derivative work) |
| ESP32-C6-MINI-1 footprint and STEP model (`PCB/3d/espressif/`) | https://github.com/espressif/kicad-libraries | License of the Espressif KiCad libraries repository (see its LICENSE file) |
| 3D models of the LiPo connector S2B-PH-SM4-TB, of the SK6812MINI-E LED and of the PEC11R encoder (`PCB/3d/lcsc/`) | EasyEDA / LCSC part library, exported with `easyeda2kicad` | EasyEDA/LCSC terms of use for their component library; models are redistributed only to let the board be viewed and the enclosure be checked, not for any other purpose |
| `easyeda2kicad` (tool used once to export the models above, not redistributed) | https://github.com/uPesy/easyeda2kicad.py | AGPL-3.0 |
| Freerouting 2.1.0 (`PCB/tools/`, excluded from the repository, no longer used) | https://github.com/freerouting/freerouting | GPL-3.0 |

Component datasheets and the JLCPCB/LCSC part numbers are referenced, not copied.

## Enclosure (`Case/`)

| Item | Source | License |
|---|---|---|
| FreeCAD 1.1 (tool, not redistributed) | https://www.freecad.org | LGPL-2.1-or-later |
| `Template_A3_Cartiglio.svg` drawing template | made for this project (derived from the FreeCAD TechDraw templates) | CC BY 4.0 with this project |

## Documentation

Mermaid diagrams are rendered by GitHub; no Mermaid code is redistributed.
Product names (ESP32, Zigbee, JLCPCB, LCSC, KiCad, FreeCAD, Nordic PPK2, Home Assistant, Zigbee2MQTT) belong
to their respective owners and are used only to describe compatibility.
